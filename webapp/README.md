# Results viewer (React)

A read-only, static web app that shows the project's results. It computes nothing: it only reads the files in `public/data/`, which hold aggregates and reports, never customer rows.

## View

```bash
cd webapp
npm install
npm run dev            # http://localhost:5173
# or a static build:
npm run build && npm run preview
```

## The page

One page, read top to bottom, built for the grader:

| Section | Shows | Reads |
|---|---|---|
| Hero ledger | each agent run and my analysis side by side: low-risk n, baseline, combinations reported, combinations claimed | `agent/<run>/findings.json`, `analysis/findings.json` |
| The question | the research question, X/Y/Z, the low-risk definition | (static) |
| Where the answers split | every combination either side claimed or the agent reported, both verdicts, link to the reason | `comparison.json` |
| Every combination, by size | one chart: cell size (log) against churn rate, the 30-customer limit, the baseline | `comparison.json` |
| Why they differ | the D-entries of `why_different.md`, key fields shown | `why_different.md` |
| Where the agent went wrong | the M-entries of `mistakes.md`, full entry behind a disclosure | `mistakes.md` |
| What I checked | the verification table from `why_different.md` | `why_different.md` |

Every section shows a plain message when its file does not exist yet. Design: Hallmark redesign (theme Almanac); the CSS stamp at the top of `src/styles.css` records the decisions.

## Refresh the data

From the project root, after `results/` changes:

```bash
uv run python webapp/scripts/export_data.py
```

It copies only findings JSON, the comparison, the reports and `common/plan.md`, and computes aggregate data summaries (counts and churn rates per group). No rows, prompts or raw model output.
