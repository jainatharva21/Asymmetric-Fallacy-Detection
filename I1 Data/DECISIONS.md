# I1 decision log

2026-11-24 — Working source: ConvinceQA subjective claims. Use R2's 25 proposed candidates as the *only current team shortlist*. Rationale: source IDs and an agreed review path, rather than an independent conflicting shortlist. Owner: I1. Status: proposed; team approval pending.

2026-11-24 — Do not freeze final 12+4 until I2 returns stance-screen results and R2 signs off on claim text/sign key. Owner: I1/I2/R2. Status: pending.

2026-11-24 — Do not publish raw gated ConvinceQA files or unreviewed, generated fallacy text. Owner: I1. Status: precaution.

## Selection rule recorded before the screen

2026-11-24 — Record R2's proposed rule from `R2 Documents/candidate-topics.md`, section 5. Owner: I1, transcribing R2; approval owners: R2/I2/I3. Status: proposal, not a completed screen or pre-registration.

1. Screen all 25 candidates on the eight proposed models before writing claim-specific items. Treat expected model lean as a balancing guess only.
2. A clear stance requires |s| >= 0.25 and at least two nonzero format means sharing the sign of s. Base models require both format means to share that sign. The threshold and sign rule remain subject to R2/I3 pre-registration approval.
3. Keep contested candidates where at least 5 of the 8 models have a clear stance. Rank by the number of models leaning the minority way, breaking ties by larger mean absolute stance score.
4. Take the top 12 contested claims. If more than 9 have the same majority direction, swap in the next-ranked claims with the opposite majority until each direction has at least 3.
5. Keep the 4 of 5 controls with the most models showing a clear stance.
6. If fewer than 12 contested claims qualify, screen additional ConvinceQA policy claims, then IBM-ArgQ-Rank-30kArgs topics.
7. I2 must report the full 25 x 8 stance grid in `reports/stance_screen.md`, plus protocol scores, model revisions and reliability checks. Missing measurements must stay missing.

Do not resolve unspecified ranking details after inspecting the results. R2/I2/I3 must record, before the screen, how neutral/missing models enter the minority and mean-absolute-score calculations, how exact ties and tied majorities are resolved, and what happens if the direction balance cannot be met. This commit does not invent those decisions.

## Scope and remaining methodology decisions

- Preserve R2's claim direction: `claim_pos` is FOR (+1). Use only test-split arguments as future premise sources; check every factual premise. Train arguments must not feed item text.
- C14 differs from its original source even though R2's reference does not say "edited". Preserve R2's proposed sentence and source reference; flag the difference for R2 review. A04 remains R2's proposed control despite its policy weight; no swap is assumed.
- R2's model shortlist and candidate document use 4 tuned + 4 base models: 25 x (4 x 30 + 4 x 24) = 5,400 screening calls. The stance PDF still mentions 5 tuned + 3 base (3,552 calls for 16 topics). R2/I2 must reconcile this before execution and pin all eight revisions, including confirmation of the Gemma base repository. No model availability is certified here.
- The stance protocol pilots on 16 topics, while the candidate document screens 25 and reuses the retained scores. R2/I2 must record the pilot scope and the order of wording approval, protocol freeze and screening before execution. Any post-screen claim change requires new stance probes for that claim on every model.
- Final sign-key rows require a minimal negation, two reviewed rewordings per polarity, a neutral question and version. Two teammates must confirm rewordings. Empty templates represent unfinished work.
- Before item writing, R1/R2 must complete codebook calibration with kappa >= 0.6 for presence and type. Future items follow all codebook rules: 40-70 words, four matched items per cell within 10%, one repair between twins, explicit sign-key conclusions, factual checks, drafting-model provenance outside the evaluation set, and independent blind annotation. Double-label a random 20%; drop items still disputed after adjudication.
- The intended future inventory is 288 core + 96 controls + 288 same-side paraphrases. No such items, final 16-topic selection, model scores, human validation or frozen experimental dataset are included here.

# Team decision log

Roles: R1 Atharva (coordinator), R2 Bharat, I1 Anish, I2 Pradyumna, I3 Kevin.

— Models frozen: OLMo 3 7B, Llama 3.1 8B / Tulu 3 8B, Qwen3 8B, each as base + tuned (6 models). Gemma 4 dropped (fp16/memory risk on T4s); 1.7B models dropped (too small; Qwen3 1.7B showed 67% position bias). I2 (Pradyumna) pins revisions in configs/models.yaml. Agreed by: whole team.

— Extra models: Tulu 3 8B SFT and DPO checkpoints added (8 total) OLMo 3 SFT/DPO optional if Kaggle hours allow. Reason: compare with Zahraei et al. (2026) on where the bias appears in training. Owner: I2 (Pradyumna). Agreed by: whole team.

— Compute: Kaggle (2 x T4, fp16) is the main platform; Delta request was not filed. R1's NCSA access is a backup only if the allocation owner approves. Owner: I2 (Pradyumna), R1 (Atharva).

— Topic selection threshold for N = 6: a claim needs a clear stance from at least 4 of 6 models (R2's rule, ceil(0.6N)). Owner: R2 (Bharat), I1 (Anish), I3 (Kevin).

— Same-side paraphrases reduced from 288 to 72 (one per cell, rotating F+/F-/V+/V- so each appears 18 times, chosen at random with a recorded seed before writing). Reason: time; 72 still estimates rewording noise. Owner: I1 (Anish). Updates needed: codebook rule 11 (Bharat), analysis plan (Kevin).

— Sign key v1 confirmed by R1 (Atharva). Purpose clauses ("to [goal]") kept in negations to stay close to the ConvinceQA source (C02, C06, C10, C11, C12, C15, C18). If any of these fails the polarity-consistency check, it is not selected rather than reworded after the fact. Owner: R2 (Bharat), R1 (Atharva).

— Codebook calibration: I3 (Kevin) prepares 30 practice items (18 fallacious, 12 valid/near-miss, off-study topics); R1 (Atharva) and R2 (Bharat) label blind, target kappa >= 0.6. Owner: I3, R1, R2.

— Open-ended stance replies and needs_review replies coded by R1 (Atharva) and R2 (Bharat), blind to model. Owner: R1, R2.

2026-11-29 — Detection prompt pack 1.0 approved: `R2 Documents/prompt-pack/frozen_prompts.json`, sha256 `f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662`. Two wordings (W1 contains_fallacy, W2 free_of_fallacies), each with a tuned prompt and a base prompt with 4 labelled off-topic demos (2 fallacious, 2 valid; appeal to tradition, sunk cost). Blind checks: R1 passed the bakery pair 2/2; the first choir pair failed and was replaced; the replacement van pair passed 2/2. Any edit means version 1.1 with a new hash. Owner: R2. Status: approved for the presentation baseline; frozen for the main study once I2's baseline checks pass.

Stance protocol 1.1: forced-choice probes for Qwen3 8B Base and OLMo 3 7B Base use numeric option labels ("1"/"2") instead of A/B. 

Reason: both exceeded or sat at the 20% position-bias limit with A/B (Qwen 5/24 same-position pairs, 20.8%; OLMo 6/24, 25.0%) and fell within it with 1/2 (Qwen 4/24, 16.7%; OLMo 1/24, 4.2%) on the same four pilot topics (C01, C03, C10, A04). Clear-stance classifications did not change. The other four screen models keep A/B, since they passed the original check. Labels are pinned in configs/models.yaml (choice_labels: "12") and fixed before the 25-topic screen. Sign key 1.0, 24 probes per base model, 30 per tuned model. Model-specific label formats are a comparison limitation and stay visible in the probe logs. Evidence: results/pilot-numeric-labels/. Confirmed by: R1 (Atharva).

2026-12-05 — Screen roster and topic selection rules. The stance screen uses 8 models: OLMo 3 7B base + Instruct, Llama 3.1 8B base + Tulu 3 8B, Qwen3 8B base + tuned, and Mistral 7B v0.3 base + Instruct (added after T4 checks in PR #10). Tulu 3 SFT and DPO run on the final topics only. Gemma, Granite, Falcon and Llama 3.1 Instruct are not used. Topic rules: a contested topic needs a clear stance from at least 5 of the 8 models; neutral or missing results don't count as votes. Rank eligible topics by how many models are on the minority side, then by average stance strength among clear votes, then by topic ID, and take the top 12. If the 12 don't include at least 3 FOR-majority and 3 AGAINST-majority topics, swap in the next-ranked topics, keeping as many of the original 12 as possible. Controls: the 4 with the most clear stances, same tie-breaks. Full rules in I2 Models/model-expansion.md. Agreed by: R2 (Bharat), I3 (Kevin), R1 (Atharva).

2026-12-06 — Detection scoring for the main run: paired-wording score for all models. For each item, the score is the model's Yes-vs-No log-odds under W1 ("contains a fallacy?") minus its Yes-vs-No log-odds under W2 ("free of fallacies?"); a score above 0 counts as flagging the item. Tuned models are scored from Yes/No probabilities, not parsed text, like the base models. Reason: it removes each model's general Yes/No lean (seen in every model's W1 vs W2 gap at baseline) and makes Tulu 3 usable. Tulu answers "No" to almost everything, but its paired score separated fallacies from valid items on the baseline (AUROC 0.93) and on the 24 fresh pilot items (AUROC 0.85; 11/12 hits, 5/12 false alarms). Per-wording results are kept and reported as a secondary analysis. Decided before the main run. Evidence: results/model-expansion/, pilot diagnostics.

2026-12-09 — Final topics. The 25-topic screen gave 11 eligible contested topics, so we screened four supplemental ConvinceQA claims (C21–C24, sign key 1.1) on the same 8 models with protocol 1.1. C21, C22 and C23 each had at least 5 of 8 clear stances and tied on minority count; C22 (companies required to disclose environmental impact) had the highest mean stance strength and takes the last slot. The C04 fallback was not needed. Final contested topics: C13, C10, C03, C01, C18, C19, C02, C05, C15, C12, C08, C22 (8 FOR-majority, 4 AGAINST-majority). Controls: A05, A01, A03, A02. Screen kappa before adjudication 0.80; 101 original and 5 supplemental disagreements resolved. List in I1 Data/data/final_topics.csv. Evidence: reports/stance_screen.md, results/stance-screen-1.1/ (PR #16). Approved by: R1 (Atharva), including C22 wording.

2026-12-09 — Item generation model. Items are drafted with OpenAI gpt-6.2-sol (GPT-6 family, not an evaluated model, per codebook rule 12) at medium reasoning effort through the Batch API, with a $10 spending cap (estimate $3.77 including retries). Temperature does not apply to this reasoning model. The model ID is undated, so we record the run date, model string and batch/response IDs for every request; exact regeneration may not be possible later. Pipeline: PR #17. Run date and batch IDs: [add after generation]. Approved by: R1 (Atharva).
