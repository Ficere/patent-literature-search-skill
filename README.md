# patent-literature-search-skill

Agent Skill for **traceable patent & technical-literature search over a finite provided corpus**:
patent-number normalisation (US application / publication / grant, WO, EP; OCR-merged forms) →
number and topic queries with per-term evidence and anchors → source-located claim versions →
observed-only family links → legal-status policy → source/licence tiers → risk register →
independent validation that re-runs the search and checks every quote against its anchor.

- Entry point: [`SKILL.md`](SKILL.md) (YAML frontmatter `name`/`description`, rules, workflow, failure table).
- Self-check (synthetic corpus incl. generated PDF facsimiles, stdlib only):
  `python3 scripts/selfcheck.py --work /tmp/patent-selfcheck` → `RESULT: PASS (87/87 checks)`.
- Example: [`examples/synthetic_case`](examples/synthetic_case) → [`examples/example_output`](examples/example_output).
- Only Python 3 standard library is required; outputs are deterministic (identical bytes on re-run).

## What it guarantees

- **Number types are kept apart**: application (`US17/123456`), publication (`US20210123456A1`), grant
  (`US11123456B2`), WO (`WO2021123456A1`), EP (`EP3456789A1`); OCR noise/merged forms and ambiguous kinds
  are flagged; a query found in the wrong number field is kept and flagged `kind_confusion`.
- **Queries are explainable**: number hits report field / text-mention / family-link anchors; topic hits
  report per-term matched field, synonym flag, coverage, snippet and anchor; filtered-out docs and no-hit
  reasons (finite-corpus caveat) are listed.
- **Family = observed links only** (incl. reverse links and shared-number overlaps): `not exhaustive`,
  simple vs extended family not determined, **claim scope equality not asserted**.
- **Claims are verbatim** per source/version with anchors and OCR-boundary flags; missing claims or a
  missing text layer are flagged (`needs_ocr`), never invented; runtime OCR text can be supplied via
  `work/extracted/<pdf>.txt`.
- **Legal status policy**: `provided_official` only with official-register data in the corpus;
  otherwise `supplied_unverified` or `unknown` with a reason; conflicts are detected and risked.
- **Source/licence log** with green/yellow/red tiers and allowed-display limits; no live retrieval;
  no paywall bypass; not a legal opinion.
- `validate_outputs.py` re-runs the query plan over `corpus.json` and re-checks scores, evidence
  anchors/snippets, claim quotes, field values, family links, legal-status policy, source tiers, risk
  register, candidate CSV, report caveats and the output contract.
- `result.json` carries `case_id`, every `output_contract` field, queries, patent summaries, legal/source
  summaries, artifacts with sha256, sources, uncertainty, limitations and change log.

## License

MIT (see `LICENSE`).
