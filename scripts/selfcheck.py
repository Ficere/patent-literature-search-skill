#!/usr/bin/env python3
"""selfcheck -- end-to-end synthetic test of the patent & technical literature
search skill (no hidden/official case data).

Builds a synthetic corpus: 6 patent records (with a deliberate mis-filed number
and a duplicate record with a conflicting supplied legal status), 3 USPTO-like
facsimile PDFs (one text-layer with claims, one OCR-merged WO claim list, one
PDF without a text layer), 2 comparison papers; runs the documented pipeline
and checks number normalisation, ranking, evidence anchors, claims, family
caveats, legal-status policy, licence tiers, report, validation and negative
cases.

Usage: python3 scripts/selfcheck.py --work /tmp/patent-selfcheck
Expected final line: RESULT: PASS (N/N checks)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
TOTAL = 0
PASSED = 0
FAILS = []


def check(cond, msg):
    global TOTAL, PASSED
    TOTAL += 1
    if cond:
        PASSED += 1
        print(f"  ok   {msg}")
    else:
        FAILS.append(msg)
        print(f"  FAIL {msg}")


def run(cmd, expect_ok=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if expect_ok and p.returncode != 0:
        print("  command failed:", " ".join(map(str, cmd)))
        print(p.stdout[-3000:])
        print(p.stderr[-2000:])
    return p


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def esc(s):
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(path, lines):
    """Write a minimal single-page PDF whose text is in an uncompressed stream."""
    content = "BT /F1 10 Tf 72 730 Td "
    parts = []
    for i, ln in enumerate(lines):
        if i == 0:
            parts.append(f"({esc(ln)}) Tj")
        else:
            parts.append(f"0 -13 Td ({esc(ln)}) Tj")
    content += " ".join(parts) + " ET"
    cb = content.encode("latin-1")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(cb)).encode() + b" >>\nstream\n" + cb + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(bytes(out))


def make_pdf_no_text(path):
    content = "q 1 0 0 1 0 0 cm Q"
    cb = content.encode("latin-1")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << >> >>",
        b"<< /Length " + str(len(cb)).encode() + b" >>\nstream\n" + cb + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(path).write_bytes(bytes(out))


def make_input(inp):
    inp.mkdir(parents=True, exist_ok=True)
    records = {
        "license": "CC-BY-4.0 (synthetic demo data)",
        "source_type": "supplied_record",
        "patents": [
            {"publication_number": "US 2021/0123456 A1", "application_number": "US 16/123,456",
             "grant_number": "US 11,123,456 B2", "title": "Solid electrolyte composition for lithium secondary battery",
             "assignee": "Apex Energy Labs", "inventors": ["A. Rivera", "M. Chen"],
             "priority_date": "2019-03-15", "filing_date": "2020-03-13", "grant_date": "2023-05-02",
             "ipc": ["H01M10/0562", "H01M4/62"],
             "abstract": "A solid electrolyte composition for lithium batteries with improved ionic conductivity.",
             "claims": ["A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.",
                        "The composition of claim 1 wherein the oxide is Li7La3Zr2O12.",
                        "A battery comprising the composition of claim 1."],
             "family": ["US 2021/0123456 A1", "EP 3 456 789 A1"]},
            {"publication_number": "US 2021/0123456 A1", "application_number": "US 16/123,456",
             "title": "Solid electrolyte composition for lithium secondary battery",
             "assignee": "Apex Energy Labs", "priority_date": "2019-03-15", "filing_date": "2020-03-13",
             "publication_date": "2021-04-29", "ipc": ["H01M10/0562"],
             "abstract": "A solid electrolyte composition for lithium secondary battery applications.",
             "claims": ["A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.",
                        "A battery comprising the composition of claim 1."],
             "family": ["US 11,123,456 B2"]},
            {"publication_number": "EP 3 456 789 A1", "application_number": "EP 20191234.5",
             "title": "Solid electrolyte composition for lithium secondary battery",
             "assignee": "Apex Energy Labs", "priority_date": "2019-03-15",
             "ipc": ["H01M10/0562"],
             "abstract": "Solid electrolyte composition for lithium battery cells.",
             "claims": ["A solid electrolyte composition comprising a garnet-type oxide.",
                        "A battery cell comprising the solid electrolyte composition."],
             "family": ["US 2021/0123456 A1"]},
            {"publication_number": "WO 2021/123456 A1", "application_number": "WO 2020/123456",
             "title": "Composite cathode active material for lithium batteries",
             "assignee": "Northwind Battery", "priority_date": "2019-12-10", "filing_date": "2020-12-09",
             "publication_date": "2021-06-24", "ipc": ["H01M4/525", "H01M4/62"],
             "abstract": "A nickel-rich composite cathode active material for lithium batteries.",
             "claims": ["A composite cathode active material comprising a nickel-rich layered oxide.",
                        "The cathode of claim 1 wherein the nickel content is at least 80 mol%."]},
            {"application_number": "US 17/555,000", "grant_number": "US 2021/0888888 A1",
             "title": "Solid electrolyte membrane and method of manufacture",
             "assignee": "Northwind Battery", "filing_date": "2021-12-01", "ipc": ["H01M50/403"],
             "abstract": "A solid electrolyte membrane for lithium batteries and a method of manufacture.",
             "claims": ["A solid electrolyte membrane comprising a polymer matrix.",
                        "The membrane of claim 1 having a thickness below 30 micrometers."],
             "legal_status": {"value": "Pending", "date": "2024-01-15"},
             "legal_status_source": "supplied record (not an official register)"},
            {"grant_number": "US 10,987,654 B1", "application_number": "US 15/987,654",
             "title": "Lithium metal anode protection layer",
             "assignee": "Northwind Battery", "priority_date": "2018-02-20", "filing_date": "2019-02-19",
             "grant_date": "2021-03-02", "ipc": ["H01M4/134", "H01M10/0525"],
             "abstract": "A protection layer for lithium metal anodes in rechargeable batteries.",
             "claims": ["A lithium metal anode comprising a protection layer.",
                        "The anode of claim 1 wherein the protection layer comprises a fluoride."],
             "legal_status": {"value": "Active", "date": "2024-02-01"},
             "legal_status_source": "supplied record (not an official register)"},
        ],
    }
    (inp / "patent_records.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    legal_notes = [
        {"grant_number": "US 10,987,654 B1", "title": "Lithium metal anode protection layer (second source)",
         "legal_status": {"value": "Expired", "date": "2023-06-30"},
         "legal_status_source": "supplied record (not an official register)",
         "abstract": "Supplied legal-status note that disagrees with the first record."}
    ]
    (inp / "legal_notes.json").write_text(json.dumps({"source_type": "supplied_record", "patents": legal_notes}, ensure_ascii=False, indent=2), encoding="utf-8")

    make_pdf(inp / "US11123456B2.pdf", [
        "United States Patent",
        "US 11,123,456 B2",
        "Title: Solid electrolyte composition for lithium secondary battery",
        "Assignee: Apex Energy Labs",
        "IPC: H01M 10/0562",
        "Abstract: A solid electrolyte composition for lithium batteries with improved ionic conductivity.",
        "What is claimed is:",
        "1. A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.",
        "2. The composition of claim 1 wherein the oxide is Li7La3Zr2O12.",
        "3. A battery comprising the composition of claim 1.",
    ])
    make_pdf(inp / "WO2021123456A1.pdf", [
        "PCT WO 2021123456 A1",
        "Title: Composite cathode active material for lithium batteries",
        "Int. Cl. H01M 4/525",
        "Abstract: A nickel-rich composite cathode active material for lithium batteries.",
        "What is claimed is: 1.A composite cathode active material comprising a nickel-rich layered oxide.2.The cathode of claim 1 wherein the nickel content is at least 80 mol%.",
    ])
    make_pdf_no_text(inp / "US20210099999A1.pdf")
    (inp / "paper_review.txt").write_text(
        "Solid-state electrolytes for lithium batteries: a review\n\n"
        "Abstract: Solid-state electrolytes are promising for lithium batteries. "
        "This review compares garnet-type solid electrolyte compositions with polymer membranes and discusses US 11,123,456 B2 as an example.\n\n"
        "Introduction: solid electrolyte lithium conductivity remains a key challenge.\n", encoding="utf-8")
    (inp / "paper_cathode.txt").write_text(
        "Nickel-rich layered cathodes for lithium batteries\n\n"
        "Abstract: Nickel-rich cathode active materials increase energy density. We compare composite cathode active material designs.\n", encoding="utf-8")

    case = {
        "case_id": "SYN-PAT-01",
        "question": "Resolve the target patent numbers, map the observed family, check claims, and find related patents and papers on solid electrolyte lithium batteries.",
        "queries": [
            {"id": "Q1", "type": "number", "value": "US 2021/0123456 A1", "note": "publication number"},
            {"id": "Q2", "type": "number", "value": "US 16/123,456", "note": "application number"},
            {"id": "Q3", "type": "number", "value": "US 11,123,456 B2", "note": "grant number"},
            {"id": "Q4", "type": "number", "value": "WO2021123456A1", "note": "OCR-merged WO number"},
            {"id": "Q5", "type": "number", "value": "US 2021/0888888 A1", "note": "mis-filed number kind"},
            {"id": "Q6", "type": "topic", "terms": ["solid electrolyte", "lithium"],
             "synonyms": {"solid electrolyte": ["solid-state electrolyte"]}, "ipc": ["H01M10"], "scope": "patents", "top_k": 10},
            {"id": "Q7", "type": "topic", "terms": ["cathode active material", "nickel"], "scope": "all", "top_k": 5},
            {"id": "Q8", "type": "topic", "terms": ["perovskite", "solar cell"], "scope": "all", "top_k": 5},
        ],
        "output_contract": {"report": "search_report.md", "candidates": "candidate_set.csv",
                            "findings": "findings.json", "legal_status": "legal_status.json",
                            "code": "reproduce.sh", "audit": "search_audit.md"},
    }
    (inp / "case.json").write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
    (inp / "task.md").write_text("# Task\nResolve the patent numbers in the queries, map observed family links, list source-located claims, check legal status where possible, and run the topic queries.\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/patent-selfcheck")
    args = ap.parse_args()
    work = Path(args.work)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    inp = work / "input"
    out = work / "output"
    make_input(inp)
    py = sys.executable
    S = lambda name: str(SCRIPTS / name)

    print("== Step 0: probe / discover / extract")
    p = run([py, S("probe_env.py"), "--work", str(work)])
    check(p.returncode == 0 and (work / "env.json").exists(), "probe_env writes env.json with PDF routes")
    p = run([py, S("discover_case.py"), "--input", str(inp), "--work", str(work)])
    disc = json.loads((work / "discovery.json").read_text())
    check(disc["case_id"] == "SYN-PAT-01", "case_id read from case.json")
    kinds = {f["name"]: f["kind"] for f in disc["files"]}
    check(kinds.get("US11123456B2.pdf") == "pdf" and kinds.get("patent_records.json") == "record" and kinds.get("paper_review.txt") == "text",
          "PDF / record / text files classified")
    check(len(disc["queries_from_case"]) == 8, "8 queries found in case.json")
    p = run([py, S("extract_corpus.py"), "--input", str(inp), "--work", str(work)])
    check(p.returncode == 0, "extract_corpus exits 0")
    corpus = json.loads((work / "corpus.json").read_text())
    docs = corpus["documents"]
    by_file = {}
    for d in docs:
        by_file.setdefault(d["source_file"], []).append(d)
    check(len(docs) == 12, f"12 documents extracted (7 records incl. duplicate, 3 facsimiles, 2 papers): got {len(docs)}")
    check({d["type"] for d in docs} == {"patent_record", "patent_facsimile", "scientific_paper"}, "document types patent_record / patent_facsimile / scientific_paper")
    fac1 = by_file["US11123456B2.pdf"][0]
    check(fac1["doc_id"] == "US11123456B2" and fac1["type"] == "patent_facsimile" and fac1["claims"]["available"] and len(fac1["claims"]["items"]) == 3,
          "US facsimile: number parsed, type patent_facsimile, 3 claims segmented")
    check(fac1["claims"]["items"][0]["text"].startswith("A solid electrolyte composition") and fac1["claims"]["items"][0]["anchor"],
          "claim text extracted verbatim with an anchor")
    fac2 = by_file["WO2021123456A1.pdf"][0]
    check(fac2["doc_id"] == "WO2021123456A1" and fac2["claims"]["available"] and len(fac2["claims"]["items"]) == 2,
          "OCR-merged WO facsimile: 2 claims segmented")
    check("ocr_boundary_merged_number" in (fac2["claims"].get("flags") or []), "OCR merged claim numbering flagged")
    check(any("ocr_merged" in (m.get("flags") or []) for m in fac2["numbers"]["mentions"]), "OCR-merged WO number mention flagged")
    fac3 = by_file["US20210099999A1.pdf"][0]
    check(fac3["extraction"].get("needs_ocr") is True and not fac3["text_blocks"], "PDF without text layer flagged needs_ocr (nothing invented)")
    paper = by_file["paper_review.txt"][0]
    check(paper["type"] == "scientific_paper" and "US11123456B2" in paper["numbers"]["all"], "review paper parsed and its patent mention normalised")
    dup = by_file["legal_notes.json"][0]
    dup_ids = [d["doc_id"] for d in docs if "US10987654B1" in d["numbers"]["all"]]
    check(len(dup_ids) == 2 and any("#" in i for i in dup_ids) and dup["legal_status"]["status"] == "supplied_unverified",
          "duplicate record kept separately (doc id suffixed) with supplied_unverified legal status")
    rec_grant = [d for d in by_file["patent_records.json"] if "US11123456B2" in d["numbers"]["all"]][0]
    check(rec_grant["legal_status"]["status"] == "unknown" and rec_grant["legal_status"]["official"] is False,
          "record without legal status -> unknown")
    check(rec_grant["license"] == "CC-BY-4.0 (synthetic demo data)", "file-level licence propagated to records")

    print("== Step 1: auto query plan from case.json (no query_plan.json yet)")
    p = run([py, S("search_corpus.py"), "--input", str(inp), "--work", str(work)])
    check(p.returncode == 0 and (work / "query_plan.json").exists(), "search_corpus falls back to queries from case.json and saves query_plan.json")
    p = run([py, S("search_corpus.py"), "--input", str(inp), "--work", str(work)])
    search = json.loads((work / "search_results.json").read_text())
    Q = search["queries"]
    check(search["order"] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"], "8 queries executed in order")
    q1 = Q["Q1"]
    check(q1["parsed"]["canonical"] == "US20210123456A1" and q1["parsed"]["kind"] == "publication", "Q1 publication number normalised")
    q1docs = {c["doc_id"]: c for c in q1["candidates"]}
    check("US20210123456A1" in q1docs and q1docs["US20210123456A1"]["matched_field"] == "publication_number" and not q1docs["US20210123456A1"]["kind_confusion"],
          "Q1 matched the publication record in its publication_number field without kind confusion")
    q2 = Q["Q2"]
    check(q2["parsed"]["canonical"] == "US16/123456" and q2["parsed"]["kind"] == "application", "Q2 application number normalised (US16/123456)")
    check({c["doc_id"] for c in q2["candidates"]} >= {"US11123456B2#2", "US20210123456A1"}, "Q2 application number matched both records carrying application_number")
    q3 = Q["Q3"]
    check(q3["parsed"]["canonical"] == "US11123456B2" and {c["doc_id"] for c in q3["candidates"]} >= {"US11123456B2", "US11123456B2#2"},
          "Q3 grant number matched the record and the facsimile")
    check(all(not c["kind_confusion"] for c in q3["candidates"]), "Q3 grant matches have no kind confusion")
    q4 = Q["Q4"]
    check(q4["parsed"]["canonical"] == "WO2021123456A1" and "ocr_merged" in (q4["parsed"]["flags"] or []), "Q4 OCR-merged WO number normalised and flagged ocr_merged")
    check({c["doc_id"] for c in q4["candidates"]} >= {"WO2021123456A1", "WO2021123456A1#2"}, "Q4 matched WO record and facsimile")
    q5 = Q["Q5"]
    q5docs = {c["doc_id"]: c for c in q5["candidates"]}
    check(q5docs and any(c["kind_confusion"] for c in q5["candidates"]), "Q5 mis-filed number flagged as kind_confusion")
    q6 = Q["Q6"]
    top6 = [c["doc_id"] for c in q6["candidates"][:3]]
    check(q6["candidates"] and q6["candidates"][0]["doc_id"] in ("US11123456B2", "US11123456B2#2"), f"Q6 ranks a US11123456B2 document first ({top6})")
    check(q6["candidates"][0]["matched_terms"] == 2 and q6["candidates"][0]["coverage"] == 1.0, "Q6 top candidate matches both terms (coverage 1.0)")
    check(all(e["anchor"] and e["snippet"] for e in q6["candidates"][0]["evidence"]), "Q6 evidence has anchors and snippets")
    check(any(fo["doc_id"] == "US20210888888A1" for fo in q6["filtered_out"]) or all(c["doc_id"] != "US20210888888A1" for c in q6["candidates"]),
          "Q6 IPC filter H01M10 excludes the H01M50/403 membrane record with a reason")
    q7 = Q["Q7"]
    q7docs = {c["doc_id"] for c in q7["candidates"]}
    check("WO2021123456A1" in q7docs and "WO2021123456A1#2" in q7docs, "Q7 cathode topic matched WO record + facsimile")
    check(any(d["type"] == "scientific_paper" and d["doc_id"] in q7docs for d in docs), "Q7 matched the cathode paper (type scientific_paper)")
    q8 = Q["Q8"]
    check(not q8["candidates"] and q8["no_hit_reason"], "Q8 (perovskite/solar) is an honest no-hit with a reason")

    print("== Step 2: findings")
    p = run([py, S("assemble_findings.py"), "--input", str(inp), "--work", str(work)])
    check(p.returncode == 0, "assemble_findings exits 0")
    findings = json.loads((work / "findings.json").read_text())
    check(len(findings["patents"]) == 10, f"10 patent dossiers (6 records + duplicate + 3 facsimiles): got {len(findings['patents'])}")
    check(findings["query_order"] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"], "findings carry all 8 queries")
    check(len(findings["candidate_rows"]) == sum(len(Q[q]["candidates"]) for q in Q), "candidate_rows equals the sum of query candidates")
    fam = findings["family_map"]
    check("not exhaustive" in fam["coverage"].lower() and fam["claim_scope_equal"] == "not_asserted", "family map caveat: observed only, not exhaustive, scope not asserted")
    famrec = fam["patents"]["US20210123456A1"]
    check(any(l["to"] == "US11123456B2" for l in famrec["observed_links"]), "observed family link US20210123456A1 -> US11123456B2 kept")
    check(any(o["number"] == "US10987654B1" for o in fam["observed_overlaps"]), "shared-number overlap recorded for the duplicated grant")
    legal = findings["legal_status"]
    check(legal["documents"]["US11123456B2"]["status"] == "unknown", "US11123456B2 legal status unknown (no official register data)")
    check(legal["documents"]["US10987654B1"]["status"] == "supplied_unverified", "supplied legal status marked supplied_unverified")
    check(any(c["number"] == "US10987654B1" for c in legal["conflicts"]), "conflicting supplied legal statuses (Active vs Expired) detected as conflict")
    check(not legal["official_register_available"], "official_register_available is false (none in corpus)")
    cv = findings["claim_versions"]
    check(len(cv["US11123456B2"]["versions"]) == 1 and len(cv["US11123456B2"]["versions"][0]["items"]) == 3,
          "US11123456B2 has its 3 claims from the facsimile")
    check(len(cv["WO2021123456A1"]["versions"]) == 1 and "ocr_boundary_merged_number" in (cv["WO2021123456A1"]["versions"][0]["flags"] or []),
          "WO claim version retains the OCR boundary flag")
    no_text_cv = next(v for k, v in cv.items() if k.startswith("US20210099999A1"))
    check(no_text_cv["available"] is False and no_text_cv["scope_comparison"] == "not_asserted",
          "PDF without text layer: no claims, scope not asserted")
    check(all(v["scope_comparison"] == "not_asserted" for v in cv.values()), "no claim-scope equality asserted anywhere")
    slog = {s["doc_id"]: s for s in findings["source_log"]}
    check(len(slog) == 12 and slog["US11123456B2"]["tier"] == "green" and slog["paper_review.txt" if "paper_review.txt" in slog else next(k for k, v in slog.items() if v["source_file"] == "paper_review.txt")]["tier"] == "yellow",
          "source log covers all docs; licensed record = green, unlicensed paper = yellow")
    notes_doc = next(k for k, v in slog.items() if v["source_file"] == "legal_notes.json")
    check(slog[notes_doc]["tier"] == "yellow" and "not specified" in slog[notes_doc]["license"], "record without licence -> yellow tier with note")
    rflags = {r["flag"] for r in findings["risk_register"]}
    check({"family_not_exhaustive", "claim_scope_not_assessed", "finite_corpus_not_live_search", "no_official_register_in_corpus", "legal_status_conflict"} <= rflags,
          "risk register includes global caveats, legal conflict and register flags")
    check(sum(1 for r in findings["risk_register"] if r["flag"] == "legal_status_unknown") >= 5, "risk register lists unknown legal status per patent")
    empty_doc = next(k for k, v in findings["patents"].items() if v["source_file"] == "US20210099999A1.pdf")
    check("needs_ocr" in findings["patents"][empty_doc]["flags"] and findings["patents"][empty_doc]["evidence_strength"] == "low",
          "no-text-layer PDF: needs_ocr flag and low evidence strength")
    check(len(findings["limitations"]) >= 6 and any("not a legal opinion" in l for l in findings["limitations"]), "limitations include non-legal-opinion statement")

    print("== Step 3: validation and assembly")
    p = run([py, S("validate_outputs.py"), "--work", str(work)])
    check(p.returncode == 0, "validate_outputs passes on clean run")
    val = json.loads((work / "validation.json").read_text())
    check(val["passed"] and val["fail"] == 0 and val["pass"] >= 12, f"validation pass={val.get('pass')} warn={val.get('warn')} fail={val.get('fail')}")
    report = (work / "search_report.md").read_text(encoding="utf-8")
    check("finite provided corpus" in report.lower() and "not exhaustive" in report.lower() and "not a legal opinion" in report.lower(),
          "report carries the required caveats")
    check("Q1" in report and "US11123456B2" in report and "legal" in report.lower(), "report lists queries, patents and legal status")
    p = run([py, S("assemble_outputs.py"), "--input", str(inp), "--work", str(work), "--output", str(out)])
    check(p.returncode == 0, "assemble_outputs exits 0")
    rjson = json.loads((out / "result.json").read_text())
    check(rjson["case_id"] == "SYN-PAT-01" and rjson["status"] == "ok", "result.json case_id + status=ok")
    for field in ("report", "candidates", "findings", "legal_status", "code", "audit"):
        fn = rjson.get(field)
        check(bool(fn) and (out / fn).exists() and (out / fn).stat().st_size > 0, f"contract field '{field}' -> {fn!r} exists")
    check(len(rjson["queries"]) == 8 and len(rjson["patents"]) == 10, "result.json lists 8 queries and 10 patent summaries")
    check(rjson["legal_summary"]["counts"].get("supplied_unverified", 0) == 3, "result legal counts: 3 supplied_unverified documents")
    check(rjson["quality"]["validation_passed"] is True and not rjson["contract_missing"], "quality validation passed, no missing contract fields")
    p = run([py, S("validate_outputs.py"), "--work", str(work), "--output", str(out)])
    val2 = json.loads((work / "validation.json").read_text())
    check(p.returncode == 0 and val2["passed"], "final validate_outputs --output passes")

    print("== Step 4: OCR text route (external text dump)")
    (work / "extracted").mkdir(exist_ok=True)
    (work / "extracted" / "US20210099999A1.pdf.txt").write_text(
        "United States Patent\nUS 2021/0099999 A1\nTitle: Solid electrolyte separator\n"
        "What is claimed is:\n1. A solid electrolyte separator comprising a ceramic layer.\n2. The separator of claim 1 wherein the ceramic layer comprises alumina.\n", encoding="utf-8")
    run([py, S("extract_corpus.py"), "--input", str(inp), "--work", str(work)])
    corpus2 = json.loads((work / "corpus.json").read_text())
    ocr_doc = next(d for d in corpus2["documents"] if d["source_file"] == "US20210099999A1.pdf")
    check(ocr_doc["extraction"]["method"].startswith("external_text_file") and ocr_doc["extraction"].get("needs_ocr") is False
          and ocr_doc["claims"]["available"] and len(ocr_doc["claims"]["items"]) == 2, "OCR text dump ingested: claims segmented, needs_ocr cleared")
    run([py, S("search_corpus.py"), "--input", str(inp), "--work", str(work)])
    run([py, S("assemble_findings.py"), "--input", str(inp), "--work", str(work)])
    p = run([py, S("validate_outputs.py"), "--work", str(work)])
    check(p.returncode == 0, "validation passes again after ingesting OCR text")
    # remove OCR dump and restore the original corpus for determinism/negative tests
    (work / "extracted" / "US20210099999A1.pdf.txt").unlink()
    run([py, S("extract_corpus.py"), "--input", str(inp), "--work", str(work)])
    run([py, S("search_corpus.py"), "--input", str(inp), "--work", str(work)])
    run([py, S("assemble_findings.py"), "--input", str(inp), "--work", str(work)])
    run([py, S("validate_outputs.py"), "--work", str(work)])

    print("== Step 5: determinism")
    h_search, h_find = sha(work / "search_results.json"), sha(work / "findings.json")
    h_report = sha(work / "search_report.md")
    run([py, S("search_corpus.py"), "--input", str(inp), "--work", str(work)])
    run([py, S("assemble_findings.py"), "--input", str(inp), "--work", str(work)])
    check(sha(work / "search_results.json") == h_search and sha(work / "findings.json") == h_find and sha(work / "search_report.md") == h_report,
          "re-running search + findings reproduces identical bytes")

    print("== Step 6: negative cases")
    orig_search = (work / "search_results.json").read_text(encoding="utf-8")
    sj = json.loads(orig_search)
    sj["queries"]["Q6"]["candidates"][0]["score"] += 5
    (work / "search_results.json").write_text(json.dumps(sj, ensure_ascii=False, indent=2), encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "search_recompute" in p.stdout, "tampered score rejected (search_recompute)")
    (work / "search_results.json").write_text(orig_search, encoding="utf-8")

    orig_find = (work / "findings.json").read_text(encoding="utf-8")
    fj = json.loads(orig_find)
    fj["claim_versions"]["US11123456B2"]["versions"][0]["items"][0]["text"] += " with invented wording"
    (work / "findings.json").write_text(json.dumps(fj, ensure_ascii=False, indent=2), encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "claims_vs_source" in p.stdout, "tampered claim text rejected (claims_vs_source)")
    fj = json.loads(orig_find)
    fj["legal_status"]["documents"]["US11123456B2"].update({"status": "provided_official", "value": "Active", "official": True})
    (work / "findings.json").write_text(json.dumps(fj, ensure_ascii=False, indent=2), encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "legal_status_policy" in p.stdout, "legal status asserted without official register data rejected (legal_status_policy)")
    fj = json.loads(orig_find)
    fj["family_map"]["patents"]["US11123456B2"]["observed_links"].append({"to": "EP9999999A1", "relation": "family", "anchor": "x#p1"})
    (work / "findings.json").write_text(json.dumps(fj, ensure_ascii=False, indent=2), encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "family_map" in p.stdout, "invented family link rejected (family_map)")
    (work / "findings.json").write_text(orig_find, encoding="utf-8")
    orig_rep = (work / "search_report.md").read_text(encoding="utf-8")
    (work / "search_report.md").write_text(orig_rep.replace("not exhaustive", "exhaustive"), encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "report" in p.stdout, "report missing the 'not exhaustive' caveat rejected")
    (work / "search_report.md").write_text(orig_rep, encoding="utf-8")
    rows = (work / "candidate_set.csv").read_text(encoding="utf-8").splitlines()
    (work / "candidate_set.csv").write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
    p = run([py, S("validate_outputs.py"), "--work", str(work)], expect_ok=False)
    check(p.returncode != 0 and "candidate_rows" in p.stdout, "candidate_set.csv missing a row rejected")
    (work / "candidate_set.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    run([py, S("validate_outputs.py"), "--work", str(work)])

    # unmapped contract field -> partial + final gate fails
    dj = json.loads((work / "discovery.json").read_text())
    dj["output_contract"]["mystery_output"] = "mystery.txt"
    (work / "discovery.json").write_text(json.dumps(dj), encoding="utf-8")
    p = run([py, S("assemble_outputs.py"), "--input", str(inp), "--work", str(work), "--output", str(out)], expect_ok=False)
    rj = json.loads((out / "result.json").read_text())
    check(p.returncode == 2 and rj["status"] == "partial" and "mystery_output" in rj["contract_missing"], "unmapped contract field -> partial + contract_missing")
    p = run([py, S("validate_outputs.py"), "--work", str(work), "--output", str(out)], expect_ok=False)
    check(p.returncode != 0 and "contract_mystery_output" in p.stdout, "final gate rejects unmapped contract field")
    dj["output_contract"].pop("mystery_output")
    (work / "discovery.json").write_text(json.dumps(dj), encoding="utf-8")
    run([py, S("validate_outputs.py"), "--work", str(work)])
    p = run([py, S("assemble_outputs.py"), "--input", str(inp), "--work", str(work), "--output", str(out)])
    check(p.returncode == 0, "restored run assembles with status ok again")
    p = run([py, S("validate_outputs.py"), "--work", str(work), "--output", str(out)])
    check(p.returncode == 0, "restored run passes the final gate again")

    print("== Step 7: empty input")
    empty = work / "empty_input"
    empty.mkdir()
    (empty / "case.json").write_text(json.dumps({"case_id": "SYN-EMPTY", "queries": [{"id": "Q1", "type": "topic", "terms": ["solid electrolyte"]}]}), encoding="utf-8")
    (empty / "task.md").write_text("no documents\n", encoding="utf-8")
    w2 = work / "w2"
    run([py, S("discover_case.py"), "--input", str(empty), "--work", str(w2)])
    p = run([py, S("extract_corpus.py"), "--input", str(empty), "--work", str(w2)])
    c2 = json.loads((w2 / "corpus.json").read_text())
    check(p.returncode == 0 and c2["documents"] == [], "empty input: corpus has zero documents (nothing fabricated)")
    run([py, S("search_corpus.py"), "--input", str(empty), "--work", str(w2)])
    s2 = json.loads((w2 / "search_results.json").read_text())
    check(s2["queries"]["Q1"]["candidates"] == [] and s2["queries"]["Q1"]["no_hit_reason"], "empty corpus: query returns honest no-hit")

    print()
    print(f"RESULT: {'PASS' if PASSED == TOTAL else 'FAIL'} ({PASSED}/{TOTAL} checks)")
    return 0 if PASSED == TOTAL else 1


if __name__ == "__main__":
    raise SystemExit(main())
