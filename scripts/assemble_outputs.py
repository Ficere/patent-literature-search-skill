#!/usr/bin/env python3
"""assemble_outputs -- copy search/findings artifacts into /app/output, map
output_contract fields, write reproduce.sh, a human-readable audit and
result.json (case_id, status, query summary, candidates, patent summaries,
provenance, uncertainty, limitations, change log).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import caseio
import datalib


def looks_like_filename(s):
    return isinstance(s, str) and ("/" not in s.strip("/")) and ("." in s) and " " not in s.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    args = ap.parse_args()
    work = Path(args.work)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    findings = datalib.read_json(work / "findings.json", None)
    search = datalib.read_json(work / "search_results.json", None)
    discovery = datalib.read_json(work / "discovery.json", {}) or {}
    validation = datalib.read_json(work / "validation.json", {}) or {}
    plan = datalib.read_json(work / "query_plan.json", {}) or {}
    if findings is None or search is None:
        print("ERROR: findings.json / search_results.json missing; run the pipeline first")
        return 1
    case_id = findings.get("case_id") or discovery.get("case_id") or "unknown"
    contract = discovery.get("output_contract") or {}

    fixed = ["search_report.md", "findings.json", "search_results.json", "query_log.json", "family_map.json",
             "legal_status.json", "claim_versions.json", "source_log.json", "risk_register.json",
             "candidate_set.csv", "report_claims.json", "corpus_index.json", "extract_log.json"]
    copied = {}

    def copy_art(src, name):
        src = Path(src)
        dst = out / name
        if src.exists() and src.resolve() != dst.resolve():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    for name in fixed:
        if (work / name).exists():
            copy_art(work / name, name)
            copied[name] = {"sha256": datalib.sha256_file(out / name), "bytes": (out / name).stat().st_size}
    # corpus (large-ish text) include for reproducibility
    if (work / "corpus.json").exists():
        copy_art(work / "corpus.json", "corpus.json")
    (out / "reproduce.sh").write_text(build_reproduce_sh(case_id), encoding="utf-8")

    # human-readable audit
    vsum = {"pass": validation.get("pass", 0), "warn": validation.get("warn", 0), "fail": validation.get("fail", 0)}
    lines = ["# Search validation report", "",
             f"Result: **{'PASS' if validation.get('passed') else 'FAIL'}** — pass={vsum['pass']} warn={vsum['warn']} fail={vsum['fail']}", "",
             "`validate_outputs.py` re-runs the query plan over `corpus.json` (number normalisation/matching, topic scoring, evidence anchors/snippets), checks every field value and claim quote against the corpus anchors, enforces the legal-status policy, the observed-only family policy, the source/licence tiers and the report caveats, then verifies the output contract.", ""]
    issues = [c for c in validation.get("checks", []) if c.get("level") != "pass"]
    if issues:
        lines += ["| check | level | message |", "|---|---|---|"]
        for c in issues:
            lines.append(f"| {c.get('code')} | {c.get('level')} | {str(c.get('message')).replace('|', chr(92) + '|')} |")
    else:
        lines.append("No warnings or failures.")
    lines.append("")
    (out / "search_audit.md").write_text("\n".join(lines), encoding="utf-8")

    canonical = {
        "report": "search_report.md",
        "candidates": "candidate_set.csv",
        "candidate_set": "candidate_set.csv",
        "data": "candidate_set.csv",
        "search_results": "search_results.json",
        "results": "search_results.json",
        "evidence": "search_results.json",
        "stats": "findings.json",
        "findings": "findings.json",
        "query_log": "query_log.json",
        "family_map": "family_map.json",
        "legal_status": "legal_status.json",
        "claim_versions": "claim_versions.json",
        "source_log": "source_log.json",
        "risk_register": "risk_register.json",
        "code": "reproduce.sh",
        "audit": "search_audit.md",
        "validation": "validation.json",
        "corpus": "corpus.json",
    }
    canonical = {k: v for k, v in canonical.items() if (out / v).exists() or v == "validation.json"}
    overrides = {}
    if isinstance(plan, dict):
        overrides.update(plan.get("output_contract_map") or {})
    resolution = caseio.resolve_contract(contract, canonical, overrides)
    contract_fields = {}
    missing = list(resolution["missing"])
    for field, canon in resolution["mapping"].items():
        if canon is None:
            contract_fields[field] = None
            continue
        expected = contract.get(field)
        target = canon
        if looks_like_filename(expected) and expected != canon:
            src = out / canon
            if src.exists():
                copy_art(src, expected)
                target = expected
        contract_fields[field] = target
    if "result" in contract and contract_fields.get("result") is None:
        contract_fields["result"] = "result.json"
        if "result" in missing:
            missing.remove("result")
    if missing:
        print("MISSING_CONTRACT_FIELDS:", missing)

    s = findings.get("summary", {})
    status = "ok"
    if validation.get("fail", 1) > 0 or missing or not validation.get("passed"):
        status = "partial"
    if not findings.get("patents") and not findings.get("queries"):
        status = "failed"

    all_files = {}
    for p in sorted(out.iterdir()):
        if p.is_file():
            all_files[p.name] = {"sha256": datalib.sha256_file(p), "bytes": p.stat().st_size}

    queries_out = []
    for qid in findings.get("query_order", []):
        r = findings["queries"][qid]
        q = {"id": qid, "type": r["type"]}
        if r["type"] == "number":
            q["input"] = r.get("input")
            q["canonical"] = (r.get("parsed") or {}).get("canonical")
            q["kind"] = (r.get("parsed") or {}).get("kind")
            q["parse_flags"] = (r.get("parsed") or {}).get("flags")
            q["candidates"] = [{"doc_id": c["doc_id"], "matched_field": c.get("matched_field"),
                                "matched_canonical": c.get("matched_canonical"),
                                "kind_confusion": c.get("kind_confusion"), "anchor": c.get("anchor")}
                               for c in r.get("candidates", [])]
        else:
            q["terms"] = r.get("query")
            q["synonyms"] = (r.get("params") or {}).get("synonyms")
            q["ipc"] = (r.get("params") or {}).get("ipc")
            q["candidates"] = [{"doc_id": c["doc_id"], "score": c.get("score"), "coverage": c.get("coverage"),
                                "excluded": c.get("excluded"),
                                "evidence": [{"term": e.get("term"), "field": e.get("field"),
                                              "anchor": e.get("anchor"), "snippet": e.get("snippet")}
                                             for e in c.get("evidence", [])]}
                               for c in r.get("candidates", [])]
        q["no_hit"] = bool(r.get("no_hit_reason"))
        q["no_hit_reason"] = r.get("no_hit_reason")
        queries_out.append(q)

    patents_out = []
    for did, d in findings.get("patents", {}).items():
        ls = findings.get("legal_status", {}).get("documents", {}).get(did, {})
        patents_out.append({
            "doc_id": did, "title": d.get("title"), "doc_type": d.get("doc_type"),
            "numbers": d.get("numbers", {}).get("all_canonical"),
            "legal_status": {"status": ls.get("status"), "value": ls.get("value"), "official": ls.get("official"),
                             "reason": ls.get("reason") or ls.get("note")},
            "claims_available": bool((findings.get("claim_versions", {}).get(did) or {}).get("available")),
            "n_claims": sum(len(v.get("items") or []) for v in (findings.get("claim_versions", {}).get(did) or {}).get("versions") or []),
            "family_links_observed": len((findings.get("family_map", {}).get("patents", {}).get(did) or {}).get("observed_links") or []),
            "evidence_strength": d.get("evidence_strength"),
            "flags": [f for f in (d.get("flags") or []) if not f.startswith("missing_field:")][:12],
        })

    result = {
        "case_id": case_id,
        "status": status,
        "summary": (f"{s.get('n_queries')} queries over a finite corpus of {s.get('n_documents')} documents "
                    f"({s.get('n_patents')} patents); {s.get('n_candidates')} candidate row(s); "
                    f"{s.get('n_no_hit_queries')} no-hit query(ies); legal status counts {s.get('legal_status_counts')}; "
                    f"observed family links only (not exhaustive); claim scope not assessed; not a legal opinion."),
        "queries": queries_out,
        "patents": patents_out,
        "source_tiers": s.get("source_tiers"),
        "legal_summary": {"counts": s.get("legal_status_counts"),
                          "official_register_available": findings.get("legal_status", {}).get("official_register_available"),
                          "conflicts": findings.get("legal_status", {}).get("conflicts")},
        "risk_summary": {"n": s.get("n_risks"), "high": s.get("high_risk_count")},
        "artifacts": all_files,
        "sources": {"input_dir": discovery.get("input_dir"), "task_md_sha256": discovery.get("task_md_sha256"),
                    "files": discovery.get("files"),
                    "query_date": findings.get("query_date"),
                    "scope": findings.get("scope")},
        "quality": {"validation": vsum, "validation_passed": validation.get("passed"),
                    "fails": validation.get("fails", [])},
        "uncertainty": list(dict.fromkeys([
            "finite provided corpus only; absence of a hit is not evidence of non-existence",
            "family links are observed links only; simple vs extended family not determined; equal claim scope not assessed",
            "legal status unknown or supplied_unverified unless official-register data was present in the corpus; no live status lookup",
            "claim text may come from OCR-merged or inferred boundaries where flagged",
        ] + [f"{p['doc_id']}: {p['legal_status']['status']}" for p in patents_out if p["legal_status"]["status"] in ("unknown", "supplied_unverified", "conflict")][:10])),
        "limitations": list(findings.get("limitations") or []) + ([f"output_contract fields without an artifact: {missing}"] if missing else []),
        "contract_missing": missing,
        "change_log": [
            {"step": "discover_case", "note": f"{len(discovery.get('files', []))} input file(s)"},
            {"step": "extract_corpus", "note": f"{s.get('n_documents')} documents ({s.get('by_type')})"},
            {"step": "search_corpus", "note": f"{s.get('n_queries')} queries, {s.get('n_candidates')} candidate row(s)"},
            {"step": "assemble_findings", "note": f"{s.get('n_patents')} patent dossier(s), {s.get('n_risks')} risk(s)"},
            {"step": "validate_outputs", "note": f"pass={vsum['pass']} warn={vsum['warn']} fail={vsum['fail']}"},
            {"step": "assemble_outputs", "note": "contract files copied; result.json written"},
        ],
        "run": {"skill": "patent-literature-search", "generator": "assemble_outputs.py",
                "python": sys.version.split()[0], "deterministic": True, "reproduce": "bash /app/output/reproduce.sh"},
    }
    structural = {"case_id", "status", "summary", "queries", "patents", "source_tiers", "legal_summary", "risk_summary",
                  "artifacts", "sources", "quality", "uncertainty", "limitations", "contract_missing", "change_log", "run"}
    ocv = {}
    for field, fname in contract_fields.items():
        ocv[field] = fname
        if field not in structural:
            result[field] = fname
    result["output_contract_values"] = ocv
    result["output_contract"] = contract
    datalib.write_json(out / "result.json", result)

    print(f"CASE_ID: {case_id}")
    print(f"QUERIES: {len(queries_out)} | PATENTS: {len(patents_out)} | CANDIDATES: {s.get('n_candidates')}")
    print(f"CONTRACT: {json.dumps(contract_fields, ensure_ascii=False)}")
    print(f"STATUS: {status}")
    print("RESULT:", "PASS" if status == "ok" else ("PARTIAL" if status == "partial" else "FAIL"))
    return 0 if status == "ok" else 2


def build_reproduce_sh(case_id):
    return f"""#!/usr/bin/env bash
# Reproduce the patent & literature search for case {case_id} with the patent-literature-search skill.
# Deterministic: same inputs + query_plan.json -> same corpus, normalisation, scores, findings, report and audit.
set -euo pipefail
SKILL="${{SKILL:-/skills/weekly-skill}}"
W="${{WORK:-/app/work}}"
O="${{OUT:-/app/output}}"
I="${{INPUT:-/input}}"
mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_case.py" --input "$I" --work "$W"
# If no Python PDF text route exists, dump PDF/OCR text with the runtime tools into
# $W/extracted/<pdf filename>.txt before extract_corpus.py (optional, per available tools).
python3 "$SKILL/scripts/extract_corpus.py" --input "$I" --work "$W"
# The agent writes $W/query_plan.json from templates/query_plan.template.json after reading
# task.md, case_facts.md and corpus_index.json (keep a copy of the plan used for this run in $W).
python3 "$SKILL/scripts/search_corpus.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/assemble_findings.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W" --output "$O"
"""


if __name__ == "__main__":
    raise SystemExit(main())
