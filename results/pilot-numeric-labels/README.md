# Numeric-label follow-up and stance screen decision

The four-topic follow-up used the pinned Qwen3 8B Base and OLMo 3 7B Base checkpoints on Kaggle T4 x2 at fp16. It used the same four topics as the A/B pilot: C01, C03, C10 and A04. Each model completed 96 probes. No probe fell below the valid-answer-mass threshold.

| Base checkpoint | Same-position pairs with A/B | Same-position pairs with 1/2 |
| --- | ---: | ---: |
| Qwen3 8B Base | 5 of 24 (20.8%) | 4 of 24 (16.7%) |
| OLMo 3 7B Base | 6 of 24 (25.0%) | 1 of 24 (4.2%) |

The clear-stance classifications stayed the same for both models: FOR on C01 and C10, AGAINST on C03 and unclear on A04. Protocol 1.1 uses numeric labels for these two checkpoints and retains A/B for the other four, which passed the original position-bias check. Use sign key 1.0, 24 probes per base model and 30 per tuned model. The labels are fixed before screening the 25 candidates. Model-specific label formats are a comparison limitation and remain visible in the probe logs.

The exploratory pilot logs and reliability reports are in this directory. The screen uses the separate protocol 1.1 run and adjudicated coding.
