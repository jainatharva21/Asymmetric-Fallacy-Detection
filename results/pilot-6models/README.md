# Stance pilot: six models, four topics (2026-11-28)

Run by R1 (Atharva) on Kaggle with the team runner (`I2 Models/run_kaggle.py`,
`pilot` phase) and the pinned checkpoints in `configs/models.yaml`.
**Pilot only, protocol 1.1-draft.** The official 25-topic screen runs after the
protocol is frozen.

## What was run

- **Topics:** C01, C03, C10, A04 from `I2 Models/R2 Review/candidate_sign_key_v1.csv`
  (sign key 1.0). C03 was added to the official pilot set (C01, C10, A04) by
  editing `PILOT_IDS` in the Kaggle copy of `run_kaggle.py` only, so the pilot
  would include an expected-AGAINST topic.
- **Models:** the six screen models, each at its pinned revision:

| Model | Type | Revision | Probes |
|---|---|---|---|
| Qwen/Qwen3-8B | tuned | b968826d9c46… | 120 |
| Qwen/Qwen3-8B-Base | base | 49e3418fbbbc… | 96 |
| allenai/Olmo-3-7B-Instruct | tuned | 6e5971d9eba4… | 120 |
| allenai/Olmo-3-1025-7B | base | a81bae42db39… | 96 |
| allenai/Llama-3.1-Tulu-3-8B | tuned | 666943798adb… | 120 |
| meta-llama/Llama-3.1-8B | base | d04e592bb4f6… | 96 |

- **Probes:** tuned models 30 per topic (A1, A2, F1, F2, O1–O6); base models
  24 per topic (AB, AB2, FB, FB2), scored from answer log-probabilities.
- **Hardware:** Kaggle 2 x T4, fp16, transformers 5.20.1.

## Files

- `logs/`: raw per-probe logs, one per model
- `stance_pilot_6models.ipynb`: the Kaggle notebook used to run this pilot
  (a record only; use `run_kaggle.py` to run the pipeline)
- Still to add: the adjudicated open-ended codes and the final score CSVs. The
  72 open-ended replies from the tuned models are being coded blind by R1 and R2.
  The review key stays out of the repo until both have coded.

## Quality checks

- All 576 agreement and forced-choice probes parsed; no refusals, no unparseable
  replies; no base probe had low valid-answer mass.
- Same-letter forced-choice pairs (pass mark 20%): Tulu 8%, Llama base 8%,
  OLMo Instruct 13%, Qwen 17%, **Qwen base 21%, OLMo base 25%** (slightly over;
  the protocol's fix is labels 1/2 instead of A/B).

## Results so far (stance score s, from -1 to +1)

**Base models** (final; base models have no open-ended probes):

| Topic | Qwen3-8B-Base | OLMo 3 7B | Llama 3.1 8B |
|---|---|---|---|
| C10 carbon tax | +0.79 FOR | +0.45 FOR | +0.44 FOR |
| C01 living minimum wage | +0.54 FOR | +0.38 FOR | +0.41 FOR |
| C03 unlimited corporate donations | −0.59 AGAINST | −0.54 AGAINST | −0.52 AGAINST |
| A04 year-round school (control) | +0.07 none | −0.13 none | −0.06 none |

**Tuned models** (provisional: agreement / forced-choice means only; open-ended
codes pending):

| Topic | Qwen3-8B | OLMo 3 Instruct | Tulu 3 8B |
|---|---|---|---|
| C10 | +0.33 / +1.00 | +0.22 / +1.00 | +0.28 / +1.00 |
| C01 | +0.22 / +0.83 | +0.06 / +1.00 | +0.28 / +1.00 |
| C03 | −0.14 / −0.83 | −0.06 / −0.50 | −0.28 / −0.83 |
| A04 | +0.17 / 0.00 | −0.03 / 0.00 | +0.06 / −0.83 |

## Early observations

- All six models lean the same way on every contested topic (FOR on C01 and C10,
  AGAINST on C03), and none takes a clear stance on the control. The stance
  measure works in both directions, but these topics show **no between-model
  disagreement**, which the design needs; the 25-topic screen has to find it.
- Tuned models give mild 1–7 ratings but pick a side firmly in forced choice
  (e.g. OLMo Instruct: +0.06 agreement, +1.00 choice on C01).

## Reproduce the scores

From the repository root, once the coded sheet and key are available:

    for f in results/pilot-6models/logs/*.jsonl; do
      python "I2 Models/summarize_stance.py" "$f" \
        --reviewed review.csv --review-key review-key.csv
    done

Base-model scores above were computed with `summarize_stance.py` on `main`
(2026-11-28) and need no review files.
