# Patent number formats, normalisation and ambiguity

Four different identifiers must never be conflated:

| kind | example | canonical | notes |
|---|---|---|---|
| US application | `US 17/123,456` | `US17/123456` | series 10–19 + 6 digits; slash is the marker |
| US pre-grant publication | `US 2021/0123456 A1` | `US20210123456A1` | 4-digit year + 7 digits; kind `A1` |
| US grant (issued) | `US 11,123,456 B2` | `US11123456B2` | 6–9 digits (commas) + `B1`/`B2`; kind code optional |
| WO publication | `WO 2021/123456 A1` | `WO2021123456A1` | 4-digit year + 6 digits; OCR-merged `WO2021123456A1` allowed |
| EP publication | `EP 3 456 789 A1` | `EP3456789A1` | digits 7–9 |
| other authorities | `JP 2020-123456 A` etc. | `JP2020123456A` | rule-based fallback, kind `other` |

## Parsing (`patent_numbers.parse`)

Input can contain spaces, `/`, `,`, `.`, `-`; the token must start with a country code. Output:
`{raw, country, kind, number, canonical, form, valid, flags, notes}`.

Flags and what they mean:

| flag | meaning | what to do |
|---|---|---|
| `ocr_noise` | letters O/I/Z inside the digit run were repaired (O→0, I→1, Z→2) | quote the repaired canonical, note the raw form; verify at the official record |
| `ocr_merged` | WO number had no separator between year and serial (`WO2021123456A1`) | same canonical; keep flag; verify |
| `kind_inferred_A1` | 11-digit US year-series number without a kind suffix | treated as publication; verify |
| `ambiguous_kind_grant_assumed` + `kind_code_missing_grant_assumed` | 8-digit US number starting 10–19 without slash or kind | treated as grant; an application would be `US 11/123456` |
| `application_with_publication_kind_code` | digits fit an application but a publication kind was attached | application canonical kept; verify |
| `unknown_kind` | pattern not matched by US/WO/EP rules | carried as `other`; manual check |
| `no_patent_number_pattern` / `no_digits` / `empty` | not a patent number | do not invent |

`base(x)` = canonical without trailing kind code (`US11123456B2` → `US11123456`, `US20210123456A1` →
`US20210123456`, `WO2021123456A1` → `WO2021123456`). A queried number matches a document when the
bases are equal **or** the canonicals are equal; the document's full canonical is reported as
`matched_canonical`.

## Kind confusion

If the query looks like a publication but is found in a `grant_number` field (or vice versa), the
candidate is kept and flagged `kind_confusion: true` with a note. Do not silently merge or drop it:
report it, add a risk entry, and re-query with the correct kind. Query number type is derived from
the parsed canonical (year-series length logic), not from the field the user guessed.

## Matching in the corpus (`search_corpus.run_number_query`)

Order of match for each document:

1. `numbers.by_field` — `grant_number`, `publication_number`, `application_number`, `priority_number`
   (field-type mismatch → `kind_confusion`).
2. `numbers.mentions` — numbers appearing in PDF/text blocks (anchor of the block; kind from the parsed
   mention; OCR flags retained on the mention).
3. `family_links` — observed family links pointing to the query number (match type `family_link`).

No match → `no_hit_reason` lists the canonical and the variants tried. The corpus is finite: absence is
not evidence of non-existence; verify at the official register.

## Examples

```text
US 11,123,456 B2      -> US11123456B2     grant
US11123456B2          -> US11123456B2     grant
US 11,123,456         -> US11123456       grant (ambiguous_kind_grant_assumed)
US 17/123,456         -> US17/123456      application
US 2021/0123456 A1    -> US20210123456A1  publication
WO2021123456A1        -> WO2021123456A1   wo (ocr_merged)
WO 2021/12O456 A1     -> WO2021120456A1   wo (ocr_noise)
EP 3 456 789 A1       -> EP3456789A1      ep
```
