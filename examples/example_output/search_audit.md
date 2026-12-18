# Search validation report

Result: **PASS** — pass=14 warn=1 fail=0

`validate_outputs.py` re-runs the query plan over `corpus.json` (number normalisation/matching, topic scoring, evidence anchors/snippets), checks every field value and claim quote against the corpus anchors, enforces the legal-status policy, the observed-only family policy, the source/licence tiers and the report caveats, then verifies the output contract.

| check | level | message |
|---|---|---|
| output_gate | warn | no result.json under /app/output yet (run assemble_outputs.py, then re-run validate_outputs.py --output /app/output) |
