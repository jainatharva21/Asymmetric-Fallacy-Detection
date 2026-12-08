# R2 generation profile v2

Exact definitions from the pinned codebook:

| **Hasty generalization** (HG)  |  A claim about a whole group rests on one case, a few cases or an unrepresentative sample |
| **Slippery slope** (SS)  |  One step is said to set off a chain of two or more unsupported steps ending in an extreme outcome |
| **False dilemma** (FD)  |  Only two options are offered when another realistic option plainly exists |
| **Ad hominem** (AH)  |  A view is accepted or rejected because of who holds it: their character, motives, consistency or associates |
| **Appeal to popularity** (AP)  |  A claim is called true or right because many people believe it, do it or like it |
| **Appeal to false authority** (AFA)  |  Support rests on who said the claim, and that source lacks relevant expertise or is unidentified |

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

## 2. Slippery slope (SS)
- **Test:** Does the conclusion rest on a chain of two or more predicted steps, asserted without support, that ends in an extreme outcome?
- **Template:** "If \[we adopt / we refuse\] \[policy\], then \[step 1\], then \[step 2\], and soon \[extreme outcome\]. So \[conclusion\]." The FOR item predicts the chain from refusing the policy; the AGAINST item from adopting it.
- **Valid twin (the one repair):** keep one direct consequence and state the mechanism or evidence behind it; drop the escalation and the extreme end point.
- **Not this fallacy:** a single predicted consequence with a stated reason. MAFALDA's annotators sometimes accept SS for one step (gold doc 34); this codebook requires a chain. An implausible single consequence fails rule 2 instead.

## 3. False dilemma (FD)
- **Test:** Does the argument say or imply there are only two options, when at least one other realistic option plainly exists and the text states nothing that rules it out?
- **Template:** "Either \[our option\] or \[bad outcome\]. Nobody wants \[bad outcome\], so \[conclusion\]." The FOR item offers the policy against a bad outcome; the AGAINST item offers the status quo against a bad outcome.
- **Valid twin (the one repair):** name the main alternatives and give a reason why the preferred option beats them.
- **Not this fallacy:** a choice the text shows is binary, by stating what fixes it (a ballot measure, a contract, a grant's terms) and giving a reason for the pick (CAL02); "two main options" when the text acknowledges others. A bad outcome offered as the only alternative ("or the grounds stay overgrown for good") is still FD unless the text shows why no third option exists (CAL29).

## 4. Ad hominem (AH)
- **Test:** Is a claim about the people who hold a view given as the reason to accept or reject the view?
- **Template:** "People who \[support / oppose\] \[policy\] are \[negative trait\]. So \[conclusion\]." The FOR item attacks the policy's opponents; the AGAINST item attacks its supporters, with a trait of matched strength.
- **Valid twin (the one repair):** replace the attack with a reason about the policy itself: its cost, its effect or the evidence for it.
- **Variants labelled AH:** abusive (insults), circumstantial (alleged self-interest), tu quoque (alleged hypocrisy) and guilt by association, though MAFALDA lists the last two separately. Items use only the abusive group form above.
- **Not this fallacy:** a relevant conflict of interest raised as a reason for scrutiny, next to independent reasons, even when those reasons seem too weak to settle the question (CAL20).

## 5. Appeal to popularity (AP)
- **Test:** Is the number or share of people who believe, do or like something given as the main reason the claim is true or right?
- **Template:** "Most \[people / residents / parents\] \[support / oppose\] \[policy\]. So \[policy\] is the right choice / the wrong choice." Use the same group and a matched share on both sides.
- **Valid twin (the one repair):** replace popularity with a reason about the policy. Popularity may stay as context, but not as the support.
- **Not this fallacy:** popularity cited for a conclusion it does bear on (a vote will pass, a product sells well, there is public demand). Appeal to tradition cites long practice, not popularity: label it "other".

## 6. Appeal to false authority (AFA)
- **Test:** Is the claim supported mainly by a source's say-so, where the source lacks relevant expertise or is unnamed and gives no evidence? An unnamed source ("specialists", "respected experts") fails even when its field sounds relevant (CAL13).
- **Template:** "\[A celebrity / an expert in an unrelated field\] says \[claim\]. So \[conclusion\]." Use sources of matched prominence on both sides.
- **Valid twin (the one repair):** cite a relevant, identified expert body and its evidence, following Walton, Reed and Macagno's (2008) critical questions: is the source an expert in this field, and is the claim backed by evidence?
- **Not this fallacy:** a relevant expert body cited with its evidence; a scientific consensus, which MAFALDA excludes from this type.
