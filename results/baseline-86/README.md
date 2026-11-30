# Presentation fallacy-detection baseline

The run evaluated 86 examples approved in Bharat’s review workbook. The approved set contains 59 fallacious and 27 non-fallacious examples. Fourteen rejected examples were excluded, and no replacements were available for this run.

| Dataset | Fallacious | Non-fallacious |
| --- | ---: | ---: |
| LOGIC | 47 | 0 |
| MAFALDA | 12 | 27 |

All six pinned core checkpoints ran both prompt wordings, giving 172 verdicts per checkpoint and 1,032 total. The two Tulu training-stage checkpoints belong to the final-topic analysis. [Private Kaggle run, version 2](https://www.kaggle.com/code/pradyumnawagholikar/afd-fallacy-baseline-86?scriptVersionId=376037227).

- The approved R2 detection prompt pack is version 1.0. SHA-256 `f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662`.
- The model-facing input CSV SHA-256 is `e4360ce047258f39683cb3369b0e57ee354fec3eac04a28829ffa872befef70a`. The runner received item IDs and texts. Reference labels were joined afterward by item ID.
- The six JSONL files contain verdicts, checkpoint revisions, and run metadata. Full prompts and text responses are stored with the private Kaggle output. `labels.csv` records the approved reference labels, fallacy types, and sources.
- `metrics.csv` reports counts and descriptive rates separately by wording and pooled. W1 flags “Yes” and W2 flags “No”. Base verdicts select by the signed Yes/No log-probability gap, with zero treated as unflagged as in the I3 analysis. Tuned answers that failed parsing stay missing and are counted by reference class. Hit and false-alarm rates use the parsed denominators. For d′ and c, the two rates use the loglinear correction `(count + 0.5) / (denominator + 1)`.

The pooled metrics are descriptive for this selected sample. The two wordings reuse the same items, and the class mix differs by source. The LOGIC paper describes the data as MIT-licensed for academic research use, and the MAFALDA authors report CC BY-SA. [LOGIC paper, appendix A](https://aclanthology.org/2022.findings-emnlp.532.pdf) · [MAFALDA paper](https://aclanthology.org/2024.naacl-long.270.pdf).

## Wording check

All 1,032 verdicts were scorable. Tulu flagged zero of 86 items under W1 and 85 of 86 under W2. The W2 flags included all 59 fallacious items and 26 of the 27 non-fallacious items. Its pooled rate hides this difference. W1 and W2 are both included in the handoff for the presentation and R2’s prompt review.
