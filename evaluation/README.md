# Writer-approved run evaluation

This folder contains a replay check for the five historical run bundles whose
reported changes were approved by the writers. It uses each run's saved DITA
map, article HTML, patch report, and output topics as the reference record.

The run bundles contain real customer-facing articles, so they aren't included
in this public repository. The script and the results below are kept as a
record of the evaluation.

From the repository root, run:

```bash
python evaluation/replay_approved_runs.py
```

The script replays the current engine in temporary directories. It compares
the operation counts and categories with the archived patch report, then
compares every emitted DITA topic with its archived output using canonical
XML. It does not modify the saved runs.

## Current corpus

The five bundles contain 86 reported operations in total:

| Historical report category | Count |
|---|---:|
| Applied automatically | 41 |
| Skipped for safety | 27 |
| Detected for manual review | 14 |
| Map edits | 4 |
| **Total** | **86** |

Every reported proposal in these runs was approved by the writers. The replay
reports drift when current behavior differs from the archived writer-approved
run. Drift needs review before changing the reference outputs; the tool does
not assume that every difference is either a regression or an improvement.

The first replay against the current engine found drift in all five runs. The
current replay reported 68 operations, with 55 marked APPLIED (80.9%). Four of
the 11 archived DITA outputs match exactly; six other shared filenames differ,
one archived output is no longer emitted, and eight additional topics are now
emitted. Treat the 80.9% as an observed auto-apply ratio, not a verified quality
score, until the changed results are reviewed. See
[`current_replay.json`](current_replay.json) for per-run details.

The run bundles do not record writer time, so they cannot substantiate the
reported time reduction on their own.

The corpus is deliberately fixed to these run IDs in
`replay_approved_runs.py`. Add a run only after its writer-reviewed result is
available in the same `inputs/` and `outputs/` structure and its approval is
recorded.

## Reusing the engine for another company

The Schematron validator can load a company's DITA rules, but Schematron only
checks the output structure. The article parser currently targets one family
of Help Center HTML templates, and the patch engine encodes DITA mapping and
safety behavior. A reusable company profile therefore needs the Schematron
rules plus a source-page adapter and any company-specific DITA conventions.
