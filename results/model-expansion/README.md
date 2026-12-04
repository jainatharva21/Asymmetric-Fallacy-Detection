# Free model checks and tuned baseline rerun

The dual-T4 fp16 run finished in 1,429 seconds. Seven candidates each returned 16 verified verdicts across eight examples and both frozen wordings. The three established tuned checkpoints each returned 172 verified verdicts on the complete 86-item baseline. All 628 verdicts had finite Yes and No completion scores. The study roster is pending approval. [Private Kaggle run](https://www.kaggle.com/code/pradyumnawagholikar/afd-model-expansion?scriptVersionId=377888590) · [Candidate pins and topic-selection proposal](../../I2%20Models/model-expansion.md).

| Candidate | Cold test time including model download and load | Peak allocated memory on either T4 | Median Yes/No answer mass |
| --- | ---: | ---: | ---: |
| Mistral 7B base | 134 s | 6.88 GiB | 93.4% |
| Mistral 7B Instruct | 121 s | 6.79 GiB | 100.0% |
| Meta Llama 3.1 8B Instruct | 126 s | 7.53 GiB | 100.0% |
| Granite 3.3 8B base | 127 s | 7.92 GiB | 36.8% |
| Granite 3.3 8B Instruct | 153 s | 7.85 GiB | 99.7% |
| Falcon3 7B base | 107 s | 7.07 GiB | 97.5% |
| Falcon3 7B Instruct | 114 s | 6.99 GiB | 100.0% |

Answer mass is the sum of the two unconditional completion probabilities. The low mass for Granite base means other continuations received most of the probability on a typical smoke probe. The smoke results measure compatibility and answer format, with eight examples per checkpoint.

## Tulu scoring

Generated answers and Yes/No probability verdicts agreed on all 516 rows across Tulu, OLMo Instruct, and Qwen Instruct. Tulu flagged 0 of 86 on W1 and 85 of 86 on W2 either way. Its median Yes/No answer mass was 99.96%. Tulu strongly preferred one of the expected answers and the disagreement was between prompt wordings.

The exploratory two-wording score subtracts the W2 log-odds of Yes from the W1 log-odds of Yes for each item. This cancels a constant preference for Yes or No that affects both prompts equally. With a strict threshold of zero, Tulu flagged 59 of 59 fallacious examples and 12 of 27 non-fallacious examples, with AUROC 0.935. This is an exploratory result on the same baseline that revealed the wording problem. Any change to the study scoring needs evaluation on fresh examples and team approval before the main run.

[Generated and probability comparisons](baseline-comparison.csv) · [Exploratory paired results](paired-wording-exploratory.csv) · [Runtime and memory](runtime.csv) · [Original baseline labels](../baseline-86/labels.csv).

The JSONL files retain item IDs, wording, model pins, answer scores and run metadata. The Kaggle output contains the full rendered prompts and replies. The run used detection prompt pack 1.0 and the same 86 reviewed items and labels as the presentation baseline.
