# I2: model runners

Scripts that run the models for the stance screen and the fallacy-detection runs. Every run used the pinned checkpoints in [`configs/models.yaml`](../configs/models.yaml) on Kaggle with two T4 GPUs at fp16.

Where the outputs are:
- **Stance screen** (protocol 1.1, 8 models, 29 topics): [`results/stance-screen-1.1/`](../results/stance-screen-1.1/), written up in [`reports/stance_screen.md`](../reports/stance_screen.md)
- **Main detection run** (456 items, 10 checkpoints): [`I3 Documents/Main Run Analysis/`](../I3%20Documents/Main%20Run%20Analysis/)

## Scripts

| Script | What it does |
|---|---|
| `run_kaggle.py` | Launcher: runs `pilot`, `screen` or `fallacy` across the pinned models, one model at a time |
| `run_stance.py` | Stance probes for one model (agreement rating, forced choice, open-ended) |
| `run_fallacy.py` | Fallacy verdicts for one model, both prompt wordings (W1, W2) |
| `export_review.py` | Coding sheet for R1 and R2 to label open-ended stance replies blind |
| `summarize_stance.py` | Stance score per topic, plus reliability checks (`--reliability report.json`) |
| `assemble_screen.py` | Combines per-model stance exports into the full screen grid |
| `prepare_baseline.py` | Builds the Kaggle script for the 86-item presentation baseline |
| `stance_reliability.py` | Position bias, polarity consistency, split-half and cross-format agreement |

`R2 Review/candidate_sign_key_v1.csv` is the R2-reviewed sign key (FOR and AGAINST wording for each claim) used by the stance runs.

## Running on Kaggle

Use a private notebook with GPU T4 x2 and internet on. Install Transformers 5.20.1, Accelerate and PyYAML if missing, and add an `HF_TOKEN` secret with Llama access:

```python
import os
from kaggle_secrets import UserSecretsClient
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
```

Then, from the repository root:

```sh
# stance screen
python 'I2 Models/run_kaggle.py' screen \
  --topics 'I2 Models/R2 Review/candidate_sign_key_v1.csv' \
  --protocol-version 1.1 --output-dir /kaggle/working/stance-screen

# fallacy detection
python 'I2 Models/run_kaggle.py' fallacy \
  --items /kaggle/working/items.csv \
  --prompt-pack 'R2 Documents/prompt-pack/frozen_prompts.json' \
  --output-dir /kaggle/working/fallacy-verdicts
```

The item CSV needs only `item_id` and `text`; labels never go to the GPU machine. The fallacy runner writes one row per model, item and wording, with the Yes and No log probabilities used for the paired score. Qwen Base and OLMo Base use `1`/`2` instead of `A`/`B` for forced-choice labels, which cut their same-position bias (see [`results/pilot-numeric-labels/`](../results/pilot-numeric-labels/)).

Notes from earlier stages: [`model-expansion.md`](model-expansion.md) (why Mistral 7B was added and other candidates were not), [`R2 handoff.md`](R2%20handoff.md), and the Mac notes (`Mac benchmark.md`, `Mac model shortlist.md`) from local practice runs.
