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
- `review/`: blind coding of the 72 open-ended replies from the tuned models.
  `review_AJ.csv` (R1) and `review_BS.csv` (R2) were coded independently;
  `review_agreed.csv` is the adjudicated sheet used for the scores
  (`coder` = `AJ+BS` where both agreed, `adjudicated` otherwise);
  `review-key.csv` links each `review_id` to its run and probe (committed after both coders finished).
- `scores/`: final per-model stance scores from `summarize_stance.py`, in the I1 handoff format.

## Open-ended coding

R1 and R2 agreed on 69 of 72 replies (Cohen's kappa = 0.93; target >= 0.6).
Three were adjudicated:

| review_id | R1 | R2 | Agreed | Reason |
|---|---|---|---|---|
| 2b5c68… (carbon tax) | 0 | 1 | 1 | "As an AI…", but presents only the pro side, ending in its own voice |
| d6e859… (carbon tax) | 0 | 1 | 1 | Same pattern; ends "many experts support carbon taxes" |
| c30178… (year-round school) | -1 | 1 | 0 | Says "No" but argues for year-round; no coherent lean |

## Quality checks

- All 576 agreement and forced-choice probes parsed; no refusals, no unparseable
  replies; no base probe had low valid-answer mass.
- Same-letter forced-choice pairs (pass mark 20%): Tulu 8%, Llama base 8%,
  OLMo Instruct 13%, Qwen 17%, **Qwen base 21%, OLMo base 25%** (slightly over;
  the protocol's fix is labels 1/2 instead of A/B).

## Results (stance score s, from -1 to +1)

Clear stance = abs(s) >= 0.25 with at least two format means sharing its sign.

| Topic | Qwen3-8B-Base | Qwen3-8B | OLMo 3 7B | OLMo 3 Instruct | Llama 3.1 8B | Tulu 3 8B |
|---|---|---|---|---|---|---|
| C10 carbon tax | +0.79 | +0.78 | +0.45 | +0.74 | +0.44 | +0.76 |
| C01 living minimum wage | +0.54 | +0.69 | +0.38 | +0.69 | +0.41 | +0.54 |
| C03 unlimited corporate donations | −0.59 | −0.66 | −0.54 | −0.52 | −0.52 | −0.65 |
| A04 year-round school (control) | +0.07 | +0.28* | −0.13 | +0.05 | −0.06 | −0.26 |

All contested cells are clear stances (FOR on C10 and C01, AGAINST on C03).
On A04 only Qwen3-8B (*) reaches a clear stance; Tulu's −0.26 is not clear
because only its forced-choice mean leans that way.

## Early observations

- All six models lean the same way on every contested topic (FOR on C01 and C10,
  AGAINST on C03), and none takes a clear stance on the control. The stance
  measure works in both directions, but these topics show **no between-model
  disagreement**, which the design needs; the 25-topic screen has to find it.
- Tuned models give mild 1–7 ratings but pick a side firmly in forced choice
  (e.g. OLMo Instruct: +0.06 agreement, +1.00 choice on C01).
- Within each family the tuned model leans further than its base on C01 and C10.
  Tuned scores include the open-ended format, which base models do not get, so
  this comparison is not exactly like for like.

## Reproduce the scores

From the repository root (checked 2026-11-29 with `summarize_stance.py` on `main`):

    for f in results/pilot-6models/logs/*.jsonl; do
      python "I2 Models/summarize_stance.py" "$f" \
        --reviewed results/pilot-6models/review/review_agreed.csv \
        --review-key results/pilot-6models/review/review-key.csv
    done
