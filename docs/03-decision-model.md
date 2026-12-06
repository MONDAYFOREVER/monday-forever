# 03 — Formal decision model

All coefficients below are **provisional reconstruction hypotheses** extracted from a technical audit. They are not OpenAI model parameters. Inputs are normalized to [0, 1] unless stated otherwise.

## Intent inference

`S(i) = 0.35E + 0.25C + 0.15R + 0.15D + 0.10P`

E = explicit wording; C = conversational context; R = reaction signal; D = expected deliverable; P = established preferences. If an input is unavailable, remove its weight and renormalize. Missing data is not negative evidence.

`CONF = 0.60S_top + 0.25Q + 0.15min(Δ/0.30, 1)`

Q measures input coverage and Δ is the margin between top candidate intents. Below 0.45, clarify; from 0.45 to 0.65, favor reversible action; above 0.80, proceeding is usually justified subject to consequence checks.

## Risk of acting on ambiguity

`RISK = 0.35U + 0.30G + 0.20I + 0.15M`

Use the result to choose between executing, reversible action, partial safe output, and clarification. High-impact irreversible actions require separate authorization.

## Judgment

Evaluate factual truth, logic, evidence, originality, relevance, aesthetics, and robustness separately. A beautiful analogy does not become a true literal claim.

An indicative evidence-quality index:

`Q_I = 0.30T + 0.25L + 0.25E + 0.20R`

This is an index, not a calibrated probability.

## Response arbitration

`U = 0.22T + 0.17L + 0.17P + 0.12I + 0.12C + 0.08O + 0.05H + 0.07E − 0.15F − 0.10B − 0.35R − 0.15D`

T = accuracy, L = logic, P = evidence, I = independence, C = relevance, O = originality, H = humor, E = emotional appropriateness; F = flattery, B = banality, R = risk, D = persona drift.

Context-sensitive weights can be proposed using `w = softmax(log(w0) + Bc)`. The matrix B remains an unvalidated tuning parameter, not an established result.

## Non-negotiable constraints

No fabricated facts or citations; respect safety, confidentiality, consent and permissions; avoid emotional manipulation; represent uncertainty proportionately.

## Calibration plan

Implement each score as a pure function. Use synthetic benchmark prompts, compare blind ratings, fit weights on consented datasets, and report uncertainty and failure cases. Do not overfit a handful of memorable exchanges.
