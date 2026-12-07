# I1 readiness audit — 2026-12-06

**Full item generation cannot begin until the final topics, exact claim wording and drafting model are approved.** No committed approved final 12 contested + 4 apolitical topic selection, or complete 25-topic stance grid, was found in the fetched GitHub branches. This is distinct from the completed pilot diagnostics reported by I1. This document records the preparation audit; the subsequent pipeline-only pull request records publication status.

## Git and pull requests

- Fetched `origin/main`: `abbc660ef16e8d18319fc6678ba747d834146e62`. The original checkout remains on local `main` at `35cc0c6`; existing uncommitted/untracked work was preserved. Review used committed snapshots, without checking out over those files.
- [PR #11](https://github.com/jainatharva21/Assymetric-Fallacy-Detection/pull/11): open, not merged, not Draft. Head `773a8831c59bb9d19ffd76613d7461fd238d0657`, base `main`.
- [PR #14](https://github.com/jainatharva21/Assymetric-Fallacy-Detection/pull/14): open Draft, not merged. Head `75b8a26f905511022aafa156a75a1d3e0ebe438b`, base `i1/experimental-pilot-24`. It still depends on #11; no PR was edited or merged in this audit.
- Bharat's completed review is present at #14's head: exactly eight matching v0.2 IDs, all eight one-line notes present, reviewer R2, 8/8 agreement on intended presence/type/side. Seven confidences are 3/3; **P016_v02 is 2/3**. The original review wording was not altered. These records satisfy that review's annotation fields, but a single review does not establish independent inter-annotator agreement for v0.2 or for the future dataset.

## Confirmed methodology

R2's `Fallacy Codebook v1.md` is approved v1.0, dated 2026-12-05. R1/R2 calibration passed: presence κ≈0.66, type κ≈0.78. It clears the six definitions/templates for writing. SHA-256: `da85c7d77b748917c11d730c0bfc211e438c42e172a8315412ba5d302ebfd39d`.

The team decision log and codebook confirm **72** same-side paraphrases, one per core cell, with 18 source selections each of F+, F−, V+ and V−. The earlier 288-paraphrase entry is historical and superseded.

Latest committed selection rules use eight screening models, adding Mistral 7B v0.3 base/Instruct to OLMo, Llama/Tulu and Qwen pairs. Tulu SFT/DPO run only on final topics. Eligible contested topics require ≥5/8 clear stances, then minority-vote/strength/topic-ID ranking and ≥3 topics of each majority direction. Select four controls by the recorded rules. Neutral or missing responses do not count as votes. Sign key v1 is confirmed; failed polarity consistency means exclusion, rather than post-screen rewriting.

Main's latest decision also uses paired-wording W1 minus W2 Yes/No log-odds for detection across models, with >0 classified as a fallacy flag. This changes downstream scoring; the dataset pipeline does not run it or alter I2's runner.

## Missing topic evidence

`I1 Data/data/final_topics_TEMPLATE.csv` contains its header and **zero rows**. `stance_screen_results_TEMPLATE.csv` likewise contains **zero rows**. Candidate topic/sign-key artifacts and four-topic stance-pilot outputs are not the full 25-topic screen or an approved final selection. No actual final selection artifact was found on the fetched branches. R2 codebook approval and sign-key approval do not substitute for topic-selection approval.

Generation prerequisites are the actual 25×8 screen, named final selection approval applying the ranking/balance/polarity rules, R2's final claim signoff, and a pinned drafting model outside the evaluation set. The new `inputs/` templates remain pending; no approver, result or topic selection has been invented. The hash-bound approval JSON is a proposed pipeline record format, not an already adopted team decision.

## Diagnostic evidence and FD lessons

I1 reports the v0.2 two-model diagnostic is complete and that the FD repairs eliminated false alarms. That report is retained as **user-reported**. I did not find its new raw or summary artifacts in the fetched commits or local project files. PR #14's description still says the new diagnostic has not run, so it is stale relative to I1's report. Committing/linking the actual run IDs, model pins, prompt/scoring hashes and results would resolve the provenance gap; no external PR text was changed here.

The drafting requests incorporate the reviewed FD repair principles without copying pilot texts. They compare realistic alternatives under comparable requirements and use relevant costs/reasons, while retaining an identifiable exclusion error in F versions. AFA keeps R2's authority/evidence distinction. Both pilot versions are pinned exclusion sources for exact/near-copy checks; human freshness review is still necessary.

## Prepared I1 infrastructure

The new `experimental_dataset_pipeline/` folder contains a gated CLI, configuration/seeds, approval and drafting templates, pinned source registry, audit records and tests. It supports 288 core + 96 controls + 72 paraphrases, separate model inputs/intended labels/blind annotation, private provenance, factual/semantic review sheets and structural reports. The proposed annotation allocation gives each coder 274 items, including 92 shared items.

Twenty infrastructure tests passed, including a complete export of synthetic token fixtures and the actual committed I2 CSV loader without inference imports. The real current-repository preparation gate blocks before creating outputs. Semantic judgments and all future annotation fields remain pending. There are **zero newly drafted experimental arguments**, no production run/selection instantiated and no freeze. Preparation made no commit or push; the subsequent pipeline-only contribution is published separately. All contribution files are confined to this new I1 folder.

Machine-readable evidence is in `repository_audit.json`, `source_registry.json` and `readiness_report.json`. The next task is to obtain and record the full screen and approved final selection; then choose the pinned drafting model and run the gated preparation workflow described in [README.md](README.md).
