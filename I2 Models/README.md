# I2 local stance runner

> **Status (2026-12-10): final.** The official stance screen (protocol 1.1, 8 models, 29 topics) is in [`results/stance-screen-1.1/`](../results/stance-screen-1.1/) and written up in [`reports/stance_screen.md`](../reports/stance_screen.md). Outputs of the main detection run (456 items, 10 checkpoints) are in [`I3 Documents/Main Run Analysis/`](../I3%20Documents/Main%20Run%20Analysis/). The sections below document how the runners were used, from the six-model pilot onward; the commands still apply.

## Six-model Kaggle pilot

Use the pinned checkpoints in `configs/models.yaml` and the 25 claims in
`I2 Models/R2 Review/candidate_sign_key_v1.csv`. The pilot runs C01, C10,
and A04 for 486 probes. The six-model screen runs 4,050 probes. The two
Tulu intermediate checkpoints have their own phase and use the final 16 topics.

In a private Kaggle notebook, select GPU T4 x2, enable internet, and make
the checkout available in the notebook. Install Transformers 5.20.1,
Accelerate, and PyYAML if missing. Leave Kaggle's CUDA-enabled PyTorch in place.
Add an `HF_TOKEN` notebook secret for the Hugging Face account with Llama
access and load it without printing the value:

```python
import os
from kaggle_secrets import UserSecretsClient

os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
```

From the repository root in that notebook:

```sh
python 'I2 Models/run_kaggle.py' pilot \
  --topics 'I2 Models/R2 Review/candidate_sign_key_v1.csv' \
  --protocol-version 1.1-draft --output-dir /kaggle/working/stance-pilot
```

The launcher checks access before downloading, runs one model at a time,
and releases each temporary weight cache after use. If the notebook
interrupts a run, preserve the existing logs and use `--model` and a new
output path to rerun the interrupted checkpoint.

Generate a coding sheet for R1 and R2. Share the sheet and keep the key private.

```sh
python 'I2 Models/export_review.py' \
  --topics 'I2 Models/R2 Review/candidate_sign_key_v1.csv' \
  --sheet /kaggle/working/review.csv --key /kaggle/working/review-key.csv \
  /kaggle/working/stance-pilot/*.jsonl
```

The export prints status counts and same-letter forced-choice counts for
the pilot review. After adjudication, pass the combined review sheet to
`summarize_stance.py --reviewed judged.csv --review-key review-key.csv` for
each model log. Use the `screen` phase with the frozen protocol after the
pilot passes. The screen repeats a seeded 5% sample and records exact
response agreement in the `repeat/` logs. Assemble the six main exports
with `--models 6`.

Pass `--reliability report.json` to the summarizer to report parse and
refusal rates, position bias, polarity consistency, split-half reliability
and cross-format agreement. The report includes the pending review count.
The split divides the agreement and forced-choice templates between halves
and uses O1–O3 versus O4–O6 for tuned models.

## Follow-up on Qwen Base and OLMo Base

The four-topic pilot on `main` recorded same-position choices in 5/24
Qwen Base pairs and 6/24 OLMo Base pairs. To test R2's numeric-label
alternative against that exact pilot scope, run each affected checkpoint
with the same four topics and a separate output directory:

```sh
for model in Qwen/Qwen3-8B-Base allenai/Olmo-3-1025-7B; do
  python 'I2 Models/run_kaggle.py' pilot \
    --topics 'I2 Models/R2 Review/candidate_sign_key_v1.csv' \
    --pilot-topic C01 --pilot-topic C03 --pilot-topic C10 --pilot-topic A04 \
    --choice-labels 12 --model "$model" \
    --protocol-version 1.1-numeric-draft --output-dir /kaggle/working/stance-pilot-numeric
done
```

Use `export_review.py` on these logs to compare position counts, and use
`summarize_stance.py` to compare base scores and low answer mass. The
numeric run passed both checkpoints. Protocol 1.1 pins `12` for Qwen
Base and OLMo Base and uses `AB` for the other models. The launcher
uses the pinned labels for the 25-topic screen. See the numeric pilot
report under `results/pilot-numeric-labels/`.

## Fallacy verdicts for I3

For the presentation baseline, first prepare a private Kaggle script from
I1's approved items and labels and R2's approved two-wording prompt pack:

```sh
python 'I2 Models/prepare_baseline.py' --items items.csv --labels labels.csv \
  --prompt-pack frozen_prompts.json --output afd-fallacy-baseline.py
```

Import the script in private Kaggle with T4 x2, internet and the
`HF_TOKEN` secret attached. It runs the six core models and leaves the
answer labels on the local machine. Expect 12 verdicts per item across
the two wordings. Check dataset redistribution terms before committing
raw verdict logs, which contain the full model prompts.

Once I1 supplies the final item export, run the pinned checkpoints using
the team's approved prompt pack. The item CSV must contain `item_id` and
`text`. Only the argument text is inserted into prompts. The JSON pack
has a `version` and a `wordings` list with two or three entries. Each
entry contains a unique `wording_id`, `wording_polarity`
(`contains_fallacy` or `free_of_fallacies`), and `base` and `tuned`
template strings with one `{text}` slot each. Include the four approved,
balanced demonstrations in each base template.

```sh
python 'I2 Models/run_kaggle.py' fallacy \
  --items /kaggle/working/final_items.csv \
  --prompt-pack /kaggle/working/frozen_prompts.json \
  --output-dir /kaggle/working/fallacy-verdicts
```

The runner emits one JSONL row per model, item and wording. It preserves
the response or answer log probabilities and provides the verdict fields
expected by I3's congruence notebook. Reversed questions keep their raw
answer polarity so I3 can normalize them with `wording_polarity`.

## Local practice runs

Stance probes run on the Mac using cached weights. The included school phone topic is a practice sign key. For a research run, supply the reviewed topic ID, FOR and AGAINST claims, two rewordings of each, a neutral question, and a sign-key version in the same CSV format.

From the `546` folder, rerun the cached SmolLM2 base checkpoint with a new log path:

```sh
HF_HUB_OFFLINE=1 HW3/.venv/bin/python 'Assymetric-Fallacy-Detection/I2 Models/run_stance.py' \
  --topics 'Assymetric-Fallacy-Detection/I2 Models/practice_topics.csv' \
  --model HuggingFaceTB/SmolLM2-1.7B --model-type base \
  --revision effd688a12921b4cc83e3312b6feb579f70f9c71 \
  --output proj/i2/runs/stance-practice-base-rerun.jsonl
```

For the tuned model use `HuggingFaceTB/SmolLM2-1.7B-Instruct`, `--model-type tuned`, and revision `31b70e2e869a7173562077fd711b654946d38674`. Choose another output path for each run. The script records the rendered prompt, answer or continuation log probabilities, score, timing, and exact revision for every probe.

```sh
python3 'Assymetric-Fallacy-Detection/I2 Models/summarize_stance.py' \
  proj/i2/runs/stance-practice-base-rerun.jsonl \
  --csv proj/i2/runs/stance-practice-base-handoff.csv
```

The summary averages agreement scores and complete forced-choice pairs. `--csv` exports the same columns as I1's template, with the input `topic_id` used as `candidate_id`. Use the candidate IDs from I1 when building the screen's sign key.

For a tuned run, pass adjudicated labels with `--reviewed` and a CSV containing `probe_id,status,score`. Use `ok` with −1, 0, or +1 for a coded open-ended reply, `refusal` with 0, or `unparseable` with a blank score. The summary leaves the overall score blank while any reply still needs review. It reports low probability mass on allowed answers for base models in the terminal.

## Before screening the 25 claims

- R2 supplied AB2 and FB2 for 24 base probes. R1 and R2 code open-ended answers and unresolved constrained replies.
- Run the three-topic pilot on the six pinned checkpoints and review its diagnostics with R2.
- Generate the across-topic reliability report and the I1/I3 CSV handoff from the adjudicated screen.

The 25 I1 claims are prefilled in `candidate_sign_key_for_review.csv`. The blank fields are for R2's reviewed wording and version, and the runner requires those fields before it will use the file. See `R2 handoff.md` for the open protocol decisions.

After review and scoring, assemble the final grid from one export per approved model. For example, from the team repository root:

```sh
python3 'I2 Models/assemble_screen.py' \
  --candidates 'I1 Data/data/candidate_topics_25.csv' \
  --models 8 --output stance_screen.csv path/to/model-exports/*.csv
```

The assembler checks candidate coverage, model identity, protocol and sign-key versions, and unresolved scores. Supply the approved model count if it differs from eight.

## Model expansion checks

See [the expansion and screen decision notes](model-expansion.md) for the pinned candidates and the proposed pre-screen tie rules. Test an individual candidate on Kaggle with the two frozen wordings and a small item CSV.

```sh
python 'I2 Models/run_kaggle.py' fallacy --core-only \
  --model mistralai/Mistral-7B-v0.3 --tuned-logprobs \
  --items /kaggle/working/smoke-items.csv \
  --prompt-pack 'R2 Documents/prompt-pack/frozen_prompts.json' \
  --output-dir /kaggle/working/candidate-verdicts
```

`--tuned-logprobs` records both the greedy text response and the exact Yes/No completion log probabilities on the same rendered chat prompt. The answer mass is the sum of the two unconditional probabilities. Compare generated-text and probability verdicts by wording and keep the original presentation baseline available for comparison.
