#!/usr/bin/env python3
"""probe_env -- report Python, PDF-text routes and OCR tooling before running
the patent-literature search skill."""

from __future__ import annotations

import argparse
import importlib
import json
import platform
import shutil
import sys
from pathlib import Path

PY_LIBS = ["pypdf", "PyPDF2", "fitz", "pdfplumber", "pytesseract", "yaml"]
BINARIES = ["pdftotext", "pdfinfo", "pdftoppm", "tesseract", "ocrmypdf", "python3"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    libs = {}
    for name in PY_LIBS:
        try:
            mod = importlib.import_module(name)
            libs[name] = getattr(mod, "__version__", "available")
        except Exception:
            libs[name] = None
    bins = {b: shutil.which(b) for b in BINARIES}
    pdf_routes = []
    if bins.get("pdftotext"):
        pdf_routes.append("pdftotext -layout")
    for mod in ("pypdf", "PyPDF2", "fitz", "pdfplumber"):
        if libs.get(mod):
            pdf_routes.append(mod)
    pdf_routes.append("builtin-simple-pdf (uncompressed text streams)")
    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "libs": libs,
        "binaries": bins,
        "pdf_text_routes": pdf_routes,
        "ocr_route": ("tesseract" if bins.get("tesseract") else None) or ("ocrmypdf" if bins.get("ocrmypdf") else None)
                     or ("pytesseract" if libs.get("pytesseract") else None) or "runtime OCR tool (write text to /app/work/extracted/<pdf>.txt)",
        "notes": [
            "Core scripts use only the Python standard library; patent numbers are queried against the provided corpus, never a live database.",
            "If no Python PDF extractor exists, use the runtime PDF-text / OCR tools to dump each PDF's text to /app/work/extracted/<pdf filename>.txt (page markers '--- page N ---' optional); extract_corpus.py ingests those files.",
            "PDFs without a usable text layer are flagged (text_layer=none / needs_ocr=true); their numbers/claims stay unavailable until OCR text is supplied - nothing is invented.",
        ],
    }
    (work / "env.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print("RESULT: OK env.json written")


if __name__ == "__main__":
    main()
