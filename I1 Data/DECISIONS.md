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
