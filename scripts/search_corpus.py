#!/usr/bin/env python3
"""search_corpus -- run the query plan over work/corpus.json.

Query plan (work/query_plan.json):
{
  "queries": [
    {"id": "Q1", "type": "number", "value": "US 2021/0123456 A1", "note": "..."},
    {"id": "Q2", "type": "topic", "terms": ["solid electrolyte", "lithium"],
     "synonyms": {"solid electrolyte": ["solid-state electrolyte", "SE"]},
     "ipc": ["H01M10"], "assignee": "", "scope": "patents", "top_k": 10,
     "exclude_terms": [], "note": "..."}
  ],
  "query_date": "not_recorded",
  "scope": "all"
}

Scoring (deterministic, explainable):
  field weights  title 3.0 | abstract 2.0 | claims 2.0 | description/body 1.0 |
                 IPC/CPC 2.5 | assignee 2.0 | other text 0.5
  a term matches a field when all tokens of the term (or of a synonym) occur in it;
  synonym-only matches get 0.6 x weight; each extra matched field adds 0.2;
  doc score = sum of per-term best gains; coverage = matched terms / query terms;
  ranking = (score desc, coverage desc, doc_id).

Number queries normalise the query with patent_numbers.parse and match against the
document's normalised numbers (grant / publication / application / priority fields,
family numbers and text mentions).  Matches to the wrong number type are kept but
flagged `kind_confusion`.  A miss is reported as `no_hit` with the variants tried;
absence in a finite corpus is never presented as proof that a patent does not exist.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import datalib
import patent_numbers as pn

STOPWORDS = set("""a an the and or of for to in on with by from as at is are was were be been being that this these those
it its their there which who whom whose what when where why how not no but if then than so such can could may might must
shall should will would do does did done have has had having into over under between among within without about against
also more most less least other others some any each every both either neither only own same very just too can't won't
said comprising consists consisting thereof wherein whereby therein said""".split())

FIELD_WEIGHTS = {"title": 3.0, "abstract": 2.0, "claims": 2.0, "description": 1.0, "ipc": 2.5,
                 "assignee": 2.0, "other": 0.5}
IPC_RE = re.compile(r"\b([A-H]\d{2}[A-Z])\s*(\d{1,4})\s*/\s*(\d{1,6})\b")


def stem(w):
    w = w.lower()
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and not w.endswith("ses"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokenize(text):
    if not text:
        return []
    words = re.findall(r"[A-Za-z][A-Za-z0-9]*|\d+(?:\.\d+)?|[\u4e00-\u9fff]", str(text))
    return [stem(w) for w in words if w.lower() not in STOPWORDS]


def _as_text(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return " ; ".join(_as_text(x) for x in v)
    if isinstance(v, dict):
        return " ; ".join(f"{k}: {_as_text(x)}" for k, x in v.items())
    return str(v)


def ipc_codes_of(doc):
    codes = []
    for key in ("ipc", "cpc"):
        v = (doc.get("fields") or {}).get(key)
        for item in (v if isinstance(v, list) else [v]):
            if not item:
                continue
            s = str(item).upper().replace(" ", "")
            m = IPC_RE.search(s)
            if m:
                codes.append(f"{m.group(1)}{m.group(2)}/{m.group(3)}")
            elif s:
                codes.append(s)
    for b in doc.get("text_blocks", []):
        for m in IPC_RE.finditer(b["text"]):
            codes.append(f"{m.group(1)}{m.group(2)}/{m.group(3)}")
    uniq = []
    for c in codes:
        if c not in uniq:
            uniq.append(c)
    return uniq


def assignee_of(doc):
    v = (doc.get("fields") or {}).get("assignee")
    if v:
        return _as_text(v)
    text = "\n".join(b["text"] for b in doc.get("text_blocks", []))
    m = re.search(r"(?:Assignee|Applicant|Patentee)\s*[:.]\s*([^\n]{2,120})", text)
    return m.group(1).strip() if m else ""


def doc_fields(doc):
    """Return list of {field, weight, text, anchor} for scoring/evidence."""
    out = []
    fields = doc.get("fields") or {}
    blocks = doc.get("text_blocks") or []
    first_anchor = blocks[0]["anchor"] if blocks else doc.get("origin_anchor")
    claims = doc.get("claims") or {}

    def add(name, text, anchor=None, weight=None):
        if text and str(text).strip():
            out.append({"field": name, "weight": FIELD_WEIGHTS.get(name, weight or 0.5),
                        "text": str(text), "anchor": anchor or first_anchor})

    if fields:
        add("title", _as_text(fields.get("title")), doc.get("origin_anchor"))
        add("abstract", _as_text(fields.get("abstract")), doc.get("origin_anchor"))
        add("claims", _as_text(fields.get("claims")), doc.get("origin_anchor"))
        add("description", _as_text(fields.get("description")), doc.get("origin_anchor"))
        add("ipc", " ".join(ipc_codes_of(doc)), doc.get("origin_anchor"))
        add("assignee", _as_text(fields.get("assignee")), doc.get("origin_anchor"))
        rest = []
        for k, v in fields.items():
            if k in ("title", "abstract", "claims", "description", "ipc", "cpc", "assignee"):
                continue
            rest.append(f"{k}: {_as_text(v)}")
        add("other", " ".join(rest), doc.get("origin_anchor"))
        if blocks:
            add("description", "\n".join(b["text"] for b in blocks), first_anchor)
    else:
        # PDFs / text: title from metadata or first block; claims from claim items; body = all blocks
        title_text = doc.get("title") or ""
        if title_text and title_text != doc.get("source_file"):
            add("title", title_text, first_anchor)
        claim_text = "\n".join(it.get("text", "") for it in claims.get("items", [])) if claims.get("available") else ""
        if claim_text:
            add("claims", claim_text, claims.get("section_anchor") or first_anchor)
        add("ipc", " ".join(ipc_codes_of(doc)), first_anchor)
        add("assignee", assignee_of(doc), first_anchor)
        body = "\n".join(b["text"] for b in blocks)
        if body:
            add("description", body, first_anchor)
    return out


def _snippet(text, tokens, width=240):
    text = re.sub(r"\s+", " ", str(text))
    if not text:
        return ""
    lower_tokens = [t.lower() for t in tokens]
    sents = re.split(r"(?<=[.!?;])\s+", text)
    for s in sents:
        sl = s.lower()
        if any(t in sl for t in lower_tokens):
            s = s.strip()
            if len(s) > width:
                # center around first hit
                idx = min([sl.find(t) for t in lower_tokens if t in sl] or [0])
                start = max(0, idx - width // 3)
                s = ("..." if start > 0 else "") + s[start:start + width].strip() + ("..." if start + width < len(s) else "")
            return s
    return text[:width] + ("..." if len(text) > width else "")


def match_terms(term_spec, synonyms):
    """Return variants: [(variant_text, is_synonym)]."""
    out = [(term_spec, False)]
    for syn in synonyms.get(term_spec, []) or []:
        out.append((syn, True))
    # synonyms may be keyed case-insensitively
    for k, vals in synonyms.items():
        if k != term_spec and k.lower() == str(term_spec).lower():
            for syn in vals or []:
                out.append((syn, True))
    seen = set()
    uniq = []
    for text, is_syn in out:
        key = (str(text).lower(), is_syn)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((text, is_syn))
    return uniq


def score_document(doc, query):
    """Score one document against a topic query.  Returns (candidate, fields)."""
    fields = doc_fields(doc)
    term_field_tokens = []
    for f in fields:
        term_field_tokens.append((f, set(tokenize(f["text"]))))
    terms = query.get("terms") or []
    synonyms = query.get("synonyms") or {}
    evidence = []
    matched_terms = 0
    total_score = 0.0
    for term in terms:
        best = None
        best_fields = []
        for variant, is_syn in match_terms(term, synonyms):
            vtoks = tokenize(variant)
            if not vtoks:
                continue
            for f, ftoks in term_field_tokens:
                if all(t in ftoks for t in vtoks):
                    gain = f["weight"] * (0.6 if is_syn else 1.0)
                    if best is None or gain > best["gain"]:
                        best = {"gain": gain, "field": f["field"], "weight": f["weight"], "variant": variant,
                                "is_synonym": is_syn, "anchor": f["anchor"], "text": f["text"], "tokens": vtoks}
                    best_fields.append(f["field"])
        if best:
            matched_terms += 1
            gain = best["gain"] + 0.2 * max(0, len(set(best_fields)) - 1)
            total_score += gain
            evidence.append({"term": term, "matched_as": best["variant"], "is_synonym": best["is_synonym"],
                             "field": best["field"], "weight": best["weight"], "gain": round(gain, 4),
                             "anchor": best["anchor"],
                             "snippet": _snippet(best["text"], best["tokens"] + tokenize(term))})
    coverage = round(matched_terms / len(terms), 4) if terms else 0.0
    final = round(total_score * (0.6 + 0.4 * coverage), 4)
    cand = {
        "doc_id": doc["doc_id"], "doc_type": doc["type"], "title": doc["title"],
        "source_file": doc["source_file"], "source_type": doc["source_type"],
        "score": final, "raw_score": round(total_score, 4), "coverage": coverage,
        "matched_terms": matched_terms, "n_terms": len(terms),
        "evidence": evidence, "numbers": (doc.get("numbers") or {}).get("by_field", {}),
        "excluded": False, "excluded_reason": None,
    }
    return cand


def _contains_any(text, terms):
    toks = set(tokenize(text))
    for t in terms or []:
        tt = tokenize(t)
        if tt and all(x in toks for x in tt):
            return t
    return None


def run_topic_query(doc_list, query):
    q = dict(query)
    scope = q.get("scope") or "all"
    docs = [d for d in doc_list if scope == "all" or
            (scope == "patents" and d["type"] in ("patent_record", "patent_facsimile")) or
            (scope == "papers" and d["type"] == "scientific_paper")]
    consider = []
    excluded_filter = []
    for d in docs:
        if q.get("ipc"):
            codes = [c.upper().replace(" ", "") for c in ipc_codes_of(d)]
            pref = [str(x).upper().replace(" ", "") for x in q["ipc"]]
            if not any(c.startswith(p) for c in codes for p in pref):
                excluded_filter.append({"doc_id": d["doc_id"], "reason": f"no IPC/CPC code starting with {q['ipc']} (codes seen: {codes[:4]})"})
                continue
        if q.get("assignee"):
            asg = assignee_of(d).lower()
            if str(q["assignee"]).lower() not in asg:
                excluded_filter.append({"doc_id": d["doc_id"], "reason": f"assignee does not contain '{q['assignee']}' (assignee: '{assignee_of(d)[:60]}')"})
                continue
        consider.append(d)
    candidates = []
    for d in consider:
        cand = score_document(d, q)
        if cand["matched_terms"] == 0:
            continue
        # screening: exclude_terms / require_terms
        alltext = "\n".join(f["text"] for f in doc_fields(d))
        excl = _contains_any(alltext, q.get("exclude_terms"))
        if excl:
            cand["excluded"] = True
            cand["excluded_reason"] = f"matched exclude term '{excl}'"
        if q.get("require_terms"):
            missing = [t for t in q["require_terms"] if _contains_any(alltext, [t]) is None]
            if missing:
                cand["excluded"] = True
                cand["excluded_reason"] = (cand.get("excluded_reason") or "") + f"; missing required term(s): {missing}"
        candidates.append(cand)
    candidates.sort(key=lambda c: (not c["excluded"], -c["score"], -c["coverage"], c["doc_id"]))
    top_k = int(q.get("top_k") or 10)
    result = {
        "id": q.get("id"), "type": "topic", "query": q.get("terms"),
        "params": {k: q.get(k) for k in ("synonyms", "ipc", "assignee", "scope", "top_k", "exclude_terms", "require_terms") if q.get(k) is not None},
        "n_docs_considered": len(consider), "n_docs_in_scope": len(docs),
        "candidates": candidates[:top_k],
        "n_candidates_total": len(candidates),
        "n_excluded_by_screening": sum(1 for c in candidates if c["excluded"]),
        "filtered_out": excluded_filter,
        "no_hit_reason": None if candidates else ("no document in the provided corpus matched any query term under the scope/filters (corpus is finite; absence is not exhaustive)"),
        "limitations": [f"searched the provided corpus only ({len(doc_list)} documents); not a live database query"],
    }
    return result


def run_number_query(doc_list, query):
    q = dict(query)
    raw = q.get("value") or q.get("number") or ""
    scope = q.get("scope") or "all"
    parsed = pn.parse(raw)
    canon = parsed.get("canonical")
    variants = pn.variants(raw)
    docs = [d for d in doc_list if scope == "all" or
            (scope == "patents" and d["type"] in ("patent_record", "patent_facsimile")) or
            (scope == "papers" and d["type"] == "scientific_paper")]
    candidates = []
    if canon:
        for d in docs:
            nums = d.get("numbers") or {}
            by_field = nums.get("by_field") or {}
            hit = None
            for field_name, values in by_field.items():
                mm = next((v for v in (values or []) if v == canon or pn.same_number(v, canon)), None)
                if mm:
                    hit = {"matched_field": field_name, "matched_canonical": mm, "anchor": d.get("origin_anchor"),
                           "match_type": "field"}
                    break
            if hit is None:
                for m in nums.get("mentions") or []:
                    if m.get("canonical") and (m.get("canonical") == canon or pn.same_number(m.get("canonical"), canon)):
                        hit = {"matched_field": "text_mention", "matched_canonical": m.get("canonical"),
                               "anchor": m.get("anchor"), "match_type": "text_mention", "raw": m.get("raw")}
                        break
            if hit is None:
                for f in d.get("family_links") or []:
                    if f.get("to") and (f.get("to") == canon or pn.same_number(f.get("to"), canon)):
                        hit = {"matched_field": "family_link", "matched_canonical": f.get("to"),
                               "anchor": f.get("anchor"), "match_type": "family_link", "relation": f.get("relation")}
                        break
            if hit is None:
                continue
            kind_note = None
            kind_confusion = False
            field_kind = {"grant_number": "grant", "publication_number": "publication",
                          "application_number": "application", "priority_number": "priority"}.get(hit["matched_field"])
            if field_kind and parsed.get("kind") and field_kind != parsed.get("kind"):
                kind_confusion = True
                kind_note = (f"query looks like a {pn.kind_label(parsed)} but was found in the '{hit['matched_field']}' field "
                             f"of this document ({field_kind}); publication / application / grant numbers are different identifiers")
            elif hit["match_type"] == "text_mention" and parsed.get("kind") in ("application", "publication", "grant"):
                # mention match: check the mention kind recorded in raw text if available
                mkind = None
                for m in nums.get("mentions") or []:
                    if m.get("canonical") == canon:
                        mkind = m.get("kind")
                        break
                if mkind and mkind != parsed.get("kind") and parsed.get("kind") != "application":
                    kind_confusion = True
                    kind_note = f"query kind '{parsed.get('kind')}' differs from the mention kind '{mkind}' in the text"
            # evidence snippet
            snippet = ""
            for b in d.get("text_blocks") or []:
                if b["anchor"] == hit.get("anchor") or canon[:8] in b["text"]:
                    m = re.search(re.escape(raw), b["text"]) or re.search(r"(US|WO|EP)[^.;]{0,24}", b["text"])
                    snippet = b["text"][max(0, (m.start() if m else 0) - 40): (m.start() if m else 0) + 200].replace("\n", " ")
                    hit["anchor"] = hit.get("anchor") or b["anchor"]
                    break
            candidates.append({
                "doc_id": d["doc_id"], "doc_type": d["type"], "title": d["title"],
                "source_file": d["source_file"], "score": 1.0, "coverage": 1.0,
                "matched_field": hit["matched_field"], "matched_canonical": hit["matched_canonical"],
                "match_type": hit.get("match_type"), "anchor": hit.get("anchor"),
                "kind_confusion": kind_confusion, "kind_note": kind_note,
                "evidence": [{"term": raw, "matched_as": hit["matched_canonical"], "field": hit["matched_field"],
                              "anchor": hit.get("anchor"), "snippet": snippet}],
                "numbers": by_field, "excluded": False, "excluded_reason": None,
            })
    result = {
        "id": q.get("id"), "type": "number", "input": raw,
        "parsed": {k: parsed.get(k) for k in ("canonical", "kind", "form", "country", "number", "flags", "notes", "valid")},
        "variants_tried": variants,
        "n_docs_considered": len(docs),
        "candidates": candidates,
        "n_candidates_total": len(candidates),
        "no_hit_reason": None if candidates else (
            f"no document in the provided corpus carries {canon or raw}; tried variants {variants}. "
            "The corpus is finite: absence here is not evidence that the patent family does not exist; check the official register"),
        "limitations": ["matched against the provided corpus only; number kind (application/publication/grant) is reported explicitly"],
    }
    return result


def run_queries(corpus, plan):
    docs = corpus.get("documents") or []
    queries = plan.get("queries") or []
    results = {}
    order = []
    query_log = []
    for q in queries:
        qid = str(q.get("id") or f"Q{len(order)+1}")
        qtype = q.get("type") or ("number" if (q.get("value") or q.get("number")) else "topic")
        if qtype == "number":
            res = run_number_query(docs, {**q, "id": qid})
        else:
            res = run_topic_query(docs, {**q, "id": qid})
        results[qid] = res
        order.append(qid)
        query_log.append({
            "query_id": qid, "type": qtype,
            "input": q.get("value") or q.get("number") or q.get("terms"),
            "normalized": res.get("parsed", {}).get("canonical") if qtype == "number" else None,
            "terms": q.get("terms"), "synonyms": q.get("synonyms"),
            "ipc": q.get("ipc"), "assignee": q.get("assignee"), "scope": q.get("scope") or "all",
            "top_k": q.get("top_k"),
            "n_docs_considered": res.get("n_docs_considered"),
            "n_results": len(res.get("candidates") or []),
            "no_hit": bool(res.get("no_hit_reason")),
            "note": q.get("note"),
        })
    scope_text = ("Search runs over the finite corpus extracted from the provided /input files only. "
                  "No live patent database or web search was performed; observed family links are not exhaustive; "
                  "legal status is reported only from official-register data present in the corpus.")
    return {"queries": results, "order": order, "query_log": query_log,
            "query_date": plan.get("query_date") or "not_recorded (corpus as provided)",
            "scope": scope_text,
            "plan_scope": plan.get("scope") or "all",
            "n_documents": len(docs)}, query_log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    corpus = datalib.read_json(work / "corpus.json", None)
    if corpus is None:
        print("ERROR: work/corpus.json missing; run extract_corpus.py first")
        return 2
    plan_path = work / "query_plan.json"
    if not plan_path.exists():
        from_case = datalib.read_json(work / "queries_from_case.json", None)
        if from_case:
            plan = {"queries": from_case if isinstance(from_case, list) else from_case.get("queries", [])}
            datalib.write_json(plan_path, plan)
            print("NOTE: query_plan.json not found; using queries from case.json (auto-saved to query_plan.json)")
        else:
            print("ERROR: work/query_plan.json not found; write it from templates/query_plan.template.json first")
            return 2
    plan = datalib.read_json(plan_path, {}) or {}
    out, query_log = run_queries(corpus, plan)
    datalib.write_json(work / "search_results.json", out)
    datalib.write_json(work / "query_log.json", {"query_date": out["query_date"], "scope": out["scope"],
                                                 "corpus_fingerprint": datalib.sha256_file(work / "corpus.json"),
                                                 "entries": query_log})
    for qid in out["order"]:
        r = out["queries"][qid]
        if r["type"] == "number":
            p = r.get("parsed") or {}
            print(f"QUERY {qid} [number] {r.get('input')!r} -> {p.get('canonical')} kind={p.get('kind')} candidates={len(r['candidates'])}"
                  + (" NO_HIT" if r.get("no_hit_reason") else ""))
            for c in r["candidates"]:
                print(f"  - {c['doc_id']} field={c['matched_field']} kind_confusion={c['kind_confusion']}")
        else:
            print(f"QUERY {qid} [topic] terms={r.get('query')} candidates={len(r['candidates'])}/{r['n_docs_considered']} considered")
            for c in r["candidates"][:5]:
                print(f"  - {c['doc_id']} score={c['score']} coverage={c['coverage']} excluded={c['excluded']} evidence={[e['term'] + '@' + e['field'] for e in c['evidence']]}")
            if r.get("no_hit_reason"):
                print("  NO_HIT:", r["no_hit_reason"])
    print(f"RESULT: OK {len(out['order'])} queries searched over {out['n_documents']} documents")
    print("NEXT: run assemble_findings.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
