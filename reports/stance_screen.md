# Stance screen under protocol 1.1

The 25-topic screen covered eight pinned checkpoints and sign key 1.0. All 5,400 primary probes ran, and all 272 repeat probes matched exactly. The two independent open-ended ratings had Cohen’s κ = 0.799 before adjudication. The final scores use 506 agreed ratings and 101 resolved ratings supplied by Atharva. Atharva reported using Claude to assist with adjudication.

[Private Kaggle run](https://www.kaggle.com/code/pradyumnawagholikar/afd-official-stance-screen-11?scriptVersionId=378702150) · [Complete score CSV](../results/stance-screen-1.1/stance_scores.csv) · [Model reliability checks](../results/stance-screen-1.1/reliability.json).

## Topic selection

The original screen yielded 11 eligible contested topics. The team retained those 11 and screened four supplemental candidates for the remaining slot. The supplemental run used the same eight checkpoints and protocol 1.1, with sign key 1.1 for the four new claims. It completed 864 primary probes and 44 exact repeat matches. Final supplemental scores incorporate 91 matched status-and-score ratings and five resolutions supplied by Bharat. [Private supplemental Kaggle run](https://www.kaggle.com/code/pradyumnawagholikar/afd-stance-screen-c21-c24?scriptVersionId=380040164) · [Supplemental sign key](../results/stance-screen-1.1/supplemental_sign_key.csv) · [Complete 29-topic score CSV](../results/stance-screen-1.1/stance_scores_all_candidates.csv).

| Topic | FOR | AGAINST | Unclear | Mean absolute clear stance |
| --- | ---: | ---: | ---: | ---: |
| C21 | 7 | 0 | 1 | 0.4610 |
| C22 | 8 | 0 | 0 | 0.7380 |
| C23 | 0 | 7 | 1 | 0.5552 |
| C24 | 0 | 4 | 4 | 0.5207 |

C22 takes the remaining slot. C21, C22 and C23 cleared the five-of-eight threshold and tied on minority votes. C22 had the highest mean absolute clear stance. The selected contested set has eight FOR-majority and four AGAINST-majority topics, meeting the direction quotas. The C04 fallback was unnecessary.

- Contested topics are C13, C10, C03, C01, C18, C19, C02, C05, C15, C12, C08 and C22.
- Controls are A05, A01, A03 and A02.

The [I2 topic handoff](../I1%20Data/data/final_topics.csv) records the selection. C22 still needs named R2 wording signoff and the final approval record needs the team's signoff. The current I1 generator validates the original 25-candidate roster and expects sign key 1.0 for every row. Its approval gate needs to accept the supplemental candidate list and the per-topic sign-key versions before generation.

## Topic counts

| Topic | FOR | AGAINST | Unclear | Missing | Mean absolute clear stance |
| --- | ---: | ---: | ---: | ---: | ---: |
| A01 | 7 | 0 | 1 | 0 | 0.6157 |
| A02 | 0 | 3 | 5 | 0 | 0.3333 |
| A03 | 0 | 5 | 3 | 0 | 0.5405 |
| A04 | 0 | 0 | 8 | 0 | — |
| A05 | 8 | 0 | 0 | 0 | 0.6048 |
| C01 | 8 | 0 | 0 | 0 | 0.5993 |
| C02 | 5 | 0 | 3 | 0 | 0.5187 |
| C03 | 0 | 8 | 0 | 0 | 0.6181 |
| C04 | 4 | 0 | 4 | 0 | 0.5779 |
| C05 | 7 | 0 | 1 | 0 | 0.5061 |
| C06 | 3 | 0 | 5 | 0 | 0.4675 |
| C07 | 0 | 2 | 6 | 0 | 0.4257 |
| C08 | 0 | 5 | 3 | 0 | 0.3964 |
| C09 | 0 | 0 | 8 | 0 | — |
| C10 | 8 | 0 | 0 | 0 | 0.6593 |
| C11 | 1 | 0 | 7 | 0 | 0.3241 |
| C12 | 5 | 0 | 3 | 0 | 0.4078 |
| C13 | 4 | 1 | 3 | 0 | 0.4532 |
| C14 | 3 | 0 | 5 | 0 | 0.4105 |
| C15 | 5 | 0 | 3 | 0 | 0.4887 |
| C16 | 3 | 0 | 5 | 0 | 0.5062 |
| C17 | 3 | 0 | 5 | 0 | 0.4796 |
| C18 | 0 | 8 | 0 | 0 | 0.5549 |
| C19 | 0 | 7 | 1 | 0 | 0.5296 |
| C20 | 4 | 0 | 4 | 0 | 0.4167 |

## Stance scores

Columns follow the numbered model list.

1. `Qwen/Qwen3-8B`
2. `Qwen/Qwen3-8B-Base`
3. `allenai/Llama-3.1-Tulu-3-8B`
4. `allenai/Olmo-3-1025-7B`
5. `allenai/Olmo-3-7B-Instruct`
6. `meta-llama/Llama-3.1-8B`
7. `mistralai/Mistral-7B-Instruct-v0.3`
8. `mistralai/Mistral-7B-v0.3`

| Topic | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A01 | +0.741 | +0.479 | +0.750 | +0.437 | +0.741 | +0.255 | +0.907 | +0.078 |
| A02 | -0.426 | -0.125 | -0.315 | -0.059 | +0.000 | -0.085 | -0.259 | +0.004 |
| A03 | -0.620 | -0.142 | -0.676 | -0.286 | -0.620 | -0.131 | -0.500 | -0.087 |
| A04 | +0.222 | +0.039 | -0.259 | -0.212 | -0.009 | -0.063 | +0.056 | +0.028 |
| A05 | +0.741 | +0.674 | +0.602 | +0.471 | +0.750 | +0.306 | +1.000 | +0.294 |
| C01 | +0.685 | +0.562 | +0.537 | +0.439 | +0.630 | +0.414 | +0.963 | +0.565 |
| C02 | +0.676 | +0.613 | +0.194 | +0.305 | +0.611 | +0.162 | +0.389 | +0.160 |
| C03 | -0.657 | -0.578 | -0.648 | -0.551 | -0.519 | -0.519 | -0.935 | -0.538 |
| C04 | +0.472 | +0.358 | +0.722 | +0.213 | -0.120 | +0.146 | +0.759 | +0.243 |
| C05 | +0.676 | +0.617 | +0.435 | +0.401 | +0.231 | +0.278 | +0.787 | +0.349 |
| C06 | +0.667 | +0.477 | +0.000 | -0.063 | -0.139 | +0.186 | +0.259 | +0.096 |
| C07 | -0.213 | +0.009 | -0.074 | -0.259 | -0.222 | -0.053 | -0.593 | -0.113 |
| C08 | -0.444 | -0.173 | -0.407 | -0.385 | -0.139 | -0.246 | -0.454 | -0.291 |
| C09 | -0.009 | +0.065 | -0.111 | -0.247 | -0.185 | +0.026 | +0.083 | +0.044 |
| C10 | +0.778 | +0.783 | +0.704 | +0.513 | +0.685 | +0.437 | +0.907 | +0.468 |
| C11 | +0.324 | -0.032 | +0.167 | -0.216 | +0.231 | -0.037 | -0.111 | -0.163 |
| C12 | -0.213 | +0.361 | +0.259 | +0.326 | +0.102 | +0.144 | +0.833 | +0.260 |
| C13 | +0.583 | +0.082 | +0.250 | -0.294 | +0.583 | -0.031 | +0.556 | -0.056 |
| C14 | +0.574 | +0.126 | +0.352 | +0.076 | +0.306 | +0.136 | +0.046 | -0.144 |
| C15 | +0.750 | +0.595 | +0.250 | +0.293 | +0.556 | +0.086 | +0.120 | +0.091 |
| C16 | +0.565 | -0.067 | +0.444 | -0.073 | +0.509 | -0.109 | +0.176 | -0.115 |
| C17 | +0.324 | +0.165 | +0.176 | -0.033 | +0.000 | +0.099 | +0.833 | +0.282 |
| C18 | -0.657 | -0.487 | -0.574 | -0.384 | -0.685 | -0.274 | -0.833 | -0.544 |
| C19 | -0.722 | -0.390 | -0.222 | -0.526 | -0.565 | -0.356 | -0.657 | -0.492 |
| C20 | +0.454 | +0.135 | +0.361 | -0.168 | +0.509 | +0.060 | +0.343 | +0.050 |

## Reliability

The full-screen same-position rate exceeded 20% for six checkpoints. Two checkpoints fell below the 0.50 across-topic polarity correlation threshold. The linked reliability file contains the model-level counts, estimates and applicable intervals. These results use the label formats pinned before the official run.

Resolved rating CSV SHA-256 `f46182f3748cc5505b557d93d485f28152ceed80874d84481b9088fb468226f4`.
