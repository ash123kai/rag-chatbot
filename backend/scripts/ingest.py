"""Bulk-ingest every PDF in backend/data/manuals/ into the vector store.

Usage (from backend/):
    ./venv/bin/python scripts/ingest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.core import ingestion  # noqa: E402


def main() -> None:
    manuals_dir = Path(settings.manuals_dir)
    manuals_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(manuals_dir.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {manuals_dir}.")
        print("Drop the MHI / SCADA / PLC manuals there and re-run this script.")
        return

    total = 0
    for pdf in pdfs:
        print(f"Ingesting {pdf.name} ...", flush=True)
        result = ingestion.ingest_pdf(pdf)
        total += result["chunks_added"]
        print(f"  -> {result['chunks_added']} chunks from {result['pages']} pages")

    print(f"\nDone. {total} chunks indexed from {len(pdfs)} manual(s).")


if __name__ == "__main__":
    main()
