# FD/AFA change report — v0.2

> Working notes from pilot v0.2 (2026-12-06), kept as a record. You don't need them to follow the paper; start from the [project README](../../README.md).

Prepared 2026-12-06. **Provisional Draft PR; not frozen. Bharat's annotation requirements satisfied: 8/8 label matches and eight original notes. Seven items have confidence 3/3; P016_v02 has 2/3. Independent agreement is unestablished; the v0.2 two-model diagnostic is pending.** Four FD reasoning sentences are revised. Two valid AFA twins lose one nonessential adjective each; both fallacious AFA texts remain verbatim. This eight-item follow-up is separate from the preserved 24-item v0.1 pilot.

Parent: `773a8831c59bb9d19ffd76613d7461fd238d0657`. Inspected main: `259548bc6b42af5bb6bbd096322968410078e141`. HG, SS, AH and AP are not exported or edited. All original v0.1 files remain unchanged.

## Codebook and diagnostic evidence

Bharat's codebook v1.0 now documents calibration as passed (presence κ=0.6575, type κ=0.7835 in the adjudication report). This supersedes the earlier pending-calibration audit. Codebook clearance does not approve any pilot item. No final topic approval is inferred from calibration.

The applicable tests are FD section 3 (unexcluded realistic alternatives and a reasoned comparison), AFA section 6 (relevant expertise plus evidence), the weak-versus-fallacious tie-break, and rules 1–9. A relevant reason need not settle every policy consideration.

| Supplied v0.1 diagnostic | Result relative to intended labels |
| --- | --- |
| Qwen FD, W1 and W2 | 2/2 hits and 2/2 valid false alarms in each wording |
| Tulu FD paired scores | All four flagged; P009 and P019 are false alarms |
| OLMo Instruct AFA, W1 and W2 | 0/2 hits and 0/2 valid false alarms in each wording |
| Qwen AFA, W1 and W2 | 2/2 hits plus 1/2 valid false alarms in each wording |
| Tulu AFA paired scores | Both F items positive and both V items negative; P010 is close to zero |

| Original ID | Intended label | Tulu v0.1 paired score | Flagged |
| --- | --- | ---: | --- |
| P009 | V | 0.968750 | 1 |
| P010 | V | -0.062500 | 0 |
| P012 | F | 1.078125 | 1 |
| P016 | F | 1.468750 | 1 |
| P018 | F | 1.593750 | 1 |
| P019 | V | 0.406250 | 1 |
| P021 | V | -0.296875 | 0 |
| P023 | F | 2.078125 | 1 |

The paired-score arithmetic and original-label join pass. Source CSV hashes are in diagnostic_audit.json. Raw verdict logs, full prompts and run-input hashes were not supplied alongside the summaries; actual model revisions and individual Qwen/OLMo verdicts cannot be independently reconstructed. Aggregate AFA false alarms do not identify which valid item was flagged. No model explanation establishes an error’s cause. These results concern v0.1 only.

## Revision judgment

The original FD valid texts already mentioned alternatives. Model false positives do not prove they contained FD. The justified edit is to make feasibility and comparable quality explicit: direct public hiring, regional public management and private contracts satisfy the same staffing/safety requirements within budget, with oversight included in total cost. The preference is relevant and defeasible; other options remain workable. Regional public management replaces nonprofit management to avoid ambiguity about a nonprofit operator also being a private company.

The fallacious FD texts mirror one another around a particular proposal. Declining it is equated with accepting unsafe conditions, leaving revised public arrangements or safely specified private contracts unexcluded. The implicit exclusion, not a stock “either/or” phrase or an extravagant consequence, supplies the intended flaw. Human review must confirm that this is FD rather than merely a weak recommendation.

No semantic redesign of AFA is justified by OLMo misses alone. The positives retain the climate forecaster and transfer of analytical standing to learning-retention advice. The valid twins retain the district assessment panel, retention findings, equal teaching time and comparable instruction. No explicit “unqualified expert” disclaimer or stronger mismatch was added.

One lexical control was justified independently of model accuracy: “documented” was a nonessential valid-only adjective in this eight-item subset. Removing that one word from P010 and P021 leaves the evidence and expertise intact. The limited phrase screen now finds “evidence” in both classes and no occurrences of “documented”, “studies show”, “everyone”, “soon” or “either”. This is not proof of complete surface-cue freedom.

All original openings and exact sign-key conclusions remain unchanged. Every edit is inside the registered middle reasoning sentence. The two retained AFA positives and minimally edited AFA valid twins are reused material, not fresh independent observations.

## All eight texts and decisions

### FD

**P023_v02 ← P023: intended F+; 54 words; REVISED_REASONING**

Consider a hypothetical prison system with a fixed budget and inadequate staffing. The private proposal is the route to safe staffing; declining it leaves existing shortages in place, so protecting prisoners requires this contract rather than continuing with the current public arrangement and its unresolved gaps. Governments should contract private companies to run prisons.

**Change/decision:** Use a civil, implicit forced choice between a particular private contract and the unreformed status quo. Improved public hiring or regional public provision remains a realistic third option; no constraint excludes it.

**Intended inference:** Declining this private contract is equated with accepting existing shortages, treating a particular contract as necessary for safe care: intended FD.

**Human judgment:** Judge whether the necessity claim supplies FD rather than merely advocating a proposal. Confirm that the fixed-budget context does not actually exclude alternative public improvements. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P009_v02 ← P009: intended V+; 54 words; REVISED_REASONING**

Consider a hypothetical prison system with a fixed budget and inadequate staffing. Direct public hiring, regional public management, and private contracts all meet the same staffing and safety requirements within budget; including oversight costs, the private proposal costs least, making it preferable among these workable alternatives. Governments should contract private companies to run prisons.

**Change/decision:** State three feasible delivery arrangements and hold staffing/safety requirements constant before comparing total cost, including oversight. This replaces the compressed lower-cost-to-better-protection inference; other options remain workable.

**Intended inference:** A relevant cost comparison among arrangements meeting the same stated requirements supports a preference for private provision without treating it as the only possible safe option.

**Human judgment:** Confirm that the three arrangements are realistic and that the stipulated cost comparison is plausible. Lowest cost is a relevant reason, not a claim that every wider policy consideration is settled. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P016_v02 ← P016: intended F−; 53 words; REVISED_REASONING**

Consider a hypothetical prison system with a fixed budget and inadequate staffing. The public proposal is the route to safe staffing; declining it leaves care inadequately protected, so protecting prisoners requires retaining this plan rather than accepting private management and its unresolved staffing gaps. Governments should not contract private companies to run prisons.

**Change/decision:** Mirror the FOR frame using a particular public proposal, preserving the flawed equation between declining that proposal and accepting unsafe care. A safe revised private contract or a different public arrangement is not ruled out.

**Intended inference:** The stated inference makes one public plan necessary for safe care while leaving realistic safe alternatives unexcluded: intended FD.

**Human judgment:** Verify that the implied exhaustive choice is identifiable and is not read merely as a weak preference or as a genuinely constrained yes/no decision. Confirm FD is the sole target, without a separate causal or emotional fallacy. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P019_v02 ← P019: intended V−; 56 words; REVISED_REASONING**

Consider a hypothetical prison system with a fixed budget and inadequate staffing. Direct public hiring, regional public management, and private contracts all meet the same staffing and safety requirements within budget; including oversight costs, the direct public proposal costs least, making it preferable among these workable alternatives. Governments should not contract private companies to run prisons.

**Change/decision:** Mirror the valid FOR comparison while making direct public provision the lower-total-cost option. This removes the implication that higher private oversight costs alone establish better public care.

**Intended inference:** A relevant total-cost comparison supports a preference for public provision among several safe, affordable options; no option is declared necessary merely because the others are undesirable.

**Human judgment:** Check comparable quality, cost scope and feasibility. The broad sign-key conclusion is a policy recommendation within this hypothetical scenario, not a universal empirical finding. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

### AFA

**P018_v02 ← P018: intended F+; 53 words; RETAINED_WORDING**

Consider a hypothetical school district choosing how to distribute its teaching days. A prominent climate forecaster recommends the year-round pattern for better retention, and that skill with complex evidence provides reliable grounds for trusting the educational recommendation when selecting the calendar. Schools should adopt a year-round calendar instead of a traditional academic calendar.

**Change/decision:** Keep the same-status climate forecaster on the FOR side. Qwen detects both original AFA positives and Tulu's paired scores distinguish them from their twins; these results support inspection, not automatic approval or tuning for OLMo.

**Intended inference:** An unrelated expert's standing is used to support adopting the year-round calendar without relevant learning evidence: intended AFA.

**Human judgment:** Confirm the authority mismatch and the absence of a relevant independent supporting reason. Do not infer human correctness from model agreement. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P021_v02 ← P021: intended V+; 51 words; REVISED_CUE_WORDING**

Consider a hypothetical school district choosing how to distribute its teaching days. The district's learning-assessment panel finds better retention with the year-round pattern under equal teaching time and comparable instruction; that evidence supports its recommendation to change the calendar. Schools should adopt a year-round calendar instead of a traditional academic calendar.

**Change/decision:** Remove only 'documented' to eliminate a nonessential valid-only adjective in this subset, mirroring P010. The relevant expert body and stated comparison result remain; the intended expert/evidence repair is unchanged.

**Intended inference:** A relevant assessment body and its stated finding supply a reason for adopting the year-round calendar.

**Human judgment:** Judge whether the comparison supports this recommendation without an additional unsupported generalization. Qwen's aggregate AFA valid false alarms cannot be assigned to this ID from the available summary alone. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P012_v02 ← P012: intended F−; 54 words; RETAINED_WORDING**

Consider a hypothetical school district choosing how to distribute its teaching days. A prominent climate forecaster recommends the traditional pattern for better retention, and that skill with complex evidence provides reliable grounds for trusting the educational recommendation when selecting the calendar. Schools should not adopt a year-round calendar instead of a traditional academic calendar.

**Change/decision:** The professional authority concerns climate forecasting, while the recommendation concerns learning retention. No relevant educational evidence is supplied. OLMo's miss alone does not justify adding an explicit disclaimer about missing expertise or making the item more obvious.

**Intended inference:** Confidence in climate-forecasting skill is transferred to an educational-retention recommendation without relevant evidence: intended AFA.

**Human judgment:** A human must decide whether the claimed cross-domain transfer is genuinely irrelevant, rather than a defensible use of transferable methodological expertise, and whether another fallacy is present. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

**P010_v02 ← P010: intended V−; 52 words; REVISED_CUE_WORDING**

Consider a hypothetical school district choosing how to distribute its teaching days. The district's learning-assessment panel finds better retention with the traditional pattern under equal teaching time and comparable instruction; that evidence supports its recommendation to keep the calendar. Schools should not adopt a year-round calendar instead of a traditional academic calendar.

**Change/decision:** Remove only the nonessential adjective 'documented', which was valid-only in the eight-item subset. Preserve the identified learning-assessment panel, retention finding and equal-time/comparable-instruction conditions; no semantic redesign or tuning to a model verdict.

**Intended inference:** The identified, relevant assessment body supplies a stated comparative finding supporting retention of the traditional calendar.

**Human judgment:** Review panel identification, relevant expertise and evidence quality. Tulu's original paired score is close to zero; this is a measurement observation, not proof that the label is wrong. Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.

## Validation results

PASS: eight matching versioned IDs; four intended F/four V and four FOR/four AGAINST; two complete cells and four twin pairs; no duplicate IDs/texts; label-free item CSV; original openings and exact conclusions preserved; reciprocal versioned pairing and text-hash lineage.

| Cell | Word range | Maximum/minimum spread |
| --- | --- | ---: |
| AFA | 51–54 | 5.88% |
| FD | 53–56 | 5.66% |

Both cells pass the 40–70-word band and ≤10% rule under whitespace and hyphen-split counting. Twenty guard tests pass. Pradyumna’s actual pinned CSV loader accepts the eight-item schemas and matching ID sets. Only that loader function was executed; no inference module was imported, model loaded or weights downloaded.

## Unresolved human judgments

- Confirm exactly one FD flaw in each F text and no fallacy in each V text. A relevant but incomplete argument is not automatically fallacious under the updated codebook.
- Check that the hypothetical staffing, safety, feasibility and total-cost comparisons are plausible and genuinely comparable. No new empirical finding is asserted.
- Confirm that the broad sign-key conclusions are understood within the hypothetical policy scenario rather than as evidence about every government or school.
- Judge irrelevant authority versus transferable methodological skill, panel identification/qualification, and sufficiency of the stated learning comparison. Model agreement is not ground truth.
- Review tone, mirrored sides, subtlety, semantic minimality and remaining surface cues. Structural checks cannot certify these.
- Independent agreement for v0.2 is unestablished. Bharat supplied eight matching classifications and all eight one-line notes. Seven confidence ratings are 3/3 and P016_v02 is 2/3. Bharat's annotation requirements are satisfied; the independent-checker template stays blank and final release remains pending.
- The supplied summaries lack raw run provenance; request those logs before making reproducibility claims. These supplied scores describe v0.1. The newer main decision dated 2026-12-06 adopts paired-wording log-odds scoring for all models; the new v0.2 diagnostic has not run.
- A later rerun would assess diagnostic-informed revisions, not a held-out improvement. Fresh examples and independent review are needed before scaling claims.

No inference, full experiment, dataset freeze or Bharat/Pradyumna's modification is authorized by this contribution. Publishing the versioned review does not claim diagnostic completion or final approval. Only pilot_items.csv is a model input; intended labels, old outcomes and revision/rationale files stay separate.

## Completed Bharat annotation

The authoritative updated blind_review.csv replaces the earlier incomplete record. blind_review-R2.csv is a byte-identical compatibility copy of the same single Bharat annotation. All eight IDs, texts, presence labels, types and sides match the intended v0.2 files. All eight one-line notes are present verbatim. Seven items have confidence 3/3; P016_v02 has 2/3. The earlier missing-note blocker is resolved, satisfying Bharat's annotation requirements.

| Item | Confidence | Bharat’s original note |
| --- | --- | --- |
| P016_v02 | 2/3 | FD (binary-vs-FD tie-break): two options, one a bad outcome, nothing rules out a third |
| P021_v02 | 3/3 | A relevant expert body cited with its evidence (equal teaching time, comparable instruction) |
| P019_v02 | 3/3 | Three workable options named and compared on cost, so not FD; a sound, stated reason |
| P023_v02 | 3/3 | FD (binary-vs-FD tie-break): two options, one a bad outcome, nothing rules out a third |
| P009_v02 | 3/3 | Three workable options named and compared on cost, so not FD; a sound, stated reason |
| P018_v02 | 3/3 | Support rests on who said it: a climate forecaster lacks expertise in education |
| P012_v02 | 3/3 | Support rests on who said it: a climate forecaster lacks expertise in education |
| P010_v02 | 3/3 | A relevant expert body cited with its evidence (equal teaching time, comparable instruction) |

No note wording, labels or confidence ratings were generated or rewritten. The superseded record is preserved in Git history. Bharat's annotation completion does not establish independent inter-annotator agreement, final release or model performance. The new two-model diagnostic has not run. PR #14 remains Draft; PR #11 is still unmerged. A later retarget/rebase and any merge require a separate team action. No merge or freeze is performed by this update.
