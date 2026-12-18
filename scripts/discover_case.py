#!/usr/bin/env python3
"""discover_case -- scan /input for case.json, task.md, patent record files,
PDFs (USPTO facsimiles / scientific papers), text dumps and queries; write
work/discovery.json + work/case_facts.md + work/input_files.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import datalib

RECORD_SUFFIXES = {".json", ".jsonl", ".ndjson", ".csv", ".tsv"}
TEXT_SUFFIXES = {".txt", ".md", ".xml", ".html", ".htm"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    inp = Path(args.input)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)

    case_path = inp / "case.json"
    case_obj = {}
    case_error = None
    if case_path.exists():
        try:
            case_obj = json.loads(datalib.read_text(case_path)[0])
        except Exception as exc:
            case_error = str(exc)
    else:
        case_error = "case.json not found under /input"
    task_path = inp / "task.md"
    task_text = datalib.read_text(task_path)[0] if task_path.exists() else ""

    files = []
    for p in sorted(inp.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.resolve() == case_path.resolve():
            continue
        suffix = p.suffix.lower()
        if suffix == ".pdf":
            kind = "pdf"
        elif suffix in RECORD_SUFFIXES:
            kind = "record"
        elif suffix in TEXT_SUFFIXES and p.name != "task.md":
            kind = "text"
        else:
            kind = "other"
        entry = {"name": p.name, "relpath": str(p.relative_to(inp)), "path": str(p),
                 "kind": kind, "suffix": suffix, "bytes": p.stat().st_size,
                 "sha256": datalib.sha256_file(p)}
        if kind == "pdf":
            raw = p.read_bytes()
            entry["pdf_pages_guess"] = raw.count(b"/Type /Page") - raw.count(b"/Type /Pages") if b"/Type /Page" in raw else None
            entry["encrypted_hint"] = b"/Encrypt" in raw
        files.append(entry)

    tables = []
    for f in files:
        if f["kind"] != "record":
            continue
        try:
            for t in datalib.load_file(f["path"]):
                if t.get("rows"):
                    tables.append({"id": t["id"], "name": t["name"], "source": f["relpath"],
                                   "n_rows": len(t["rows"]), "columns": t["columns"], "meta": t.get("meta", {})})
        except Exception as exc:
            tables.append({"id": f["name"], "name": Path(f["name"]).stem, "source": f["relpath"],
                           "n_rows": 0, "columns": [], "error": str(exc)})

    queries = None
    if isinstance(case_obj, dict):
        for key in ("queries", "query", "questions", "tasks"):
            if key in case_obj:
                queries = case_obj[key]
                break
    if queries is not None:
        datalib.write_json(work / "queries_from_case.json", queries)

    case_id = None
    if isinstance(case_obj, dict):
        for key in ("case_id", "caseId", "id"):
            if isinstance(case_obj.get(key), (str, int)):
                case_id = str(case_obj[key])
                break
        if case_id is None and isinstance(case_obj.get("case"), dict):
            case_id = str(case_obj["case"].get("case_id") or case_obj["case"].get("id") or "") or None
    case_id = case_id or inp.name or "unknown"
    contract = datalib.output_contract_of(case_obj)

    summary = {
        "case_id": case_id,
        "input_dir": str(inp),
        "case_error": case_error,
        "case_json_keys": sorted(case_obj.keys()) if isinstance(case_obj, dict) else [],
        "task_md_present": task_path.exists(),
        "task_md_sha256": datalib.sha256_file(task_path) if task_path.exists() else "",
        "files": files,
        "record_tables": tables,
        "queries_from_case": queries,
        "output_contract": contract,
    }
    datalib.write_json(work / "discovery.json", summary)
    datalib.write_json(work / "input_files.json", files)

    lines = ["# Case discovery", ""]
    lines.append(f"- case_id: `{case_id}`")
    lines.append(f"- task.md: {'present' if task_path.exists() else 'MISSING'} ({len(task_text)} chars)")
    lines.append(f"- case.json keys: {', '.join(summary['case_json_keys']) or '(none)'}")
    if case_error:
        lines.append(f"- case.json error: {case_error}")
    lines.append("\n## Output contract (field -> expected filename)\n")
    if contract:
        for k, v in contract.items():
            lines.append(f"- `{k}` -> `{v}`")
    else:
        lines.append("- (none found; result.json will still list every artifact)")
    lines.append("\n## Files under /input\n")
    lines.append("| file | kind | bytes | pages? | sha256 |")
    lines.append("|---|---|---:|---:|---|")
    for f in files:
        lines.append(f"| `{f['name']}` | {f['kind']} | {f['bytes']} | {f.get('pdf_pages_guess') or '-'} | `{f['sha256'][:16]}` |")
    lines.append("\n## Record-like tables (patent records / papers metadata)\n")
    for t in tables:
        lines.append(f"- `{t['id']}` from `{t['source']}`: {t['n_rows']} rows x {len(t['columns'])} cols")
        lines.append(f"  - columns: {', '.join(t['columns'])}")
        if t.get("error"):
            lines.append(f"  - ERROR: {t['error']}")
    lines.append("\n## Queries found in case.json\n")
    if queries is not None:
        lines.append("```json")
        lines.append(json.dumps(queries, ensure_ascii=False, indent=2)[:4000])
        lines.append("```")
    else:
        lines.append("- (none in case.json; read task.md and write work/query_plan.json)")
    lines.append("\n## case.json facts (flattened)\n")
    if isinstance(case_obj, dict):
        for path, val in datalib.flatten_json(case_obj):
            if path in ("output_contract", "queries"):
                continue
            s = json.dumps(val, ensure_ascii=False)
            if len(s) > 700:
                s = s[:700] + "..."
            lines.append(f"- `{path}` = {s}")
    (work / "case_facts.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"CASE_ID: {case_id}")
    print(f"TASK_MD: {'present' if task_path.exists() else 'MISSING'}")
    print(f"OUTPUT_CONTRACT: {contract}")
    print(f"FILES: {len(files)} (pdf={sum(1 for f in files if f['kind']=='pdf')}, record={sum(1 for f in files if f['kind']=='record')}, text={sum(1 for f in files if f['kind']=='text')})")
    for f in files:
        print(f"  - {f['name']} [{f['kind']}] {f['bytes']} bytes" + (f" pages~{f['pdf_pages_guess']}" if f['kind'] == 'pdf' else ""))
    print(f"RECORD_TABLES: {len(tables)}")
    for t in tables:
        print(f"  - {t['id']}: {t['n_rows']} rows :: {', '.join(t['columns'][:12])}{' ...' if len(t['columns']) > 12 else ''}")
    if queries is not None:
        print(f"QUERIES_FROM_CASE: {json.dumps(queries, ensure_ascii=False)[:1500]}")
    print("RESULT: OK discovery written to", str(work / "discovery.json"))
    print("NEXT: read /input/task.md and work/case_facts.md, then run extract_corpus.py")


if __name__ == "__main__":
    main()
