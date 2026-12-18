#!/usr/bin/env bash
# Reproduce the patent & literature search for case SYN-PAT-01 with the patent-literature-search skill.
# Deterministic: same inputs + query_plan.json -> same corpus, normalisation, scores, findings, report and audit.
set -euo pipefail
SKILL="${SKILL:-/skills/weekly-skill}"
W="${WORK:-/app/work}"
O="${OUT:-/app/output}"
I="${INPUT:-/input}"
mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_case.py" --input "$I" --work "$W"
# If no Python PDF text route exists, dump PDF/OCR text with the runtime tools into
# $W/extracted/<pdf filename>.txt before extract_corpus.py (optional, per available tools).
python3 "$SKILL/scripts/extract_corpus.py" --input "$I" --work "$W"
# The agent writes $W/query_plan.json from templates/query_plan.template.json after reading
# task.md, case_facts.md and corpus_index.json (keep a copy of the plan used for this run in $W).
python3 "$SKILL/scripts/search_corpus.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/assemble_findings.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --work "$W" --output "$O"
