"""Company semantic layer — a knowledge graph stored in PostgreSQL.

Model (foreign keys form the graph):

    machines    (code PK, name, plc JSONB, aliases JSONB, description,
                 program_blocks JSONB, data_blocks JSONB)
       │
       ├── tags        (machine_code, name, description, unit, address,
       │                data_type, raw_address, default_value, kind)
       ├── alarms      (machine_code, number, description, bit_address,
       │                severity, trigger_condition)
       └── parameters  (machine_code, name, category, description,
                        attributes JSONB, kpis JSONB)

At query time we resolve the target machine, pull the parameters / tags / alarms
relevant to the question (Postgres full-text search), and hand the LLM the
company's REAL tag names and formulas so generated code is grounded in this
plant, not just the generic manual.
"""

from __future__ import annotations

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from ..models.schemas import Source
from . import postgres

# Dict keys that don't match their SQL column name (`default`/`trigger` are
# reserved-ish words, so the columns are suffixed).
_TAG_COLS = ["name", "description", "unit", "address", "data_type",
             "raw_address", "default_value", "kind"]
_ALARM_COLS = ["number", "description", "bit_address", "severity", "trigger_condition"]


def _tag_out(row: dict) -> dict:
    """Map a tags row back to the dict shape the rest of the app expects."""
    row = dict(row)
    row["default"] = row.pop("default_value", "")
    return row


def _alarm_out(row: dict) -> dict:
    row = dict(row)
    row["trigger"] = row.pop("trigger_condition", "")
    return row


def ensure_indexes() -> None:
    """Create tables + full-text indexes (kept under the old name for callers)."""
    postgres.ensure_schema()


# --------------------------------------------------------------------------- #
# Writes (seeding + query-driven growth)
# --------------------------------------------------------------------------- #
def upsert_machine(code: str, name: str, plc: dict | None = None,
                   aliases: list[str] | None = None, description: str = "",
                   program_blocks: list[dict] | None = None,
                   data_blocks: list[dict] | None = None) -> None:
    pool = postgres.get_pool()
    if pool is None:
        return
    with pool.connection() as conn:
        conn.execute(
            """
            INSERT INTO machines (code, name, plc, aliases, description,
                                  program_blocks, data_blocks)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name, plc = EXCLUDED.plc,
                aliases = EXCLUDED.aliases, description = EXCLUDED.description,
                program_blocks = EXCLUDED.program_blocks,
                data_blocks = EXCLUDED.data_blocks
            """,
            (code, name, Jsonb(plc or {}), Jsonb(aliases or []), description,
             Jsonb(program_blocks or []), Jsonb(data_blocks or [])),
        )


def upsert_tags(machine_code: str, tags: list[dict]) -> int:
    pool = postgres.get_pool()
    if pool is None:
        return 0
    with pool.connection() as conn:
        for t in tags:
            conn.execute(
                """
                INSERT INTO tags (machine_code, name, description, unit, address,
                                  data_type, raw_address, default_value, kind)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (machine_code, name) DO UPDATE SET
                    description = EXCLUDED.description, unit = EXCLUDED.unit,
                    address = EXCLUDED.address, data_type = EXCLUDED.data_type,
                    raw_address = EXCLUDED.raw_address,
                    default_value = EXCLUDED.default_value, kind = EXCLUDED.kind
                """,
                (machine_code, t["name"], t.get("description", ""), t.get("unit", ""),
                 t.get("address", ""), t.get("data_type", ""), t.get("raw_address", ""),
                 str(t.get("default", "")), t.get("kind", "")),
            )
    return len(tags)


def upsert_alarms(machine_code: str, alarms: list[dict]) -> int:
    pool = postgres.get_pool()
    if pool is None:
        return 0
    with pool.connection() as conn:
        for a in alarms:
            conn.execute(
                """
                INSERT INTO alarms (machine_code, number, description,
                                    bit_address, severity, trigger_condition)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (machine_code, number) DO UPDATE SET
                    description = EXCLUDED.description,
                    bit_address = EXCLUDED.bit_address,
                    severity = EXCLUDED.severity,
                    trigger_condition = EXCLUDED.trigger_condition
                """,
                (machine_code, a["number"], a.get("description", ""),
                 a.get("bit_address", ""), a.get("severity", ""), a.get("trigger", "")),
            )
    return len(alarms)


def upsert_parameter(machine_code: str, name: str, attributes: list[dict],
                     category: str = "", description: str = "",
                     kpis: list[dict] | None = None) -> None:
    """Create/replace a parameter table. This is what 'grow from queries' calls."""
    pool = postgres.get_pool()
    if pool is None:
        return
    with pool.connection() as conn:
        conn.execute(
            """
            INSERT INTO parameters (machine_code, name, category, description,
                                    attributes, kpis)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (machine_code, name) DO UPDATE SET
                category = EXCLUDED.category, description = EXCLUDED.description,
                attributes = EXCLUDED.attributes, kpis = EXCLUDED.kpis
            """,
            (machine_code, name, category, description,
             Jsonb(attributes or []), Jsonb(kpis or [])),
        )


def missing_tags(machine_code: str, names: list[str]) -> list[str]:
    """Return the tag symbols that don't exist for this machine."""
    pool = postgres.get_pool()
    if pool is None:
        return list(names or [])
    try:
        with pool.connection() as conn:
            rows = conn.execute(
                "SELECT name FROM tags WHERE machine_code = %s", (machine_code,)
            ).fetchall()
        have = {r[0] for r in rows}
        return [n for n in (names or []) if n not in have]
    except Exception:
        return list(names or [])


def add_attribute(machine_code: str, parameter: str, attribute: dict) -> None:
    """Add/replace a single attribute inside a parameter table (create it if new).

    Used to define a DERIVED field = combination of tags via a formula, without
    wiping the parameter's other attributes.
    """
    pool = postgres.get_pool()
    if pool is None:
        return
    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            row = cur.execute(
                "SELECT * FROM parameters WHERE machine_code = %s AND name = %s",
                (machine_code, parameter),
            ).fetchone()
    doc = row or {}
    attrs = [a for a in doc.get("attributes", []) if a.get("name") != attribute["name"]]
    attrs.append(attribute)
    upsert_parameter(
        machine_code, parameter, attrs,
        category=doc.get("category") or "derived",
        description=doc.get("description") or "Fields computed from PLC tags via formulas.",
        kpis=doc.get("kpis") or [],
    )


# --------------------------------------------------------------------------- #
# Reads
# --------------------------------------------------------------------------- #
def list_machines() -> list[dict]:
    pool = postgres.get_pool()
    if pool is None:
        return []
    try:
        with pool.connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                return cur.execute("SELECT * FROM machines ORDER BY code").fetchall()
    except Exception:
        return []


def stats() -> dict:
    empty = {"available": False, "machines": 0, "parameters": 0, "tags": 0, "alarms": 0}
    pool = postgres.get_pool()
    if pool is None:
        return empty
    try:
        with pool.connection() as conn:
            row = conn.execute(
                """
                SELECT (SELECT count(*) FROM machines),
                       (SELECT count(*) FROM parameters),
                       (SELECT count(*) FROM tags),
                       (SELECT count(*) FROM alarms)
                """
            ).fetchone()
        return {"available": True, "machines": row[0], "parameters": row[1],
                "tags": row[2], "alarms": row[3]}
    except Exception:
        return empty


def _detect_machine(question: str, machines: list[dict]) -> dict | None:
    """Match the question against machine code / name / aliases."""
    q = question.lower()
    for m in machines:
        needles = [m.get("code", ""), m.get("name", ""), *(m.get("aliases") or [])]
        for n in needles:
            if n and n.lower() in q:
                return m
    return None


# Full-text search per table. `replace(name,'_',' ')` lets "transformer temp"
# match a tag symbol like Transformer_Temp.
_FTS = {
    "tags": ("tags", "replace(name, '_', ' ') || ' ' || description"),
    "alarms": ("alarms", "number || ' ' || description || ' ' || trigger_condition"),
    "parameters": ("parameters",
                   "replace(name, '_', ' ') || ' ' || description || ' ' "
                   "|| attributes::text || ' ' || kpis::text"),
}


def _text_search(conn, table: str, query: str, machine_code: str | None, limit: int) -> list[dict]:
    tbl, doc = _FTS[table]
    # Two subtleties:
    #  * %(mc)s must be cast — Postgres cannot infer the type of a bare
    #    placeholder compared against NULL ("could not determine data type").
    #  * plainto_tsquery ANDs every word, so a multi-word question would match
    #    almost nothing. Rewriting '&' to '|' gives OR semantics (what Mongo's
    #    $text did) while still letting ts_rank order by how well each row matches.
    sql = f"""
        WITH q AS (
            SELECT replace(plainto_tsquery('english', %(q)s)::text, ' & ', ' | ')::tsquery AS tsq
        )
        SELECT t.*, ts_rank(to_tsvector('english', {doc}), q.tsq) AS score
        FROM {tbl} t, q
        WHERE (%(mc)s::text IS NULL OR t.machine_code = %(mc)s::text)
          AND to_tsvector('english', {doc}) @@ q.tsq
        ORDER BY score DESC
        LIMIT %(lim)s
    """
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            return cur.execute(sql, {"q": query, "mc": machine_code, "lim": limit}).fetchall()
    except Exception:
        return []


def search(question: str, machine_code: str | None) -> dict:
    """Return parameters / tags / alarms relevant to the question."""
    pool = postgres.get_pool()
    if pool is None:
        return {"parameters": [], "tags": [], "alarms": []}
    try:
        with pool.connection() as conn:
            params = _text_search(conn, "parameters", question, machine_code, 4)
            tags = _text_search(conn, "tags", question, machine_code, 8)
            alarms = _text_search(conn, "alarms", question, machine_code, 5)
            # Fallback: if nothing matched but we know the machine, list its
            # parameters so the model knows what the semantic layer covers.
            if machine_code and not params:
                with conn.cursor(row_factory=dict_row) as cur:
                    params = cur.execute(
                        "SELECT * FROM parameters WHERE machine_code = %s LIMIT 6",
                        (machine_code,),
                    ).fetchall()
    except Exception:
        return {"parameters": [], "tags": [], "alarms": []}
    return {
        "parameters": params,
        "tags": [_tag_out(t) for t in tags],
        "alarms": [_alarm_out(a) for a in alarms],
    }


# --------------------------------------------------------------------------- #
# LLM context
# --------------------------------------------------------------------------- #
def _fmt_tag(t: dict) -> str:
    """Format a tag as 'Name [%DB1.DBD0 · Real · kA · raw %IW256] — description'."""
    meta = [x for x in (t.get("address"), t.get("data_type"), t.get("unit")) if x]
    if t.get("raw_address"):
        meta.append(f"raw {t['raw_address']}")
    if t.get("default") not in (None, ""):
        meta.append(f"default {t['default']}")
    s = t.get("name", "")
    if meta:
        s += f" [{' · '.join(meta)}]"
    if t.get("description"):
        s += f" — {t['description']}"
    return s


def _fmt_alarm(a: dict) -> str:
    """Format an alarm as 'A008 Transformer Overtemperature [%DB2.DBX0.7 · Critical] (trigger: …)'."""
    s = f"{a.get('number', '')} {a.get('description', '')}".strip()
    meta = [x for x in (a.get("bit_address"), a.get("severity")) if x]
    if meta:
        s += f" [{' · '.join(meta)}]"
    if a.get("trigger"):
        s += f" (trigger: {a['trigger']})"
    return s


def _fmt_attrs(attrs: list[dict], limit: int = 14) -> str:
    parts = []
    for a in attrs[:limit]:
        unit = f" ({a['unit']})" if a.get("unit") else ""
        formula = f" = {a['formula']}" if a.get("formula") else ""
        extra = ""
        if a.get("inputs"):
            extra = f" [computed from tags: {', '.join(a['inputs'])}"
            extra += f" -> {a['output']}]" if a.get("output") else "]"
        parts.append(f"{a['name']}{unit}{formula}{extra}")
    if len(attrs) > limit:
        parts.append("…")
    return ", ".join(parts)


def build_context(question: str, machine: str | None = None) -> dict:
    """Build the semantic-layer context block for the LLM.

    Returns {"text": str, "sources": list[Source], "machine": str|None,
             "ask_machine": bool}. Empty/safe when Postgres is unavailable.
    """
    if not postgres.available():
        return {"text": "", "sources": [], "machine": None, "ask_machine": False}

    ensure_indexes()
    machines = list_machines()
    if not machines:
        return {"text": "", "sources": [], "machine": None, "ask_machine": False}

    # Resolve target machine.
    chosen = None
    if machine:
        chosen = next((m for m in machines if m["code"].lower() == machine.lower()), None)
    if chosen is None:
        chosen = _detect_machine(question, machines)
    ask_machine = False
    if chosen is None:
        if len(machines) == 1:
            chosen = machines[0]
        else:
            ask_machine = True

    machine_code = chosen["code"] if chosen else None
    found = search(question, machine_code)

    # --- assemble the text block ---
    lines: list[str] = ["COMPANY SEMANTIC LAYER (authoritative, company-specific ground truth):"]
    roster = "; ".join(
        f"{m['code']} — {m['name']}"
        + (f" (PLC: {m['plc'].get('family','')} {m['plc'].get('cpu','')})".rstrip() if m.get("plc") else "")
        for m in machines
    )
    lines.append(f"Machines on record: {roster}.")

    if ask_machine:
        lines.append(
            "The machine for THIS question was not identified and several exist. "
            "Before giving machine-specific tags or code, ask the engineer which "
            "machine / PLC they mean (list the options above)."
        )
    elif chosen:
        plc = chosen.get("plc") or {}
        plc_str = " ".join(x for x in [plc.get("vendor", ""), plc.get("family", ""), plc.get("cpu", "")] if x)
        lines.append(f"Target machine: {chosen['code']} — {chosen['name']}"
                     + (f" · PLC: {plc_str}" if plc_str else "") + ".")
        dbs = chosen.get("data_blocks") or []
        if dbs:
            lines.append("PLC data blocks: "
                         + "; ".join(f"{d.get('block','')} = {d.get('purpose','')}" for d in dbs))
        obs = chosen.get("program_blocks") or []
        if obs:
            lines.append("Organization blocks (OBs): "
                         + "; ".join(f"{o.get('block','')} ({o.get('purpose','')})" for o in obs))

    sources: list[Source] = []

    for p in found["parameters"]:
        attrs = _fmt_attrs(p.get("attributes") or [])
        lines.append(f"• Parameter '{p['name']}' [{p.get('machine_code','')}]: {attrs}")
        for k in (p.get("kpis") or []):
            unit = f" [{k['unit']}]" if k.get("unit") else ""
            lines.append(f"    KPI {k['name']} = {k.get('formula','')}{unit}")
        snippet = f"attributes: {attrs}"
        sources.append(Source(source=f"semantic · {p.get('machine_code','')} · {p['name']}",
                              page=None, snippet=snippet[:240], score=None))

    if found["tags"]:
        tag_str = "; ".join(_fmt_tag(t) for t in found["tags"])
        lines.append(f"• Relevant PLC tags (name [address · type · unit] — description): {tag_str}")
        sources.append(Source(source=f"semantic · {machine_code or 'tags'} · PLC tags",
                              page=None, snippet=tag_str[:240], score=None))

    if found["alarms"]:
        al_str = "; ".join(_fmt_alarm(a) for a in found["alarms"])
        lines.append(f"• Relevant alarms (number description [bit · severity] (trigger)): {al_str}")
        sources.append(Source(source=f"semantic · {machine_code or 'alarms'} · alarms",
                              page=None, snippet=al_str[:240], score=None))

    lines.append(
        "When writing code, use these EXACT tag names, attributes and formulas — "
        "they are the company's ground truth. Do not invent tag names or parameter values."
    )

    # If we found nothing machine-specific and aren't asking, keep the block minimal.
    has_facts = bool(found["parameters"] or found["tags"] or found["alarms"])
    if not has_facts and not ask_machine:
        return {"text": "", "sources": [], "machine": machine_code, "ask_machine": False}

    return {"text": "\n".join(lines), "sources": sources,
            "machine": machine_code, "ask_machine": ask_machine}
