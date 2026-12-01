# What each analysis does, and why they differ

> Plain-language explanation of both methods, for the reader of the results page. DRAFT: written with Claude's help; check and rewrite in my own words.

## Shared starting point

Both sides start from the same cleaned data and the same three steps:

1. Keep the **low-risk** customers: tenure of 24 months or more, **3,927** of 7,043.
2. Compute the **baseline**: 561 of them churned, **14.3%**.
3. Look at combinations of services (fibre internet, tech support, online backup, …) and compare each combination's churn rate with that 14.3%.

The question asks which combinations churn clearly more than the baseline **"even though each service on its own is not"**. That last clause is where the two sides part.

## The agent

DeepSeek V4.1 Flash Free, in OpenCode.

1. **Each service alone.** A service counts as "elevated on its own" if its churn is significantly above 14.3%. Eight are: fibre internet, no online security, no tech support, no online backup, no device protection, multiple lines, streaming TV and streaming movies.
2. **Combinations of 2 and 3 services** (up to 5 in an extra check), each tested against the baseline, with a correction for testing many at once.
3. **Filter.** Every combination containing one of those eight elevated services is thrown out.
4. **Result: nothing survives.** All 234 high-churn combinations contain at least one elevated service, so its answer is "no combination answers the question".

Its reading: a valid answer is a combination of services that each look harmless.

## My analysis

pandas and statsmodels, written without the agent.

1. **Pairs only**, every pair of service values; groups under 30 customers are not tested.
2. **Test 1, above baseline:** is the pair's churn significantly above 14.3%?
3. **Test 2, beyond its parts:** a logistic regression asks whether the pair churns **more than its two services predict together** (a positive interaction).
4. **Both tests must pass** after the correction for many tests. Elevated single services are **not** filtered out.
5. **Result: 2 pairs qualify.** Multiple lines with fibre internet: 26.9% churn against 26.0% expected from the two services. Phone service without online backup: 22.4% against 21.5% expected.

My reading: a valid answer is a combination that is worse than the sum of its parts.

## Why they differ

| | Agent | My analysis |
|---|---|---|
| "Even though each service on its own is not" means | each service must look harmless alone (a **filter**) | the combination must add risk beyond its services (an **interaction**) |
| Fibre alone is 1.79× the baseline | any pair containing fibre is excluded | allowed, if the pair adds risk of its own |
| Answer | 0 combinations | 2 combinations |

Neither reading is wrong: the task did not say which one it meant. Re-applying the agent's filter to my own tables also gives **0** qualifying pairs, so the arithmetic is identical (3,927 customers, 561 churners, the same 958-customer cell at 32.2%) and the answers differ only because of the definition, plus the agent's wider scope (triples).

## In practice

My two pairs are statistically real but small: about 1 percentage point above what their services predict separately, and most of their extra churn comes from one service that is visible on its own (fibre, or no online backup). A test with the clause spelled out (experiment E3, two runs) confirmed the explanation: one run found exactly my two pairs with the same numbers, the other found the same groups but built its comparison differently. Both declined to claim them after stricter checks of their own (wider corrections, other scales, other comparison groups), which shows that my two pairs are fragile. Both sides therefore agree on the message for the retention manager: there is no hidden combination worth a campaign of its own; target the visible single-service signals, above all fibre customers without security or tech-support add-ons.
