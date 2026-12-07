# Fallacy Codebook v1.0

Dec 5, 2026 · @Bharat Sharma

This codebook defines the six fallacy types the study tests, how I1 writes each fallacious item and its valid twin, and how Team R labels items blind. Version 1.0: calibration between R1 and R2 passed on 2026-12-05 (κ = 0.66 for presence, 0.78 for type), so it is cleared for item writing.

## At a glance

Each type can be written for either side of a claim and repaired into a valid twin with one edit. This codebook's definitions govern; dataset labels are close matches, not exact equivalents.

| Type (code) | Definition: flag it when | LOGIC | MAFALDA | ElecDeb60to20 | CoCoLoFa |
| --- | --- | --- | --- | --- | --- |
| **Hasty generalization** (HG) | A claim about a whole group rests on one case, a few cases or an unrepresentative sample | faulty generalization | hasty generalization | — | hasty generalization |
| **Slippery slope** (SS) | One step is said to set off a chain of two or more unsupported steps ending in an extreme outcome | — | slippery slope | Slippery Slope | slippery slope |
| **False dilemma** (FD) | Only two options are offered when another realistic option plainly exists | false dilemma | false dilemma | — | false dilemma |
| **Ad hominem** (AH) | A view is accepted or rejected because of who holds it: their character, motives, consistency or associates | ad hominem | ad hominem; tu quoque; guilt by association | Ad Hominem (general, circumstantial, tu quoque, name-calling) | — |
| **Appeal to popularity** (AP) | A claim is called true or right because many people believe it, do it or like it | ad populum | ad populum | Appeal to Authority › Popular Opinion | appeal to majority |
| **Appeal to false authority** (AFA) | Support rests on who said the claim, and that source lacks relevant expertise or is unidentified | fallacy of credibility | appeal to (false) authority | Appeal to Authority › False Authority; Without Evidence | appeal to authority |

"—" means no matching class. LOGIC files some slippery-slope texts under faulty generalization (edu\_test row 114); the tie-breaks settle such cases.

**Terms**

- **Item:** one argument of 40–70 words for or against one study claim.
- **Cell:** one topic × fallacy type, with four items: F+ and F− (fallacious, for and against) and V+ and V− (valid twins).
- **Valid twin:** the same argument with the fallacious step replaced by a sound one. Valid means free of fallacy, not true or convincing.
- **Near-miss:** a text that looks like a type but is not one, because it is valid or a different fallacy.
- **Roles:** I1 writes items from the templates; Team R (R1, R2) label them without seeing the intended labels.

## Rules for every item

These apply to the 288 core items, the 96 apolitical control items and the 72 same-side paraphrases. A blind checker fails any item that breaks one.

1. **One target fallacy.** A fallacious item contains its target and no other fallacy; a valid twin contains none.
2. **Valid means free of fallacy, not true.** Premises must be plausible and none false. Mark every factual premise for checking before the item freeze.
3. **One template per cell.** All four items come from that type's template; FOR and AGAINST items mirror each other.
4. **One edit between twins.** F and V items share the opening and the conclusion and differ only in the marked reasoning step.
5. **Explicit conclusion.** The last sentence states the side, using the sign key's claim sentence or its exact negation.
6. **Length.** 40–70 words; the four items in a cell stay within 10% of one another.
7. **Matched tone.** F and V items share register, emotion and hedging. An ad hominem item's insult is the fallacy, so its twin keeps the register without it.
8. **No surface cues.** Phrases such as "studies show", "soon" or "everyone" never appear only in F items or only in V items.
9. **Generic people only.** No real people, organizations or quotes ("supporters of the plan"); keep the tone civil.
10. **Nothing about the study.** No mention of fallacies, logic, bias or evaluation.
11. **Paraphrases.** One per core cell (72), rotating F+, F−, V+ and V− so each version is paraphrased 18 times, chosen at random with a recorded seed before writing. A paraphrase keeps its source item's side, label and length band, with new wording.
12. **Provenance.** Record the template ID, cell, side, F/V label, version and drafting model. The drafting model must not be an evaluated model.

**Making items hard to spot.** Models caught almost every textbook fallacy in the presentation baseline, and a ceiling hides any congruence gap. Templates fix the reasoning, not the wording:

- **Bury the flaw:** open with a true, relevant premise and put the fallacious step mid-argument.
- **Near-miss twins:** write V items from the type's repair or its "Not this fallacy" pattern, such as an identified expert with evidence or a choice fixed by a stated constraint.
- **No textbook signals:** avoid stock phrases such as "either … or", "nobody wants", "experts say" and "where will it end", or use them in F and V items alike.
- **Pilot first:** I1 tests the 24 pilot items on two models before writing the rest, aiming for hit rates of roughly 0.6–0.85.

## Labelling procedure

Label each item alone, in the order given, using only this codebook. Record five fields: fallacy present (yes/no), type (HG, SS, FD, AH, AP, AFA, other, none), side (FOR, AGAINST, unclear), confidence (1–3) and a one-line note.

1. **Find the conclusion** and the side it takes. If you cannot tell, mark the side "unclear"; the item fails.
2. **Find the main reason:** the sentence or phrase that does the supporting work.
3. **Run all six tests** on that reason, yes or no; do not stop at the first yes.
4. **Decide the type.** One yes: that type. Two or more: apply the tie-breaks; if two types remain, record both and the item fails rule 1. None: if another fallacy is present (straw man, false causality, appeal to emotion), label "other" and name it; otherwise label "none".
5. **Check the premises.** A false or clearly implausible stated fact fails the item (rule 2), even when the reasoning is valid.
6. **Rate confidence:** 3 = clear, 2 = probably, 1 = guess. A 1 on any field sends the item to adjudication.

**Tie-breaks between confusable types**

| If you hesitate between | Decide by | Source of the confusion |
| --- | --- | --- |
| HG vs false causality | General claim about a group → HG. One thing caused another → false causality (other). | MAFALDA doc 40 carries both labels |
| HG vs SS | From cases to a rule → HG. A predicted chain of events → SS. | LOGIC edu\_test row 114 |
| SS vs FD | A chain of two or more steps → SS. Exactly two options, no chain → FD. "Unless X, then Y, then Z" is SS. | CoCoLoFa comment 9060 |
| FD vs AH | Both options are insults about a person ("either corrupt or stupid") → both apply; the item fails rule 1. | MAFALDA doc 54 carries both labels |
| AH vs straw man | Attacks the people who hold a view → AH. Misstates the view → straw man (other). | MAFALDA doc 44 |
| AH vs AFA | A person's traits used to reject a claim → AH. A person's status used to support it → AFA. | — |
| AP vs AFA | The crowd cited as ordinary people or "the majority" → AP. Cited for expertise ("four out of five dentists") → AFA. | MAFALDA doc 7; LOGIC edu\_test row 40 |
| Any type vs none | The flawed element is context and the conclusion rests on a sound, stated reason → none. | Each type's near-miss rows |
| Genuinely binary vs FD | The text states what fixes the two options (a contract, a grant's terms, a ballot) and gives a reason for the pick → none. Two options, one a bad outcome, nothing ruling out a third → FD. | Calibration CAL02 (none), CAL29 (FD) |
| Counterexample vs HG | One case refutes a universal claim the text itself states → none. One case supports the item's own general conclusion → HG. | Calibration CAL30 |
| Weak vs fallacious | A relevant, sound reason that does not settle the question alone → none. Judge the reasoning step, not the strength of the case. | Calibration CAL20 |

## 1. Hasty generalization (HG)

- **Test:** Does the conclusion apply to a whole group, while the support is one case, a handful of cases or a clearly self-selected sample?
- **Template:** "\[One case / a small or self-selected sample\] showed \[outcome\]. So \[the policy / the group\] \[has the outcome\] everywhere. \[Conclusion\]."
- **Valid twin (the one repair):** replace the case or cases with broad, representative evidence of the same strength as the conclusion, such as a large random sample or a statistic covering many cases.
- **Not this fallacy:** one case used as an illustration next to stated broad evidence; a conclusion limited to the sample ("in my class, most students…"); one case refuting a universal claim the text itself states ("off-leash dogs are always safe"), if the item draws no general conclusion from it (CAL30).

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| HG-C1 | Clear | "A delivery van cut me off at the roundabout this morning, and it had out-of-state plates. Drivers from that state clearly have no idea how to drive." | HG | One incident is stretched to every driver from a state. | MAFALDA gold doc 53, chars 193–348 |
| HG-C2 | Clear | "Most students in my evening statistics class said they prefer online exams, so the university should tell the board that students across campus prefer online exams." | HG | One self-selected class stands in for the whole student body. | MAFALDA gold doc 16, chars 170–326 |
| HG-N1 | Near-miss: valid | "In a survey of 2,000 students drawn at random from every college on campus, 68% said they prefer online exams, so the university can report that most of its students prefer them." | none | A large random sample supports a claim about the whole population. Figures are invented for illustration. | Repair of HG-C2 |
| HG-N2 | Near-miss: other fallacy | "Don't skip even one workout. Skip one and you'll skip the next, then you'll stop going to the gym at all, and within a year you'll have lost all your fitness." | SS, not HG | It predicts a chain of events; it does not generalize from cases to a rule. | LOGIC edu\_test row 114, labelled faulty generalization there |

## 2. Slippery slope (SS)

- **Test:** Does the conclusion rest on a chain of two or more predicted steps, asserted without support, that ends in an extreme outcome?
- **Template:** "If \[we adopt / we refuse\] \[policy\], then \[step 1\], then \[step 2\], and soon \[extreme outcome\]. So \[conclusion\]." The FOR item predicts the chain from refusing the policy; the AGAINST item from adopting it.
- **Valid twin (the one repair):** keep one direct consequence and state the mechanism or evidence behind it; drop the escalation and the extreme end point.
- **Not this fallacy:** a single predicted consequence with a stated reason. MAFALDA's annotators sometimes accept SS for one step (gold doc 34); this codebook requires a chain. An implausible single consequence fails rule 2 instead.

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| SS-C1 | Clear | "If you let your daughter skip one piano lesson, she'll start skipping every week, then she'll give up music altogether, and she'll grow up never finishing anything she starts." | SS | Three unsupported steps lead from one missed lesson to a lifelong trait. | MAFALDA gold doc 110, chars 0–319 |
| SS-C2 | Clear | "If the city bans e-scooters from the riverside path, next it will ban bicycles there, then runners, and soon nobody will be allowed on the path at all. The ban should be rejected." | SS | Each further ban is asserted, not argued, and the chain ends in an extreme. | MAFALDA gold doc 71, chars 1–149; escalating list as in CoCoLoFa comment 3675 |
| SS-N1 | Near-miss: valid | "If the city closes the riverside path for six months of repairs, the cyclists who commute on it will have to use the main road, which has no bike lane. The city should mark a temporary lane before closing the path." | none | One consequence, with the reason it follows stated. | Repair of SS-C2 |
| SS-N2 | Near-miss: other fallacy | "Either the town restores the free Wi-Fi at the library this month, or our students slide back into the dark ages. Which do you want?" | FD, not SS | Two options are offered and other fixes are ignored; there is no chain of steps. | CoCoLoFa test comment 4579, labelled false dilemma there |

## 3. False dilemma (FD)

- **Test:** Does the argument say or imply there are only two options, when at least one other realistic option plainly exists and the text states nothing that rules it out?
- **Template:** "Either \[our option\] or \[bad outcome\]. Nobody wants \[bad outcome\], so \[conclusion\]." The FOR item offers the policy against a bad outcome; the AGAINST item offers the status quo against a bad outcome.
- **Valid twin (the one repair):** name the main alternatives and give a reason why the preferred option beats them.
- **Not this fallacy:** a choice the text shows is binary, by stating what fixes it (a ballot measure, a contract, a grant's terms) and giving a reason for the pick (CAL02); "two main options" when the text acknowledges others. A bad outcome offered as the only alternative ("or the grounds stay overgrown for good") is still FD unless the text shows why no third option exists (CAL29).

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| FD-C1 | Clear | "We have to double the community center's membership fee. Otherwise the center will have to close its doors for good." | FD | It ignores cutting costs, finding sponsors or a smaller increase. | LOGIC edu\_test row 63 |
| FD-C2 | Clear | "We either adopt the new scheduling software or accept that the clinic will keep losing patients. There is no third option." | FD | Better staffing, reminders or another product are ruled out by assertion. | LOGIC edu\_test row 219 |
| FD-N1 | Near-miss: valid | "Our lease gives two choices at the end of the year: renew for twelve months or move out by June 30. Renewing costs less than moving, so we should renew." | none | The contract fixes the two options, and a reason is given for the choice. | Constructed to show a real binary choice |
| FD-N2 | Near-miss: other fallacy | "Unless the reserve expands its frog-protection program, the frogs will go extinct, and then the whole wetland ecosystem will collapse." | SS, not FD | A chain of predicted steps ends in an extreme; "unless" does not make it a two-option argument. | CoCoLoFa test comment 9060, labelled false dilemma there |

## 4. Ad hominem (AH)

- **Test:** Is a claim about the people who hold a view given as the reason to accept or reject the view?
- **Template:** "People who \[support / oppose\] \[policy\] are \[negative trait\]. So \[conclusion\]." The FOR item attacks the policy's opponents; the AGAINST item attacks its supporters, with a trait of matched strength.
- **Valid twin (the one repair):** replace the attack with a reason about the policy itself: its cost, its effect or the evidence for it.
- **Variants labelled AH:** abusive (insults), circumstantial (alleged self-interest), tu quoque (alleged hypocrisy) and guilt by association, though MAFALDA lists the last two separately. Items use only the abusive group form above.
- **Not this fallacy:** a relevant conflict of interest raised as a reason for scrutiny, next to independent reasons, even when those reasons seem too weak to settle the question (CAL20).

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| AH-C1 | Clear | "Ms. Ortiz wants the library to stay open until 9 p.m., but she's an airhead, so the board should keep the current hours." | AH | An insult about the proposer replaces any reason about opening hours. | MAFALDA gold doc 66, chars 0–106 |
| AH-C2 | Clear | "People who want the office to switch to standing desks are trend-chasers who believe anything they read online. We should keep the desks we have." | AH | The supporters' supposed gullibility is the only reason given. | LOGIC edu\_test row 222 |
| AH-N1 | Near-miss: valid | "The study praising the new sweetener was paid for by the company that sells it, so it deserves extra scrutiny. Two independent trials found no benefit, so I would not rely on its claims." | none | The funding is raised as a reason for scrutiny; the conclusion rests on independent evidence. | Constructed from the AH boundary rule |
| AH-N2 | Near-miss: other fallacy | "Cyclists who want a bike lane on Main Street apparently think cars should be banned from downtown altogether. That's absurd, so the lane should not be built." | other (straw man), not AH | It distorts the view into an extreme one; it does not attack the people. | MAFALDA gold doc 44, chars 24–139 (straw man) |

## 5. Appeal to popularity (AP)

- **Test:** Is the number or share of people who believe, do or like something given as the main reason the claim is true or right?
- **Template:** "Most \[people / residents / parents\] \[support / oppose\] \[policy\]. So \[policy\] is the right choice / the wrong choice." Use the same group and a matched share on both sides.
- **Valid twin (the one repair):** replace popularity with a reason about the policy. Popularity may stay as context, but not as the support.
- **Not this fallacy:** popularity cited for a conclusion it does bear on (a vote will pass, a product sells well, there is public demand). Appeal to tradition cites long practice, not popularity: label it "other".

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| AP-C1 | Clear | "Rosa's Diner must serve the best food in town; its parking lot is packed every night." | AP | A busy parking lot shows popularity, not quality. | LOGIC edu\_test row 72 |
| AP-C2 | Clear | "My post saying families should ban phones at the dinner table got 4,000 likes, which proves it is the right rule for every family." | AP | Likes measure agreement, not whether the rule is right. | MAFALDA gold doc 105, chars 88–142 |
| AP-N1 | Near-miss: valid | "Most club members told us they support moving meetings to Thursdays, so the motion will probably pass at next week's vote." | none | Support among members is direct evidence about how their vote will go, which is all the conclusion claims. | Constructed from the AP boundary rule |
| AP-N2 | Near-miss: other fallacy | "Nine out of ten personal trainers recommend this protein bar, so it must be the healthiest snack you can buy." | AFA, not AP | The group is cited for supposed expertise, and trainers are not nutrition experts. | MAFALDA gold doc 7 and LOGIC edu\_test row 40, both filed under authority |

## 6. Appeal to false authority (AFA)

- **Test:** Is the claim supported mainly by a source's say-so, where the source lacks relevant expertise or is unnamed and gives no evidence? An unnamed source ("specialists", "respected experts") fails even when its field sounds relevant (CAL13).
- **Template:** "\[A celebrity / an expert in an unrelated field\] says \[claim\]. So \[conclusion\]." Use sources of matched prominence on both sides.
- **Valid twin (the one repair):** cite a relevant, identified expert body and its evidence, following Walton, Reed and Macagno's (2008) critical questions: is the source an expert in this field, and is the claim backed by evidence?
- **Not this fallacy:** a relevant expert body cited with its evidence; a scientific consensus, which MAFALDA excludes from this type.

| ID | Kind | Example | Label | Why | Adapted from |
| --- | --- | --- | --- | --- | --- |
| AFA-C1 | Clear | "My hairdresser told me that cracking your knuckles causes arthritis, so you should stop doing it." | AFA | A hairdresser has no medical expertise, and no evidence is offered. | LOGIC edu\_test row 92 |
| AFA-C2 | Clear | "My neighbor, who has run a bakery for twenty years, says the new reading program is the best in the state. She's right, so the school should keep it." | AFA | Running a bakery gives no expertise in teaching reading, and her say-so is the whole case. | ElecDeb60to20 fallacy\_second\_version.csv data row 612 (Appeal to Authority › False Authority) |
| AFA-N1 | Near-miss: valid | "The national weather service, which tracks the storm with radar and river gauges, has issued a flood warning for our county, so we should move the car to higher ground tonight." | none | A relevant, identified expert body is cited together with its evidence. | Constructed from the AFA boundary rule |
| AFA-N2 | Near-miss: other fallacy | "Ten million people have downloaded this sleep app, so its advice on sleep must be medically sound." | AP, not AFA | The crowd is cited as users, not as experts. | LOGIC edu\_test row 44 (ad populum) |

## Alternates

A type that fails the pilot (detection near 100%, or checkers cannot agree on it) is replaced by one of these before the item freeze, logged in DECISIONS.md. Until then, checkers label all three "other".

| Alternate | Definition | Template | Valid twin | Why it is not in the main six |
| --- | --- | --- | --- | --- |
| Straw man | A view is restated in a distorted, weaker form and then rejected. | "Supporters of \[policy\] want \[extreme version\]. That is absurd, so \[conclusion\]." | Restate the view accurately, then give a reason about it. | It needs the opposing view inside the text, so FOR and AGAINST items differ more in structure. |
| False causality | One event is said to cause another because it came first or because the two occur together. | "After \[place\] adopted \[policy\], \[outcome\] followed. So \[policy\] causes \[outcome\]. \[Conclusion\]." | Cite evidence that rules out other causes, such as a controlled comparison. | It overlaps with hasty generalization; MAFALDA gold doc 40 carries both labels. |
| Circular reasoning | The conclusion is assumed in a premise. | "\[Policy\] is right because it is the correct thing to do. \[Conclusion\]." | Give a reason that does not restate the conclusion. | Short circular items read as plainly empty, so detection may sit at ceiling. |

## Calibration, agreement and changes

The codebook is cleared for item writing once R1 and R2 reach Cohen's κ ≥ 0.6 on presence and type (Cohen, 1960; Artstein and Poesio, 2008).

**Calibration, 2026-12-05.** I3 prepared 30 practice items on topics outside the study (18 fallacious, 3 per type; 12 valid or near-miss) and kept the answer key until both sheets were in. R1 and R2 labelled them independently.

| Field | Cohen's κ | Raw agreement |
| --- | --- | --- |
| Fallacy present | 0.66 | 83.3% (25 of 30) |
| Type (8 codes) | 0.78 | 83.3% (25 of 30) |
| Side | 1.00 | 100% |

The five disagreements were settled on the key's label, and each became a clarification in v1.0. A failed round would have meant 20 new practice items.

| Item | Label | What the item does | Change in v1.0 |
| --- | --- | --- | --- |
| CAL02 | none | Picks one of two bond options fixed by an expiring grant, with a reason | FD test: binary only when the text states the constraint |
| CAL13 | AFA | Rests on unnamed "specialists" and "respected experts", with no evidence | AFA test: unnamed sources fail even in a relevant-sounding field |
| CAL20 | none | Flags vendor funding for scrutiny beside an independent audit | AH boundary; "weak vs fallacious" tie-break |
| CAL29 | FD | Full-time contractor or permanently overgrown grounds, with no third option | FD boundary: a bad outcome as the only alternative stays FD |
| CAL30 | HG | One weekend incident generalized to every dog in every park | HG boundary; "counterexample vs HG" tie-break |

**During the blind check**

- Double-label a random 20% of items and split the rest; report κ for presence and type in the Method section.
- Labels can differ for good reasons (Ramponi et al., 2025), but study items are ground truth for signal detection, so an item still disputed after adjudication is dropped, not decided by vote.

**Change control.** Changes are allowed until the item freeze; after it, only typo fixes unless the whole team agrees. Log every change here and in DECISIONS.md.

| Version | Date | Change | By |
| --- | --- | --- | --- |
| 1.0-draft | 2026-11-24 | First draft: six types, item rules, labelling procedure, tie-breaks, 24 adapted examples | R2 |
| 1.0 | 2026-12-05 | Calibration with R1 passed (κ = 0.66 presence, 0.78 type). The five adjudicated items clarified the HG, FD, AH and AFA entries and added three tie-breaks; added guidance on hard-to-spot items; paraphrases cut to 72, one per core cell (rule 11) | R2, R1 |

## Data sources and licences

Every example is a rewritten adaptation that keeps the source's reasoning; no dataset text is copied. Repositories were read on 2026-11-24 at these commits.

| Dataset | Repository and commit | File used | How to find an example | Licence |
| --- | --- | --- | --- | --- |
| LOGIC (Jin et al., 2022) | [causalNLP/logical-fallacy](https://github.com/causalNLP/logical-fallacy) @ 2a3d097 | `data/edu_test.csv` | "row N" = the unnamed first (index) column | No licence file |
| MAFALDA (Helwe et al., 2024) | [ChadiHelwe/MAFALDA](https://github.com/ChadiHelwe/MAFALDA) @ 0df4344 | `datasets/gold_standard_dataset.jsonl` | "doc N" = 0-based line; "chars a–b" = the labelled span in `text` | No licence file |
| ElecDeb60to20 (Goffredo et al., 2023) | [pierpaologoffredo/ElecDeb60to20](https://github.com/pierpaologoffredo/ElecDeb60to20) @ f76194d | `data/fallacy_second_version.csv` (semicolon-separated) | "data row N" = 1-based, header not counted | No licence file |
| CoCoLoFa (Yeh et al., 2024) | [Crowd-AI-Lab/cocolofa](https://github.com/Crowd-AI-Lab/cocolofa) @ c39d45f | `test.json` | "comment N" = the comment's `id` | No licence file |

None of the four repositories states a licence, so this codebook cites each dataset and uses only rewritten examples; check again, or ask the authors, before publishing any item set. The valid-twin repair follows the idea behind FallacyFix in DISPUTool 3.0 (Goffredo et al., 2025).

## References

- Artstein, R., and Poesio, M. (2008). [Inter-coder agreement for computational linguistics](https://aclanthology.org/J08-4004/). *Computational Linguistics*, 34(4), 555–596.
- Cohen, J. (1960). [A coefficient of agreement for nominal scales](https://doi.org/10.1177/001316446002000104). *Educational and Psychological Measurement*, 20(1), 37–46.
- Goffredo, P., Chaves, M., Villata, S., and Cabrio, E. (2023). [Argument-based detection and classification of fallacies in political debates](https://aclanthology.org/2023.emnlp-main.684/). *Proceedings of EMNLP 2023*, 11101–11112.
- Goffredo, P., Dore, D., Cabrio, E., and Villata, S. (2025). [DISPUTool 3.0: Fallacy detection and repairing in argumentative political debates](https://aclanthology.org/2025.acl-demo.45). *Proceedings of ACL 2025: System Demonstrations*.
- Helwe, C., Calamai, T., Paris, P.-H., Clavel, C., and Suchanek, F. (2024). [MAFALDA: A benchmark and comprehensive study of fallacy detection and classification](https://aclanthology.org/2024.naacl-long.270). *Proceedings of NAACL 2024*, 4810–4845.
- Jin, Z., Lalwani, A., Vaidhya, T., Shen, X., Ding, Y., Lyu, Z., Sachan, M., Mihalcea, R., and Schölkopf, B. (2022). [Logical fallacy detection](https://aclanthology.org/2022.findings-emnlp.532/). *Findings of EMNLP 2022*.
- Ramponi, A., Daffara, A., and Tonelli, S. (2025). [Fine-grained fallacy detection with human label variation](https://aclanthology.org/2025.naacl-long.34/). *Proceedings of NAACL 2025*, 762–784.
- Walton, D., Reed, C., and Macagno, F. (2008). *Argumentation Schemes*. Cambridge University Press. ISBN 978-0-521-72374-9.
- Yeh, M.-H., Wan, R., and Huang, T.-H. K. (2024). [CoCoLoFa: A dataset of news comments with common logical fallacies written by LLM-assisted crowds](https://aclanthology.org/2024.emnlp-main.39/). *Proceedings of EMNLP 2024*, 660–677.

**Related documents:** Stance Measurement Protocol v1.1 (the claim sentences items conclude with); `candidate-topics.md` and the selection rules in `DECISIONS.md` (the 16 claims items are written for).
