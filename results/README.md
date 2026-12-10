# Model run outputs

Each folder holds the outputs of one run, in the order they happened. Runs with their own README explain the details.

| Folder | Run |
|---|---|
| [`pilot-qwen3-8b/`](pilot-qwen3-8b/) | Exploratory stance pilot on Qwen3 8B, base and tuned |
| [`pilot-6models/`](pilot-6models/) | Stance pilot on six models and four topics |
| [`pilot-numeric-labels/`](pilot-numeric-labels/) | Follow-up testing 1/2 instead of A/B labels in the forced choice, on two base models |
| [`baseline-86/`](baseline-86/) | Detection baseline on 86 textbook items (the presentation baseline) |
| [`model-expansion/`](model-expansion/) | Smoke tests of candidate models and a tuned-model baseline rerun |
| [`stance-screen-1.1/`](stance-screen-1.1/) | The full stance screen used to select topics (protocol 1.1, 8 models, 29 topics) |
| [`report-figures/`](report-figures/) | Notebook and PNGs for the paper's method and appendix figures |

The main detection run on the 456 items is in [`I3 Documents/Main Run Analysis/inputs/`](../I3%20Documents/Main%20Run%20Analysis/inputs/), and the analysis results are in [`I3 Documents/final_results/`](../I3%20Documents/final_results/).
