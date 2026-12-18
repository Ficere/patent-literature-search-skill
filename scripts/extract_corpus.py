#!/usr/bin/env python3
"""extract_corpus -- build work/corpus.json from /input:

  * patent record files (JSON / JSONL / CSV / TSV): one document per record,
    fields mapped through aliases, patent numbers normalised, claims parsed,
    family links extracted, legal status normalised (official vs supplied vs
    unknown), licence/source metadata retained;
  * PDFs (USPTO facsimiles, scientific papers): text extracted with pdftotext /
    pypdf / PyMuPDF / pdfplumber / builtin simple extractor, or an external text
    dump in work/extracted/<pdf filename>.txt (from runtime PDF/OCR tools);
    pages -> blocks with stable anchors; patent numbers and claims segmented;
    PDFs without a usable text layer are flagged (needs_ocr / text_layer=none)
    and nothing is invented for them;
  * plain text files: blocks like PDFs.

Output: work/corpus.json, work/corpus_index.json, work/extract_log.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

import datalib
import patent_numbers as pn

ALIASES = {
    "title": ["title", "invention_title", "patent_title", "name"],
    "assignee": ["assignee", "applicant", "assignee_name", "owner", "patentee", "applicant_name"],
    "inventors": ["inventors", "inventor", "authors", "author"],
    "priority_date": ["priority_date", "priority", "earliest_priority_date", "priority_filing_date"],
    "filing_date": ["filing_date", "application_date", "filed", "date_filed"],
    "publication_date": ["publication_date", "pub_date", "published", "date_published"],
    "grant_date": ["grant_date", "issue_date", "issued_date", "date_of_patent", "grant"],
    "ipc": ["ipc", "ipc_codes", "ipc_class", "international_classification", "classification"],
    "cpc": ["cpc", "cpc_codes", "cpc_class"],
    "abstract": ["abstract", "summary"],
    "claims": ["claims", "claim_text", "claim"],
    "description": ["description", "specification", "body", "detailed_description"],
    "publication_number": ["publication_number", "publication_no", "pub_no", "publication", "pub_number"],
    "application_number": ["application_number", "application_no", "app_no", "application", "app_number"],
    "grant_number": ["grant_number", "patent_number", "grant_no", "patent_no", "grant", "patent"],
    "priority_number": ["priority_number", "priority_application", "priority_numbers", "priority_application_number"],
    "family": ["family", "family_members", "family_links", "family_ids", "related_patents", "family_member"],
    "legal_status": ["legal_status", "legal_status_value", "status", "status_value"],
    "legal_status_source": ["legal_status_source", "status_source", "legal_status_provenance"],
    "license": ["license", "licence", "terms", "data_license", "license_terms"],
    "source_type": ["source_type", "provenance", "source_kind", "record_source"],
    "cited": ["cited_patents", "references", "prior_art", "citations", "cited"],
    "doi": ["doi", "DOI"],
    "journal": ["journal", "venue", "conference"],
    "year": ["year", "publication_year", "date"],
}

NUMBER_FIELDS = ["publication_number", "application_number", "grant_number", "priority_number"]
FIELD_KIND = {"grant_number": "grant", "publication_number": "publication", "application_number": "application",
              "priority_number": "priority"}

OFFICIAL_SOURCE_HINTS = ("uspto", "official_facsimile", "official_register", "patent_office", "official")
RECORD_SOURCE_HINTS = ("supplied", "provided", "record", "corpus", "dataset")


def _first(row, aliases):
    for a in aliases:
        if a in row and row[a] not in (None, ""):
            return row[a], a
        # case-insensitive key match
        for k in row:
            if str(k).lower() == a.lower() and row[k] not in (None, ""):
                return row[k], k
    return None, None


def _as_list(v):
    """List-ish values.  Strings are NOT split on commas (US grant numbers
    contain commas: 'US 11,123,456 B2'); multi-number strings are tokenised
    with patent_numbers.extract in _patent_tokens()."""
    if v is None:
        return []
    if isinstance(v, list):
        return v
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return []
        if ";" in s or "\n" in s:
            return [x.strip() for x in re.split(r"[;\n]", s) if x.strip()]
        return [s]
    return [v]


def _patent_tokens(value):
    """Return raw patent-number strings contained in a field value."""
    if isinstance(value, str):
        toks = [m["raw"] for m in pn.extract(value)]
        return toks or [value]
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            out.extend(_patent_tokens(item))
        return out
    if isinstance(value, dict):
        v = value.get("number") or value.get("id") or value.get("value") or value.get("to") or ""
        return _patent_tokens(v)
    return [value]


def _canon_numbers(values, kind=None):
    out = []
    raws = []
    for v in _patent_tokens(values):
        p = pn.parse(v)
        raws.append({"raw": str(v), "canonical": p.get("canonical"), "kind": p.get("kind") or kind,
                     "flags": p.get("flags", []), "form": p.get("form")})
        if p.get("canonical"):
            out.append(p["canonical"])
    return out, raws


def _family_links(values, anchor):
    links = []
    raw_items = values if isinstance(values, list) else [values]
    for v in raw_items:
        if isinstance(v, dict):
            target = v.get("to") or v.get("number") or v.get("id") or v.get("member") or ""
            rel = v.get("relation") or v.get("type") or "family"
            p = pn.parse(target)
            links.append({"to_raw": str(target), "to": p.get("canonical") or str(target), "relation": rel, "anchor": anchor})
        else:
            for tok in _patent_tokens(v):
                p = pn.parse(tok)
                if p.get("canonical"):
                    links.append({"to_raw": str(tok), "to": p["canonical"], "relation": "family_or_related", "anchor": anchor})
    return links


# ------------------------------------------------------------------- claims
CLAIM_HEAD_RE = re.compile(r"(?:what\s+is\s+claimed\s+is|we\s+claim|the\s+invention\s+claimed\s+is|i\s+claim|claims?)\s*:?", re.IGNORECASE)


def parse_claims_text(text, section_label="claims"):
    """Segment a claims section into numbered claims.  Returns dict with items,
    flags and whether the section was found/merged."""
    res = {"available": False, "items": [], "flags": [], "section_label": section_label}
    if not text or not str(text).strip():
        res["flags"].append("claims_empty")
        return res
    text = str(text)
    m = None
    for cand in CLAIM_HEAD_RE.finditer(text):
        g = cand.group(0)
        before = text[max(0, cand.start() - 2):cand.start()]
        at_line = cand.start() == 0 or before.endswith("\n") or before.strip() == "" or before.endswith(". ") or before.endswith(": ")
        if re.search(r"what\s+is\s+claimed|we\s+claim|i\s+claim|invention\s+claimed", g, re.IGNORECASE):
            m = cand
            break
        if re.match(r"^claims?\s*:?\s*$", g.strip(), re.IGNORECASE) and at_line:
            m = cand
    if m is None:
        # maybe the whole text is the claims list (record field)
        body = text
        start = 0
        res["flags"].append("claims_section_heading_not_found")
    else:
        body = text[m.end():]
        start = m.end()
        if not re.search(r"what\s+is\s+claimed|we\s+claim|i\s+claim|invention\s+claimed", m.group(0), re.IGNORECASE):
            res["flags"].append("claims_section_inferred")
    body = body.lstrip(" :\n")
    # split numbered claims: "1. ..." at line or inline boundary
    parts = re.split(r"(?:^|\n|\s{2,})(?=\d{1,3}\s*[\.\)]\s*[A-Z])", body)
    items = []
    for part in parts:
        mm = re.match(r"\s*(\d{1,3})\s*[\.\)]\s*(.*)", part, re.DOTALL)
        if mm:
            txt = mm.group(2).strip()
            if txt:
                items.append({"number": int(mm.group(1)), "text": _norm_ws(txt)})
    # inline merged OCR fallback: "1.A method...2.The method..."
    if len(items) <= 1 and re.search(r"(?<!\d)1\s*[\.\)]\s*\w", body):
        chunks = re.split(r"(?=(?<!\d)\d{1,2}\s*[\.\)]\s*[A-Z])", body)
        merged = []
        for ch in chunks:
            mm = re.match(r"\s*(\d{1,2})\s*[\.\)]\s*(.*)", ch, re.DOTALL)
            if mm and mm.group(2).strip():
                merged.append({"number": int(mm.group(1)), "text": _norm_ws(mm.group(2))})
        if len(merged) > len(items):
            items = merged
            res["flags"].append("ocr_boundary_merged_number")
    if items:
        res["available"] = True
        res["items"] = items
    else:
        res["flags"].append("claims_not_segmented")
    res["section_text_length"] = len(body)
    return res


def _norm_ws(s):
    return re.sub(r"\s+", " ", str(s)).strip()


# ------------------------------------------------------------------ PDF text
def _pdf_unescape(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            mp = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "(": "(", ")": ")", "\\": "\\"}
            if n in mp:
                out.append(mp[n])
                i += 2
                continue
            if n.isdigit():
                j = i + 1
                oct_digits = ""
                while j < len(s) and len(oct_digits) < 3 and s[j] in "01234567":
                    oct_digits += s[j]
                    j += 1
                try:
                    out.append(chr(int(oct_digits, 8)))
                except Exception:
                    pass
                i = j
                continue
            out.append(n)
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def builtin_pdf_text(raw: bytes):
    """Extract literal strings from simple/uncompressed or FlateDecode PDFs."""
    texts = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.DOTALL):
        data = m.group(1)
        try:
            data = zlib.decompress(data)
        except Exception:
            pass
        content = data.decode("latin-1", "replace")
        if "Tj" not in content and "TJ" not in content:
            continue
        tok_re = re.compile(r"\((?:[^()\\]|\\.)*\)|\[(?:[^\]\\]|\\.)*\]\s*TJ|<[0-9A-Fa-f\s]+>|T[dD*]|Tj|'")
        for tm in tok_re.finditer(content):
            tok = tm.group(0)
            if tok.startswith("("):
                texts.append(_pdf_unescape(tok[1:-1]))
            elif tok.startswith("["):
                for sm in re.finditer(r"\((?:[^()\\]|\\.)*\)|<[0-9A-Fa-f\s]+>", tok):
                    st = sm.group(0)
                    if st.startswith("("):
                        texts.append(_pdf_unescape(st[1:-1]))
                    else:
                        try:
                            texts.append(bytes.fromhex(re.sub(r"\s", "", st[1:-1])).decode("latin-1", "replace"))
                        except Exception:
                            pass
            elif tok.startswith("<"):
                try:
                    texts.append(bytes.fromhex(re.sub(r"\s", "", tok[1:-1])).decode("latin-1", "replace"))
                except Exception:
                    pass
            elif tok in ("Td", "TD", "T*"):
                texts.append("\n")
    return "".join(texts)


def extract_pdf_text(path, override_text=None):
    """Return (text, method, pages_count_hint, flags)."""
    flags = []
    if override_text is not None:
        return override_text, "external_text_file (runtime PDF/OCR tool)", None, flags
    text = ""
    method = None
    try:
        p = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, timeout=60)
        if p.returncode == 0 and p.stdout:
            candidate = p.stdout.decode("utf-8", "replace")
            if len(candidate.strip()) > 20:
                text, method = candidate, "pdftotext -layout"
    except Exception:
        pass
    if method is None:
        for mod in ("pypdf", "PyPDF2", "fitz", "pdfplumber"):
            try:
                if mod in ("pypdf", "PyPDF2"):
                    m = __import__(mod)
                    reader = m.PdfReader(str(path))
                    candidate = "\n\f".join((pg.extract_text() or "") for pg in reader.pages)
                    if len(candidate.strip()) > 20:
                        text, method = candidate, mod
                        break
                elif mod == "fitz":
                    m = __import__("fitz")
                    doc = m.open(str(path))
                    candidate = "\n\f".join(pg.get_text() for pg in doc)
                    if len(candidate.strip()) > 20:
                        text, method = candidate, "PyMuPDF"
                        break
                else:
                    m = __import__("pdfplumber")
                    with m.open(str(path)) as pdf:
                        candidate = "\n\f".join((pg.extract_text() or "") for pg in pdf.pages)
                    if len(candidate.strip()) > 20:
                        text, method = candidate, "pdfplumber"
                        break
            except Exception:
                continue
    if method is None:
        try:
            raw = Path(path).read_bytes()
            candidate = builtin_pdf_text(raw)
            if len(re.sub(r"\s+", "", candidate)) > 20:
                text, method = candidate, "builtin-simple-pdf"
        except Exception as exc:
            flags.append(f"pdf_read_error:{exc}")
    if method is None:
        return "", "none", None, flags + ["no_pdf_text_route_succeeded", "text_layer_empty_or_tiny", "needs_ocr"]
    low = re.sub(r"\s+", " ", text)
    letters = sum(1 for c in low if c.isalpha())
    if letters < 40 or len(low) < 80:
        flags.append("text_layer_empty_or_tiny")
        return text, method, None, flags + ["needs_ocr"]
    return text, method, None, flags


def split_pages(text):
    """Split on form-feed or '--- page N ---' markers."""
    if "\f" in text:
        return [t.strip() for t in text.split("\f")]
    parts = re.split(r"(?m)^\s*---\s*page\s+\d+\s*---\s*$", text)
    if len(parts) > 1:
        return [t.strip() for t in parts[1:]] if not parts[0].strip() else [t.strip() for t in parts]
    return [text.strip()]


def blocks_from_pages(pages, filename, start_page=1):
    blocks = []
    for pi, page in enumerate(pages):
        page_no = start_page + pi
        paras = [p.strip() for p in re.split(r"\n\s*\n", page) if p.strip()]
        if not paras:
            continue
        for bi, para in enumerate(paras):
            para = re.sub(r"[ \t]+", " ", para)
            blocks.append({"anchor": f"{filename}#p{page_no}#b{bi}", "page": page_no, "text": para.strip()})
    return blocks


# ------------------------------------------------------------------ documents
def _display_license(v):
    if isinstance(v, dict):
        v = v.get("name") or v.get("license") or v.get("terms") or json.dumps(v, ensure_ascii=False)
    return str(v).strip() if v not in (None, "") else None


def _norm_source_type(v, default):
    if not v:
        return default
    s = str(v).lower()
    if any(h in s for h in ("official_facsimile", "uspto", "facsimile")):
        return "official_facsimile"
    if any(h in s for h in ("official_register", "register")):
        return "official_register"
    if any(h in s for h in ("paper", "scientific", "article", "journal")):
        return "scientific_paper"
    if any(h in s for h in RECORD_SOURCE_HINTS):
        return "supplied_record"
    return default


def normalize_legal_status(ls, lsrc, source_type, anchor):
    if ls is None or (isinstance(ls, str) and not ls.strip()):
        return {"status": "unknown", "value": None, "official": False, "anchor": None,
                "reason": "no legal status data in the provided corpus; current official legal status not verified"}
    as_of = None
    src_is_official = False
    if isinstance(ls, dict):
        value = ls.get("value") or ls.get("status") or ls.get("state") or ls.get("label")
        as_of = ls.get("as_of") or ls.get("date") or ls.get("checked_at")
        st_src = str(ls.get("source_type") or ls.get("source") or "").lower()
        if st_src and not any(neg in st_src for neg in ("not an official", "not official", "non-official", "unofficial", "unverified", "supplied")) \
                and any(h in st_src for h in ("official", "register", "uspto", "epo", "wipo")):
            src_is_official = True
    else:
        value = str(ls).strip()
    def _official_hint(text):
        t = str(text or "").lower()
        if any(neg in t for neg in ("not an official", "not official", "non-official", "unofficial", "unverified", "supplied")):
            return False
        return any(h in t for h in ("official", "register", "uspto", "epo", "wipo"))

    if lsrc:
        if _official_hint(lsrc):
            src_is_official = True
    base = {"value": value, "official": src_is_official, "as_of": as_of, "source_type": None,
            "anchor": anchor}
    if src_is_official:
        base.update({"status": "provided_official", "source_type": "official_register"})
        return base
    base.update({"status": "supplied_unverified", "source_type": source_type,
                 "reason": "legal status comes from a supplied (non-official) record; verify at the official register before relying on it"})
    return base


def record_to_doc(row, filename, row_index, file_meta):
    fields = {}
    anchors = {}
    source_type = _norm_source_type(_first(row, ALIASES["source_type"])[0], file_meta.get("source_type", "supplied_record"))
    license_v = _display_license(_first(row, ALIASES["license"])[0] or file_meta.get("license"))
    for canon_key, aliases in ALIASES.items():
        if canon_key in ("legal_status", "legal_status_source", "license", "source_type"):
            continue
        v, k = _first(row, aliases)
        if v not in (None, "", []):
            fields[canon_key] = v
    anchor_base = f"{filename}#row{row_index}"
    nums = {}
    number_raws = []
    for nf in NUMBER_FIELDS:
        v, _ = _first(row, ALIASES[nf])
        if v not in (None, ""):
            canon, raws = _canon_numbers(v, kind=FIELD_KIND[nf])
            nums[nf] = canon
            number_raws.extend([{**r, "field": nf, "anchor": anchor_base} for r in raws])
    fam = _family_links(_first(row, ALIASES["family"])[0], anchor_base)
    cited = _family_links(_first(row, ALIASES["cited"])[0], anchor_base)
    claims_v, _ = _first(row, ALIASES["claims"])
    claims = parse_claims_text(claims_v if isinstance(claims_v, str) else "\n".join(f"{i+1}. {c}" for i, c in enumerate(_as_list(claims_v))), "record_claims") if claims_v not in (None, "", []) else {}
    ls, _ = _first(row, ALIASES["legal_status"])
    lsrc, _ = _first(row, ALIASES["legal_status_source"])
    legal = normalize_legal_status(ls, lsrc, source_type, anchor_base)
    if claims and claims.get("available"):
        claims["version"] = "record_claims"
        claims["section_anchor"] = anchor_base
        claims["items"] = [{**it, "anchor": anchor_base} for it in claims["items"]]
    # full-text block for search/evidence
    parts = []
    for key in ("title", "assignee", "inventors", "abstract", "claims", "description", "ipc", "cpc", "family"):
        v = fields.get(key)
        if v not in (None, "", []):
            parts.append(f"{key}: " + (json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v))
    if number_raws:
        parts.append("numbers: " + "; ".join(f"{r['raw']} -> {r.get('canonical')}" for r in number_raws))
    block = {"anchor": anchor_base, "page": None, "text": "\n".join(parts)}
    doc_id = None
    for nf in ("grant_number", "publication_number", "application_number"):
        if nums.get(nf):
            doc_id = nums[nf][0]
            break
    if not doc_id:
        doc_id = f"REC-{Path(filename).stem}-{row_index}"
    all_numbers = sorted({n for v in nums.values() for n in v})
    doc = {
        "doc_id": doc_id,
        "type": "patent_record",
        "title": str(fields.get("title") or doc_id),
        "source_file": filename,
        "source_type": source_type,
        "license": license_v,
        "fields": {k: v for k, v in fields.items()},
        "numbers": {"by_field": nums, "all": all_numbers, "raws": number_raws, "mentions": []},
        "family_links": fam,
        "cited_links": cited,
        "legal_status": legal,
        "claims": claims,
        "text_blocks": [block],
        "extraction": {"method": "record_fields", "flags": []},
        "origin_anchor": anchor_base,
    }
    return doc


def pdf_to_doc(path, filename, work, file_meta):
    override = work / "extracted" / (filename + ".txt")
    override_text = datalib.read_text(override)[0] if override.exists() else None
    text, method, _, flags = extract_pdf_text(path, override_text=override_text)
    pages = split_pages(text) if text else []
    blocks = blocks_from_pages(pages, filename) if pages else []
    joined = "\n".join(b["text"] for b in blocks)
    upper = joined[:4000].upper()
    if not joined.strip():
        # no text layer: classify by filename shape only; nothing is invented
        stem = Path(filename).stem
        dtype = "patent_facsimile" if re.search(r"(?:US|WO|EP)\d", stem, re.IGNORECASE) else "other"
        default_source = "official_facsimile" if dtype == "patent_facsimile" else "other"
    elif "WHAT IS CLAIMED" in joined.upper() or "UNITED STATES PATENT" in upper or "U.S. PATENT" in upper or "PATENT NO" in upper or re.search(r"\bUS\s*\d[\d,]+", joined[:2000]):
        dtype = "patent_facsimile"
        default_source = "official_facsimile"
    elif file_meta.get("source_type"):
        dtype = "scientific_paper" if "paper" in str(file_meta.get("source_type")).lower() else "other"
        default_source = _norm_source_type(file_meta.get("source_type"), "other")
    else:
        dtype = "scientific_paper" if re.search(r"(abstract|introduction|references|doi|et al\.)", joined, re.IGNORECASE) else "other"
        default_source = "scientific_paper" if dtype == "scientific_paper" else "other"
    source_type = _norm_source_type(file_meta.get("source_type"), default_source)
    license_v = _display_license(file_meta.get("license"))
    mentions = []
    for p in pn.extract(joined):
        mentions.append({"raw": p["raw"], "canonical": p.get("canonical"), "kind": p.get("kind"),
                         "flags": p.get("flags", []), "anchor": _anchor_for_offset(blocks, p.get("span", [0, 0])[0])})
    nums_by_field = {}
    # title: first non-empty short lines (prefer "Title" pattern; else first block first line)
    title = filename
    m = re.search(r"(?:Title|TITLE)\s*:\s*(.+)", joined)
    if m:
        title = m.group(1).strip()[:200]
    elif blocks:
        first_lines = [ln.strip() for ln in blocks[0]["text"].splitlines() if ln.strip()]
        if dtype == "patent_facsimile":
            for ln in first_lines[:8]:
                if re.match(r"^(US|United States|U\.S\.)", ln) or re.search(r"\d", ln):
                    continue
                if len(ln) > 8 and not re.search(r"(patent|inventor|assignee|claims|sheet|date)", ln, re.IGNORECASE):
                    title = ln[:200]
                    break
        elif first_lines:
            title = first_lines[0][:200]
    # publication/grant number from the head text
    head = joined[:1500]
    head_mentions = [p for p in pn.extract(head)]
    for p in head_mentions:
        if p.get("kind") == "grant" and "grant_number" not in nums_by_field:
            nums_by_field["grant_number"] = [p["canonical"]]
        elif p.get("kind") == "publication" and "publication_number" not in nums_by_field:
            nums_by_field["publication_number"] = [p["canonical"]]
        elif p.get("kind") in ("wo", "ep") and "publication_number" not in nums_by_field:
            nums_by_field["publication_number"] = [p["canonical"]]
        elif p.get("kind") == "application" and "application_number" not in nums_by_field:
            nums_by_field["application_number"] = [p["canonical"]]
    # claims
    claims = {}
    if dtype == "patent_facsimile":
        cm = re.search(r"(?:what\s+is\s+claimed\s+is|we\s+claim|the\s+invention\s+claimed\s+is|i\s+claim)\s*:?", joined, re.IGNORECASE)
        if cm:
            ctext = joined[cm.start():]
            claims = parse_claims_text(ctext, "facsimile_claims")
            # anchor = block containing the claims heading
            c_anchor = _anchor_for_offset(blocks, cm.start())
            claims["section_anchor"] = c_anchor
            claims["version"] = f"{Path(filename).stem}_claims_v1"
            claims["items"] = [{**it, "anchor": _anchor_for_offset(blocks, cm.start() + len(ctext[:0]) + _find_claim_offset(ctext, it["number"])) if False else c_anchor}
                               for it in claims.get("items", [])]
        else:
            claims = {"available": False, "items": [], "flags": ["claims_section_not_found"], "version": None}
    all_numbers = sorted({n for v in nums_by_field.values() for n in v} | {m["canonical"] for m in mentions if m.get("canonical")})
    doc_id = None
    for key in ("grant_number", "publication_number"):
        if nums_by_field.get(key):
            doc_id = nums_by_field[key][0]
            break
    if not doc_id and dtype == "patent_facsimile":
        stem_ps = pn.parse(Path(filename).stem)
        if stem_ps.get("canonical"):
            doc_id = stem_ps["canonical"]
            nums_by_field.setdefault("grant_number" if stem_ps.get("kind") == "grant" else "publication_number", [doc_id])
            all_numbers = sorted(set(all_numbers) | {doc_id})
    if dtype in ("scientific_paper", "other"):
        doc_id = f"DOC-{Path(filename).stem}"
    if not doc_id:
        doc_id = f"DOC-{Path(filename).stem}"
    return {
        "doc_id": doc_id,
        "type": dtype,
        "title": title,
        "source_file": filename,
        "source_type": source_type,
        "license": license_v,
        "fields": {},
        "numbers": {"by_field": nums_by_field, "all": all_numbers, "raws": head_mentions, "mentions": mentions},
        "family_links": [],
        "cited_links": [],
        "legal_status": normalize_legal_status(None, None, source_type, None),
        "claims": claims,
        "text_blocks": blocks,
        "pages": len(pages),
        "extraction": {"method": method, "flags": flags, "chars": len(joined),
                       "text_layer": "ok" if "needs_ocr" not in flags else "none_or_insufficient",
                       "needs_ocr": "needs_ocr" in flags},
        "origin_anchor": f"{filename}#p1",
    }


def _find_claim_offset(text, number):
    m = re.search(rf"(?:^|\n|\s)\s*{number}\s*[\.\)]", text)
    return m.start() if m else 0


def _anchor_for_offset(blocks, offset):
    if not blocks:
        return None
    acc = 0
    for b in blocks:
        ln = len(b["text"]) + 1
        if offset < acc + ln:
            return b["anchor"]
        acc += ln
    return blocks[-1]["anchor"]


def text_to_doc(path, filename, file_meta):
    raw, enc = datalib.read_text(path)
    pages = split_pages(raw)
    blocks = blocks_from_pages(pages, filename)
    joined = "\n".join(b["text"] for b in blocks)
    dtype = "scientific_paper" if re.search(r"(abstract|introduction|references|et al\.|doi)", joined, re.IGNORECASE) else "other"
    mentions = [{"raw": p["raw"], "canonical": p.get("canonical"), "kind": p.get("kind"), "flags": p.get("flags", []),
                 "anchor": _anchor_for_offset(blocks, p["span"][0])} for p in pn.extract(joined)]
    all_numbers = sorted({m["canonical"] for m in mentions if m.get("canonical")})
    first_line = next((ln.strip() for ln in joined.splitlines() if ln.strip()), filename)
    return {
        "doc_id": f"DOC-{Path(filename).stem}",
        "type": dtype, "title": first_line[:200], "source_file": filename,
        "source_type": _norm_source_type(file_meta.get("source_type"), "scientific_paper" if dtype == "scientific_paper" else "other"),
        "license": _display_license(file_meta.get("license")), "fields": {},
        "numbers": {"by_field": {}, "all": all_numbers, "raws": [], "mentions": mentions},
        "family_links": [], "cited_links": [],
        "legal_status": normalize_legal_status(None, None, _norm_source_type(file_meta.get("source_type"), "other"), None),
        "claims": {}, "text_blocks": blocks,
        "extraction": {"method": f"text_file ({enc})", "flags": [], "chars": len(joined)},
        "origin_anchor": f"{filename}#p1",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    inp = Path(args.input)
    discovery = datalib.read_json(work / "discovery.json", {}) or {}
    files = discovery.get("files") or []
    # file-level metadata: case.json may carry per-file source/license declarations
    case_obj = datalib.read_json(work / "case.json", {}) or {}
    file_meta_map = {}
    for key in ("file_metadata", "sources", "documents"):
        v = case_obj.get(key) if isinstance(case_obj, dict) else None
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    name = item.get("file") or item.get("name") or item.get("path")
                    if name:
                        file_meta_map[Path(str(name)).name] = item
        elif isinstance(v, dict):
            for name, item in v.items():
                if isinstance(item, dict):
                    file_meta_map[Path(str(name)).name] = item
    docs = []
    log = []
    for f in files:
        name = f["name"]
        meta = file_meta_map.get(name, {})
        if f["kind"] == "pdf":
            try:
                doc = pdf_to_doc(Path(f["path"]), name, work, meta)
            except Exception as exc:
                doc = {"doc_id": f"DOC-{Path(name).stem}", "type": "other", "title": name, "source_file": name,
                       "source_type": "other", "license": None, "fields": {},
                       "numbers": {"by_field": {}, "all": [], "raws": [], "mentions": []},
                       "family_links": [], "cited_links": [],
                       "legal_status": normalize_legal_status(None, None, "other", None),
                       "claims": {}, "text_blocks": [],
                       "extraction": {"method": "error", "flags": [f"extract_error:{exc}"], "needs_ocr": False},
                       "origin_anchor": None}
            docs.append(doc)
            log.append({"file": name, "kind": "pdf", "doc_id": doc["doc_id"], "type": doc["type"],
                        "method": doc["extraction"].get("method"), "flags": doc["extraction"].get("flags"),
                        "pages": doc.get("pages"), "blocks": len(doc["text_blocks"]),
                        "claims": len((doc.get("claims") or {}).get("items", []))})
        elif f["kind"] == "record":
            path = Path(f["path"])
            tables = []
            try:
                if path.suffix.lower() in (".json", ".jsonl", ".ndjson"):
                    raw = datalib.read_text(path)[0]
                    if path.suffix.lower() == ".json":
                        try:
                            obj = json.loads(raw)
                        except Exception:
                            obj = None
                        if isinstance(obj, dict):
                            file_meta_extra = {k: obj.get(k) for k in ("license", "source_type", "provenance", "retrieved", "source") if obj.get(k) is not None}
                            meta = {**file_meta_extra, **meta}
                            for key in ("patents", "records", "corpus", "documents", "items", "data"):
                                if isinstance(obj.get(key), list):
                                    tables = [_table_from_list(obj[key], f["name"], key)]
                                    break
                        if not tables:
                            tables = [t for t in datalib.load_file(str(path)) if t.get("rows")]
                    else:
                        tables = [t for t in datalib.load_file(str(path)) if t.get("rows")]
                else:
                    tables = [t for t in datalib.load_file(str(path)) if t.get("rows")]
            except Exception as exc:
                log.append({"file": name, "kind": "record", "error": str(exc)})
                tables = []
            for t in tables:
                for i, row in enumerate(t["rows"]):
                    if not isinstance(row, dict):
                        continue
                    doc = record_to_doc(row, name, i, meta)
                    # decide whether the table is really patents or another metadata table
                    if not doc["numbers"]["all"] and not (doc["fields"].get("claims") or doc["fields"].get("abstract") or doc["fields"].get("title")):
                        continue
                    if not doc["numbers"]["all"] and not doc["fields"].get("claims") and doc["type"] == "patent_record":
                        doc["type"] = "scientific_paper" if (doc["fields"].get("doi") or doc["fields"].get("journal") or doc["fields"].get("authors")) else "other"
                        if doc["type"] == "scientific_paper":
                            doc["source_type"] = "scientific_paper"
                    docs.append(doc)
                    log.append({"file": name, "kind": "record", "row": i, "doc_id": doc["doc_id"], "type": doc["type"],
                                "numbers": doc["numbers"]["all"], "claims": len((doc.get("claims") or {}).get("items", []))})
        elif f["kind"] == "text":
            try:
                doc = text_to_doc(Path(f["path"]), name, meta)
                docs.append(doc)
                log.append({"file": name, "kind": "text", "doc_id": doc["doc_id"], "type": doc["type"], "blocks": len(doc["text_blocks"])})
            except Exception as exc:
                log.append({"file": name, "kind": "text", "error": str(exc)})

    # de-duplicate doc ids (two sources can describe the same patent)
    seen_ids = {}
    for d in docs:
        base_id = d["doc_id"]
        if base_id in seen_ids:
            seen_ids[base_id] += 1
            d["doc_id"] = f"{base_id}#{seen_ids[base_id] + 1}"
            d["extraction"].setdefault("flags", []).append("duplicate_doc_id_renamed")
        else:
            seen_ids[base_id] = 0
    # reverse family links: if A links to B and B exists, record observed back-link on B
    by_num = {}
    for d in docs:
        for n in d["numbers"]["all"]:
            by_num.setdefault(n, [])
            if d["doc_id"] not in by_num[n]:
                by_num[n].append(d["doc_id"])
    for d in docs:
        if d["type"] not in ("patent_record", "patent_facsimile"):
            continue
        own = [n for n in (d.get("numbers") or {}).get("all", [])]
        own_key = own[0] if own else None
        for link in d["family_links"]:
            target_num = link.get("to")
            for target_id in by_num.get(target_num, [])[:5]:
                if target_id == d["doc_id"] or not own_key:
                    continue
                tdoc = next((x for x in docs if x["doc_id"] == target_id), None)
                if tdoc is None or tdoc["type"] not in ("patent_record", "patent_facsimile"):
                    continue
                existing = {(x.get("to"), x.get("relation")) for x in tdoc["family_links"]}
                if (own_key, "reverse_of_observed_link") not in existing:
                    tdoc["family_links"].append({"to_raw": own_key, "to": own_key, "relation": "reverse_of_observed_link", "anchor": link.get("anchor")})
            # target is a canonical number but no patent doc? keep the link as observed mention (not exhaustive)

    corpus = {"documents": docs, "generated_by": "extract_corpus.py", "schema": 1}
    datalib.write_json(work / "corpus.json", corpus)
    index = {"n_documents": len(docs),
             "by_type": {t: sum(1 for d in docs if d["type"] == t) for t in sorted({d["type"] for d in docs})},
             "documents": [{"doc_id": d["doc_id"], "type": d["type"], "title": d["title"], "source_file": d["source_file"],
                            "source_type": d["source_type"], "license": d["license"],
                            "numbers": d["numbers"]["all"], "n_blocks": len(d["text_blocks"]),
                            "claims_available": bool((d.get("claims") or {}).get("available")),
                            "n_claims": len((d.get("claims") or {}).get("items", [])),
                            "legal_status": d["legal_status"].get("status"),
                            "extraction": d["extraction"]} for d in docs]}
    datalib.write_json(work / "corpus_index.json", index)
    datalib.write_json(work / "extract_log.json", {"entries": log})

    for d in docs:
        extra = ""
        if d["extraction"].get("needs_ocr"):
            extra += " [NEEDS_OCR]"
        if d["extraction"].get("flags"):
            extra += " flags=" + ",".join(str(x) for x in d["extraction"]["flags"])
        print(f"DOC {d['doc_id']} [{d['type']}] {d['title'][:70]!r} numbers={d['numbers']['all']} "
              f"blocks={len(d['text_blocks'])} claims={(d.get('claims') or {}).get('available')}"
              f"({len((d.get('claims') or {}).get('items', []))}) legal={d['legal_status'].get('status')}{extra}")
    print(f"CORPUS: {len(docs)} documents ({index['by_type']})")
    print("RESULT: OK corpus.json / corpus_index.json / extract_log.json written")
    print("NEEDS_OCR_DOCS:", [d["doc_id"] for d in docs if d["extraction"].get("needs_ocr")])
    print("NEXT: write work/query_plan.json from task.md/case queries, then run search_corpus.py")


def _table_from_list(lst, filename, key):
    cols = []
    rows = []
    for item in lst:
        if not isinstance(item, dict):
            continue
        for k in item:
            if k not in cols:
                cols.append(k)
        rows.append({k: datalib.parse_value(v)[0] for k, v in item.items()})
    stats = {"missing_cells": 0}
    rows = [datalib._normalise_row(r, cols, stats) for r in rows]
    return {"id": f"{filename}:{key}", "source": filename, "name": key, "columns": cols, "rows": rows,
            "meta": {"format": "json", "json_path": key}}


if __name__ == "__main__":
    main()
