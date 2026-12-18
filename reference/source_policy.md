# Source, licence, legal-status and claim-scope policy

## 1. Legal status

Only data explicitly identified as coming from an **official register** (e.g. a record field
`legal_status` with `source_type: "official_register"` / "USPTO" / "EPO" / "WIPO", or
`legal_status_source` naming an official register) may be reported as:

`provided_official` — value (e.g. "Active", "Granted", "Expired"), date (`as_of`), anchor.

Everything else:

| situation | status | what is written |
|---|---|---|
| no legal-status information in the corpus | `unknown` | value null; reason "no legal status data in the provided corpus; current official legal status not verified" |
| status present but from a supplied/non-official record | `supplied_unverified` | keep value + date, mark not official, reason "comes from a supplied (non-official) record; verify at the official register" |
| sources disagree on the value for the same patent | conflict entry in `legal_status.conflicts` | list values per source; unresolved; high risk |
| official data present | `provided_official` | cite anchor and date; still note as-of date |

Never derive legal status from publication/grant kind ("it is a grant, so active"), from age, or from a
reposted web summary. The corpus here has no live lookup: `as_of` is "as provided; not a live check".
If the task asks for current status and no official data exists, say it cannot be verified offline and
give the manual step (official register + query date).

## 2. Family

- Build the family map from **observed** links only: `family`/`family_members`/`family_links` fields,
  shared priority/number fields, and numbers mentioned in text (with anchors). Reverse links are
  labelled `reverse_of_observed_link`.
- Always state: `observed links and shared numbers in the provided corpus only; not exhaustive`;
  `simple_vs_extended: not_determined_from_provided_corpus`; `claim_scope_equal: not_asserted`.
- Family membership/shared priority does **not** establish equal claim scope across members or
  jurisdictions. Do not compare or equate scope; point to the source-located claim versions.
- Shared numbers across documents (duplicate records, facsimile + record) are listed as
  `observed_overlaps`, not as separate family members.

## 3. Claims

- Quote claim text **verbatim** from the source; never rewrite or summarise it as the claim.
- Each version keeps: `version` (e.g. `<file>_claims_v1` or `record_claims`), `source_file`,
  `source_type`, `section_anchor`, per-claim `number`, `text`, `anchor`, and `flags`.
- OCR/segmentation flags: `ocr_boundary_merged_number` (numbers merged in OCR text),
  `claims_section_inferred` (heading inferred, e.g. bare "Claims"), `claims_section_heading_not_found`,
  `claims_not_segmented`, `claims_empty`. If no claims can be extracted: `available: false` and a risk
  entry; do not fill in claims from memory or another document.
- Multiple sources (record + facsimile) → separate versions; never merge them. `scope_comparison` is
  always `not_asserted`.

## 4. Source and licence tiers

| source type | licence stated | tier | allowed display |
|---|---|---|---|
| official_facsimile / official_register | public official document | **green** | bibliographic fields + short claim excerpts; quote within the task |
| supplied_record | licence stated | **green** | fields + short excerpts within the stated terms |
| supplied_record | not stated | **yellow** | fields + short excerpts for this task only; do not redistribute |
| scientific_paper | licence stated | **green** | short excerpts for comparison within the stated terms |
| scientific_paper | not stated | **yellow** | short excerpts only; check the publisher licence before reuse |
| other / unknown | any | **red** | bibliographic metadata only; do not reproduce text |

Also record `access` = "provided in /input; no live retrieval performed" and the licence string
(or "not specified in provided materials"). Do not bypass paywalls, do not use credentials, do not
upload restricted data, do not paste full texts of restricted sources into outputs. The report
includes the log table and the tier meaning.

## 5. Risk register and evidence strength

Per document: `evidence_strength` = **high** when claims are available, numbers are parsed and there
are no OCR/segmentation flags; **medium** when claims exist but OCR flags/inferred boundaries, or
numbers only; **low** when no text layer/no claims/only a mention.

Risk entries (flag, level, evidence, manual_check) are required for: unknown/supplied_unverified legal
status, legal-status conflicts, OCR-merged/inferred claim boundaries, missing claims, no text layer,
missing fields, OCR noise in number mentions, number-query no-hit, kind confusion, query OCR flags.
Global entries: `family_not_exhaustive`, `claim_scope_not_assessed`, `finite_corpus_not_live_search`,
and `no_official_register_in_corpus` when no official register data exists.

Manual checks always name the source to check (official register / Patent Center / EPO Register /
WIPO Patentscope / official patent document / publisher licence) and what to record (value, date).

## 6. Forbidden statements

- "The family is complete / all family members are …"
- "The claims of the family members are identical / have the same scope"
- "The patent is active/granted/expired" without an official-register source and date
- "No other patents exist on this topic" (finite corpus / keyword search)
- legal opinions: infringement, freedom-to-operate, validity, patentability — state explicitly that
  this is a retrieval and verification record, not a legal opinion.
