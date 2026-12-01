# Results viewer (React)

A read-only, static web app that presents the project as a slide deck. It computes nothing: it only reads the files in `public/data/`, which hold aggregates and reports, never player rows, names or player codes.

## View

```bash
cd webapp
npm install
npm run dev            # http://localhost:5173
# or a static build:
npm run build && npm run preview
```

Arrow keys move between slides; `#slide-id` links work (for example `#forecast`).

## The deck

| Slide | Shows | Reads |
|---|---|---|
| Kick-off | the question and the 500-credit budget | — |
| The question | X / Y / Z | `presentation.md` |
| The listone | rows, players, seasons, share never played, players per role | `summary.json` |
| Why an agent | what it can do, what can go wrong | `presentation.md` |
| Predict before you look | the three steps: forecast, analysis, real result | `presentation.md` |
| The forecast | forecast vs real R² (chart), the 16 coefficient signs (sheet, per forecast season), cell scores, recall check | `agent/*/forecast.json`, `analysis.json`, `forecast_scores.json` |
| The real answer | out-of-sample R² per test season, A vs B (chart) | `analysis.json` |
| Who is underpriced | the 12 role × price-tier residuals with 95% CIs (chart) | `analysis.json` |
| Agent vs the real results | match / differ scoreboard per analysis run, what the differences are | `comparison_summary.json`, `agent/*/findings.json` |
| Checked on the data | every claim tested with plain averages on the raw files | `claims_check.json` |
| Cards shown | M01–M06 as yellow and red cards | `presentation.md` |
| For my auction · Next time | conclusions and implications | `presentation.md` |
| Appendix | `why_different.md`, `mistakes.md`, the agent's own answers and choices, `observations.md`, `plan.md`, the task and rules | as named |

Slide wording lives in `results/report/presentation.md`, so it can be edited without touching code. Every section shows a plain message when its file is missing.

**Design.** Matchday-programme theme: pitch green with chalk lines, programme paper, gold credit coins, referee cards. Role colours (P/D/C/A) and the two chart series were checked with a colour-blindness validator; the role letter is always printed next to the colour. Charts are inline SVG with hover and keyboard tooltips; on phones they scroll sideways inside their card instead of shrinking. Not affiliated with fantacalcio.it; no logos or brand assets are used.

## Refresh the data

From the project root, after `results/` changes:

```bash
uv run python webapp/scripts/export_data.py
```

It copies the real result (`results/analysis/findings.json`), every collected agent run's `findings.json` / `forecast.json`, the outputs of `results/comparison/compare.py`, the reports and the plan, and writes `summary.json` from the analysis tables. No rows, player codes, prompts or raw model output.
