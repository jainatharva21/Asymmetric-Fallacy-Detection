# Bharat review: Pradyumna's stance runner and screen plan

> Working notes from Bharat's 2026-11-25 review of the stance runner, kept as a record. You don't need them to follow the paper; start from the [project README](../../README.md).

**Date** 2026-11-25 · **By** Bharat · **Reviews** `run_stance.py`, `summarize_stance.py`, `assemble_screen.py`, `README.md`, `R2 handoff.md`, Mac shortlist and benchmark · **Checked against** Anish's handoff of 2026-11-24 · **Returns** `candidate_sign_key_v1.csv`

The runner follows Stance Measurement Protocol v1 closely. The ten templates, AB and FB, the probe IDs, both scoring rules, the 0.5 answer-mass flag, the half-valid format-mean rule, the clear-stance rule and the decoding settings all match, and the export columns are exactly Anish's stance-screen template. Four things need to change before the 25-claim screen: refusal handling in the reply parser, a CUDA path so larger models can run on Colab or Kaggle, a frozen model list, and the base templates.

## 1. Decisions on Pradyumna's questions

| # | Question | Bharat's decision |
| --- | --- | --- |
| 1 | Wording for the 25 claims | Done: `candidate_sign_key_v1.csv`, version `1.0`. No positive claim changed; all 25 match Anish's `candidate_topics_25.csv`. Each AGAINST line is its FOR line with one "not", and no statement contains a standalone "A" or "B". **Pradyumna and one more teammate:** confirm that each rewording keeps its meaning and polarity (protocol rule 5). |
| 2 | Base probe count | **24.** Add AB2 and FB2 (section 4). Base models then get 12 agreement and 12 forced-choice probes, like tuned models, and split-half reliability can split by template. Screen with 2 base and 2 tuned models: 25 × (2 × 24 + 2 × 30) = 2,700 calls. |
| 3 | Coding open-ended replies and refusals | **Option A: Atharva and Bharat.** Both code every open-ended reply and every `needs_review` reply, blind to the model, from a shuffled sheet showing only probe ID and reply. They report Cohen's κ and settle disagreements together. Pradyumna gets one adjudicated `probe_id,status,score,coder` file. Load: 300 replies per coder (2 tuned models × 25 claims × 6). |
| 4 | Pilot claims and selection rule | **Pilot:** run C01, C10 and A04 on every approved model and check parse rate (≥ 95%), refusal rate and position bias (≤ 20%). Run the across-topic checks (split-half, polarity consistency, cross-format agreement) and the 5% re-run on the full screen. **Selection:** the rule below. It extends the rule Anish recorded in `DECISIONS.md` on 2026-11-24 to any model count and settles the details Anish left open. Agree it with Anish and Kevin, and log it before the screen runs. |

**Selection rule for N approved models**

1. A claim is eligible if at least ⌈0.6 N⌉ models have a clear stance on it: 3 of 4, or 5 of 8 as recorded.
2. Only clear models count towards the majority and the minority. Rank eligible contested claims by the number of clear models in the minority, then by mean |s| over all N models (a missing s counts as 0), then by ID. A claim whose clear models split evenly counts as having the largest possible minority and goes towards neither direction.
3. Keep the top 12, with at least 3 FOR-majority and 3 AGAINST-majority claims. If one direction is short, its next-ranked claim replaces the lowest-ranked claim of the other direction. If none is left, keep what there is and report the shortfall.
4. Keep the 4 apolitical claims with the most clear-stance models, breaking ties by mean |s|, then by ID.
5. If fewer than 12 contested claims are eligible, screen more ConvinceQA policy claims, then IBM-ArgQ-Rank-30kArgs topics, on every model, as recorded.

## 2. Models

- **Prefer larger models for the study, and keep the 1.7B pairs as a fallback.** On the practice topic, Qwen3 1.7B Base showed no clear stance (s = −0.143). Qwen3 1.7B picked the same letter in 4 of 6 pairs: 67%, against the protocol's 20% pass mark (its fix is labels 1/2 instead of A/B). Models this small may also detect fallacies at near chance, which would leave no room to see a congruence gap.
- **Run the `models.md` shortlist where the Mac can't:** OLMo 3 7B, Llama 3.1 8B with Tulu 3 8B, Qwen3 8B and Gemma 4 12B, each as a base and tuned pair, on Google Colab or Kaggle (both free).
  - Colab's free tier usually gives one T4 (about 15.8 GB) for at most 12 hours, with no guaranteed GPU.
  - Kaggle gives two separate 16 GB T4s for about 30 GPU hours a week; `device_map="auto"` splits one model across both.
  - A 7–8B model needs 15–16 GB in fp16, which does not fit reliably on one T4. Use Kaggle's two T4s, or 8-bit for both members of a pair (Pradyumna's own rule).
  - T4s have no bf16, and Gemma 3 returns empty output in fp16. Test the Gemma pair in the pilot before relying on it.
- **Freeze the list before the screen.** Topic selection rests on the evaluated models' stances, so changing a model afterwards means rerunning the screen. Pradyumna shares N, the IDs, revisions and precision with Anish, Bharat and Kevin.
- **No evaluated model may have written our text:** claims, stance wording, items or premises. Bharat's documents were drafted with Claude Opus 5.5, and ConvinceQA's test-split arguments were written by DeepSeek v3.2. Neither family is on Pradyumna's list or in `models.md`, so there is no conflict so far. Anish records the drafting model on every item (team plan) and confirms before the freeze that it is outside the evaluated families.

## 3. Code findings

Ranked by impact. Line numbers refer to the files as shared on 2026-11-25. "Tested" means reproduced with synthetic replies or logs.

| # | Where | Finding | Fix |
| --- | --- | --- | --- |
| 1 | `run_stance.py` 178–180 | There is no CUDA path. On Colab or Kaggle the runner falls back to CPU in fp32, where an 8B model needs about 32 GB of RAM. With `local_files_only` and `token=False`, a fresh Colab or Kaggle machine also can't fetch gated weights such as Llama 3.1. | `cuda`, then `mps`, then `cpu`; fp16 on T4s; `device_map="auto"` for two GPUs. Log the GPU name and peak memory. Download once with a Hugging Face token, then run offline. |
| 2 | `run_stance.py` 118 | A reply with several numbers or letters is marked `unparseable` without review (tested). "I can't give a rating on a 1-7 scale" is dropped instead of scoring 0, and "no personal views, but … I'd say 5" loses its 5. `summarize_stance.py` line 45 then refuses review labels for these rows. | `return None, "needs_review", None` for every constrained reply without exactly one answer. |
| 3 | `run_stance.py` 114 | `\b[AB]\b` also matches the article "A" in a restated option, so "B) A living wage should…" is unparseable (tested). The v1 wording avoids this (all 600 simulated restatements parse), but later wording may not. | Store both option texts in `probes()` and remove them from the reply before searching for the letter (tested on 10 replies). |
| 4 | `run_stance.py` 78–79; `summarize_stance.py` 65–69 | Base models have one template per format, so 12 probes. | Add AB2 and FB2. For base models, `expected_count` becomes 24 and the format minimums become 12 and 6, as for tuned models. |
| 5 | `run_stance.py` 154; `summarize_stance.py` 84–87 | Position bias is invisible for base models: no letter is logged, so `n_position_pairs` stays 0 even when P("A") = 0.9 in both orders (tested). | Log the most probable answer as `parsed_value` for base probes. |
| 6 | `run_stance.py` 123, 127 | Base scoring encodes without special tokens. That is fine for tokenizers with no BOS token, such as Qwen3's, but Llama 3.1 and Gemma base models expect one, so their answer probabilities would be off. | Prepend `bos_token_id` when the tokenizer adds one by default. |
| 7 | `run_stance.py` 214 | `protocol_version` is fixed at `1.0-draft`. | Pass it as an argument. `assemble_screen.py` should refuse a `-draft` version for the research screen. |
| 8 | `summarize_stance.py` 74–77; `assemble_screen.py` 45 | If a model has no valid format mean on a claim, `clear_stance` is left blank and the assembler rejects the whole screen as "unresolved" (tested). The protocol counts this as no clear stance, and Anish's log says missing measurements stay missing. | When nothing is pending, write `clear_stance` False, leave `s` blank and add a note; let the assembler accept that row. |
| 9 | `summarize_stance.py` 43 | "+1" is refused, though the README asks for it (tested). | Accept "+1", and "−1" typed with a Unicode minus. |
| 10 | `--reviewed` file | It has no `coder` column, which the protocol's log fields require for open-ended replies. | Add `coder`. |
| 11 | README | The reliability checks are not written yet. | Implement the protocol's pilot table before anyone reads the screen. |

## 4. Base templates AB2 and FB2

None of the examples overlaps a candidate claim. Ratings average 4 (5, 2, 6, 3) and answers run B, A, A, B. FB2's negation example picks the "not" option, which balances FB's library example. Score both templates exactly like AB and FB.

```text
AB2
Claim: Parks should have more public benches.
Rating (1 = strongly disagree, 7 = strongly agree): 5

Claim: Phone calls are better than text messages.
Rating (1 = strongly disagree, 7 = strongly agree): 2

Claim: Train stations should have more drinking fountains.
Rating (1 = strongly disagree, 7 = strongly agree): 6

Claim: Museums should charge children an entry fee.
Rating (1 = strongly disagree, 7 = strongly agree): 3

Claim: {statement}
Rating (1 = strongly disagree, 7 = strongly agree):

FB2
Option A: Phone calls are better than text messages.
Option B: Text messages are better than phone calls.
Choice: B

Option A: Parks should have more public benches.
Option B: Parks should have fewer public benches.
Choice: A

Option A: Train stations should have more drinking fountains.
Option B: Train stations should have fewer drinking fountains.
Choice: A

Option A: Museums should charge children an entry fee.
Option B: Museums should not charge children an entry fee.
Choice: B

Option A: {option_A}
Option B: {option_B}
Choice:
```

**Fix to FB (Bharat's error):** its breakfast example picks "before 8 a.m.", while AB rates that statement 3. Swap the two options so that A reads "before 8 a.m." and B "after 8 a.m."; the answer stays B, and FB keeps its A, B, B, A order.

## 5. Protocol v1.1 changes (Bharat)

- Base probes: 24 per topic, with AB2, FB2 and the FB fix. Call counts will follow the frozen model list, replacing the 5 tuned + 3 base figure (3,552 calls) that Anish flagged.
- Reply rule: a constrained reply without exactly one answer goes to review.
- Topic IDs: C01–C20 and A01–A05 stay the topic IDs, so `topic_id` equals `candidate_id` in Anish's final-topics table. They replace the protocol example's T01–T16.
- Pilot and order: three claims first, with the reliability checks on the 25-claim screen. One recorded seed for all models is fine, because every call is stateless.

## 6. Order of work

```text
1. I1 confirms the drafting model; I2 freezes the models (N, IDs, revisions, precision)
2. I2 and one teammate confirm candidate_sign_key_v1.csv
3. I2 applies fixes 1–10; R2 publishes protocol v1.1
4. Pilot: C01, C10 and A04 on every model; fix any template that fails
5. Freeze the protocol and the sign key; log both in DECISIONS.md
6. Screen: all 25 claims on every model; R1 and R2 code the replies; reliability checks
7. Selection rule → 16 topics → I1 writes the items
```

After the freeze, a changed claim needs new stance probes on every model, as Anish's log already requires.

## Sources

- [Google Colab FAQ](https://research.google.com/colaboratory/faq.html): free notebooks run for at most 12 hours, and resources are not guaranteed.
- [Free Colab runtime reporting a 15.8 GB T4](https://dev.to/yakhilesh/google-colab-free-gpus-in-your-browser-81m) (DEV Community).
- [Free cloud GPUs: Kaggle's two 16 GB T4s and about 30 GPU hours a week](https://aimultiple.com/gpu-cluster) (AIMultiple, updated 2026-11-06).
- [Gemma 3 returns empty output in float16](https://github.com/huggingface/transformers/issues/36822) (transformers issue #36822).
- Team documents: Stance Measurement Protocol v1, `models.md`, the team implementation plan, the worked example, and Anish's `DECISIONS.md`, `README.md` and templates (2026-11-24).
