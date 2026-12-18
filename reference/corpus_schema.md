# Corpus schema, field aliases, anchors and OCR boundaries

## Documents (`work/corpus.json` → `documents[]`)

```json
{
  "doc_id": "US11123456B2",              // canonical number, #2 suffix for a second source, DOC-<stem> for papers
  "type": "patent_record | patent_facsimile | scientific_paper | other",
  "title": "…",
  "source_file": "patent_records.json",  // or US11123456B2.pdf / paper.txt
  "source_type": "supplied_record | official_facsimile | official_register | scientific_paper | other",
  "license": "CC-BY-4.0 …" | null,
  "fields": { … record fields by canonical alias … },
  "numbers": {
    "by_field": {"grant_number": ["US11123456B2"], "publication_number": ["US20210123456A1"], …},
    "all": ["…"], "raws": [{"raw","canonical","kind","flags","field","anchor"}],
    "mentions": [{"raw","canonical","kind","flags","anchor"}]
  },
  "family_links": [{"to_raw","to","relation","anchor"}],
  "cited_links": [ … prior-art / cited references … ],
  "legal_status": {"status","value","official","as_of","source_type","anchor","reason"},
  "claims": {"available": true, "version": "…", "section_anchor": "…",
             "items": [{"number": 1, "text": "…", "anchor": "…"}],
             "flags": ["ocr_boundary_merged_number", …]},
  "text_blocks": [{"anchor": "US11123456B2.pdf#p1#b0", "page": 1, "text": "…"}],
  "extraction": {"method": "pdftotext -layout | pypdf | PyMuPDF | pdfplumber | builtin-simple-pdf | external_text_file | record_fields",
                 "flags": ["needs_ocr", "no_pdf_text_route_succeeded", "text_layer_empty_or_tiny", "duplicate_doc_id_renamed", …],
                 "needs_ocr": false, "chars": 1234},
  "origin_anchor": "patent_records.json#row0"
}
```

## Record field aliases (applied case-insensitively)

| canonical | accepted keys |
|---|---|
| title | title, invention_title, patent_title, name |
| assignee | assignee, applicant, assignee_name, owner, patentee, applicant_name |
| inventors | inventors, inventor, authors, author |
| priority_date | priority_date, priority, earliest_priority_date, priority_filing_date |
| filing_date | filing_date, application_date, filed, date_filed |
| publication_date | publication_date, pub_date, published, date_published |
| grant_date | grant_date, issue_date, issued_date, date_of_patent, grant |
| ipc / cpc | ipc, ipc_codes, ipc_class, international_classification, classification / cpc, cpc_codes, cpc_class |
| abstract | abstract, summary |
| claims | claims, claim_text, claim (string with "1. … 2. …" or a list) |
| description | description, specification, body, detailed_description |
| publication_number | publication_number, publication_no, pub_no, publication, pub_number |
| application_number | application_number, application_no, app_no, application, app_number |
| grant_number | grant_number, patent_number, grant_no, patent_no, grant, patent |
| priority_number | priority_number, priority_application, priority_numbers, priority_application_number |
| family | family, family_members, family_links, family_ids, related_patents, family_member |
| legal_status | legal_status, legal_status_value, status, status_value (string or `{value,date/as_of,source_type}`) |
| legal_status_source | legal_status_source, status_source, legal_status_provenance |
| license | license, licence, terms, data_license, license_terms |
| source_type | source_type, provenance, source_kind, record_source |
| cited | cited_patents, references, prior_art, citations, cited |
| doi / journal / year | doi / journal, venue, conference / year, publication_year, date |

A record-file-level `license` / `source_type` (top-level JSON key, or `file_metadata`/`sources`/
`documents` in case.json) is propagated to every record in that file.

Multiple values: JSON lists, or strings separated by `;`/newlines. Strings are tokenised for patent
numbers with `patent_numbers.extract` (commas inside a US grant number do not split it).

## Anchors

- record: `patent_records.json#row0` — the single text block holds `key: value` lines of that row.
- PDF/text: `<file>#p<page>#b<block>` — pages split by form feed or `--- page N ---`; blocks by blank
  lines; page numbers start at 1.
- Claim items reuse the block anchor that contains them; claim text is a verbatim substring of that
  block (whitespace-normalised comparison).
- `_anchor_resolve` in `assemble_findings.py` resolves anchors for the validator.

## PDF text extraction and OCR boundaries

Routes tried in order: `pdftotext -layout` → `pypdf`/`PyPDF2` → `PyMuPDF` (`fitz`) → `pdfplumber` →
builtin simple extractor (uncompressed or FlateDecode streams, `(…) Tj`, `[…] TJ`, `<hex>` strings).
If a file `work/extracted/<pdf filename>.txt` exists it is used first (runtime PDF-text / OCR tool
output; `--- page N ---` markers optional) and the method is recorded as `external_text_file`.

Flags:

- `no_pdf_text_route_succeeded`, `text_layer_empty_or_tiny`, `needs_ocr` — no usable text; numbers and
  claims stay unavailable; the document is still listed (title/type from filename only) and risk
  entry `no_text_layer` is added.
- `ocr_boundary_merged_number` — claim numbers were merged in OCR text and segmented heuristically.
- `claims_section_inferred` — heading found via a bare "Claims" line, not "What is claimed is".
- `claims_section_heading_not_found` — claims text taken from the whole provided claims string.
- `claims_not_segmented`, `claims_empty` — no claim items.
- `ocr_noise` / `ocr_merged` on number mentions — see `number_formats.md`.
- `duplicate_doc_id_renamed` — two sources describe the same patent; both kept, id suffixed `#2`.

## Findings (`work/findings.json`)

`case_id`, `summary` (counts), `queries`, `query_order`, `candidate_rows`, `patents` (dossier per
patent: `numbers`, `fields` with `status` `source_located`/`not_available`, `flags`,
`evidence_strength`), `family_map`, `legal_status`, `claim_versions`, `claim_versions_by_number`,
`source_log`, `risk_register`, `limitations`, `corpus` (documents summary incl. legal status),
`query_date`, `scope`.
