# Query construction, scoring, evidence and no-hit handling

## Query plan

One query per task question. Number questions → `number`; topic questions ("who else works on X",
"related technical literature") → `topic`. If the task explicitly restricts scope (patents only, papers
only, an IPC class, an assignee, a date/scope rule that cannot be expressed), encode it in the query
params and mention the restriction in `report.limitations`.

```json
{"id": "Q1", "type": "number", "value": "US 2021/0123456 A1", "note": "target publication"}
{"id": "Q2", "type": "topic", "terms": ["solid electrolyte", "lithium"],
 "synonyms": {"solid electrolyte": ["solid-state electrolyte", "SE"]},
 "ipc": ["H01M10"], "assignee": "", "scope": "patents", "top_k": 10,
 "exclude_terms": [], "require_terms": [], "note": "solid electrolyte patents"}
```

- `terms`: phrases are tokenised (lowercase, light plural stemming, stopwords removed); a term matches
  a field when all its tokens occur in that field. Keep terms specific ("solid electrolyte") and add a
  second facet term when the question has two concepts.
- `synonyms`: alternative phrasings mapped to a term; synonym-only matches get **0.6 ×** the field
  weight and are labelled `is_synonym: true` in evidence.
- `ipc`: prefix match on IPC/CPC codes found in record fields and in PDF text (`H01M10` matches
  `H01M10/0562`); documents with no matching prefix are listed in `filtered_out` with the codes seen.
- `assignee`: case-insensitive substring on the assignee field / parsed "Assignee:" line.
- `scope`: `patents` (record + facsimile), `papers` (scientific papers), `all`.
- `exclude_terms` / `require_terms`: screening after scoring; excluded candidates stay in the list with
  `excluded: true` and a reason and rank after included ones.

## Scoring (deterministic)

Field weights: title **3.0**, abstract **2.0**, claims **2.0**, IPC/CPC **2.5**, assignee **2.0**,
description/body **1.0**, other text **0.5**.

For each term: take the best matching variant (term = 1.0, synonym = 0.6) × field weight; add **0.2**
per additional matched field. `coverage = matched_terms / query_terms`; document score =
`sum(gains) × (0.6 + 0.4 × coverage)`. Ranking: excluded last, then score desc, coverage desc, doc_id.
`top_k` truncates; `n_candidates_total` reports the untruncated count.

Every candidate carries `evidence`: `{term, matched_as, is_synonym, field, weight, gain, anchor,
snippet}` — the snippet is the first sentence containing a token, centred on the hit, and the anchor
is the block/record row it came from. The validator re-runs this scoring and requires the same
candidates, scores, coverage and evidence anchors/snippets.

## Number queries

See `number_formats.md`: canonical + base matching, kind confusion flag, variants tried, anchors.
A number hit returns `score: 1.0, coverage: 1.0` and `matched_field` / `matched_canonical` /
`match_type` (`field`, `text_mention`, `family_link`).

## No-hit and ambiguity

- No candidates → `no_hit_reason` explains the scope/filters and states that the corpus is finite
  (absence is not exhaustive). Add a risk entry; check number kind, OCR spelling, synonyms, IPC prefix
  and scope before concluding anything.
- Same canonical number in several documents (record + facsimile + duplicate record): all are returned
  (document ids with `#2` suffix); do not collapse them into one.
- Several candidates of similar score: report the top_k with evidence; say that the ranking is
  keyword-based and not a legal relevance judgement.
- OCR-merged claim numbering or number formatting: keep the candidate, flag it, add a manual check.

## What to put in the report

For each query: terms/synonyms/filters, documents considered, candidate table (rank, doc, type, score,
coverage, evidence term@field, anchors, excluded reason, snippet), filtered-out list and no-hit reason.
Do not hand-edit scores or snippets — re-run the scripts.
