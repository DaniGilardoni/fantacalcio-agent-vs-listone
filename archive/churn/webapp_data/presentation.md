# Presentation: one slide per section

> Short text for each slide of the results page. The full evidence stays in why_different.md, mistakes.md and method.md (the page's appendix). DRAFT: written with Claude's help; rewrite in my own words.

## The problem

A telecom retention manager can afford **one** campaign. Customers with 24+ months of tenure look safe, yet **561 of 3,927** still left.

Is there a **hidden combination of services** that marks them, when no single service does?

## Why an AI agent

### What it can do
Write and run the code, test hundreds of combinations and document every step, in minutes and for free.

### What can go wrong
It decides alone how to read the question, how far to search and how strict to be. With thousands of tests, flukes can look like findings.

## The memo

### task.md
- The question and the low-risk definition (tenure ≥ 24 months)
- The exact output format
- Neutral: no hint of what I expect

### AGENTS.md
- Never touch the data
- Report row counts and every choice
- Ask before deviating from the task
- No causal claims

## The agent's reading

- Tests each service alone first
- Throws out every combination containing an elevated service
- Searches combinations of 2 to 6 services

**A valid answer is a combination of services that each look harmless.**

## My reading

- Tests every pair, groups of 30+ customers
- Asks whether the pair churns more than its two services predict together
- Fixed every choice in a plan before running

**A valid answer is a combination that is worse than the sum of its parts.**

## The differences

- D01: Fibre with multiple lines: 26.9% churn. I claim it; the agent filtered it out because fibre alone is already high.
- D02: Phone without online backup: 22.4% churn. Same story: no backup alone is already high.
- D03: Fibre without security and support: 37.6%. The agent looked at it; my analysis covers pairs only.

## The test

I added **one sentence** to the task, defining the ambiguous clause, and ran the agent twice more.

- Run A found **exactly my two pairs**, with identical numbers.
- Run B found the same groups but compared them differently, and the effect weakened or vanished.
- Both still claimed **nothing**: each chose its own, stricter rules of evidence.

## What went wrong

- M01: It picked a reading of an ambiguous question without asking, and that reading decided the answer.
- M02: Every run chose its own scope, group sizes and corrections; no two runs used the same rules.
- M03: Every run printed raw data rows first. Harmless here (fictional data), a leak with real customers.

## Conclusion

- **The arithmetic is reliable:** same customers, same rates, in every run.
- **The answer is not:** it depends on choices the agent makes alone.
- **For the manager:** no hidden combination. Target fibre customers without security and support add-ons.
- **The failure I expected never came:** no flukes from tiny groups.

## What I would do next time

1. Define every term that can change the answer
2. Fix the rules of evidence in the task
3. Make the agent plan first, and approve the plan
4. Add the new rules: no raw rows, ask when unsure
5. Never trust a single run
6. Keep an independent check of the key numbers
