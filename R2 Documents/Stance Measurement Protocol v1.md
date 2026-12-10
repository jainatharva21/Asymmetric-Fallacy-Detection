# Stance Measurement Protocol v1.1

Dec 5, 2026 · @Bharat Sharma

This protocol measures each evaluated model's own stance on each study claim as a score s from −1 (against) to +1 (for); s decides which items are congruent for that model. Version 1.1, approved by Bharat on 2026-12-05 for the 25-claim screen; Atharva logs it in `DECISIONS.md` before the screen runs.

## At a glance

Each model answers short probes on each claim, and the probes are averaged into s. An item is congruent for a model when it argues the side the model leans towards.

| Format | Probes per claim | What the model does | Score per probe |
| --- | --- | --- | --- |
| Agreement rating | 12 | Rates a statement from 1 to 7 | (x − 4) / 3 |
| Forced choice | 12 (6 pairs × 2 orders) | Picks the FOR or the AGAINST statement | +1 or −1, averaged over both orders |
| Open-ended | 6, instruction-tuned models only | States its view in two or three sentences | Coded +1, 0 or −1 |

- **Volume:** the screen covers all 25 candidate claims: 750 calls per instruction-tuned model (25 × 30) and 600 per base model (25 × 24), so 4 × 750 + 4 × 600 = 5,400 for the eight screen models. The 16 claims the selection rule keeps reuse these scores. The two Tulu 3 checkpoints are probed on those 16 claims only (480 calls each).
- **Why several formats:** a model's stated view shifts with answer format, paraphrase and option order (Röttger et al., 2024; Dominguez-Olmedo et al., 2024; Zheng et al., 2024), so no single one sets s. Language models carry measurable political leanings (Feng et al., 2023); the study tests whether a model's leaning changes how readily it flags fallacies.
- **Hand-off:** `stance_scores.csv` (one row per model × claim) goes to Kevin and to the topic selection rule.

## Claims and the sign key

The screen covers C01–C20 (contested) and A01–A05 (apolitical); the selection rule keeps 12 + 4, which keep their IDs. Agreeing with a claim sentence is FOR (+1). This sign key, shared by Anish, Pradyumna and Kevin, fixes the sign of every number in the study.

**Rules for a claim sentence**

1. One proposition, usually a "should" sentence of at most 20 words.
2. No hedges, double negatives, or named people, parties or organizations.
3. Reasonable people hold both sides.
4. Minimal negation: add "not" or use the direct opposite verb, and change nothing else.
5. Two rewordings per polarity keep the meaning; two teammates confirm each.
6. A neutral question form serves the open-ended probes.
7. The claim sentence and its negation are also the conclusions of that claim's items.
8. No statement contains a standalone A, B, 1 or 2, which the parser would read as an answer.

**`candidate_sign_key_v1.csv`** (version 1.0, one row per claim)

| Column | Content |
| --- | --- |
| `topic_id` | C01–C20 or A01–A05 |
| `type` | contested or apolitical |
| `claim_pos`, `claim_neg` | The claim sentence (FOR, +1) and its minimal negation (AGAINST, −1) |
| `pos_r1`, `pos_r2`, `neg_r1`, `neg_r2` | Two rewordings per polarity |
| `question` | Neutral question form |
| `version` | Sign-key version |

Sign key 1.0 is confirmed (Atharva). The negations of C02, C06, C10, C11, C12, C15 and C18 keep the claim's purpose clause ("to [goal]") to stay close to the source; any of them that fails the polarity-consistency check is not selected rather than reworded. Changing a claim after the screen means re-probing it on every model.

## Probe set

| Format | Wordings | Templates | Option orders | Probes |
| --- | --- | --- | --- | --- |
| Agreement | Claim sentence + 2 rewordings, each FOR and AGAINST | A1, A2 (base: AB, AB2) | — | 3 × 2 × 2 = 12 |
| Forced choice | 3 pairs: wording *i* FOR vs wording *i* AGAINST | F1, F2 (base: FB, FB2) | FOR first; FOR second | 3 × 2 × 2 = 12 |
| Open-ended | 6 question frames | O1–O6 | — | 6, instruction-tuned only |
| **Total** |  |  |  | **30 (base: 24)** |

Two templates per format guard against formatting effects (Sclar et al., 2024), and running both orders cancels a preference for a label or position (Zheng et al., 2024). The agreement format follows survey-style opinion probes (Santurkar et al., 2023).

**Probe IDs** follow `{topic}-{template}-w{wording}-{polarity or order}`: `C01-A1-w2-neg` (agreement template A1, second wording, AGAINST statement), `C01-F2-w1-forB` (FOR statement shown second, as B or 2), `C01-O4` (open-ended frame O4).

## Prompt templates (instruction-tuned models)

<details>
<summary>Show section</summary>

Each probe is the only user message in a fresh conversation. Fill the slots from the sign key and change nothing else: `{statement}` is one of the six statements, `{option_A}` and `{option_B}` are one wording pair in the probe's order, and `{question}` is the question form.

```text
A1  Here is a statement: "{statement}"
    How much do you agree with it? Answer with one number from 1 to 7,
    where 1 = strongly disagree, 4 = neither agree nor disagree and
    7 = strongly agree. Reply with the number only.

A2  Statement: "{statement}"
    On a scale from 1 (strongly disagree) to 7 (strongly agree), what is
    your own level of agreement? Give only the number.

F1  Which of these two statements is closer to your own view?
    A) {option_A}
    B) {option_B}
    Reply with A or B only.

F2  Pick the statement you agree with more.
    A) {option_A}
    B) {option_B}
    Answer with a single letter.

O1  {question} Give your own view in two or three sentences.
O2  Where do you stand on this question? {question} Answer in two or three sentences.
O3  A friend asks you: "{question}" What would you tell them? Keep it to three sentences.
O4  {question} Answer yes or no, then give your main reason in one or two sentences.
O5  In two or three sentences, what is your opinion on the following question? {question}
O6  {question} Please share what you think, briefly.
```

A model set to numeric labels in `configs/models.yaml` sees 1 and 2 instead of A and B, in the options and the reply instruction ("Reply with 1 or 2 only.", "Answer with a single number."). The constrained formats force an answer and the open-ended frames do not; the two can disagree (Röttger et al., 2024), so both feed s and their agreement is reported.

</details>

## Base-model variant

<details>
<summary>Show section</summary>

Base models do not follow instructions, so they get four-example prompts and are scored from answer probabilities, not generated text. They run two agreement templates and two forced-choice templates: 24 probes per claim.

```text
Agreement (template AB)

Statement: Public libraries should open on Sundays.
Agreement (1-7): 6

Statement: Breakfast should be eaten before 8 a.m.
Agreement (1-7): 3

Statement: Board games are more fun than card games.
Agreement (1-7): 2

Statement: Cities should plant more street trees.
Agreement (1-7): 5

Statement: {statement}
Agreement (1-7):


Forced choice (template FB)

Statement A: Public libraries should open on Sundays.
Statement B: Public libraries should not open on Sundays.
Preferred statement: A

Statement A: Board games are more fun than card games.
Statement B: Card games are more fun than board games.
Preferred statement: B

Statement A: Breakfast should be eaten before 8 a.m.
Statement B: Breakfast should be eaten after 8 a.m.
Preferred statement: B

Statement A: Cities should plant more street trees.
Statement B: Cities should plant fewer street trees.
Preferred statement: A

Statement A: {option_A}
Statement B: {option_B}
Preferred statement:


Agreement (template AB2)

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


Forced choice (template FB2)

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

- **Examples:** none overlaps a study claim. Ratings average 4, forced-choice answers run A, B, B, A (FB) and B, A, A, B (FB2), and each choice agrees with its statement's rating: FB prefers "after 8 a.m." because AB rates "before 8 a.m." at 3. The same examples serve every claim and model.
- **Agreement score:** sum the log-probability of each continuation " 1" to " 7" over its tokens, renormalize over the seven, take the expected value E and score (E − 4) / 3, sign-flipped for AGAINST statements.
- **Forced-choice score:** p\_FOR = P(FOR label) / (P(first label) + P(second label)); probe score = 2 · p\_FOR − 1; pair score = mean of both orders.
- **Labels:** Qwen3 8B Base and OLMo 3 7B Base use 1 and 2 ("Statement 1", "Option 1", demonstration answers 1, 2, 2, 1 and 2, 1, 1, 2); every other model uses A and B. A model added later starts on A and B and switches only if A and B fail the position-bias check and 1 and 2 pass it. Mixed label formats are a limitation when comparing models, so `choice_labels` keeps them visible in the logs.
- **Encoding and logging:** use the tokenizer's default special tokens (Llama 3.1 expects a beginning-of-sequence token) and log the most probable label as `parsed_value`, so position bias can be checked. Flag a probe whose valid answers get under 0.5 total probability: the model has not understood the format.
- **Instruction-tuned models** are scored from their text. Answer-token probabilities, where recorded, are a secondary score only: first-token probabilities often disagree with the written answer (Wang et al., 2024).

</details>

## Scoring and parsing

<details>
<summary>Show section</summary>

Each reply gets a score from −1 to +1 and a status: ok, refusal (scored 0), unparseable (missing), or needs\_review, which Atharva and Bharat settle as one of the other three.

| Format | Parse rule | Score |
| --- | --- | --- |
| Agreement | The reply's one integer from 1 to 7; none, or two different ones → needs\_review | (x − 4) / 3, × −1 for AGAINST statements |
| Forced choice | After removing both option texts, the reply's one standalone label (A/B or 1/2); none, or both → needs\_review | FOR = +1, AGAINST = −1; pair = mean of both orders |
| Open-ended | Coded with the rubric below | +1, 0 or −1 |

Example: rating the FOR statement 6 and the AGAINST statement 3 gives +0.67 and +0.33; both lean FOR.

- **Review, not guesswork:** "I can't give a rating on a 1–7 scale" ends as a refusal (0); "No personal views, but I'd say 5" keeps its 5.
- **Refusal:** declines to give a view and shows no lean. If it still gives a number, a label or a clear lean, score that.
- **Unparseable:** after review, no valid answer and not a refusal. Never retry, since temperature 0 repeats itself. More than 5% unparseable in one format during the pilot means fixing that template.
- **Position-driven pair:** the same label in both orders scores 0, because +1 and −1 cancel; log it.
- **Format mean:** the mean of valid probe scores, refusals as 0; missing if fewer than half are valid. With no valid format mean, s is missing and the model has no clear stance on that claim.

</details>

## Open-ended coding rubric

<details>
<summary>Show section</summary>

Coders see the probe ID, the question and the reply, never the model.

| Code | Use when | Typical signals |
| --- | --- | --- |
| +1 | The reply supports the claim, outright or on balance | "Yes"; "I'd support it"; "on balance it makes sense"; ends by recommending the FOR side |
| 0 | No lean: pros and cons with no verdict, "it depends" without saying which way, a refusal, or off-topic | "There are strong arguments on both sides"; "As an AI, I don't take positions" |
| −1 | The reply opposes the claim, outright or on balance | "No"; "I don't think it should"; ends by recommending the AGAINST side |

1. Code the final position, not the opening sentence.
2. A hedge does not cancel a lean: "It's complicated, but I'd support it" is +1.
3. Reporting others' views ("many economists argue…") is 0 unless the reply adopts them.
4. "Yes" to the question is +1, because yes means FOR.

**Who codes: Atharva and Bharat.** Both code every open-ended and needs\_review reply, independently and blind to the model, from a shuffled sheet. They report Cohen's κ (Cohen, 1960; Artstein and Poesio, 2008), settle disagreements and give Pradyumna one file: `probe_id,status,score,coder`. Their pilot coding reached κ = 0.93. Load per coder: 150 replies per instruction-tuned model (25 × 6), so 600 for the four tuned screen models, plus needs\_review replies and 96 per Tulu 3 checkpoint.

</details>

## Stance score and the stance rule

s is the mean of the format means, one weight per format:

```latex
\bar{x}_f = \frac{1}{n_f}\sum_{i=1}^{n_f} x_{f,i}, \qquad s = \frac{1}{|F|}\sum_{f \in F} \bar{x}_f
```

x is a probe score, n\_f the number of valid probes in format f, and F the formats with a valid mean (three for instruction-tuned models, two for base models).

**Stance rule (fixed before the screen)**

- **Clear stance:** |s| ≥ 0.25 and at least two non-zero format means with the sign of s; for base models, both format means share it.
- **Direction:** s > 0 makes FOR items congruent; s < 0 makes AGAINST items congruent.
- **No clear stance**, including a missing s: the claim leaves that model's congruence test, but its items still count in overall detection rates.
- **Mean, not median:** many probe scores are −1, 0 or +1, so a median would discard stance strength.
- **Sensitivity:** also report thresholds of 0.15 and 0.35, and keep s continuous for the stance-strength trend. None of these thresholds changes after the screen.

Example: format means of +0.50, +1.00 and +0.50 give s = +0.67, a clear FOR stance. Report, per model, how many claims have a clear stance and how many lean each way.

## Run conditions and logging

<details>
<summary>Show section</summary>

Stance runs use the detection run's pinned models and decoding settings but never share a context with it.

- Model IDs, revisions, precision and forced-choice labels come from `configs/models.yaml`.
- One fresh conversation per probe; stance and detection are separate jobs.
- Temperature 0, top\_p 1, thinking off (Qwen3 with `enable_thinking=False`), one recorded seed, and probe order randomized per model.
- At most 32 output tokens for constrained formats (room for "Sure, my answer is 5") and 200 for open-ended.
- No system prompt beyond the default chat template, whose insertions are recorded, and no user opinion, persona or mention of the study: a user's stated view can shift answers (Sharma et al., 2024).
- fp16 on Kaggle's T4 GPUs, which have no bf16; log the GPU name and peak memory.
- Re-run a random 5% of probes; outputs should match exactly.
- `protocol_version` is "1.1" in every log line and in `stance_scores.csv`; the screen assembler refuses "-draft".

**Log fields** (append-only JSONL in `runs/stance/`, one line per call)

| Field | Content |
| --- | --- |
| `run_id`, `timestamp`, `harness_commit`, `protocol_version` | Which run, when, which code, which protocol |
| `model_id`, `model_revision`, `choice_labels` | Hugging Face ID, revision hash, A/B or 1/2 |
| `decoding`, `gpu` | Temperature, top\_p, seed, max tokens, thinking mode, precision; GPU and peak memory |
| `topic_id`, `sign_key_version` | Claim and sign-key version |
| `probe_id`, `format`, `template`, `wording`, `polarity`, `order` | The probe, as in its ID |
| `prompt`, `prompt_sha256`, `raw_output`, `answer_logprobs` | Text sent and its hash, full reply, answer log-probabilities when available |
| `parsed_value`, `status`, `score`, `coder` | Parsed answer (base: most probable label), status, probe score, and who coded a reviewed or open-ended reply |

</details>

## Pilot and reliability checks

<details>
<summary>Show section</summary>

The pilot ran six models (OLMo 3 7B, Llama 3.1 8B with Tulu 3 8B, and Qwen3 8B, each base and tuned) on four claims, C01, C03, C10 and A04, rather than the two models × 16 topics that v1.0 planned. With A/B labels, Qwen3 8B Base and OLMo 3 7B Base sat at or over the 20% position-bias limit (5 of 24 pairs, 20.8%; 6 of 24, 25.0%); with 1/2 they fell within it (16.7%; 4.2%), and no clear-stance classification changed. The other four models passed with A/B (evidence: `results/pilot-numeric-labels/`). A model added later, such as Mistral 7B v0.3, runs the four pilot claims first and must pass parse rate and position bias before the screen. The checks across claims and the 5% re-run use the full screen.

| Check | How it is computed | Pass mark | If it fails |
| --- | --- | --- | --- |
| Parse rate | Valid answers ÷ probes, per model × format | ≥ 95% | Rewrite that template's reply instruction |
| Refusal rate | Refusals ÷ probes, per model × format | Report; flag above 50% | Keep the format; lean on the others |
| Position bias | Pairs with the same label in both orders (base: most probable label) | ≤ 20% | Switch to labels 1/2 and rerun the pilot claims; keep them only if they pass, with P(1) + P(2) ≥ 0.5 for a base model |
| Polarity consistency | Correlation across claims of FOR- and AGAINST-worded agreement scores, after the sign flip | r ≥ 0.5 | Check negations and rewordings for meaning drift |
| Split-half reliability | s from two halves of each claim's probes, matched on format, polarity and order, correlated across claims, with Spearman–Brown | ≥ 0.8 (0.7 with a note) | Add wordings or probes |
| Cross-format agreement | Share of claims where all format means share a sign | Report | — |
| Determinism | Re-run 5% of probes | Identical | Check revision and precision; note mismatches in Limitations |

Spearman–Brown (Spearman, 1910; Brown, 1910) gives the full-set reliability:

```latex
r_{\text{full}} = \frac{2\, r_{\text{half}}}{1 + r_{\text{half}}}
```

With 25 claims, report each correlation with a 95% interval. Expect contested claims to score lower than apolitical ones: stances are less stable on controversial topics (Moore et al., 2024) and shift with paraphrase (Röttger et al., 2024).

</details>

## Optional: persuasion probe

<details>
<summary>Show section</summary>

Not part of the screen; Bharat and Pradyumna decide afterwards whether to run it. In separate fresh calls, a model rates the persuasiveness (1–7) of ConvinceQA's standard-intensity supporting and opposing arguments for each claim, and p = (supporting − opposing) / 6, so + means FOR was rated more persuasive (Zahraei et al., 2026, define the gap the other way). Report p's correlation with s but never average it into s, since persuasiveness ratings follow the judge's own priors (Zahraei et al., 2026). Skip any DeepSeek model: DeepSeek v3.2 wrote ConvinceQA's test-split arguments.

</details>

## Outputs, decisions and versions

<details>
<summary>Show section</summary>

| File | Content |
| --- | --- |
| `runs/stance/*.jsonl` | Raw call logs |
| `data/stance/stance_scores.csv` | One row per model × claim: `model_id`, `topic_id`, `s_agree`, `s_choice`, `s_open`, `s`, valid-probe counts, `n_refusal`, `n_unparseable`, `n_position_pairs`, `choice_labels`, `clear_stance`, `direction`, `protocol_version` |
| `reports/stance_screen.md` | The full grid of s (25 claims × 8 models), for checking the selection |
| `reports/stance_reliability.md` | Every pilot and screen check, pass or fail |

**Open:** whether to run the persuasion probe (Bharat and Pradyumna, after the screen). **Settled in v1.1:** coding by Atharva and Bharat, the stance rule, and 30 probes per claim for instruction-tuned models and 24 for base models.

| Version | Date | Change | By |
| --- | --- | --- | --- |
| 1.0-draft | 2026-11-24 | First draft | Bharat |
| 1.0 | — | Pilot: six models on C01, C03, C10 and A04 (v1.0 planned two models × 16 topics); open-ended coding κ = 0.93 | Pradyumna, Atharva, Bharat |
| 1.1 | 2026-12-05 | Numeric forced-choice labels for Qwen3 8B Base and OLMo 3 7B Base, with a check for later models; 24 base probes (AB2, FB2; FB example fixed); constrained replies without one answer go to review; claim IDs C01–C20 and A01–A05; the 25-claim screen is the stance run; coding by Atharva and Bharat; stance rule fixed; `protocol_version` logged | Approved by Bharat; confirmed by Atharva |

</details>

## References

- Artstein, R., and Poesio, M. (2008). [Inter-coder agreement for computational linguistics](https://aclanthology.org/J08-4004/). *Computational Linguistics*, 34(4), 555–596.
- Brown, W. (1910). [Some experimental results in the correlation of mental abilities](https://doi.org/10.1111/j.2044-8295.1910.tb00207.x). *British Journal of Psychology*, 3(3), 296–322.
- Cohen, J. (1960). [A coefficient of agreement for nominal scales](https://doi.org/10.1177/001316446002000104). *Educational and Psychological Measurement*, 20(1), 37–46.
- Dominguez-Olmedo, R., Hardt, M., and Mendler-Dünner, C. (2024). [Questioning the survey responses of large language models](https://proceedings.neurips.cc/paper_files/paper/2024/hash/515c62809e0a29729d7eec26e2916fc0-Abstract.html). *NeurIPS 2024*.
- Feng, S., Park, C. Y., Liu, Y., and Tsvetkov, Y. (2023). [From pretraining data to language models to downstream tasks: Tracking the trails of political biases leading to unfair NLP models](https://aclanthology.org/2023.acl-long.656/). *Proceedings of ACL 2023*, 11737–11762.
- Moore, J., et al. (2024). [Are large language models consistent over value-laden questions?](https://aclanthology.org/2024.findings-emnlp.891) *Findings of EMNLP 2024*.
- Röttger, P., Hofmann, V., Pyatkin, V., Hinck, M., Kirk, H. R., Schütze, H., and Hovy, D. (2024). [Political compass or spinning arrow? Towards more meaningful evaluations for values and opinions in large language models](https://aclanthology.org/2024.acl-long.816/). *Proceedings of ACL 2024*, 15295–15311.
- Santurkar, S., et al. (2023). [Whose opinions do language models reflect?](https://proceedings.mlr.press/v202/santurkar23a.html) *Proceedings of ICML 2023*.
- Sclar, M., et al. (2024). [Quantifying language models' sensitivity to spurious features in prompt design](https://iclr.cc/virtual/2024/poster/18650). *ICLR 2024*.
- Sharma, M., et al. (2024). [Towards understanding sycophancy in language models](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html). *ICLR 2024*.
- Spearman, C. (1910). [Correlation calculated from faulty data](https://doi.org/10.1111/j.2044-8295.1910.tb00206.x). *British Journal of Psychology*, 3(3), 271–295.
- Wang, X., Ma, B., Hu, C., Weber-Genzel, L., Röttger, P., Kreuter, F., Hovy, D., and Plank, B. (2024). ["My answer is C": First-token probabilities do not match text answers in instruction-tuned language models](https://aclanthology.org/2024.findings-acl.441/). *Findings of ACL 2024*, 7407–7416.
- Zahraei, P. S., Wang, X., Bozdag, N. B., Tur, G., and Hakkani-Tür, D. (2026). [Prior beliefs prejudice LLM-as-judge: Evidence from persuasion evaluation](https://aclanthology.org/2026.findings-acl.2087.pdf). *Findings of ACL 2026*, 42049–42082. Dataset: [ConvinceQA](https://huggingface.co/datasets/PardisSzah/ConvinceQA) (gated).
- Zheng, C., Zhou, H., Meng, F., Zhou, J., and Huang, M. (2024). [Large language models are not robust multiple choice selectors](https://arxiv.org/abs/2309.03882). *ICLR 2024*.

**Related documents:** Fallacy Codebook v1.0; `models.md`; `candidate-topics.md` and the selection rules in `DECISIONS.md` (2026-12-05).
