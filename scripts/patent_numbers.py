#!/usr/bin/env python3
"""patent_numbers -- parse, normalise, format and compare patent numbers
(US grant / US pre-grant publication / US application / WO / EP / other),
including OCR-merged forms.  Pure standard library; usable as a library or CLI.

Canonical forms
  US grant         US 11,123,456 B2   -> US11123456B2
  US publication   US 2021/0123456 A1 -> US20210123456A1
  US application   US 17/123,456      -> US17/123456
  WO publication   WO 2021/123456 A1  -> WO2021123456A1  (also OCR-merged WO2021123456)
  EP publication   EP 3 456 789 A1    -> EP3456789A1
Other authorities fall back to <CC><digits><kind>.

Every parse returns flags: ocr_merged / ocr_noise / needs_review / unknown_kind so
downstream code never silently treats an uncertain number as verified.
"""

from __future__ import annotations

import re
import sys

KINDS = ["grant", "publication", "application", "priority", "wo", "ep", "other"]

# number-like tokens after a country code.  Deliberately permissive: OCR text may
# merge digits and separators; strict validation happens in parse().
TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9])(US|WO|EP|JP|CN|KR|DE|GB|FR|CA|AU|TW|IN|RU|BR|MX|ES|IT|NL|SE|CH|AT|DK|FI|NO|PL|BE)[ \t]*[-/]?[ \t]*"
    r"((?:[A-Z]{1,2}[ \t]*)?\d[0-9OoIlZz \t,/\.\-]*\d(?:[ \t]*[A-Z][ \t]?\d?)?)",
    re.IGNORECASE,
)

KIND_SUFFIX = re.compile(r"(A[0-9]?|B[0-9]?|C[0-9]?|U|S|Y|K)\s*$")


def _strip_bt(s):
    return s.replace("\u00a0", " ").strip()


def parse(raw, strict=False):
    """Parse one raw patent-number string.  Returns a dict (never raises)."""
    out = {"raw": _strip_bt(str(raw)), "valid": False, "country": None, "kind": None,
           "number": None, "canonical": None, "form": None, "flags": [], "notes": []}
    s = re.sub(r"[ \t]+[a-z]$", "", out["raw"]).strip()
    if s != out["raw"]:
        out["raw"] = s
    if not s:
        out["flags"].append("empty")
        return out
    m = TOKEN_RE.search(s)
    if not m:
        out["flags"].append("no_patent_number_pattern")
        return out
    country = m.group(1).upper()
    body = m.group(2).strip()
    # trailing kind code (A1/B2/etc.)
    kind_code = None
    km = KIND_SUFFIX.search(body)
    if km and len(km.group(1)) <= 2:
        cand = km.group(1)
        # Only treat as kind code when it is separated from digits or clearly follows them
        digit_part_check = re.sub(r"[^0-9]", "", body[:km.start()])
        if digit_part_check and len(cand) <= 2 and (cand[0] in "ABU" or cand in ("S", "Y", "K")):
            kind_code = cand
            body = body[:km.start()].strip()
    noise = []
    # OCR letter->digit repairs inside the numeric body
    if re.search(r"[A-Za-z]", body):
        out["flags"].append("ocr_noise")
        noise.append(body)
        body = re.sub(r"[Oo]", "0", body)
        body = re.sub(r"[Il|]", "1", body)
        body = re.sub(r"[Ss]", "5", body)
        body = re.sub(r"[Bb]", "8", body)
        body = re.sub(r"[Zz]", "2", body)
        body = re.sub(r"[A-Za-z]", "", body)
    had_sep = bool(re.search(r"[\s,/.\-]", body))
    digits = re.sub(r"[^0-9]", "", body)
    if not digits:
        out["flags"].append("no_digits")
        return out
    out["country"] = country
    out["number"] = digits
    if country == "US":
        if kind_code and kind_code.upper().startswith("B"):
            if 6 <= len(digits) <= 9:
                kind = "grant"
                canon = f"US{digits}{kind_code.upper()}"
                form = f"US {_fmt_digits(digits)} {kind_code.upper()}"
            else:
                kind = "other"
                canon = f"US{digits}"
                form = f"US {digits}"
        elif kind_code and kind_code.upper().startswith("A"):
            if len(digits) == 11 and digits.startswith("20"):
                kind = "publication"
                canon = f"US{digits}{kind_code.upper()}"
                form = f"US {digits[:4]}/{digits[4:]} {kind_code.upper()}"
            elif len(digits) == 8 and 10 <= int(digits[:2]) <= 99:
                kind = "application"
                canon = f"US{digits[:2]}/{digits[2:]}"
                form = f"US {digits[:2]}/{digits[2:]}"
                out["flags"].append("application_with_publication_kind_code")
                out["notes"].append("kind code looks like a publication kind but the digits fit a US application number")
            else:
                kind = "other"
                canon = f"US{digits}{kind_code.upper()}"
                form = f"US {digits} {kind_code.upper()}"
        elif len(digits) == 11 and digits.startswith("20"):
            kind = "publication"
            canon = f"US{digits}A1"
            form = f"US {digits[:4]}/{digits[4:]} A1"
            out["flags"].append("kind_inferred_A1")
        elif len(digits) == 8 and 10 <= int(digits[:2]) <= 99 and "/" in body:
            kind = "application"
            canon = f"US{digits[:2]}/{digits[2:]}"
            form = f"US {digits[:2]}/{digits[2:]}"
        elif len(digits) == 8 and 10 <= int(digits[:2]) <= 99:
            kind = "grant"
            canon = f"US{digits}"
            form = f"US {_fmt_digits(digits)}"
            out["flags"].append("ambiguous_kind_grant_assumed")
            out["flags"].append("kind_code_missing_grant_assumed")
            out["notes"].append("8-digit US number without a slash or kind code: treated as a grant number (an application series 10-19/xxxxxx would need the slash form)")
        elif 6 <= len(digits) <= 9:
            kind = "grant"
            canon = f"US{digits}"
            form = f"US {_fmt_digits(digits)}"
            out["flags"].append("kind_code_missing_grant_assumed")
        else:
            kind = "other"
            canon = f"US{digits}"
            form = f"US {digits}"
    elif country == "WO":
        if len(digits) == 10 and digits.startswith("20"):
            kind = "wo"
            canon = f"WO{digits}{kind_code.upper() if kind_code else 'A1'}"
            form = f"WO {digits[:4]}/{digits[4:]} {kind_code.upper() if kind_code else 'A1'}"
            if not had_sep:
                out["flags"].append("ocr_merged")
                out["notes"].append("WO number has no separator between year and serial (OCR-merged form retained)")
        else:
            kind = "other"
            canon = f"WO{digits}"
            form = f"WO {digits}"
    elif country == "EP":
        kind = "ep" if 7 <= len(digits) <= 9 else "other"
        canon = f"EP{digits}{kind_code.upper() if kind_code else ''}"
        form = f"EP {digits} {kind_code.upper() if kind_code else ''}".strip()
    else:
        kind = "other"
        canon = f"{country}{digits}{kind_code.upper() if kind_code else ''}"
        form = f"{country} {digits} {kind_code.upper() if kind_code else ''}".strip()
    out.update({"valid": kind != "other" or bool(canon), "kind": kind, "canonical": canon, "form": form})
    if kind == "other":
        out["flags"].append("unknown_kind")
    if strict and out["flags"]:
        out["valid"] = False
    return out


def _fmt_digits(d):
    if len(d) >= 7:
        return f"{d[:-6]},{d[-6:-3]},{d[-3:]}" if len(d) == 8 else f"{d[:-6]},{d[-6:]}"
    if len(d) == 7:
        return f"{d[:-6]},{d[-6:]}"
    return d


def extract(text):
    """Find all patent-number tokens in text; returns list of parse() dicts."""
    out = []
    if not text:
        return out
    for m in TOKEN_RE.finditer(text):
        raw = re.sub(r"[ \t]+[a-z]$", "", text[m.start():m.end()]).strip()
        p = parse(raw)
        if p.get("canonical"):
            p["span"] = [m.start(), m.end()]
            out.append(p)
    return out


def canonical_of(raw):
    """Return a canonical string (or None) for a raw number."""
    p = parse(raw)
    return p.get("canonical")


def base(raw_or_canonical):
    """Canonical form without the trailing kind code (so US 11,123,456 matches US11123456B2)."""
    p = parse(raw_or_canonical)
    c = p.get("canonical") or str(raw_or_canonical)
    if c[:2] in ("US", "EP", "WO", "JP", "CN", "KR", "DE", "GB", "FR"):
        return re.sub(r"(A\d|B\d|C\d|U|S|Y|K)$", "", c)
    return c


def same_number(a, b):
    """True when two numbers refer to the same number irrespective of kind suffix."""
    return bool(base(a) and base(a) == base(b))


def equivalent(a, b):
    """True when two raw numbers normalise to the same canonical form."""
    pa, pb = parse(a), parse(b)
    return bool(pa.get("canonical") and pa.get("canonical") == pb.get("canonical"))


def variants(raw):
    """Alternative spellings / OCR variants for lookup (canonical, number-only, formatted)."""
    p = parse(raw)
    out = []
    for key in ("canonical", "form", "raw"):
        v = p.get(key)
        if v and v not in out:
            out.append(v)
    if p.get("number"):
        v = f"{p.get('country')}{p['number']}"
        if v not in out:
            out.append(v)
    return out


def kind_label(p):
    return {"grant": "US grant (issued patent)", "publication": "US pre-grant publication",
            "application": "US application", "priority": "priority application", "wo": "WO publication",
            "ep": "EP publication", "other": "other/unknown"}.get(p.get("kind") or "other", "unknown")


def main():
    for arg in sys.argv[1:]:
        p = parse(arg)
        print(f"{arg!r:40} -> {p.get('canonical')}  kind={p.get('kind')}  flags={p.get('flags')}")
        if p.get("notes"):
            print("    notes:", "; ".join(p["notes"]))


if __name__ == "__main__":
    main()
