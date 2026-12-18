# Patent & technical literature search report — case `SYN-PAT-01`

- **Queries:** 8 · **Documents in corpus:** 12 (patent_facsimile=3, patent_record=7, scientific_paper=2) · **Patents:** 10 · **Candidate rows:** 22
- **Query date:** not_recorded (corpus as provided)
- **Scope:** Search runs over the finite corpus extracted from the provided /input files only. No live patent database or web search was performed; observed family links are not exhaustive; legal status is reported only from official-register data present in the corpus.

> This is a retrieval and verification record over a **finite provided corpus**, not a legal opinion. Family links are observed links only (not exhaustive), claim scope across family members was not assessed, and legal status is reported only if official-register data was present.

## 1. Queries and result summary

| query | type | input | considered | candidates | top result | no-hit |
|---|---|---|---:|---:|---|---|
| Q1 | number | US 2021/0123456 A1 | 12 | 3 | US11123456B2#2 | no |
| Q2 | number | US 16/123,456 | 12 | 3 | US11123456B2 | no |
| Q3 | number | US 11,123,456 B2 | 12 | 5 | US11123456B2 | no |
| Q4 | number | WO2021123456A1 | 12 | 2 | WO2021123456A1 | no |
| Q5 | number | US 2021/0888888 A1 | 12 | 1 | US20210888888A1 | no |
| Q6 | topic | solid electrolyte, lithium | 5 | 5 | US11123456B2#2 | no |
| Q7 | topic | cathode active material, nickel | 12 | 3 | WO2021123456A1#2 | no |
| Q8 | topic | perovskite, solar cell | 12 | 0 | - | yes |

## 2. Corpus and extraction

| doc | type | title | source | source type | numbers | blocks | claims | legal status | extraction |
|---|---|---|---|---|---|---:|---:|---|---|
| US11123456B2 | patent_facsimile | Solid electrolyte composition for lithium sec... | US11123456B2.pdf | official_facsimile | US11123456B2 | 1 | 3 | unknown | builtin-simple-pdf |
| US20210099999A1 | patent_facsimile | US20210099999A1.pdf | US20210099999A1.pdf | official_facsimile | US20210099999A1 | 0 | 0 | unknown | none flags: no_pdf_text_route_succeeded, text_layer_empty_or_tiny, needs_ocr |
| WO2021123456A1 | patent_facsimile | Composite cathode active material for lithium... | WO2021123456A1.pdf | official_facsimile | WO2021123456A1 | 1 | 2 | unknown | builtin-simple-pdf |
| US10987654B1 | patent_record | Lithium metal anode protection layer (second... | legal_notes.json | supplied_record | US10987654B1 | 1 | 0 | supplied_unverified | record_fields |
| DOC-paper_cathode | scientific_paper | Nickel-rich layered cathodes for lithium batt... | paper_cathode.txt | scientific_paper | - | 2 | 0 | unknown | text_file (utf-8-sig) |
| DOC-paper_review | scientific_paper | Solid-state electrolytes for lithium batterie... | paper_review.txt | scientific_paper | US11123456B2 | 3 | 0 | unknown | text_file (utf-8-sig) |
| US11123456B2#2 | patent_record | Solid electrolyte composition for lithium sec... | patent_records.json | supplied_record | US11123456B2, US16/123456, US20210123456A1 | 1 | 3 | unknown | record_fields flags: duplicate_doc_id_renamed |
| US20210123456A1 | patent_record | Solid electrolyte composition for lithium sec... | patent_records.json | supplied_record | US16/123456, US20210123456A1 | 1 | 2 | unknown | record_fields |
| EP3456789A1 | patent_record | Solid electrolyte composition for lithium sec... | patent_records.json | supplied_record | EP201912345, EP3456789A1 | 1 | 2 | unknown | record_fields |
| WO2021123456A1#2 | patent_record | Composite cathode active material for lithium... | patent_records.json | supplied_record | WO2020123456A1, WO2021123456A1 | 1 | 2 | unknown | record_fields flags: duplicate_doc_id_renamed |
| US20210888888A1 | patent_record | Solid electrolyte membrane and method of manu... | patent_records.json | supplied_record | US17/555000, US20210888888A1 | 1 | 2 | supplied_unverified | record_fields |
| US10987654B1#2 | patent_record | Lithium metal anode protection layer | patent_records.json | supplied_record | US10987654B1, US15/987654 | 1 | 2 | supplied_unverified | record_fields flags: duplicate_doc_id_renamed |

Extraction routes: pdftotext / pypdf / PyMuPDF / pdfplumber when available, otherwise the builtin simple-PDF extractor or a runtime PDF/OCR text dump in `work/extracted/<pdf>.txt`. PDFs without a usable text layer are flagged `needs_ocr` / `text_layer=none`; no text is invented for them.

## 3. Query results

### Q1 — number query

- Input: `US 2021/0123456 A1` → canonical **US20210123456A1** (US pre-grant publication, kind `publication`); parse flags: none
- Variants tried: `US20210123456A1`, `US 2021/0123456 A1`, `US20210123456`

| doc | title | matched field | matched number | kind confusion | anchor | snippet |
|---|---|---|---|---|---|---|
| US11123456B2#2 | Solid electrolyte composition for lit... | publication_number | US20210123456A1 | no | patent_records.json#row0 | : ["H01M10/0562", "H01M4/62"] family: ["US 2021/0123456 A1", "EP 3 456 789 A1"] numbers: US 2021/0123456 A1 -> US2021... |
| US20210123456A1 | Solid electrolyte composition for lit... | publication_number | US20210123456A1 | no | patent_records.json#row1 | ] family: ["US 11,123,456 B2"] numbers: US 2021/0123456 A1 -> US20210123456A1; US 16/123,456 -> US16/123456 |
| EP3456789A1 | Solid electrolyte composition for lit... | family_link | US20210123456A1 | no | patent_records.json#row2 | ition."] ipc: ["H01M10/0562"] family: ["US 2021/0123456 A1"] numbers: EP 3 456 789 A1 -> EP3456789A1; EP 20191234.5 -... |

### Q2 — number query

- Input: `US 16/123,456` → canonical **US16/123456** (US application, kind `application`); parse flags: none
- Variants tried: `US16/123456`, `US 16/123456`, `US 16/123,456`, `US16123456`

| doc | title | matched field | matched number | kind confusion | anchor | snippet |
|---|---|---|---|---|---|---|
| US11123456B2 | Solid electrolyte composition for lit... | family_link | US16/123456 | no | patent_records.json#row1 |  |
| US11123456B2#2 | Solid electrolyte composition for lit... | application_number | US16/123456 | no | patent_records.json#row0 | US 2021/0123456 A1 -> US20210123456A1; US 16/123,456 -> US16/123456; US 11,123,456 B2 -> US11123456B2 |
| US20210123456A1 | Solid electrolyte composition for lit... | application_number | US16/123456 | no | patent_records.json#row1 | US 2021/0123456 A1 -> US20210123456A1; US 16/123,456 -> US16/123456 |

### Q3 — number query

- Input: `US 11,123,456 B2` → canonical **US11123456B2** (US grant (issued patent), kind `grant`); parse flags: none
- Variants tried: `US11123456B2`, `US 11,123,456 B2`, `US11123456`

| doc | title | matched field | matched number | kind confusion | anchor | snippet |
|---|---|---|---|---|---|---|
| US11123456B2 | Solid electrolyte composition for lit... | grant_number | US11123456B2 | no | US11123456B2.pdf#p1 |  |
| DOC-paper_review | Solid-state electrolytes for lithium... | text_mention | US11123456B2 | no | paper_review.txt#p1#b1 | ns with polymer membranes and discusses US 11,123,456 B2 as an example. |
| US11123456B2#2 | Solid electrolyte composition for lit... | grant_number | US11123456B2 | no | patent_records.json#row0 | 123456A1; US 16/123,456 -> US16/123456; US 11,123,456 B2 -> US11123456B2 |
| US20210123456A1 | Solid electrolyte composition for lit... | family_link | US11123456B2 | no | patent_records.json#row1 | aim 1."] ipc: ["H01M10/0562"] family: ["US 11,123,456 B2"] numbers: US 2021/0123456 A1 -> US20210123456A1; US 16/123,... |
| EP3456789A1 | Solid electrolyte composition for lit... | family_link | US11123456B2 | no | patent_records.json#row0 |  |

### Q4 — number query

- Input: `WO2021123456A1` → canonical **WO2021123456A1** (WO publication, kind `wo`); parse flags: ['ocr_merged']
- Variants tried: `WO2021123456A1`, `WO 2021/123456 A1`, `WO2021123456`

| doc | title | matched field | matched number | kind confusion | anchor | snippet |
|---|---|---|---|---|---|---|
| WO2021123456A1 | Composite cathode active material for... | publication_number | WO2021123456A1 | YES | WO2021123456A1.pdf#p1 |  |
| WO2021123456A1#2 | Composite cathode active material for... | publication_number | WO2021123456A1 | YES | patent_records.json#row3 | 01M4/62"] numbers: WO 2021/123456 A1 -> WO2021123456A1; WO 2020/123456 -> WO2020123456A1 |
- ⚠ kind confusion on WO2021123456A1: query looks like a WO publication but was found in the 'publication_number' field of this document (publication); publication / application / grant numbers are different identifiers
- ⚠ kind confusion on WO2021123456A1#2: query looks like a WO publication but was found in the 'publication_number' field of this document (publication); publication / application / grant numbers are different identifiers

### Q5 — number query

- Input: `US 2021/0888888 A1` → canonical **US20210888888A1** (US pre-grant publication, kind `publication`); parse flags: none
- Variants tried: `US20210888888A1`, `US 2021/0888888 A1`, `US20210888888`

| doc | title | matched field | matched number | kind confusion | anchor | snippet |
|---|---|---|---|---|---|---|
| US20210888888A1 | Solid electrolyte membrane and method... | grant_number | US20210888888A1 | YES | patent_records.json#row4 | numbers: US 17/555,000 -> US17/555000; US 2021/0888888 A1 -> US20210888888A1 |
- ⚠ kind confusion on US20210888888A1: query looks like a US pre-grant publication but was found in the 'grant_number' field of this document (grant); publication / application / grant numbers are different identifiers

### Q6 — topic query

- Terms: `solid electrolyte`, `lithium`; synonyms: {'solid electrolyte': ['solid-state electrolyte']}
- IPC/CPC filter: ['H01M10']
- Documents considered: 5; candidates: 5 (excluded by screening: 0)

| rank | doc | type | score | coverage | evidence (term@field) | anchors | excluded | snippet |
|---:|---|---|---:|---:|---|---|---|---|
| 1 | US11123456B2#2 | patent_record | 7.2 | 1.0 | solid electrolyte@title; lithium@title | patent_records.json#row0 | no | Solid electrolyte composition for lithium secondary battery |
| 2 | US20210123456A1 | patent_record | 7.2 | 1.0 | solid electrolyte@title; lithium@title | patent_records.json#row1 | no | Solid electrolyte composition for lithium secondary battery |
| 3 | EP3456789A1 | patent_record | 7.0 | 1.0 | solid electrolyte@title; lithium@title | patent_records.json#row2 | no | Solid electrolyte composition for lithium secondary battery |
| 4 | US11123456B2 | patent_facsimile | 6.8 | 1.0 | solid electrolyte@title; lithium@title | US11123456B2.pdf#p1#b0 | no | Solid electrolyte composition for lithium secondary battery |
| 5 | US10987654B1#2 | patent_record | 2.88 | 0.5 | lithium@title | patent_records.json#row5 | no | Lithium metal anode protection layer |

Filtered out before scoring:
- US20210099999A1: no IPC/CPC code starting with ['H01M10'] (codes seen: [])
- WO2021123456A1: no IPC/CPC code starting with ['H01M10'] (codes seen: ['H01M4/525'])
- US10987654B1: no IPC/CPC code starting with ['H01M10'] (codes seen: [])
- WO2021123456A1#2: no IPC/CPC code starting with ['H01M10'] (codes seen: ['H01M4/525', 'H01M4/62'])
- US20210888888A1: no IPC/CPC code starting with ['H01M10'] (codes seen: ['H01M50/403'])

### Q7 — topic query

- Terms: `cathode active material`, `nickel`
- Documents considered: 12; candidates: 3 (excluded by screening: 0)

| rank | doc | type | score | coverage | evidence (term@field) | anchors | excluded | snippet |
|---:|---|---|---:|---:|---|---|---|---|
| 1 | WO2021123456A1#2 | patent_record | 6.0 | 1.0 | cathode active material@title; nickel@abstract | patent_records.json#row3 | no | Composite cathode active material for lithium batteries |
| 2 | WO2021123456A1 | patent_facsimile | 5.6 | 1.0 | cathode active material@title; nickel@claims | WO2021123456A1.pdf#p1#b0 | no | Composite cathode active material for lithium batteries |
| 3 | DOC-paper_cathode | scientific_paper | 4.2 | 1.0 | cathode active material@description; nickel@title | paper_cathode.txt#p1#b0 | no | Nickel-rich layered cathodes for lithium batteries Abstract: Nickel-rich cathode active materials increase energy density. |

### Q8 — topic query

- Terms: `perovskite`, `solar cell`
- Documents considered: 12; candidates: 0 (excluded by screening: 0)
- **No hit.** no document in the provided corpus matched any query term under the scope/filters (corpus is finite; absence is not exhaustive)

## 4. Patent dossiers

### US11123456B2 — Solid electrolyte composition for lithium secondary battery

- Type: patent_facsimile · source: `US11123456B2.pdf` (official_facsimile) · licence: not specified · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 11,123,456 B2 | US11123456B2 | grant | - | - | - |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Solid electrolyte composition for lithium secondary battery" | source_located | official_facsimile | US11123456B2.pdf#p1 |
| Assignee / applicant | "Apex Energy Labs" | source_located | official_facsimile | US11123456B2.pdf#p1 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Filing / application date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M10/0562"] | source_located | official_facsimile | US11123456B2.pdf#p1 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | not present in the provided corpus; verify at the official register | not_available | - | - |
| Claims (record text) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | ["US11123456B2"] | source_located | official_facsimile | US11123456B2.pdf#p1 |
| Publication number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Application number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 2 link(s)
- → US16/123456 (reverse_of_observed_link) at patent_records.json#row1; in corpus: ['US11123456B2#2', 'US20210123456A1']
- → EP201912345 (reverse_of_observed_link) at patent_records.json#row0; in corpus: ['EP3456789A1']
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `US11123456B2_claims_v1` from `US11123456B2.pdf` (official_facsimile), section anchor US11123456B2.pdf#p1#b0, 3 claim(s), flags: none
  - claim 1 [US11123456B2.pdf#p1#b0]: A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.
  - claim 2 [US11123456B2.pdf#p1#b0]: The composition of claim 1 wherein the oxide is Li7La3Zr2O12.
  - claim 3 [US11123456B2.pdf#p1#b0]: A battery comprising the composition of claim 1.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `legal_status_unknown`, `missing_field:inventors`, `missing_field:priority_date`, `missing_field:filing_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:abstract`, `missing_field:claims`, `missing_field:family`, `missing_field:publication_number`, `missing_field:application_number`, `missing_field:priority_number`

### US20210099999A1 — US20210099999A1.pdf

- Type: patent_facsimile · source: `US20210099999A1.pdf` (official_facsimile) · licence: not specified · evidence strength: **low**

Number forms (normalised from the provided corpus):

- (no number parsed from the provided corpus)

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "US20210099999A1.pdf" | source_located | official_facsimile | US20210099999A1.pdf#p1 |
| Assignee / applicant | not present in the provided corpus; verify at the official register | not_available | - | - |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Filing / application date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | not present in the provided corpus; verify at the official register | not_available | - | - |
| Claims (record text) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication number | ["US20210099999A1"] | source_located | official_facsimile | US20210099999A1.pdf#p1 |
| Application number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: not available
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. No claim text was available in the provided corpus for this document.

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `no_pdf_text_route_succeeded`, `text_layer_empty_or_tiny`, `needs_ocr`, `claims_not_available`, `legal_status_unknown`, `missing_field:assignee`, `missing_field:inventors`, `missing_field:priority_date`, `missing_field:filing_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:ipc`, `missing_field:cpc`, `missing_field:abstract`, `missing_field:claims`, `missing_field:family`, `missing_field:grant_number`, `missing_field:application_number`, `missing_field:priority_number`

### WO2021123456A1 — Composite cathode active material for lithium batteries

- Type: patent_facsimile · source: `WO2021123456A1.pdf` (official_facsimile) · licence: not specified · evidence strength: **medium**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| WO 2021123456 A1 | WO2021123456A1 | wo | ocr_merged | - | - |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Composite cathode active material for lithium batteries" | source_located | official_facsimile | WO2021123456A1.pdf#p1 |
| Assignee / applicant | not present in the provided corpus; verify at the official register | not_available | - | - |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Filing / application date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M4/525"] | source_located | official_facsimile | WO2021123456A1.pdf#p1 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | not present in the provided corpus; verify at the official register | not_available | - | - |
| Claims (record text) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication number | ["WO2021123456A1"] | source_located | official_facsimile | WO2021123456A1.pdf#p1 |
| Application number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `WO2021123456A1_claims_v1` from `WO2021123456A1.pdf` (official_facsimile), section anchor WO2021123456A1.pdf#p1#b0, 2 claim(s), flags: ['ocr_boundary_merged_number']
  - claim 1 [WO2021123456A1.pdf#p1#b0]: A composite cathode active material comprising a nickel-rich layered oxide.
  - claim 2 [WO2021123456A1.pdf#p1#b0]: The cathode of claim 1 wherein the nickel content is at least 80 mol%.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `ocr_boundary_merged_number`, `legal_status_unknown`, `missing_field:assignee`, `missing_field:inventors`, `missing_field:priority_date`, `missing_field:filing_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:abstract`, `missing_field:claims`, `missing_field:family`, `missing_field:grant_number`, `missing_field:application_number`, `missing_field:priority_number`

### US10987654B1 — Lithium metal anode protection layer (second source)

- Type: patent_record · source: `legal_notes.json` (supplied_record) · licence: not specified · evidence strength: **medium**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 10,987,654 B1 | US10987654B1 | grant | - | grant_number | legal_notes.json#row0 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Lithium metal anode protection layer (second source)" | source_located | supplied_record | legal_notes.json#row0 |
| Assignee / applicant | not present in the provided corpus; verify at the official register | not_available | - | - |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Filing / application date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "Supplied legal-status note that disagrees with the first record." | source_located | supplied_record | legal_notes.json#row0 |
| Claims (record text) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | ["US10987654B1"] | source_located | supplied_record | legal_notes.json#row0 |
| Publication number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Application number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: not available
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. No claim text was available in the provided corpus for this document.

Legal status: **supplied_unverified** (value: Expired, as of: 2023-06-30) — legal status comes from a supplied (non-official) record; verify at the official register before relying on it

Flags: `legal_status_supplied_unverified`, `missing_field:assignee`, `missing_field:inventors`, `missing_field:priority_date`, `missing_field:filing_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:ipc`, `missing_field:cpc`, `missing_field:claims`, `missing_field:family`, `missing_field:publication_number`, `missing_field:application_number`, `missing_field:priority_number`

### US11123456B2#2 — Solid electrolyte composition for lithium secondary battery

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 2021/0123456 A1 | US20210123456A1 | publication | - | publication_number | patent_records.json#row0 |
| US 16/123,456 | US16/123456 | application | - | application_number | patent_records.json#row0 |
| US 11,123,456 B2 | US11123456B2 | grant | - | grant_number | patent_records.json#row0 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Solid electrolyte composition for lithium secondary battery" | source_located | supplied_record | patent_records.json#row0 |
| Assignee / applicant | "Apex Energy Labs" | source_located | supplied_record | patent_records.json#row0 |
| Inventors | ["A. Rivera", "M. Chen"] | source_located | supplied_record | patent_records.json#row0 |
| Priority date | "2019-03-15" | source_located | supplied_record | patent_records.json#row0 |
| Filing / application date | "2020-03-13" | source_located | supplied_record | patent_records.json#row0 |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | "2023-05-02" | source_located | supplied_record | patent_records.json#row0 |
| IPC codes | ["H01M10/0562", "H01M4/62"] | source_located | supplied_record | patent_records.json#row0 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "A solid electrolyte composition for lithium batteries with improved ionic conductivity." | source_located | supplied_record | patent_records.json#row0 |
| Claims (record text) | ["A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.", "The composition of claim 1 wherein the oxide is Li7La3Zr2O1... | source_located | supplied_record | patent_records.json#row0 |
| Family members (supplied) | ["US 2021/0123456 A1", "EP 3 456 789 A1"] | source_located | supplied_record | patent_records.json#row0 |
| Grant / patent number | ["US11123456B2"] | source_located | supplied_record | patent_records.json#row0 |
| Publication number | ["US20210123456A1"] | source_located | supplied_record | patent_records.json#row0 |
| Application number | ["US16/123456"] | source_located | supplied_record | patent_records.json#row0 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 4 link(s)
- → US20210123456A1 (family_or_related) at patent_records.json#row0; in corpus: ['US11123456B2#2', 'US20210123456A1']
- → EP3456789A1 (family_or_related) at patent_records.json#row0; in corpus: ['EP3456789A1']
- → US16/123456 (reverse_of_observed_link) at patent_records.json#row1; in corpus: ['US11123456B2#2', 'US20210123456A1']
- → EP201912345 (reverse_of_observed_link) at patent_records.json#row2; in corpus: ['EP3456789A1']
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row0, 3 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row0]: A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.
  - claim 2 [patent_records.json#row0]: The composition of claim 1 wherein the oxide is Li7La3Zr2O12.
  - claim 3 [patent_records.json#row0]: A battery comprising the composition of claim 1.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `duplicate_doc_id_renamed`, `claims_section_heading_not_found`, `legal_status_unknown`, `missing_field:publication_date`, `missing_field:cpc`, `missing_field:priority_number`

### US20210123456A1 — Solid electrolyte composition for lithium secondary battery

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 2021/0123456 A1 | US20210123456A1 | publication | - | publication_number | patent_records.json#row1 |
| US 16/123,456 | US16/123456 | application | - | application_number | patent_records.json#row1 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Solid electrolyte composition for lithium secondary battery" | source_located | supplied_record | patent_records.json#row1 |
| Assignee / applicant | "Apex Energy Labs" | source_located | supplied_record | patent_records.json#row1 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | "2019-03-15" | source_located | supplied_record | patent_records.json#row1 |
| Filing / application date | "2020-03-13" | source_located | supplied_record | patent_records.json#row1 |
| Publication date | "2021-04-29" | source_located | supplied_record | patent_records.json#row1 |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M10/0562"] | source_located | supplied_record | patent_records.json#row1 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "A solid electrolyte composition for lithium secondary battery applications." | source_located | supplied_record | patent_records.json#row1 |
| Claims (record text) | ["A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.", "A battery comprising the composition of claim 1."] | source_located | supplied_record | patent_records.json#row1 |
| Family members (supplied) | ["US 11,123,456 B2"] | source_located | supplied_record | patent_records.json#row1 |
| Grant / patent number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication number | ["US20210123456A1"] | source_located | supplied_record | patent_records.json#row1 |
| Application number | ["US16/123456"] | source_located | supplied_record | patent_records.json#row1 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 3 link(s)
- → US11123456B2 (family_or_related) at patent_records.json#row1; in corpus: ['US11123456B2', 'DOC-paper_review', 'US11123456B2#2']
- → US11123456B2 (reverse_of_observed_link) at patent_records.json#row0; in corpus: ['US11123456B2', 'DOC-paper_review', 'US11123456B2#2']
- → EP201912345 (reverse_of_observed_link) at patent_records.json#row2; in corpus: ['EP3456789A1']
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row1, 2 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row1]: A solid electrolyte composition comprising a lithium salt and a garnet-type oxide.
  - claim 2 [patent_records.json#row1]: A battery comprising the composition of claim 1.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `claims_section_heading_not_found`, `legal_status_unknown`, `missing_field:inventors`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:grant_number`, `missing_field:priority_number`

### EP3456789A1 — Solid electrolyte composition for lithium secondary battery

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| EP 3 456 789 A1 | EP3456789A1 | ep | - | publication_number | patent_records.json#row2 |
| EP 20191234.5 | EP201912345 | ep | - | application_number | patent_records.json#row2 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Solid electrolyte composition for lithium secondary battery" | source_located | supplied_record | patent_records.json#row2 |
| Assignee / applicant | "Apex Energy Labs" | source_located | supplied_record | patent_records.json#row2 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | "2019-03-15" | source_located | supplied_record | patent_records.json#row2 |
| Filing / application date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M10/0562"] | source_located | supplied_record | patent_records.json#row2 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "Solid electrolyte composition for lithium battery cells." | source_located | supplied_record | patent_records.json#row2 |
| Claims (record text) | ["A solid electrolyte composition comprising a garnet-type oxide.", "A battery cell comprising the solid electrolyte composition."] | source_located | supplied_record | patent_records.json#row2 |
| Family members (supplied) | ["US 2021/0123456 A1"] | source_located | supplied_record | patent_records.json#row2 |
| Grant / patent number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication number | ["EP3456789A1"] | source_located | supplied_record | patent_records.json#row2 |
| Application number | ["EP201912345"] | source_located | supplied_record | patent_records.json#row2 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 2 link(s)
- → US20210123456A1 (family_or_related) at patent_records.json#row2; in corpus: ['US11123456B2#2', 'US20210123456A1']
- → US11123456B2 (reverse_of_observed_link) at patent_records.json#row0; in corpus: ['US11123456B2', 'DOC-paper_review', 'US11123456B2#2']
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row2, 2 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row2]: A solid electrolyte composition comprising a garnet-type oxide.
  - claim 2 [patent_records.json#row2]: A battery cell comprising the solid electrolyte composition.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `claims_section_heading_not_found`, `legal_status_unknown`, `missing_field:inventors`, `missing_field:filing_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:grant_number`, `missing_field:priority_number`

### WO2021123456A1#2 — Composite cathode active material for lithium batteries

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| WO 2021/123456 A1 | WO2021123456A1 | wo | - | publication_number | patent_records.json#row3 |
| WO 2020/123456 | WO2020123456A1 | wo | - | application_number | patent_records.json#row3 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Composite cathode active material for lithium batteries" | source_located | supplied_record | patent_records.json#row3 |
| Assignee / applicant | "Northwind Battery" | source_located | supplied_record | patent_records.json#row3 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | "2019-12-10" | source_located | supplied_record | patent_records.json#row3 |
| Filing / application date | "2020-12-09" | source_located | supplied_record | patent_records.json#row3 |
| Publication date | "2021-06-24" | source_located | supplied_record | patent_records.json#row3 |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M4/525", "H01M4/62"] | source_located | supplied_record | patent_records.json#row3 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "A nickel-rich composite cathode active material for lithium batteries." | source_located | supplied_record | patent_records.json#row3 |
| Claims (record text) | ["A composite cathode active material comprising a nickel-rich layered oxide.", "The cathode of claim 1 wherein the nickel content is at least 80 m... | source_located | supplied_record | patent_records.json#row3 |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Publication number | ["WO2021123456A1"] | source_located | supplied_record | patent_records.json#row3 |
| Application number | ["WO2020123456A1"] | source_located | supplied_record | patent_records.json#row3 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row3, 2 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row3]: A composite cathode active material comprising a nickel-rich layered oxide.
  - claim 2 [patent_records.json#row3]: The cathode of claim 1 wherein the nickel content is at least 80 mol%.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **unknown** — no legal status data in the provided corpus; current official legal status not verified

Flags: `duplicate_doc_id_renamed`, `claims_section_heading_not_found`, `legal_status_unknown`, `missing_field:inventors`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:family`, `missing_field:grant_number`, `missing_field:priority_number`

### US20210888888A1 — Solid electrolyte membrane and method of manufacture

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 17/555,000 | US17/555000 | application | - | application_number | patent_records.json#row4 |
| US 2021/0888888 A1 | US20210888888A1 | publication | - | grant_number | patent_records.json#row4 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Solid electrolyte membrane and method of manufacture" | source_located | supplied_record | patent_records.json#row4 |
| Assignee / applicant | "Northwind Battery" | source_located | supplied_record | patent_records.json#row4 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Filing / application date | "2021-12-01" | source_located | supplied_record | patent_records.json#row4 |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | not present in the provided corpus; verify at the official register | not_available | - | - |
| IPC codes | ["H01M50/403"] | source_located | supplied_record | patent_records.json#row4 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "A solid electrolyte membrane for lithium batteries and a method of manufacture." | source_located | supplied_record | patent_records.json#row4 |
| Claims (record text) | ["A solid electrolyte membrane comprising a polymer matrix.", "The membrane of claim 1 having a thickness below 30 micrometers."] | source_located | supplied_record | patent_records.json#row4 |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | ["US20210888888A1"] | source_located | supplied_record | patent_records.json#row4 |
| Publication number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Application number | ["US17/555000"] | source_located | supplied_record | patent_records.json#row4 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row4, 2 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row4]: A solid electrolyte membrane comprising a polymer matrix.
  - claim 2 [patent_records.json#row4]: The membrane of claim 1 having a thickness below 30 micrometers.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **supplied_unverified** (value: Pending, as of: 2024-01-15) — legal status comes from a supplied (non-official) record; verify at the official register before relying on it

Flags: `claims_section_heading_not_found`, `legal_status_supplied_unverified`, `missing_field:inventors`, `missing_field:priority_date`, `missing_field:publication_date`, `missing_field:grant_date`, `missing_field:cpc`, `missing_field:family`, `missing_field:publication_number`, `missing_field:priority_number`

### US10987654B1#2 — Lithium metal anode protection layer

- Type: patent_record · source: `patent_records.json` (supplied_record) · licence: CC-BY-4.0 (synthetic demo data) · evidence strength: **high**

Number forms (normalised from the provided corpus):

| raw | canonical | kind | flags | field | anchor |
|---|---|---|---|---|---|
| US 15/987,654 | US15/987654 | application | - | application_number | patent_records.json#row5 |
| US 10,987,654 B1 | US10987654B1 | grant | - | grant_number | patent_records.json#row5 |

Fields:

| field | value | status | source type | anchor |
|---|---|---|---|---|
| Title | "Lithium metal anode protection layer" | source_located | supplied_record | patent_records.json#row5 |
| Assignee / applicant | "Northwind Battery" | source_located | supplied_record | patent_records.json#row5 |
| Inventors | not present in the provided corpus; verify at the official register | not_available | - | - |
| Priority date | "2018-02-20" | source_located | supplied_record | patent_records.json#row5 |
| Filing / application date | "2019-02-19" | source_located | supplied_record | patent_records.json#row5 |
| Publication date | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / issue date | "2021-03-02" | source_located | supplied_record | patent_records.json#row5 |
| IPC codes | ["H01M4/134", "H01M10/0525"] | source_located | supplied_record | patent_records.json#row5 |
| CPC codes | not present in the provided corpus; verify at the official register | not_available | - | - |
| Abstract | "A protection layer for lithium metal anodes in rechargeable batteries." | source_located | supplied_record | patent_records.json#row5 |
| Claims (record text) | ["A lithium metal anode comprising a protection layer.", "The anode of claim 1 wherein the protection layer comprises a fluoride."] | source_located | supplied_record | patent_records.json#row5 |
| Family members (supplied) | not present in the provided corpus; verify at the official register | not_available | - | - |
| Grant / patent number | ["US10987654B1"] | source_located | supplied_record | patent_records.json#row5 |
| Publication number | number not present in the provided corpus; verify at the official register | not_available | - | - |
| Application number | ["US15/987654"] | source_located | supplied_record | patent_records.json#row5 |
| Priority number | number not present in the provided corpus; verify at the official register | not_available | - | - |

Family (observed links only; not exhaustive): 0 link(s)
- Coverage: observed links and shared numbers in the provided corpus only; not exhaustive; simple vs extended family: not_determined_from_provided_corpus; claim scope equality: not_asserted

Claim versions: available
- version `record_claims` from `patent_records.json` (supplied_record), section anchor patent_records.json#row5, 2 claim(s), flags: ['claims_section_heading_not_found']
  - claim 1 [patent_records.json#row5]: A lithium metal anode comprising a protection layer.
  - claim 2 [patent_records.json#row5]: The anode of claim 1 wherein the protection layer comprises a fluoride.
- Scope comparison: not_asserted — Claim scope was not compared or equated across documents/versions; use the source-located claim text of the specific version. 

Legal status: **supplied_unverified** (value: Active, as of: 2024-02-01) — legal status comes from a supplied (non-official) record; verify at the official register before relying on it

Flags: `duplicate_doc_id_renamed`, `claims_section_heading_not_found`, `legal_status_supplied_unverified`, `missing_field:inventors`, `missing_field:publication_date`, `missing_field:cpc`, `missing_field:family`, `missing_field:publication_number`, `missing_field:priority_number`

## 5. Source and licence log

| doc | source file | source type | licence | tier | allowed display |
|---|---|---|---|---|---|
| US11123456B2 | US11123456B2.pdf | official_facsimile | not specified in provided materials | **green** | public official document: bibliographic fields and short claim excerpts; quote within the task |
| US20210099999A1 | US20210099999A1.pdf | official_facsimile | not specified in provided materials | **green** | public official document: bibliographic fields and short claim excerpts; quote within the task |
| WO2021123456A1 | WO2021123456A1.pdf | official_facsimile | not specified in provided materials | **green** | public official document: bibliographic fields and short claim excerpts; quote within the task |
| US10987654B1 | legal_notes.json | supplied_record | not specified in provided materials | **yellow** | provided record without an explicit licence: fields and short excerpts for this task only; do not redistribute |
| DOC-paper_cathode | paper_cathode.txt | scientific_paper | not specified in provided materials | **yellow** | provided comparison paper without an explicit licence: short excerpts only; check the publisher licence before reuse |
| DOC-paper_review | paper_review.txt | scientific_paper | not specified in provided materials | **yellow** | provided comparison paper without an explicit licence: short excerpts only; check the publisher licence before reuse |
| US11123456B2#2 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |
| US20210123456A1 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |
| EP3456789A1 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |
| WO2021123456A1#2 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |
| US20210888888A1 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |
| US10987654B1#2 | patent_records.json | supplied_record | CC-BY-4.0 (synthetic demo data) | **green** | provided record with stated terms: fields and short excerpts within the task; do not redistribute beyond stated terms |

Tier meaning: green = usable with attribution and quotes; yellow = usable with limits (short excerpts / task scope only); red = do not reproduce; metadata only. No live retrieval was performed; access is the provided `/input` files only.

## 6. Risk register and manual verification

| id | scope | flag | level | evidence | manual check |
|---|---|---|---|---|---|
| R1 | US11123456B2 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R2 | US11123456B2 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R3 | US11123456B2 | missing_field:priority_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R4 | US11123456B2 | missing_field:filing_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R5 | US11123456B2 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R6 | US11123456B2 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R7 | US11123456B2 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R8 | US11123456B2 | missing_field:abstract | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R9 | US11123456B2 | missing_field:claims | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R10 | US11123456B2 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R11 | US11123456B2 | missing_field:publication_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R12 | US11123456B2 | missing_field:application_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R13 | US11123456B2 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R14 | US20210099999A1 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R15 | US20210099999A1 | no_text_layer | high | PDF text layer empty/insufficient; nothing extracted from it | run OCR with the runtime OCR tool (write text to work/extracted/<pdf>.txt) and re-run extract_corpus.py |
| R16 | US20210099999A1 | no_text_layer | high | PDF text layer empty/insufficient; nothing extracted from it | run OCR with the runtime OCR tool (write text to work/extracted/<pdf>.txt) and re-run extract_corpus.py |
| R17 | US20210099999A1 | claims_not_available | medium | no claims segmented from the provided text | retrieve the official claim text (or run OCR) before any scope discussion |
| R18 | US20210099999A1 | missing_field:assignee | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R19 | US20210099999A1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R20 | US20210099999A1 | missing_field:priority_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R21 | US20210099999A1 | missing_field:filing_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R22 | US20210099999A1 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R23 | US20210099999A1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R24 | US20210099999A1 | missing_field:ipc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R25 | US20210099999A1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R26 | US20210099999A1 | missing_field:abstract | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R27 | US20210099999A1 | missing_field:claims | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R28 | US20210099999A1 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R29 | US20210099999A1 | missing_field:grant_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R30 | US20210099999A1 | missing_field:application_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R31 | US20210099999A1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R32 | WO2021123456A1 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R33 | WO2021123456A1 | ocr_boundary_merged_number | medium | claim/number boundary inferred from OCR-merged or merged text | compare the claim numbering and number formatting against the official patent document or OCR output |
| R34 | WO2021123456A1 | missing_field:assignee | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R35 | WO2021123456A1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R36 | WO2021123456A1 | missing_field:priority_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R37 | WO2021123456A1 | missing_field:filing_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R38 | WO2021123456A1 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R39 | WO2021123456A1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R40 | WO2021123456A1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R41 | WO2021123456A1 | missing_field:abstract | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R42 | WO2021123456A1 | missing_field:claims | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R43 | WO2021123456A1 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R44 | WO2021123456A1 | missing_field:grant_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R45 | WO2021123456A1 | missing_field:application_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R46 | WO2021123456A1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R47 | US10987654B1 | legal_status_supplied_unverified | medium | status 'Expired' comes from a supplied non-official record | confirm the status and its effective date at the official register before relying on it |
| R48 | US10987654B1 | missing_field:assignee | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R49 | US10987654B1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R50 | US10987654B1 | missing_field:priority_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R51 | US10987654B1 | missing_field:filing_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R52 | US10987654B1 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R53 | US10987654B1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R54 | US10987654B1 | missing_field:ipc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R55 | US10987654B1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R56 | US10987654B1 | missing_field:claims | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R57 | US10987654B1 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R58 | US10987654B1 | missing_field:publication_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R59 | US10987654B1 | missing_field:application_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R60 | US10987654B1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R61 | US11123456B2#2 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R62 | US11123456B2#2 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R63 | US11123456B2#2 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R64 | US11123456B2#2 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R65 | US20210123456A1 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R66 | US20210123456A1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R67 | US20210123456A1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R68 | US20210123456A1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R69 | US20210123456A1 | missing_field:grant_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R70 | US20210123456A1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R71 | EP3456789A1 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R72 | EP3456789A1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R73 | EP3456789A1 | missing_field:filing_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R74 | EP3456789A1 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R75 | EP3456789A1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R76 | EP3456789A1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R77 | EP3456789A1 | missing_field:grant_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R78 | EP3456789A1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R79 | WO2021123456A1#2 | legal_status_unknown | medium | no legal status data in the provided corpus | look up the current legal status at the official register (USPTO Patent Center / EPO Register / WIPO Patentscope) and record the query date |
| R80 | WO2021123456A1#2 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R81 | WO2021123456A1#2 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R82 | WO2021123456A1#2 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R83 | WO2021123456A1#2 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R84 | WO2021123456A1#2 | missing_field:grant_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R85 | WO2021123456A1#2 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R86 | US20210888888A1 | legal_status_supplied_unverified | medium | status 'Pending' comes from a supplied non-official record | confirm the status and its effective date at the official register before relying on it |
| R87 | US20210888888A1 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R88 | US20210888888A1 | missing_field:priority_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R89 | US20210888888A1 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R90 | US20210888888A1 | missing_field:grant_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R91 | US20210888888A1 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R92 | US20210888888A1 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R93 | US20210888888A1 | missing_field:publication_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R94 | US20210888888A1 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R95 | US10987654B1#2 | legal_status_supplied_unverified | medium | status 'Active' comes from a supplied non-official record | confirm the status and its effective date at the official register before relying on it |
| R96 | US10987654B1#2 | missing_field:inventors | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R97 | US10987654B1#2 | missing_field:publication_date | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R98 | US10987654B1#2 | missing_field:cpc | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R99 | US10987654B1#2 | missing_field:family | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R100 | US10987654B1#2 | missing_field:publication_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R101 | US10987654B1#2 | missing_field:priority_number | low | field not present in the provided corpus | obtain the field from the official register before relying on it |
| R102 | Q4 | kind_confusion | medium | query looks like a WO publication but was found in the 'publication_number' field of this document (publica... | confirm whether 'WO2021123456A1' is an application, publication or grant number and re-query the matching kind |
| R103 | Q4 | kind_confusion | medium | query looks like a WO publication but was found in the 'publication_number' field of this document (publica... | confirm whether 'WO2021123456A1' is an application, publication or grant number and re-query the matching kind |
| R104 | Q4 | query_ocr_merged | medium | query number parsed with flag 'ocr_merged' | verify the number as written in the official bibliographic record |
| R105 | Q5 | kind_confusion | medium | query looks like a US pre-grant publication but was found in the 'grant_number' field of this document (gra... | confirm whether 'US 2021/0888888 A1' is an application, publication or grant number and re-query the matching kind |
| R106 | Q8 | topic_query_no_hit | low | no document in the provided corpus matched any query term under the scope/filters (corpus is finite; absenc... | broaden terms/synonyms or check IPC/CPC and assignee filters; consider searching an official database |
| R107 | global | family_not_exhaustive | medium | family links are observed links in the provided corpus only | confirm simple and extended family members at the official family register (e.g. EPO OPS / WIPO Patentscope) |
| R108 | global | claim_scope_not_assessed | medium | claim scope equality across family members/jurisdictions was not assessed | compare the official claim text of each member with a patent attorney; this output is not a legal opinion |
| R109 | global | finite_corpus_not_live_search | medium | searched a finite provided corpus, not a live database | for novelty/FTO/patentability conclusions perform a live search over official databases with a recorded query date and coverage |
| R110 | global | no_official_register_in_corpus | medium | no official legal-status register data was provided | retrieve current legal status from the official register for every patent relied upon |
| R111 | US10987654B1,US10987654B1#2 | legal_status_conflict | high | sources in the provided corpus disagree on legal status: Expired (1 source(s)), Active (1 source(s)) | resolve the conflicting legal-status values at the official register and record the authoritative source and date |

## 7. Reproducibility

- Commands: `reproduce.sh` (probe → discover → extract_corpus → search_corpus → assemble_findings → validate → assemble).
- Search is a deterministic function of `corpus.json` + `query_plan.json`; `validate_outputs.py` re-runs the scoring, number matching, claim/anchor resolution and legal-status policy checks before delivery.

| input file | bytes | sha256 |
|---|---:|---|
| `US11123456B2.pdf` | 1172 | `4b9e11d7b6c3100036ae39fd27b23becaf64d46a09264cb28dead1f9b9b73f0d` |
| `US20210099999A1.pdf` | 450 | `903a389433ddbbd7b3227e48e05d94ed446aed890679ef991492b68467cec705` |
| `WO2021123456A1.pdf` | 986 | `efb42f7d37c8ff3bd651f2a6ac085cbbf7be82593952731aace3fedbf9f2e20a` |
| `legal_notes.json` | 433 | `9507a4cee37060f3caca1ebd2381ed6c6643f34cfd9b89dd04a6b4fc13db0f5b` |
| `paper_cathode.txt` | 178 | `2392e7da8d453e891f953a7c7c6010fdcf0f6eae4e03c21aafac1d69f2f5bc23` |
| `paper_review.txt` | 342 | `6bd740fcf2a27a51b363a3f2eba58940103b2c701cba87d093983562336a9cae` |
| `patent_records.json` | 4584 | `7259f000efc294f075c3e644f2e04adbd62330a99c45f89b31d16f97a5582788` |
| `task.md` | 167 | `307d1851f492eb9e0e4f0fd8dd3e8332fe45c35e622d3b2eb88c9889e117e4c5` |
| `task.md` | - | `307d1851f492eb9e0e4f0fd8dd3e8332fe45c35e622d3b2eb88c9889e117e4c5` |

## 8. Limitations

- The search covers only the finite corpus extracted from the provided /input files; no live patent database or web search was performed, so absence of a hit is not evidence that a patent family, publication or prior art does not exist.
- Observed family links and shared numbers come from the provided metadata/text and are not exhaustive; simple vs extended family was not determined; equal claim scope across family members/jurisdictions was NOT assessed.
- Legal status is unknown or supplied_unverified unless official-register data was present in the corpus; no current status was looked up; status dates are as provided.
- Claim text is quoted from the source located in the corpus; OCR-merged or inferred claim boundaries are flagged and must be checked against the official document.
- Coverage of scientific comparison papers is limited to those provided; the topic queries are keyword/synonym/IPC based and were not validated against a live database.
- This output is a retrieval and verification record, not a legal opinion: it does not provide infringement, freedom-to-operate, validity or patentability conclusions and does not replace a patent attorney.
- Source licence/terms were used as stated in the provided materials; where terms were not stated, a conservative yellow/red tier is applied and full-text redistribution is not permitted.
