# Results viewer (React)

A read-only, static web app that presents the project as a one-page interactive website. It reads aggregate tables and report prose from `public/data/` and calculates display summaries; it does not fit models or score new squads. Player-level prediction tables are not exported. For evaluation without JavaScript, read the root README, `results/report/` and `results/submission.json`.

## View

```bash
cd webapp
npm install
npm run dev            # http://localhost:5173
# or a static build:
npm run build && npm run preview
```

Arrow keys jump between chapters, M opens the contents; `#chapter-id` links work (for example `#result`).

## The site: a match report, agent vs the real results

Grouped as Before the match (1–4), The match (5–6), After the match (7–9), and the evidence.

| # | Chapter (`#id`) | Shows | Reads |
|---|---|---|---|
| | Kick-off (`#title`) | the question and the 500-credit budget | — |
| 1 | The game (`#game`) | Fantacalcio scoring, the auction, the *listone*, mispricing; why an AI agent | `presentation.md` (The game, The frame) |
| 2 | The matchup (`#matchup`) | the question, X / Y / Z, the agent squad against the *listone* squad, the rules (incl. the simplified auction) | `presentation.md` (The question, Line-ups, The rules) |
| 3 | Meet the agent (`#agent`) | the harness loop and the sandbox; the data it could see | `presentation.md` (The harness, The data), `summary.json` |
| 4 | My expectation, your call (`#call`) | my expectation; the reader picks agent / draw / *listone* before seeing the result | `presentation.md` (The expectation) |
| 5 | The result (`#result`) | real points per season against 1,000 random squads; seasons won, total gap against luck, the verdict and the reader's call | `auction/`, `presentation.md` (The decision) |
| 6 | Inside the score (`#breakdown`) | players only one squad bought, per season; points by role; accuracy per player | `auction/`, `presentation.md` (Where the points came from, By role, Player by player) |
| 7 | Post-match review (`#review`) | tabs: how the agent played (method per season), VAR check (verification), Cards M01–M03 (reflection) | `presentation.md` (How the agent played, VAR check, What went wrong) |
| 8 | Full time (`#takeaways`) | what to trust, check, not trust; what I take to my auction | `presentation.md` (Full time, For my auction) |
| 9 | Next challenge (`#next`) | what I would test next: more player information, a real auction with rival bids, steering and repeating the agent | `presentation.md` (Next challenge) |
| | Evidence (`#appendix`) | grouped by setup, analysis, reflection, verification: the plan, the task and rules, the agent's methods and choices, `why_different.md`, `mistakes.md`, `observations.md` | as named |

Most wording lives in `results/report/presentation.md` (one `##` section per block, named above); some labels also live in the React components. Every block shows a plain message when its file is missing. The main narrative covers only the auction; the full reports in Evidence retain their round-1 appendices.

**Design.** Matchday-programme theme: pitch green with chalk lines, programme paper, gold credit coins, referee cards. Role colours (P/D/C/A) and the two chart series were checked with a colour-blindness validator; the role letter is always printed next to the colour. Charts are inline SVG with hover and keyboard tooltips; on phones they scroll sideways inside their card instead of shrinking. Not affiliated with fantacalcio.it; no logos or brand assets are used.

## Refresh the data

From the project root, after `results/` changes:

```bash
uv run python webapp/scripts/export_data.py
```

It replaces the generated contents of `public/data/`, writes aggregate auction tables and `summary.json`, and copies the reports, plan, task and rules. Original player-level predictions and transcripts are not exported. Report appendices do include round-1 discussion. Run `python3 common/scripts/check_submission.py` afterward to check source/export agreement.
