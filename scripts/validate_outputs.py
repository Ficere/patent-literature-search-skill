#!/usr/bin/env python3
"""validate_outputs -- independent gate for the patent & technical literature
search skill.

A. re-runs the query plan over work/corpus.json (number normalisation/matching
   and topic scoring) and compares every candidate, score, coverage, evidence
   snippet/anchor and no-hit reason with work/search_results.json;
B. checks findings against the corpus: field values and "not_available" claims,
   claim text vs source anchor (verbatim), family links (observed only),
   legal-status policy (official register required), source/licence tiers,
   risk register, candidate rows vs candidate_set.csv;
C. checks the report: query ids, candidates, caveats (finite corpus, not
   exhaustive, claim scope not assessed, legal status, not a legal opinion),
   no placeholders, counts match;
D. optional --output: result.json case_id + every output_contract field.
Exit 0 only when zero failures.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import datalib
import patent_numbers as pn
import search_corpus as sc
from assemble_findings import _anchor_resolve, _norm

PASS = WARN = FAIL = 0
CHECKS = []
FAILS = []


def add(level, code, msg, detail=None):
    global PASS, WARN, FAIL
    if level == "pass":
        PASS += 1
    elif level == "warn":
        WARN += 1
    else:
        FAIL += 1
        FAILS.append(f"{code}: {msg}")
    CHECKS.append({"code": code, "level": level, "message": msg, **({"detail": detail} if detail else {})})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()
    work = Path(args.work)
    corpus = datalib.read_json(work / "corpus.json", None)
    search = datalib.read_json(work / "search_results.json", None)
    plan = datalib.read_json(work / "query_plan.json", None)
    findings = datalib.read_json(work / "findings.json", None)
    discovery = datalib.read_json(work / "discovery.json", {}) or {}
    if None in (corpus, search, plan, findings):
        print("ERROR: corpus.json / search_results.json / query_plan.json / findings.json missing; run extract_corpus.py, search_corpus.py and assemble_findings.py first")
        return 2
    report_path = work / "search_report.md"
    if not report_path.exists():
        print("ERROR: search_report.md missing")
        return 2
    report = report_path.read_text(encoding="utf-8")
    docs = corpus.get("documents") or []
    doc_by_id = {d["doc_id"]: d for d in docs}
    doc_by_file = {d["source_file"]: d for d in docs}
    queries = search.get("queries", {})
    order = search.get("order", [])

    # ---------------- A: re-run the search
    fresh, fresh_log = sc.run_queries(corpus, plan)
    mismatches = []
    if fresh["order"] != order:
        mismatches.append(f"query order {order} != {fresh['order']}")
    for qid in fresh["order"]:
        fq, sq = fresh["queries"][qid], queries.get(qid)
        if sq is None:
            mismatches.append(f"{qid}: missing from search_results")
            continue
        if fq["type"] != sq.get("type"):
            mismatches.append(f"{qid}: type differs")
        if fq["type"] == "number":
            if fq.get("parsed", {}).get("canonical") != sq.get("parsed", {}).get("canonical"):
                mismatches.append(f"{qid}: parsed canonical differs")
            fc = {(c["doc_id"], c.get("matched_field")): c for c in fq.get("candidates", [])}
            sc_ = {(c["doc_id"], c.get("matched_field")): c for c in sq.get("candidates", [])}
            if set(fc) != set(sc_):
                mismatches.append(f"{qid}: number candidates {sorted(sc_)} != recomputed {sorted(fc)}")
            for k in fc:
                if k in sc_ and (fc[k].get("kind_confusion") != sc_[k].get("kind_confusion") or fc[k].get("matched_canonical") != sc_[k].get("matched_canonical")):
                    mismatches.append(f"{qid}/{k}: kind/canonical mismatch")
        else:
            if len(fq.get("candidates", [])) != len(sq.get("candidates", [])):
                mismatches.append(f"{qid}: candidate count {len(sq.get('candidates', []))} != recomputed {len(fq.get('candidates', []))}")
                continue
            for i, (a, b) in enumerate(zip(fq["candidates"], sq["candidates"])):
                for field in ("doc_id", "score", "coverage", "matched_terms", "excluded"):
                    if a.get(field) != b.get(field):
                        mismatches.append(f"{qid}[{i}].{field}: {b.get(field)} != recomputed {a.get(field)}")
                ea = [(e.get("term"), e.get("field"), e.get("anchor"), e.get("snippet")) for e in a.get("evidence", [])]
                eb = [(e.get("term"), e.get("field"), e.get("anchor"), e.get("snippet")) for e in b.get("evidence", [])]
                if ea != eb:
                    mismatches.append(f"{qid}[{i}]: evidence differs from recomputed corpus evidence")
        if bool(fq.get("no_hit_reason")) != bool(sq.get("no_hit_reason")):
            mismatches.append(f"{qid}: no_hit differs")
    if mismatches:
        add("fail", "search_recompute", f"search_results.json differs from a fresh recomputation over corpus ({len(mismatches)} differences)", mismatches[:10])
    else:
        add("pass", "search_recompute", f"all {len(order)} queries reproduce identical candidates, scores, evidence anchors/snippets and no-hit flags from corpus + query plan")

    # ---------------- B: number normalisation checks
    bad_num = []
    for q in plan.get("queries", []):
        qid = str(q.get("id"))
        if q.get("type") == "number" or (q.get("type") is None and (q.get("value") or q.get("number"))):
            p = pn.parse(q.get("value") or q.get("number") or "")
            sq = queries.get(qid, {})
            if sq.get("parsed", {}).get("canonical") != p.get("canonical"):
                bad_num.append(f"{qid}: parsed canonical {sq.get('parsed', {}).get('canonical')} != {p.get('canonical')}")
            for c in sq.get("candidates", []):
                doc = doc_by_id.get(c["doc_id"])
                if doc is None:
                    bad_num.append(f"{qid}: candidate {c['doc_id']} not in corpus")
                    continue
                canon = c.get("matched_canonical")
                nstruct = doc.get("numbers") or {}
                in_doc = canon in (nstruct.get("all") or [])
                if not in_doc:
                    for vals in (nstruct.get("by_field") or {}).values():
                        if any(pn.same_number(v, canon) for v in (vals or [])):
                            in_doc = True
                            break
                if not in_doc:
                    for m in nstruct.get("mentions") or []:
                        if m.get("canonical") and pn.same_number(m.get("canonical"), canon):
                            in_doc = True
                            break
                if not in_doc:
                    for l in doc.get("family_links") or []:
                        if l.get("to") and pn.same_number(l.get("to"), canon):
                            in_doc = True
                            break
                if not in_doc:
                    bad_num.append(f"{qid}: {c['doc_id']} does not carry {canon}")
                fk = {"grant_number": "grant", "publication_number": "publication", "application_number": "application", "priority_number": "priority"}.get(c.get("matched_field"))
                expect_conf = bool(fk and p.get("kind") and fk != p.get("kind"))
                if c.get("kind_confusion") != expect_conf:
                    bad_num.append(f"{qid}/{c['doc_id']}: kind_confusion flag {c.get('kind_confusion')} != expected {expect_conf}")
    if bad_num:
        add("fail", "number_checks", f"{len(bad_num)} number normalisation/matching problems", bad_num[:10])
    else:
        add("pass", "number_checks", "number queries: canonical forms, corpus presence and kind-confusion flags are consistent")

    # ---------------- C: findings vs corpus
    patents = findings.get("patents", {})
    corpus_patents = {d["doc_id"] for d in docs if d["type"] in ("patent_record", "patent_facsimile")}
    if set(patents) != corpus_patents:
        add("fail", "dossier_coverage", f"patent dossiers {sorted(patents)} != corpus patents {sorted(corpus_patents)}")
    else:
        add("pass", "dossier_coverage", f"all {len(corpus_patents)} patents in the corpus have a dossier")
    field_problems, claim_problems, family_problems, legal_problems = [], [], [], []
    for did in sorted(corpus_patents & set(patents)):
        doc = doc_by_id[did]
        d = patents[did]
        fields = doc.get("fields") or {}
        # fields
        for key, f in d.get("fields", {}).items():
            val = f.get("value")
            if f.get("status") == "source_located":
                if key in ("grant_number", "publication_number", "application_number", "priority_number"):
                    byf = (doc.get("numbers") or {}).get("by_field", {}) or {}
                    fval = byf.get(key)
                    if fval is None:
                        fval = byf.get({"grant_number": "grant", "publication_number": "publication", "application_number": "application", "priority_number": "priority"}[key])
                    if val != (fval or []):
                        field_problems.append(f"{did}.{key}: value differs from corpus numbers")
                elif key == "title":
                    if _norm(val) != _norm(doc.get("title") if doc["type"] == "patent_facsimile" else fields.get("title")):
                        field_problems.append(f"{did}.title: value differs from corpus title")
                elif key == "ipc" and doc["type"] == "patent_facsimile":
                    if sorted(map(str, val)) != sorted(sc.ipc_codes_of(doc)):
                        field_problems.append(f"{did}.ipc: value differs from parsed IPC codes")
                elif key in ("assignee",) and doc["type"] == "patent_facsimile":
                    if _norm(val) != _norm(sc.assignee_of(doc)):
                        field_problems.append(f"{did}.assignee: value differs from parsed assignee")
                elif val != fields.get(key):
                    field_problems.append(f"{did}.{key}: value differs from corpus field")
            elif f.get("status") == "not_available":
                byf = (doc.get("numbers") or {}).get("by_field", {}) or {}
                num_present = False
                if key in ("grant_number", "publication_number", "application_number", "priority_number"):
                    fval = byf.get(key)
                    if fval is None:
                        fval = byf.get({"grant_number": "grant", "publication_number": "publication", "application_number": "application", "priority_number": "priority"}[key])
                    num_present = bool(fval)
                if fields.get(key) not in (None, "", []) or num_present:
                    field_problems.append(f"{did}.{key}: marked not_available but the corpus has a value")
            else:
                field_problems.append(f"{did}.{key}: unknown status {f.get('status')}")
        # claims: verbatim vs anchor
        cvs = (findings.get("claim_versions", {}).get(did) or {})
        doc_claims = doc.get("claims") or {}
        n_doc_claims = len(doc_claims.get("items") or []) if doc_claims.get("available") else 0
        n_find_claims = sum(len(v.get("items") or []) for v in cvs.get("versions") or [])
        if n_doc_claims != n_find_claims:
            claim_problems.append(f"{did}: findings list {n_find_claims} claim(s), corpus has {n_doc_claims}")
        for v in cvs.get("versions") or []:
            for it in v.get("items") or []:
                anchor_text = _anchor_resolve(corpus, it.get("anchor"))
                src_text = _norm(it.get("text"))
                if not src_text:
                    claim_problems.append(f"{did} claim {it.get('number')}: empty text")
                    continue
                hay = _norm(anchor_text or "")
                # claim text must be a substring of the resolved anchor or of the record claims field
                if src_text.lower() not in hay.lower():
                    rec_claims = _norm(fields.get("claims")) if isinstance(fields.get("claims"), str) else _norm(" ".join(map(str, fields.get("claims") or [])))
                    if src_text.lower() not in rec_claims.lower():
                        claim_problems.append(f"{did} claim {it.get('number')}: text not found verbatim in source anchor {it.get('anchor')}")
                # claims items in the corpus must match exactly
                corpus_item = next((x for x in (doc_claims.get("items") or []) if x["number"] == it["number"]), None)
                if corpus_item is None or _norm(corpus_item["text"]) != src_text:
                    claim_problems.append(f"{did} claim {it.get('number')}: differs from corpus claim text")
            if not v.get("source_file") or not v.get("version"):
                claim_problems.append(f"{did}: claim version missing source_file/version")
        if cvs.get("scope_comparison") != "not_asserted":
            claim_problems.append(f"{did}: scope_comparison must be 'not_asserted'")
        # family
        fam = (findings.get("family_map", {}).get("patents", {}).get(did) or {})
        corpus_links = {(l.get("to"), l.get("relation")) for l in doc.get("family_links") or []}
        find_links = {(l.get("to"), l.get("relation")) for l in fam.get("observed_links") or []}
        if not find_links <= corpus_links:
            family_problems.append(f"{did}: observed_links not present in corpus family_links: {sorted(find_links - corpus_links)[:3]}")
        if "not exhaustive" not in (fam.get("coverage") or "").lower():
            family_problems.append(f"{did}: coverage does not say 'not exhaustive'")
        if fam.get("claim_scope_equal") != "not_asserted":
            family_problems.append(f"{did}: claim_scope_equal must be 'not_asserted'")
        # legal
        ls = (findings.get("legal_status", {}).get("documents", {}).get(did) or {})
        status = ls.get("status")
        if status not in ("unknown", "supplied_unverified", "provided_official", "conflict"):
            legal_problems.append(f"{did}: invalid legal status '{status}'")
        doc_ls = doc.get("legal_status") or {}
        if status == "provided_official" and not doc_ls.get("official"):
            legal_problems.append(f"{did}: provided_official without official-register data in corpus")
        if status in ("unknown", "supplied_unverified") and not ls.get("reason"):
            legal_problems.append(f"{did}: status '{status}' without reason")
        if status == "unknown" and ls.get("official"):
            legal_problems.append(f"{did}: unknown status marked official")
        if str(ls.get("value") or "").lower() in ("active", "granted", "valid", "in force") and status == "unknown":
            legal_problems.append(f"{did}: active/granted status asserted with status=unknown")
        if status == "supplied_unverified" and str(ls.get("value") or "").lower() in ("active", "granted", "valid", "in force"):
            # allowed only when explicitly marked supplied/unverified (reason present) - recorded as uncertainty
            if not ls.get("reason") or "supplied" not in str(ls.get("reason")).lower():
                legal_problems.append(f"{did}: supplied active/granted status lacks the supplied/unverified caveat")
    if field_problems:
        add("fail", "fields_vs_corpus", f"{len(field_problems)} field values not source-located in the corpus", field_problems[:10])
    else:
        add("pass", "fields_vs_corpus", "all source_located fields match corpus values and all not_available fields are truly absent")
    if claim_problems:
        add("fail", "claims_vs_source", f"{len(claim_problems)} claim text/anchor problems", claim_problems[:10])
    else:
        add("pass", "claims_vs_source", "every claim text is verbatim in its source anchor and matches the corpus claim items")
    if family_problems:
        add("fail", "family_map", f"{len(family_problems)} family-map problems", family_problems[:10])
    else:
        add("pass", "family_map", "family links are exactly the observed corpus links; coverage says not exhaustive; scope equality not asserted")
    if legal_problems:
        add("fail", "legal_status_policy", f"{len(legal_problems)} legal-status policy problems", legal_problems[:10])
    else:
        add("pass", "legal_status_policy", "legal statuses follow the policy (unknown/supplied_unverified unless official register data in corpus)")
    # family global caveats
    famg = findings.get("family_map", {})
    if "not exhaustive" in (famg.get("coverage") or "").lower() and famg.get("claim_scope_equal") == "not_asserted" and len(famg.get("caveats") or []) >= 2:
        add("pass", "family_global", "global family caveats present (observed only, claim scope not asserted)")
    else:
        add("fail", "family_global", "global family caveats missing")
    # legal conflicts recompute
    legalg = findings.get("legal_status", {})
    conflicts = legalg.get("conflicts") or []
    if legalg.get("official_register_available") and not any((v or {}).get("official") for v in (legalg.get("documents") or {}).values()):
        add("fail", "legal_register", "official_register_available is true but no document has official status")
    else:
        add("pass", "legal_register", f"legal-status register flag consistent (official data present: {legalg.get('official_register_available')}; conflicts: {len(conflicts)})")

    # source log
    slog = findings.get("source_log") or []
    logged_files = {s.get("source_file") for s in slog}
    missing_src = [d["source_file"] for d in docs if d["source_file"] not in logged_files]
    tier_problems = []
    for s in slog:
        if s.get("tier") not in ("green", "yellow", "red"):
            tier_problems.append(f"{s.get('doc_id')}: invalid tier {s.get('tier')}")
        if not s.get("allowed_display"):
            tier_problems.append(f"{s.get('doc_id')}: allowed_display missing")
        if "live retrieval" in str(s.get("access", "")) and "no live" not in str(s.get("access", "")):
            tier_problems.append(f"{s.get('doc_id')}: access claims a live retrieval")
    if missing_src:
        tier_problems.append(f"documents missing from source log: {missing_src}")
    if not any("no live retrieval" in str(s.get("access", "")) for s in slog):
        tier_problems.append("source log does not state that no live retrieval was performed")
    if tier_problems:
        add("fail", "source_log", f"{len(tier_problems)} source/licence log problems", tier_problems[:10])
    else:
        add("pass", "source_log", f"source/licence log covers all {len(docs)} documents with green/yellow/red tiers and allowed-display rules")

    # risk register
    risks = findings.get("risk_register") or []
    risk_flags = {r.get("flag") for r in risks}
    need = {"family_not_exhaustive", "claim_scope_not_assessed", "finite_corpus_not_live_search"}
    missing_risk = need - risk_flags
    for did in corpus_patents:
        ls = (findings.get("legal_status", {}).get("documents", {}) or {}).get(did) or {}
        if ls.get("status") in ("unknown", "supplied_unverified") and f"legal_status_{ls.get('status')}" not in risk_flags:
            missing_risk.add(f"legal_status_{ls.get('status')}:{did}")
    if missing_risk:
        add("fail", "risk_register", f"risk register missing required flags: {sorted(missing_risk)[:8]}")
    else:
        add("pass", "risk_register", f"risk register covers global caveats, legal-status uncertainty and OCR/claims flags ({len(risks)} risks)")

    # candidate rows vs search + csv
    crows = findings.get("candidate_rows") or []
    exp_rows = 0
    row_problems = []
    for qid in order:
        r = queries[qid]
        exp_rows += len(r.get("candidates") or [])
    if len(crows) != exp_rows:
        row_problems.append(f"candidate_rows {len(crows)} != candidates in search results {exp_rows}")
    csv_path = work / "candidate_set.csv"
    if csv_path.exists():
        csv_rows = list(csv.DictReader(open(csv_path, newline="", encoding="utf-8")))
        if len(csv_rows) != len(crows):
            row_problems.append(f"candidate_set.csv has {len(csv_rows)} rows, findings has {len(crows)}")
        key_csv = {(r["query_id"], r["rank"], r["doc_id"]) for r in csv_rows}
        key_f = {(str(r["query_id"]), str(r["rank"]), r["doc_id"]) for r in crows}
        if key_csv != key_f:
            row_problems.append("candidate_set.csv keys differ from findings.candidate_rows")
    else:
        row_problems.append("candidate_set.csv missing")
    if row_problems:
        add("fail", "candidate_rows", "; ".join(row_problems))
    else:
        add("pass", "candidate_rows", f"candidate rows ({len(crows)}) match search results and candidate_set.csv")

    # ---------------- D: report
    rep_problems = []
    for qid in order:
        if qid not in report:
            rep_problems.append(f"query {qid} not in report")
        r = queries[qid]
        for c in r.get("candidates") or []:
            if c["doc_id"] not in report:
                rep_problems.append(f"candidate {c['doc_id']} of {qid} not in report")
    for did in patents:
        if did not in report:
            rep_problems.append(f"patent {did} dossier not in report")
    for phrase in ("finite provided corpus", "not exhaustive", "claim scope", "not a legal opinion", "Legal status"):
        if phrase.lower() not in report.lower():
            rep_problems.append(f"required caveat phrase missing: '{phrase}'")
    if "{{" in report or "}}" in report or "TODO" in report:
        rep_problems.append("report contains unresolved placeholders")
    if re.search(r"\bfamily\s+is\s+exhaustive\b", report, re.IGNORECASE) or re.search(r"\ball\s+family\s+members\b(?!\s*(are|were)\s+(not|unknown))", report, re.IGNORECASE):
        rep_problems.append("report asserts an exhaustive family")
    if rep_problems:
        add("fail", "report", f"{len(rep_problems)} report problems", rep_problems[:10])
    else:
        add("pass", "report", f"report contains all query ids, candidate doc ids, patent dossiers and required caveats ({len(report)} chars)")

    # report claims vs findings
    claims = datalib.read_json(work / "report_claims.json", None)
    if claims:
        cprob = []
        s = findings["summary"]
        if claims.get("n_queries") != s["n_queries"] or claims.get("n_documents") != s["n_documents"] or claims.get("n_patents") != s["n_patents"]:
            cprob.append("summary counts in report_claims differ from findings.summary")
        for qc in claims.get("queries", []):
            r = queries.get(qc["id"])
            if r is None or len(r.get("candidates") or []) != qc["n_results"] or bool(r.get("no_hit_reason")) != qc["no_hit"]:
                cprob.append(f"query claim {qc['id']} differs from search results")
        tier_counts = {}
        for x in (claims.get("source_tiers") or {}):
            pass
        for s2 in slog:
            tier_counts[s2["tier"]] = tier_counts.get(s2["tier"], 0) + 1
        if tier_counts != (claims.get("source_tiers") or {}):
            cprob.append("source tier counts differ from source log")
        for pc in claims.get("patents", []):
            d = patents.get(pc["doc_id"])
            if d is None:
                cprob.append(f"patent claim {pc['doc_id']} not in findings")
                continue
            if pc.get("legal_status") != (findings["legal_status"]["documents"].get(pc["doc_id"]) or {}).get("status"):
                cprob.append(f"patent claim {pc['doc_id']} legal status differs")
            ncl = sum(len(v.get("items") or []) for v in (findings["claim_versions"].get(pc["doc_id"]) or {}).get("versions") or [])
            if pc.get("claims") is not None and pc.get("evidence_strength") != d["evidence_strength"]:
                cprob.append(f"patent claim {pc['doc_id']} evidence strength differs")
        if cprob:
            add("fail", "report_claims", f"{len(cprob)} report claims inconsistent", cprob[:10])
        else:
            add("pass", "report_claims", "report counts / query / patent / source-tier claims match findings and search results")
    else:
        add("fail", "report_claims", "report_claims.json missing")

    # ---------------- E: output gate
    out = Path(args.output) if args.output else Path("/app/output")
    if (out / "result.json").exists():
        res = datalib.read_json(out / "result.json", {})
        if res.get("case_id") == findings.get("case_id"):
            add("pass", "result_case_id", f"result.json case_id = {res.get('case_id')}")
        else:
            add("fail", "result_case_id", f"result.json case_id {res.get('case_id')} != {findings.get('case_id')}")
        contract = discovery.get("output_contract") or {}
        for field in contract:
            fname = res.get(field)
            ok = bool(fname) and (out / fname).exists() and (out / fname).stat().st_size > 0
            if not ok:
                vals = res.get("output_contract_values") or {}
                fname2 = vals.get(field)
                ok = bool(fname2) and (out / fname2).exists()
            if ok:
                add("pass", f"contract_{field}", f"output_contract field '{field}' -> {fname}")
            else:
                add("fail", f"contract_{field}", f"output_contract field '{field}' is unmapped or missing")
        if res.get("contract_missing"):
            add("fail", "contract_missing", f"unmapped contract fields: {res['contract_missing']}")
        if res.get("status") == "ok":
            add("pass", "result_status", "result.json status=ok")
        else:
            add("warn", "result_status", f"result.json status={res.get('status')}")
        if res.get("queries") and res.get("artifacts"):
            add("pass", "result_content", f"result.json lists {len(res.get('queries') or [])} query result(s) and {len(res.get('artifacts') or {})} artifact(s)")
        else:
            add("fail", "result_content", "result.json missing queries/artifacts")
    else:
        add("warn", "output_gate", f"no result.json under {out} yet (run assemble_outputs.py, then re-run validate_outputs.py --output {out})")

    for f in FAILS[:25]:
        print("FAIL:", f)
    print(f"VALIDATE: {'PASS' if FAIL == 0 else 'FAIL'} pass={PASS} warn={WARN} fail={FAIL}")
    print("RESULT:", "PASS" if FAIL == 0 else "FAIL")
    datalib.write_json(work / "validation.json", {"passed": FAIL == 0, "pass": PASS, "warn": WARN, "fail": FAIL,
                                                   "checks": CHECKS, "fails": FAILS})
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
