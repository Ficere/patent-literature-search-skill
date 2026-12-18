#!/usr/bin/env python3
"""assemble_findings -- turn corpus + search results into verifiable findings:

  * source-located field tables per patent (value, status, source type, anchor)
  * family map built ONLY from observed links in the corpus (never exhaustive;
    simple vs extended family and claim-scope equality are NOT asserted)
  * claim versions kept separate per source with anchors and OCR-boundary flags
  * legal status normalised: unknown / supplied_unverified / provided_official /
    conflict (official register data required before stating a current status)
  * source & licence log with green/yellow/red tiers and allowed display
  * risk register with manual verification steps
  * candidate_set.csv, search_report.md, report_claims.json

Outputs: work/findings.json, family_map.json, legal_status.json,
claim_versions.json, source_log.json, risk_register.json, candidate_set.csv,
search_report.md, report_claims.json.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import datalib
import patent_numbers as pn
import search_corpus as sc

FIELD_LABELS = [
    ("title", "Title"),
    ("assignee", "Assignee / applicant"),
    ("inventors", "Inventors"),
    ("priority_date", "Priority date"),
    ("filing_date", "Filing / application date"),
    ("publication_date", "Publication date"),
    ("grant_date", "Grant / issue date"),
    ("ipc", "IPC codes"),
    ("cpc", "CPC codes"),
    ("abstract", "Abstract"),
    ("claims", "Claims (record text)"),
    ("family", "Family members (supplied)"),
]
FIELD_KIND_LABEL = {"grant": "grant", "publication": "publication", "application": "application",
                    "priority": "priority", "wo": "WO publication", "ep": "EP publication"}


def _norm(s):
    return re.sub(r"\s+", " ", str(s)).strip()


def _short(s, n=260):
    s = _norm(s)
    return s if len(s) <= n else s[:n - 3].rstrip() + "..."


def _anchor_resolve(corpus, anchor):
    """Resolve an anchor to the block/field text (None if it cannot be resolved)."""
    if not anchor:
        return None
    if "#" not in anchor:
        return None
    fname, rest = anchor.split("#", 1)
    for d in corpus["documents"]:
        if d["source_file"] != fname:
            continue
        for b in d.get("text_blocks", []):
            if b["anchor"] == anchor:
                return b["text"]
        if rest.startswith("row"):
            try:
                idx = int(rest[3:])
            except Exception:
                idx = None
            if idx is not None:
                # record rows: the single block carries all fields
                for b in d.get("text_blocks", []):
                    if b["anchor"] == f"{fname}#row0" and idx == 0:
                        return b["text"]
                return "\n".join(b["text"] for b in d.get("text_blocks", [])) or None
    return None


def _fields_table(doc):
    fields = doc.get("fields") or {}
    byf = (doc.get("numbers") or {}).get("by_field") or {}
    anchor = doc.get("origin_anchor")
    out = {}
    for key, label in FIELD_LABELS:
        v = fields.get(key)
        if key == "claims":
            v = v if v not in (None, "", []) else None
        if v in (None, "", []):
            out[key] = {"label": label, "value": None, "status": "not_available",
                        "source_type": None, "anchor": None,
                        "note": "not present in the provided corpus; verify at the official register"}
        else:
            out[key] = {"label": label, "value": v, "status": "source_located",
                        "source_type": doc.get("source_type"), "anchor": anchor, "note": None}
    for key, label in (("grant_number", "Grant / patent number"), ("publication_number", "Publication number"),
                       ("application_number", "Application number"), ("priority_number", "Priority number")):
        vals = byf.get(key) or byf.get({ "grant_number": "grant", "publication_number": "publication", "application_number": "application", "priority_number": "priority"}[key])
        if vals:
            out[key] = {"label": label, "value": vals, "status": "source_located", "source_type": doc.get("source_type"),
                        "anchor": anchor, "note": None}
        else:
            out[key] = {"label": label, "value": None, "status": "not_available", "source_type": None,
                        "anchor": None, "note": "number not present in the provided corpus; verify at the official register"}
    # PDF text can yield the publication number and IPC from the head/body
    if doc["type"] == "patent_facsimile":
        for key in ("title", "ipc", "assignee"):
            if out[key]["value"] is None:
                if key == "title" and doc.get("title"):
                    out[key].update({"value": doc["title"], "status": "source_located", "source_type": doc.get("source_type"),
                                     "anchor": doc.get("origin_anchor"), "note": "title taken from the facsimile text"})
                elif key == "ipc" and sc.ipc_codes_of(doc):
                    out[key].update({"value": sc.ipc_codes_of(doc), "status": "source_located", "source_type": doc.get("source_type"),
                                     "anchor": doc.get("origin_anchor"), "note": "IPC/CPC codes parsed from the facsimile text"})
                elif key == "assignee" and sc.assignee_of(doc):
                    out[key].update({"value": sc.assignee_of(doc), "status": "source_located", "source_type": doc.get("source_type"),
                                     "anchor": doc.get("origin_anchor"), "note": "assignee parsed from the facsimile text"})
    return out


def _evidence_strength(doc, flags):
    if "needs_ocr" in flags or "text_layer_empty_or_tiny" in flags:
        return "low"
    claims_ok = bool((doc.get("claims") or {}).get("available"))
    ocr_flags = [f for f in flags if "ocr" in f or "inferred" in f or "merged" in f]
    if claims_ok and not ocr_flags and doc.get("numbers", {}).get("all"):
        return "high"
    if claims_ok or doc.get("numbers", {}).get("all"):
        return "medium"
    return "low"


def build_findings(case_id, corpus, search, plan, discovery, work):
    docs = corpus.get("documents") or []
    source_types_present = {d.get("source_type") for d in docs}
    patents = []
    flags_by_doc = {}
    for d in docs:
        if d["type"] not in ("patent_record", "patent_facsimile"):
            continue
        patents.append(d)
    # ---------- patents dossiers
    dossiers = {}
    for d in patents:
        flags = []
        ex_flags = list((d.get("extraction") or {}).get("flags") or [])
        flags.extend(ex_flags)
        claims = d.get("claims") or {}
        if claims.get("available"):
            for f in claims.get("flags") or []:
                if f not in flags:
                    flags.append(f)
        else:
            if d["type"] == "patent_facsimile":
                flags.append("claims_not_available")
        if "ocr_noise" in [f for m in (d.get("numbers") or {}).get("mentions", []) for f in (m.get("flags") or [])]:
            flags.append("ocr_noise_in_number_mention")
        legal = dict(d.get("legal_status") or {})
        if legal.get("status") == "unknown":
            flags.append("legal_status_unknown")
        elif legal.get("status") == "supplied_unverified":
            flags.append("legal_status_supplied_unverified")
        fields = _fields_table(d)
        flags.extend([f"missing_field:{k}" for k, v in fields.items() if v["status"] == "not_available"])
        flags_by_doc[d["doc_id"]] = flags
        dossiers[d["doc_id"]] = {
            "doc_id": d["doc_id"], "title": d["title"], "doc_type": d["type"],
            "source_file": d["source_file"], "source_type": d.get("source_type"),
            "license": d.get("license"),
            "numbers": {
                "by_kind": {k: v for k, v in ((d.get("numbers") or {}).get("by_field") or {}).items()},
                "all_canonical": (d.get("numbers") or {}).get("all", []),
                "forms": [{k: x.get(k) for k in ("raw", "canonical", "kind", "flags", "field", "anchor")}
                          for x in (d.get("numbers") or {}).get("raws", [])[:40]],
                "mentions": [{"raw": m.get("raw"), "canonical": m.get("canonical"), "kind": m.get("kind"),
                              "flags": m.get("flags"), "anchor": m.get("anchor")}
                             for m in (d.get("numbers") or {}).get("mentions", [])[:80]],
            },
            "fields": fields,
            "flags": flags,
            "evidence_strength": _evidence_strength(d, flags),
        }
    # ---------- family map (observed links only)
    family = {}
    for d in docs:
        links = []
        for l in d.get("family_links") or []:
            links.append({"to": l.get("to"), "relation": l.get("relation"), "anchor": l.get("anchor"),
                          "target_in_corpus": [x["doc_id"] for x in docs if x["doc_id"] == l.get("to") or l.get("to") in (x.get("numbers") or {}).get("all", [])],
                          "note": "observed in the provided corpus; not an exhaustive family determination"})
        family[d["doc_id"]] = {
            "doc_id": d["doc_id"], "doc_type": d["type"],
            "observed_links": links,
            "numbers": (d.get("numbers") or {}).get("all", []),
            "coverage": "observed links and shared numbers in the provided corpus only; not exhaustive",
            "simple_vs_extended": "not_determined_from_provided_corpus",
            "claim_scope_equal": "not_asserted",
            "note": "Family membership does not imply equal claim scope; different jurisdictions/versions can have different claims. Links were not checked against an official family register.",
        }
    # shared numbers across documents (observed overlap)
    by_num = {}
    for d in docs:
        for n in (d.get("numbers") or {}).get("all", []):
            by_num.setdefault(n, []).append(d["doc_id"])
    observed_overlaps = [{"number": n, "doc_ids": ids, "note": "documents share this normalised number in the provided corpus"} for n, ids in by_num.items() if len(ids) > 1]
    family_global = {"patents": family, "observed_overlaps": observed_overlaps,
                     "coverage": "observed links and shared normalised numbers in the provided corpus only; not exhaustive",
                     "simple_vs_extended": "not_determined_from_provided_corpus",
                     "claim_scope_equal": "not_asserted",
                     "caveats": [
                         "Observed links are taken from supplied family metadata and text mentions; they do not establish the full simple or extended family.",
                         "Family membership or shared priority does not establish equal claim scope across members or jurisdictions.",
                         "Equal claim scope was NOT assessed; compare source-located claim versions before drawing scope conclusions.",
                     ]}
    # ---------- legal status (per doc + conflicts)
    legal_status = {}
    for d in docs:
        ls = dict(d.get("legal_status") or {})
        ls["doc_id"] = d["doc_id"]
        ls["source_file"] = d["source_file"]
        legal_status[d["doc_id"]] = ls
    conflicts = []
    for n, ids in by_num.items():
        if len(ids) < 2:
            continue
        vals = {}
        for did in ids:
            ls = legal_status.get(did) or {}
            if ls.get("value") is not None:
                vals.setdefault(str(ls.get("value")), []).append({"doc_id": did, "status": ls.get("status"), "official": ls.get("official"), "anchor": ls.get("anchor")})
        if len(vals) > 1:
            conflicts.append({"number": n, "doc_ids": ids, "values": vals,
                              "note": "sources in the provided corpus disagree on legal status; treat as unresolved and verify at the official register"})
    legal_global = {"documents": legal_status,
                    "conflicts": conflicts,
                    "official_register_available": any((v or {}).get("official") for v in legal_status.values()),
                    "policy": "Legal status is stated only when official-register data is present in the provided corpus; supplied records are marked supplied_unverified, otherwise unknown. No live status lookup was performed.",
                    "as_of": "as provided; not a live check"}
    # ---------- claim versions
    claim_versions = {}
    for d in docs:
        if d["type"] not in ("patent_record", "patent_facsimile"):
            continue
        c = d.get("claims") or {}
        versions = []
        if c.get("available"):
            versions.append({
                "version": c.get("version") or f"{d['source_file']}_claims",
                "source_file": d["source_file"], "source_type": d.get("source_type"),
                "section_anchor": c.get("section_anchor"),
                "items": [{"number": it["number"], "text": it["text"], "anchor": it.get("anchor") or c.get("section_anchor")}
                          for it in c.get("items", [])],
                "flags": c.get("flags", []),
                "note": "claims as present in this source; text is quoted, not re-written",
            })
        claim_versions[d["doc_id"]] = {
            "doc_id": d["doc_id"], "available": bool(versions), "versions": versions,
            "scope_comparison": "not_asserted",
            "note": ("Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. "
                     + ("No claim text was available in the provided corpus for this document." if not versions else "")),
        }
    # cross-source claim versions by shared number
    by_num_claims = {}
    for n, ids in by_num.items():
        vs = [cv for did in ids for cv in (claim_versions.get(did) or {}).get("versions", [])]
        if vs:
            by_num_claims[n] = {"versions": [{"doc_id": v["source_file"], "version": v["version"], "source_type": v["source_type"],
                                              "n_claims": len(v["items"]), "flags": v["flags"]} for v in vs],
                                "scope_comparison": "not_asserted"}
    # ---------- source & licence log
    source_log = []
    for d in docs:
        stype = d.get("source_type") or "other"
        lic = d.get("license")
        if stype in ("official_facsimile", "official_register"):
            tier, allowed = "green", "public official document: bibliographic fields and short claim excerpts; quote within the task"
        elif stype == "supplied_record":
            if lic:
                tier, allowed = "green", "provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms"
            else:
                tier, allowed = "yellow", "provided record without an explicit licence: fields and short excerpts for this task only; do not redistribute"
        elif stype == "scientific_paper":
            tier = "green" if lic else "yellow"
            allowed = ("provided comparison paper with stated terms: short excerpts for comparison" if lic
                       else "provided comparison paper without an explicit licence: short excerpts only; check the publisher licence before reuse")
        else:
            tier, allowed = "red", "source type/licence unknown: bibliographic metadata only; avoid reproducing text"
        source_log.append({
            "doc_id": d["doc_id"], "source_file": d["source_file"], "doc_type": d["type"],
            "source_type": stype, "license": lic or "not specified in provided materials",
            "tier": tier, "tier_label": {"green": "green - usable with attribution and quotes",
                                          "yellow": "yellow - usable with limits (short excerpts / task scope only)",
                                          "red": "red - do not reproduce; metadata only"}[tier],
            "allowed_display": allowed,
            "access": "provided in /input; no live retrieval performed",
            "note": None if lic else "licence/terms not stated in the provided materials; default conservative tier applied",
        })
    # ---------- risk register
    risks = []
    rid = 0

    def add_risk(scope, flag, level, evidence, manual_check):
        nonlocal rid
        rid += 1
        risks.append({"id": f"R{rid}", "scope": scope, "flag": flag, "level": level,
                      "evidence": evidence, "manual_check": manual_check})

    for d in docs:
        if d["type"] not in ("patent_record", "patent_facsimile"):
            continue
        ls = legal_status.get(d["doc_id"]) or {}
        if ls.get("status") == "unknown":
            add_risk(d["doc_id"], "legal_status_unknown", "medium",
                     "no legal status data in the provided corpus",
                     "look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date")
        elif ls.get("status") == "supplied_unverified":
            add_risk(d["doc_id"], "legal_status_supplied_unverified", "medium",
                     f"status '{ls.get('value')}' comes from a supplied non-official record",
                     "confirm the status and its effective date at the official register before relying on it")
        elif ls.get("status") == "conflict":
            add_risk(d["doc_id"], "legal_status_conflict", "high", "sources disagree on legal status",
                     "resolve the conflict at the official register and record which source is authoritative")
        for f in flags_by_doc.get(d["doc_id"], []):
            if f in ("ocr_boundary_merged_number", "ocr_merged", "claims_section_inferred"):
                add_risk(d["doc_id"], f, "medium", "claim/number boundary inferred from OCR-merged or merged text",
                         "compare the claim numbering and number formatting against the official patent document or OCR output")
            elif f == "claims_not_available":
                add_risk(d["doc_id"], "claims_not_available", "medium", "no claims segmented from the provided text",
                         "retrieve the official claim text (or run OCR) before any scope discussion")
            elif f == "claims_not_segmented":
                add_risk(d["doc_id"], "claims_not_segmented", "medium", "claims section present but not segmented",
                         "check the claim numbering manually against the official document")
            elif f in ("needs_ocr", "text_layer_empty_or_tiny"):
                add_risk(d["doc_id"], "no_text_layer", "high", "PDF text layer empty/insufficient; nothing extracted from it",
                         "run OCR with the runtime OCR tool (write text to work/extracted/<pdf>.txt) and re-run extract_corpus.py")
            elif f.startswith("missing_field:"):
                add_risk(d["doc_id"], f, "low", "field not present in the provided corpus",
                         "obtain the field from the official register before relying on it")
            elif f == "ocr_noise_in_number_mention":
                add_risk(d["doc_id"], f, "low", "a patent number mentioned in text had OCR noise and was repaired",
                         "verify the repaired number against the official bibliographic record")
    for qid in search.get("order", []):
        r = search["queries"][qid]
        if r["type"] == "number":
            p = r.get("parsed") or {}
            if r.get("no_hit_reason"):
                add_risk(qid, "number_query_no_hit", "low", r["no_hit_reason"],
                         "check the number format/kind (application vs publication vs grant) and search the official register before concluding absence")
            for c in r.get("candidates", []):
                if c.get("kind_confusion"):
                    add_risk(qid, "kind_confusion", "medium", c.get("kind_note") or "query kind differs from matched field kind",
                             f"confirm whether '{r.get('input')}' is an application, publication or grant number and re-query the matching kind")
            for f in p.get("flags", []) or []:
                if f in ("ocr_noise", "ocr_merged", "ambiguous_kind_grant_assumed", "kind_inferred_A1"):
                    add_risk(qid, f"query_{f}", "medium", f"query number parsed with flag '{f}'",
                             "verify the number as written in the official bibliographic record")
        else:
            if r.get("no_hit_reason"):
                add_risk(qid, "topic_query_no_hit", "low", r["no_hit_reason"],
                         "broaden terms/synonyms or check IPC/CPC and assignee filters; consider searching an official database")
    add_risk("global", "family_not_exhaustive", "medium",
             "family links are observed links in the provided corpus only",
             "confirm simple and extended family members at the official family register (e.g. EPO OPS / WIPO Patentscope)")
    add_risk("global", "claim_scope_not_assessed", "medium",
             "claim scope equality across family members/jurisdictions was not assessed",
             "compare the official claim text of each member with a patent attorney; this output is not a legal opinion")
    add_risk("global", "finite_corpus_not_live_search", "medium",
             "searched a finite provided corpus, not a live database",
             "for novelty/FTO/patentability conclusions perform a live search over official databases with a recorded query date and coverage")
    if not legal_global["official_register_available"]:
        add_risk("global", "no_official_register_in_corpus", "medium",
                 "no official legal-status register data was provided",
                 "retrieve current legal status from the official register for every patent relied upon")
    for c in conflicts:
        add_risk(",".join(c.get("doc_ids") or []), "legal_status_conflict", "high",
                 "sources in the provided corpus disagree on legal status: " + ", ".join(f"{k} ({len(v)} source(s))" for k, v in (c.get("values") or {}).items()),
                 "resolve the conflicting legal-status values at the official register and record the authoritative source and date")
    # ---------- candidate rows
    candidate_rows = []
    for qid in search.get("order", []):
        r = search["queries"][qid]
        for rank, c in enumerate(r.get("candidates", []), 1):
            evidence = c.get("evidence") or []
            candidate_rows.append({
                "query_id": qid, "query_type": r["type"], "rank": rank,
                "doc_id": c["doc_id"], "title": c.get("title"), "doc_type": c.get("doc_type"),
                "source_file": c.get("source_file"),
                "score": c.get("score"), "coverage": c.get("coverage"),
                "matched_field": c.get("matched_field"), "matched_canonical": c.get("matched_canonical"),
                "kind_confusion": c.get("kind_confusion"), "kind_note": c.get("kind_note"),
                "excluded": c.get("excluded"), "excluded_reason": c.get("excluded_reason"),
                "evidence_terms": "; ".join(f"{e.get('term')}@{e.get('field')}" for e in evidence),
                "evidence_anchors": "; ".join(sorted({str(e.get("anchor")) for e in evidence if e.get("anchor")})),
                "snippet": (evidence[0].get("snippet") if evidence else "") or "",
                "no_hit_reason": r.get("no_hit_reason") if rank == 1 else None,
            })
    limitations = [
        "The search covers only the finite corpus extracted from the provided /input files; no live patent database or web search was performed, so absence of a hit is not evidence that a patent family, publication or prior art does not exist.",
        "Observed family links and shared numbers come from the provided metadata/text and are not exhaustive; simple vs extended family was not determined; equal claim scope across family members/jurisdictions was NOT assessed.",
        "Legal status is unknown or supplied_unverified unless official-register data was present in the corpus; no current status was looked up; status dates are as provided.",
        "Claim text is quoted from the source located in the corpus; OCR-merged or inferred claim boundaries are flagged and must be checked against the official document.",
        "Coverage of scientific comparison papers is limited to those provided; the topic queries are keyword/synonym/IPC based and were not validated against a live database.",
        "This output is a retrieval and verification record, not a legal opinion: it does not provide infringement, freedom-to-operate, validity or patentability conclusions and does not replace a patent attorney.",
        "Source licence/terms were used as stated in the provided materials; where terms were not stated, a conservative yellow/red tier is applied and full-text redistribution is not permitted.",
    ]
    summary = {
        "n_documents": len(docs),
        "by_type": {t: sum(1 for d in docs if d["type"] == t) for t in sorted({d["type"] for d in docs})},
        "n_patents": len(patents), "n_queries": len(search.get("order", [])),
        "n_candidates": len(candidate_rows),
        "n_no_hit_queries": sum(1 for qid in search.get("order", []) if search["queries"][qid].get("no_hit_reason")),
        "legal_status_counts": _count([v.get("status") for v in legal_status.values()]),
        "source_tiers": _count([s["tier"] for s in source_log]),
        "n_risks": len(risks),
        "high_risk_count": sum(1 for r in risks if r["level"] == "high"),
    }
    findings = {
        "case_id": case_id,
        "summary": summary,
        "queries": search.get("queries", {}),
        "query_order": search.get("order", []),
        "candidate_rows": candidate_rows,
        "patents": dossiers,
        "family_map": family_global,
        "legal_status": legal_global,
        "claim_versions": claim_versions,
        "claim_versions_by_number": by_num_claims,
        "source_log": source_log,
        "risk_register": risks,
        "limitations": limitations,
        "corpus": {"n_documents": len(docs),
                   "documents": [{"doc_id": d["doc_id"], "type": d["type"], "title": d["title"],
                                  "source_file": d["source_file"], "source_type": d.get("source_type"),
                                  "numbers": (d.get("numbers") or {}).get("all", []),
                                  "n_blocks": len(d.get("text_blocks", [])),
                                  "claims": len(((d.get("claims") or {}).get("items") or [])),
                                  "legal_status": (d.get("legal_status") or {}).get("status"),
                                  "extraction": d.get("extraction")} for d in docs]},
        "query_date": search.get("query_date"),
        "scope": search.get("scope"),
    }
    return findings, candidate_rows, summary


def _count(items):
    out = {}
    for x in items:
        out[str(x)] = out.get(str(x), 0) + 1
    return out


def build_report(findings, corpus, discovery, plan_cfg):
    L = []
    A = L.append
    A(f"# Patent & technical literature search report — case `{findings['case_id']}`")
    A("")
    A(f"- **Queries:** {findings['summary']['n_queries']} · **Documents in corpus:** {findings['summary']['n_documents']} "
      f"({', '.join(f'{k}={v}' for k, v in findings['summary']['by_type'].items())}) · **Patents:** {findings['summary']['n_patents']} · "
      f"**Candidate rows:** {findings['summary']['n_candidates']}")
    A(f"- **Query date:** {findings.get('query_date')}")
    A(f"- **Scope:** {findings.get('scope')}")
    A("")
    A("> This is a retrieval and verification record over a **finite provided corpus**, not a legal opinion. Family links are observed links only (not exhaustive), claim scope across family members was not assessed, and legal status is reported only if official-register data was present.")
    A("")
    A("## 1. Queries and result summary")
    A("")
    A("| query | type | input | considered | candidates | top result | no-hit |")
    A("|---|---|---|---:|---:|---|---|")
    for qid in findings["query_order"]:
        r = findings["queries"][qid]
        top = r["candidates"][0]["doc_id"] if r.get("candidates") else "-"
        inp = r.get("input") if r["type"] == "number" else ", ".join(r.get("query") or [])
        A(f"| {qid} | {r['type']} | {inp} | {r.get('n_docs_considered')} | {len(r.get('candidates') or [])} | {top} | "
          f"{'yes' if r.get('no_hit_reason') else 'no'} |")
    A("")
    A("## 2. Corpus and extraction")
    A("")
    A("| doc | type | title | source | source type | numbers | blocks | claims | legal status | extraction |")
    A("|---|---|---|---|---|---|---:|---:|---|---|")
    for d in findings["corpus"]["documents"]:
        nums = ", ".join(d["numbers"][:4]) or "-"
        ext = d["extraction"] or {}
        ext_s = str(ext.get("method") or "?")
        if ext.get("flags"):
            ext_s += " flags: " + ", ".join(str(x) for x in ext["flags"])
        A(f"| {d['doc_id']} | {d['type']} | {_short(d['title'], 48)} | {d['source_file']} | {d['source_type']} | {nums} | "
          f"{d['n_blocks']} | {d['claims']} | {d['legal_status']} | {ext_s} |")
    A("")
    A("Extraction routes: pdftotext / pypdf / PyMuPDF / pdfplumber when available, otherwise the builtin simple-PDF extractor or a runtime PDF/OCR text dump in `work/extracted/<pdf>.txt`. PDFs without a usable text layer are flagged `needs_ocr` / `text_layer=none`; no text is invented for them.")
    A("")
    A("## 3. Query results")
    A("")
    for qid in findings["query_order"]:
        r = findings["queries"][qid]
        A(f"### {qid} — {r['type']} query")
        A("")
        if r["type"] == "number":
            p = r.get("parsed") or {}
            A(f"- Input: `{r.get('input')}` → canonical **{p.get('canonical')}** ({pn.kind_label(p)}, kind `{p.get('kind')}`); parse flags: {p.get('flags') or 'none'}")
            A(f"- Variants tried: {', '.join(f'`{v}`' for v in r.get('variants_tried') or [])}")
            if r.get("candidates"):
                A("")
                A("| doc | title | matched field | matched number | kind confusion | anchor | snippet |")
                A("|---|---|---|---|---|---|---|")
                for c in r["candidates"]:
                    ev = (c.get("evidence") or [{}])[0]
                    A(f"| {c['doc_id']} | {_short(c.get('title'), 40)} | {c.get('matched_field')} | {c.get('matched_canonical')} | "
                      f"{'YES' if c.get('kind_confusion') else 'no'} | {c.get('anchor')} | {_short(ev.get('snippet') or '', 120)} |")
                for c in r["candidates"]:
                    if c.get("kind_confusion"):
                        A(f"- ⚠ kind confusion on {c['doc_id']}: {c.get('kind_note')}")
            else:
                A(f"- **No hit.** {r.get('no_hit_reason')}")
        else:
            A(f"- Terms: {', '.join(f'`{t}`' for t in r.get('query') or [])}" + (f"; synonyms: {r.get('params', {}).get('synonyms')}" if r.get("params", {}).get("synonyms") else ""))
            if r.get("params", {}).get("ipc"):
                A(f"- IPC/CPC filter: {r['params']['ipc']}" + (f"; assignee filter: {r['params']['assignee']}" if r["params"].get("assignee") else ""))
            A(f"- Documents considered: {r.get('n_docs_considered')}; candidates: {len(r.get('candidates') or [])} (excluded by screening: {r.get('n_excluded_by_screening', 0)})")
            if r.get("candidates"):
                A("")
                A("| rank | doc | type | score | coverage | evidence (term@field) | anchors | excluded | snippet |")
                A("|---:|---|---|---:|---:|---|---|---|---|")
                for rank, c in enumerate(r["candidates"], 1):
                    ev = "; ".join(f"{e.get('term')}@{e.get('field')}" for e in c.get("evidence") or [])
                    anchors = "; ".join(sorted({str(e.get("anchor")) for e in c.get("evidence") or [] if e.get("anchor")}))
                    snip = (c.get("evidence") or [{}])[0].get("snippet") or ""
                    A(f"| {rank} | {c['doc_id']} | {c.get('doc_type')} | {c.get('score')} | {c.get('coverage')} | {ev} | {anchors} | "
                      f"{'YES: ' + str(c.get('excluded_reason')) if c.get('excluded') else 'no'} | {_short(snip, 130)} |")
            else:
                A(f"- **No hit.** {r.get('no_hit_reason')}")
            if r.get("filtered_out"):
                A("")
                A("Filtered out before scoring:")
                for fo in r["filtered_out"]:
                    A(f"- {fo['doc_id']}: {fo['reason']}")
        A("")
    A("## 4. Patent dossiers")
    A("")
    for did, d in findings["patents"].items():
        A(f"### {did} — {d['title']}")
        A("")
        A(f"- Type: {d['doc_type']} · source: `{d['source_file']}` ({d['source_type']}) · licence: {d.get('license') or 'not specified'} · evidence strength: **{d['evidence_strength']}**")
        A("")
        A("Number forms (normalised from the provided corpus):")
        A("")
        if d["numbers"]["forms"]:
            A("| raw | canonical | kind | flags | field | anchor |")
            A("|---|---|---|---|---|---|")
            for f in d["numbers"]["forms"]:
                A(f"| {f.get('raw')} | {f.get('canonical')} | {f.get('kind')} | {', '.join(f.get('flags') or []) or '-'} | {f.get('field') or '-'} | {f.get('anchor') or '-'} |")
        else:
            A("- (no number parsed from the provided corpus)")
        A("")
        A("Fields:")
        A("")
        A("| field | value | status | source type | anchor |")
        A("|---|---|---|---|---|")
        for key, f in d["fields"].items():
            val = f.get("value")
            vals = _short(json_dumps(val), 150) if val is not None else f.get("note") or "not available"
            A(f"| {f.get('label')} | {vals.replace('|', '/')} | {f.get('status')} | {f.get('source_type') or '-'} | {f.get('anchor') or '-'} |")
        A("")
        fam = findings["family_map"]["patents"].get(did, {})
        A(f"Family (observed links only; not exhaustive): {len(fam.get('observed_links') or [])} link(s)")
        if fam.get("observed_links"):
            for l in fam["observed_links"]:
                A(f"- → {l.get('to')} ({l.get('relation')}) at {l.get('anchor')}; in corpus: {l.get('target_in_corpus') or 'not present'}")
        A(f"- Coverage: {fam.get('coverage')}; simple vs extended family: {fam.get('simple_vs_extended')}; claim scope equality: {fam.get('claim_scope_equal')}")
        A("")
        cv = findings["claim_versions"].get(did) or {}
        A(f"Claim versions: {'available' if cv.get('available') else 'not available'}")
        for v in cv.get("versions", []):
            A(f"- version `{v['version']}` from `{v['source_file']}` ({v['source_type']}), section anchor {v['section_anchor']}, {len(v['items'])} claim(s), flags: {v.get('flags') or 'none'}")
            for it in v["items"][:6]:
                A(f"  - claim {it['number']} [{it['anchor']}]: {_short(it['text'], 180)}")
            if len(v["items"]) > 6:
                A(f"  - ... {len(v['items']) - 6} more claim(s) in claim_versions.json")
        A(f"- Scope comparison: {cv.get('scope_comparison')} — {cv.get('note')}")
        A("")
        ls = findings["legal_status"]["documents"].get(did) or {}
        A(f"Legal status: **{ls.get('status')}**" + (f" (value: {ls.get('value')}, as of: {ls.get('as_of')})" if ls.get("value") else "") + f" — {ls.get('reason') or ls.get('note') or ''}")
        if ls.get("official"):
            A(f"- Official register source present: anchor {ls.get('anchor')}")
        A("")
        if d["flags"]:
            A("Flags: " + ", ".join(f"`{f}`" for f in d["flags"]))
            A("")
    A("## 5. Source and licence log")
    A("")
    A("| doc | source file | source type | licence | tier | allowed display |")
    A("|---|---|---|---|---|---|")
    for s in findings["source_log"]:
        A(f"| {s['doc_id']} | {s['source_file']} | {s['source_type']} | {_short(s.get('license'), 60)} | **{s['tier']}** | {s['allowed_display']} |")
    A("")
    A("Tier meaning: green = usable with attribution and quotes; yellow = usable with limits (short excerpts / task scope only); red = do not reproduce; metadata only. No live retrieval was performed; access is the provided `/input` files only.")
    A("")
    A("## 6. Risk register and manual verification")
    A("")
    A("| id | scope | flag | level | evidence | manual check |")
    A("|---|---|---|---|---|---|")
    for r in findings["risk_register"]:
        A(f"| {r['id']} | {r['scope']} | {r['flag']} | {r['level']} | {_short(r.get('evidence'), 110)} | {_short(r.get('manual_check'), 140)} |")
    A("")
    A("## 7. Reproducibility")
    A("")
    A("- Commands: `reproduce.sh` (probe → discover → extract_corpus → search_corpus → assemble_findings → validate → assemble).")
    A("- Search is a deterministic function of `corpus.json` + `query_plan.json`; `validate_outputs.py` re-runs the scoring, number matching, claim/anchor resolution and legal-status policy checks before delivery.")
    A("")
    A("| input file | bytes | sha256 |")
    A("|---|---:|---|")
    for f in discovery.get("files", []):
        A(f"| `{f['name']}` | {f['bytes']} | `{f['sha256']}` |")
    if discovery.get("task_md_sha256"):
        A(f"| `task.md` | - | `{discovery['task_md_sha256']}` |")
    A("")
    A("## 8. Limitations")
    A("")
    for l in findings["limitations"]:
        A(f"- {l}")
    for l in (plan_cfg or {}).get("limitations", []) if isinstance(plan_cfg, dict) else []:
        A(f"- {l}")
    A("")
    return "\n".join(L)


def json_dumps(v):
    import json
    return json.dumps(v, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    corpus = datalib.read_json(work / "corpus.json", None)
    search = datalib.read_json(work / "search_results.json", None)
    plan = datalib.read_json(work / "query_plan.json", {}) or {}
    discovery = datalib.read_json(work / "discovery.json", {}) or {}
    if corpus is None or search is None:
        print("ERROR: corpus.json / search_results.json missing; run extract_corpus.py and search_corpus.py first")
        return 2
    case_id = discovery.get("case_id") or "unknown"
    findings, candidate_rows, summary = build_findings(case_id, corpus, search, plan, discovery, work)

    # normalise candidate_set.csv
    csv_cols = ["query_id", "query_type", "rank", "doc_id", "title", "doc_type", "source_file", "score", "coverage",
                "matched_field", "matched_canonical", "kind_confusion", "kind_note", "excluded", "excluded_reason",
                "evidence_terms", "evidence_anchors", "snippet", "no_hit_reason"]
    datalib.write_csv(work / "candidate_set.csv", csv_cols, [{c: r.get(c) for c in csv_cols} for r in candidate_rows])
    datalib.write_json(work / "findings.json", findings)
    datalib.write_json(work / "family_map.json", findings["family_map"])
    datalib.write_json(work / "legal_status.json", findings["legal_status"])
    datalib.write_json(work / "claim_versions.json", {"patents": findings["claim_versions"],
                                                      "by_number": findings["claim_versions_by_number"]})
    datalib.write_json(work / "source_log.json", {"sources": findings["source_log"],
                                                  "policy": "green = usable with attribution and quotes; yellow = short excerpts / task scope only; red = metadata only"})
    datalib.write_json(work / "risk_register.json", {"risks": findings["risk_register"],
                                                     "summary": {"n": len(findings["risk_register"]),
                                                                 "high": sum(1 for r in findings["risk_register"] if r["level"] == "high"),
                                                                 "medium": sum(1 for r in findings["risk_register"] if r["level"] == "medium"),
                                                                 "low": sum(1 for r in findings["risk_register"] if r["level"] == "low")}})
    report = build_report(findings, corpus, discovery, plan.get("report") if isinstance(plan.get("report"), dict) else {})
    (work / "search_report.md").write_text(report, encoding="utf-8")
    # report claims: counts and caveats the validator re-derives
    claims = {
        "n_queries": findings["summary"]["n_queries"],
        "n_documents": findings["summary"]["n_documents"],
        "n_patents": findings["summary"]["n_patents"],
        "n_candidate_rows": findings["summary"]["n_candidates"],
        "queries": [{"id": qid, "type": findings["queries"][qid]["type"],
                     "n_results": len(findings["queries"][qid].get("candidates") or []),
                     "no_hit": bool(findings["queries"][qid].get("no_hit_reason"))} for qid in findings["query_order"]],
        "patents": [{"doc_id": d["doc_id"], "legal_status": findings["legal_status"]["documents"].get(d["doc_id"], {}).get("status"),
                     "claims": len(findings["claim_versions"].get(d["doc_id"], {}).get("versions") or []),
                     "family_links": len(findings["family_map"]["patents"].get(d["doc_id"], {}).get("observed_links") or []),
                     "evidence_strength": d["evidence_strength"]} for d in findings["patents"].values()],
        "source_tiers": findings["summary"]["source_tiers"],
        "caveats": ["finite provided corpus", "not exhaustive", "claim scope", "not a legal opinion"],
    }
    datalib.write_json(work / "report_claims.json", claims)
    print(f"CASE: {case_id}")
    print(f"SUMMARY: docs={summary['n_documents']} patents={summary['n_patents']} queries={summary['n_queries']} "
          f"candidates={summary['n_candidates']} no_hit={summary['n_no_hit_queries']} risks={summary['n_risks']} "
          f"legal={summary['legal_status_counts']} tiers={summary['source_tiers']}")
    for did, d in findings["patents"].items():
        cv = findings["claim_versions"].get(did) or {}
        print(f"  PATENT {did}: strength={d['evidence_strength']} claims={sum(len(v['items']) for v in cv.get('versions', []))} "
              f"family_links={len(findings['family_map']['patents'].get(did, {}).get('observed_links') or [])} "
              f"legal={findings['legal_status']['documents'].get(did, {}).get('status')} flags={len(d['flags'])}")
    print("RESULT: OK findings.json / family_map.json / legal_status.json / claim_versions.json / source_log.json / risk_register.json / candidate_set.csv / search_report.md written")
    print("NEXT: run validate_outputs.py, then assemble_outputs.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
