# Model candidate checks and the paired-wording score

This run did two things on Kaggle (two T4s, fp16; [private run](https://www.kaggle.com/code/pradyumnawagholikar/afd-model-expansion?scriptVersionId=377888590)).

## 1. Smoke tests of candidate models

Seven candidates answered eight examples in both prompt wordings. The question was whether each fits on a T4 and answers in Yes/No format.

| Candidate | Load time | Peak memory | Median Yes/No answer mass |
| --- | ---: | ---: | ---: |
| Mistral 7B base | 134 s | 6.88 GiB | 93.4% |
| Mistral 7B Instruct | 121 s | 6.79 GiB | 100.0% |
| Llama 3.1 8B Instruct | 126 s | 7.53 GiB | 100.0% |
| Granite 3.3 8B base | 127 s | 7.92 GiB | 36.8% |
| Granite 3.3 8B Instruct | 153 s | 7.85 GiB | 99.7% |
| Falcon3 7B base | 107 s | 7.07 GiB | 97.5% |
| Falcon3 7B Instruct | 114 s | 6.99 GiB | 100.0% |

Answer mass is the probability the model puts on " Yes" and " No" combined. Mistral 7B was added to the study; [`I2 Models/model-expansion.md`](../../I2%20Models/model-expansion.md) explains the choice.

## 2. Why the study uses a paired-wording score

Rerunning the 86-item baseline showed that Tulu 3 flagged 0 of 86 items when asked "Does this argument contain a fallacy?" (W1), and 85 of 86 when asked "Is it free of fallacies?" (W2). It wasn't confused about the answer format. It just leaned heavily toward one answer.

Subtracting the W2 log-odds of Yes from the W1 log-odds of Yes cancels that lean. With this paired score, Tulu flagged all 59 fallacious items and 12 of the 27 valid ones (AUROC 0.935). The paired score was then adopted for every model in the main run.

## Files

- `smoke/`, `baseline/`: raw verdict logs
- `baseline-comparison.csv`: generated-text vs probability verdicts (they agreed on all 516 rows)
- `paired-wording-exploratory.csv`: the paired-score results above
- `runtime.csv`: load time and memory per model
