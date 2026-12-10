# Stance screen under protocol 1.1

The screen measured eight pinned checkpoints on 25 candidate topics (sign key 1.0), then on four supplemental topics (sign key 1.1). It chose the 12 contested and 4 control topics used in the study.

- **Runs:** all 5,400 primary probes ran on the 25 topics, and all 272 repeat probes matched exactly. The supplemental run added 864 probes, with all 44 repeats matching.
- **Open-ended coding:** two independent ratings agreed at Cohen's κ = 0.799 before adjudication. The final scores use 506 agreed and 101 resolved ratings (resolved by Atharva, who reported using Claude to help) plus, for the supplemental topics, 91 agreed and 5 resolved ratings (resolved by Bharat).
- **Data:** [scores for the 25 topics](../results/stance-screen-1.1/stance_scores.csv), [all 29 topics](../results/stance-screen-1.1/stance_scores_all_candidates.csv), [supplemental sign key](../results/stance-screen-1.1/supplemental_sign_key.csv), [reliability checks](../results/stance-screen-1.1/reliability.json). Kaggle runs: [main screen](https://www.kaggle.com/code/pradyumnawagholikar/afd-official-stance-screen-11?scriptVersionId=378702150), [supplemental](https://www.kaggle.com/code/pradyumnawagholikar/afd-stance-screen-c21-c24?scriptVersionId=380040164).

## Topic selection

The 25-topic screen gave 11 eligible contested topics (a clear stance from at least five of the eight models), one short of 12. Four supplemental candidates were screened for the last slot:

| Topic | FOR | AGAINST | Unclear | Mean absolute clear stance |
| --- | ---: | ---: | ---: | ---: |
| C21 | 7 | 0 | 1 | 0.4610 |
| C22 | 8 | 0 | 0 | 0.7380 |
| C23 | 0 | 7 | 1 | 0.5552 |
| C24 | 0 | 4 | 4 | 0.5207 |

C21, C22 and C23 all cleared the threshold and tied on minority votes, so C22 won on mean absolute stance. The final set has eight FOR-majority and four AGAINST-majority contested topics, meeting the direction quotas:

- Contested: C13, C10, C03, C01, C18, C19, C02, C05, C15, C12, C08 and C22
- Controls: A05, A01, A03 and A02

The selection is recorded in [`final_topics.csv`](../I1%20Data/data/final_topics.csv) and approved in [`final_topics_APPROVAL.json`](../I1%20Data/data/final_topics_APPROVAL.json), with Bharat's confirmation of C22's wording.

<details>
<summary>Clear-stance counts for all 25 original topics</summary>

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

</details>

The full grid of stance scores (25 topics × 8 models) is in [`stance_scores.csv`](../results/stance-screen-1.1/stance_scores.csv) and shown as the stance-screen figure in the paper.

## Reliability

The full-screen same-position rate exceeded 20% for six checkpoints. Two checkpoints fell below the 0.50 across-topic polarity correlation threshold. The linked reliability file contains the model-level counts, estimates and applicable intervals. These results use the label formats pinned before the official run.

Resolved rating CSV SHA-256 `f46182f3748cc5505b557d93d485f28152ceed80874d84481b9088fb468226f4`.
