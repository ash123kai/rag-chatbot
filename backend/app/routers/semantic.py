"""Semantic-layer endpoints: machine registry + query-driven table growth."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..config import settings
from ..core import llm, postgres, semantic
from ..models.schemas import (
    DerivedAttribute,
    ExtractRequest,
    Machine,
    MachineList,
    ParameterTable,
)

router = APIRouter(prefix="/semantic", tags=["semantic"])


@router.get("/machines", response_model=MachineList)
def machines() -> MachineList:
    items = [
        Machine(
            code=m["code"],
            name=m.get("name", ""),
            plc=m.get("plc", {}),
            description=m.get("description", ""),
        )
        for m in semantic.list_machines()
    ]
    return MachineList(machines=items)


@router.get("/status")
def status() -> dict:
    return semantic.stats()


@router.post("/extract", response_model=ParameterTable)
def extract(req: ExtractRequest) -> ParameterTable:
    """Structure free text (e.g. a chat answer) into a proposed parameter table.

    Does NOT save — the client previews/edits it, then POSTs to /parameters.
    """
    if not settings.llm_configured:
        raise HTTPException(status_code=503, detail="LLM not configured (set GROQ_API_KEY).")
    try:
        data = llm.extract_parameter_table(req.text, req.machine_code, req.name)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}") from exc
    return ParameterTable(**data)


@router.post("/derived")
def add_derived(req: DerivedAttribute) -> dict:
    """Define a DERIVED attribute = a formula over PLC tags (a virtual/computed tag).

    Stored inside a parameter table with its formula, input tags and output address.
    The bot will then generate code that reads the inputs, computes the formula, and
    writes the output.
    """
    if not postgres.available():
        raise HTTPException(status_code=503, detail="Semantic layer (PostgreSQL) is not available.")
    semantic.ensure_indexes()
    missing = semantic.missing_tags(req.machine_code, req.inputs)
    semantic.add_attribute(req.machine_code, req.parameter, {
        "name": req.name,
        "unit": req.unit,
        "formula": req.formula,
        "inputs": req.inputs,
        "output": req.output,
        "derived": True,
        "description": req.description,
    })
    return {
        "saved": req.name,
        "parameter": req.parameter,
        "machine_code": req.machine_code,
        "inputs": req.inputs,
        "missing_inputs": missing,  # input tags that don't exist yet (still saved)
    }


@router.post("/parameters")
def create_parameter(p: ParameterTable) -> dict:
    """Create/replace a parameter table — the 'grow from queries' write path."""
    if not postgres.available():
        raise HTTPException(status_code=503, detail="Semantic layer (PostgreSQL) is not available.")
    semantic.ensure_indexes()
    semantic.upsert_parameter(
        p.machine_code, p.name, p.attributes,
        category=p.category, description=p.description, kpis=p.kpis,
    )
    return {
        "machine_code": p.machine_code,
        "name": p.name,
        "attributes": len(p.attributes),
        "status": "saved",
    }
