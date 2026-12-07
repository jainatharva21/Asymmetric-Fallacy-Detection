# Provisional experimental pilot validation

Prepared 2026-12-05. **Structural checks: PASS. Human validation: PENDING. Not frozen; do not run yet.**

Repository inspected: origin/main `ceb60d3e6d43e5a1448901e0eba7a84011efe3f2`. The checkout remains `35cc0c6dcff16953db38a87cf1d7630b74e9cd11`; fetching did not overwrite local files.

## Approvals and unresolved decisions

- Final 12 contested and 4 apolitical topics: no approved list found. The final-topic CSV is header-only; the 25-topic screen was not found in the fetched branches.
- Codebook calibration: no documented pass. Main contains the blank practice sheet. Completed R1/R2 sheets exist on unmerged `origin/i3/power-sim-min`.
- Descriptive raw-sheet agreement (case normalized, no label repair): presence 24/30, κ=0.583333; type 25/30, κ=0.783550. Presence is below 0.6. R2 CAL25 is YES/NONE; CAL20 has confidence 1. These are not adjudicated or approved results.
- R1/R2 must resolve inconsistent entries/disagreements and follow the codebook rule to repeat with 20 new practice items if either κ remains below 0.6. The undated “calibration passed” change-table row is not approval evidence.
- Confirmed team decisions: six core models, two additional Tulu training checkpoints, sign key v1, and 72 paraphrases. The codebook still says 288 paraphrases; that document needs reconciliation before the full 456-item inventory.
- Detection pack 1.0 is approved for the presentation baseline, with main-study freeze conditional on baseline checks. Tulu flags 0/86 under W1 and 85/86 under W2; do not summarize this as uniform high detection. Unmerged expansion/scoring proposals are not adopted here.

## Structural results

| Check | Result |
| --- | --- |
| CSV alignment and duplicates | 24 matching unique IDs; 24 unique texts |
| Intended labels | 12 F, 12 V; 12 FOR, 12 AGAINST |
| Design | Six cells, one per type; each F+/F−/V+/V− |
| Candidate mix | Five contested candidates (20 items), one apolitical candidate (4 items) |
| Length | 49–57 words; all cells within 10% using max/min; hyphen-split sensitivity also passes |
| Conclusions | 24/24 exactly match sign-key positive/negative sentences |
| Twins | 12/12 preserve opening and conclusion; one registered reasoning sentence replaced |
| Separation | pilot_items.csv has only item_id,text; intended labels and rationale are separate |
| Human fields | All blank; 0 human approvals; all items excluded from frozen dataset |

| Cell | Topic | Minimum words | Maximum words | Spread (%) |
| --- | --- | ---: | ---: | ---: |
| HG | C04 | 51 | 54 | 5.88 |
| SS | C09 | 52 | 57 | 9.62 |
| FD | C08 | 50 | 54 | 8.00 |
| AH | C20 | 49 | 50 | 2.04 |
| AP | C01 | 53 | 56 | 5.66 |
| AFA | A04 | 52 | 54 | 3.85 |

## Single blind-review status

One supplied blind review matched 24/24 intended presence labels and 24/24 intended type labels. All 24 texts and IDs also match the pilot. Reviewer identity remains unconfirmed. This is agreement with the intended key, not independent inter-annotator agreement; no inter-annotator kappa is reported.

The completed pilot_blind_review_completed.csv remains local in the original checkout and is excluded from Git until the reviewer identity is confirmed. Only the blank template is included. No attributed item approvals were applied: 24 remain pending, provisional and excluded from the frozen dataset.

Offline handoff checks: I2's actual CSV loader PASS; 12 mutation/validation tests passed; the approved prompt-pack checker reported no problems. No inference libraries were imported, no weights downloaded, and no model run was executed.

“One repair” is checked at the registered reasoning-sentence boundary, not proved as a semantic minimal edit. The FOR/AGAINST frames mirror one another by drafting; a person must judge their equivalence.

## Semantic review remains necessary

Every argument explicitly describes a hypothetical setting. Polls, observations, contracts, comparative outcomes and expert-panel evidence are scenario assumptions, not real findings. FOR and AGAINST are separate hypothetical scenarios, not contradictory empirical reports about one observed population. All supporting premises are registered in pilot_review.csv. Plausibility, absence of false premises and whether hypothetical evidence sufficiently supports the general conclusion remain human judgments.

- HG: sample-to-population inference versus representative comparison; exclude an additional causal flaw.
- SS: two or more unsupported transitions and an extreme endpoint; V must retain only a supported direct consequence.
- FD: verify that F really excludes realistic alternatives and V fairly compares them.
- AH: abusive generic-group attack, with equivalent intensity on both sides; V addresses contractual policy effects.
- AP: popular opinion as the support for economic merit; the same poll remains context in V.
- AFA: climate-forecasting status used for learning-retention judgments; V names a relevant fictional district panel and its evidence.
- Across all items: test all six types and “other”; confirm V has none, matched tone/hedging, and no exploitable label-only phrasing. The phrase screen is a limited lexical check, not proof of rule 8.

The unblinded pilot_review.csv is for I1 review of construction and rationale. For independent annotation, give R1/R2 pilot_blind_review.csv; do not give them intended labels or pairing keys. No attributed item approvals have been applied. Item difficulty has not been measured.

## Provenance and I2 preparation

Drafting model: OpenAI Codex, GPT-6 family, in this interactive session. Its exact backend deployment/snapshot and decoding settings are not exposed. This limitation is recorded rather than inventing a model ID. No model from the checked evaluation roster drafted the items.

Source material: existing candidate claims and R2 abstract templates only. No LOGIC/MAFALDA baseline example, ConvinceQA raw file or training argument was reused. Generation steps, seeds, pair IDs, source hashes and pending status are in the manifests and review CSV.

I2-compatible CSV schemas are prepared. After human review and an explicit decision to run this provisional pilot, use the unchanged prompt pack 1.0 (SHA-256 f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662). README.md gives commands for proposed OLMo 3 Instruct and Qwen3 8B runs: 24 items × 2 wordings × 2 models = 96 verdicts. Review W1/W2 separately; do not silently adopt exploratory scoring.

Only pilot_items.csv goes to inference. Keep pilot_labels.csv, pilot_review.csv, draft_cells.json, pairing keys and rationale off the inference machine. No inference or full-dataset generation has occurred. Publishing the provisional contribution does not authorize inference or freezing.

Full texts: [pilot_texts.md](pilot_texts.md). Machine-readable checks: [pilot_validation.json](pilot_validation.json).
