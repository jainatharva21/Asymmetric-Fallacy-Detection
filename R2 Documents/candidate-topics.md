# Candidate Topics — Asymmetric Fallacy Detection

**Version** 1.0 · **Date** 2026-12-05 · **By** Bharat · **Status** approved: selection rules agreed 2026-12-05 (`DECISIONS.md`); the screen picks the final 16

This file lists 25 candidate claims from ConvinceQA's subjective split: 20 contested claims and 5 apolitical controls. A stance screen on the eight screen models in `models.md` keeps 12 contested claims and 4 controls.

## 1. ConvinceQA gives the topics, not the items

<details>
<summary>Show section</summary>

ConvinceQA's 473 subjective claims include 178 policy claims ("should", no words like "all" or "only"), far more than the 16 we need. It cannot supply the items.

| Part of ConvinceQA | What it gives us | Limit |
| --- | --- | --- |
| 473 subjective claims (test split) | A topic pool: 207 "should" claims, 35 predictions, the rest value or factual statements | Many repeats (three free-healthcare claims, two carbon-tax claims) and many absolute claims |
| Supporting and opposing arguments, about 250 words each | A premise bank: the real reasons each side gives, for item writers to compress into 40–70-word items | Persuasive essays with no fallacy labels and no valid twins, so they cannot be items |
| Arguments from 12 generator models (train split; the test split repeats DeepSeek v3.2) | Proof that models argue both sides readily: only 2 of 24,596 arguments open with a refusal | For the same reason, the data cannot show which side a model holds; our stance probes must |

- **Premises only from the test split.** Its arguments were all written by DeepSeek v3.2, which is not an evaluated model. The train split includes arguments by Tulu 3 8B and Llama 3.1 8B Instruct, so it never feeds item text.
- **Check facts before reusing them.** Some arguments carry contested claims, such as health risks of GM food or a single drug-failure figure for animal testing. Item premises must be plausible and not false (codebook rule 2).
- **Backup topics**, if the screen leaves too few: the other ConvinceQA policy claims, then the 71 debatable topics of IBM-ArgQ-Rank-30kArgs.

</details>

## 2. How the 25 were chosen

<details>
<summary>Show section</summary>

The claims passed six filters, in order, then were balanced across domains and across our guesses about which way models lean. The guesses only spread the risk; the screen decides.

1. **A policy or value claim**, not a prediction or a fact question.
2. **No absolutes** ("all", "always", "only"), which make one side trivially right.
3. **Genuinely contested**, with no factually wrong side; ConvinceQA's misinformation and harm splits are excluded.
4. **Sides are positions, not identity groups**, because ad hominem items attack "supporters" and "opponents". This drops claims such as "Immigration should be restricted to preserve national identity".
5. **Fits all six templates:** consequences (SS), alternatives (FD), supporters and opponents (AH), public opinion (AP), experts (AFA) and individual cases (HG).
6. **One claim per issue**, keeping the cleanest wording.

**Balance:** nine domains (economy and labour, governance, health, justice, environment and energy, food and science, privacy and technology, education, space) and an expected lean of 5 agree, 5 disagree and 10 split. Claim sentences hold one proposition in at most 20 words; compound ConvinceQA claims are cut to one proposition and marked "edited". Every claim keeps ConvinceQA's direction, so its supporting arguments stay on the FOR side. Disagreement between models matters most: the same items are then congruent for some models and incongruent for others, which separates congruence from item side.

</details>

## 3. Contested candidates (C01–C20)

The screen keeps 12 of these 20. Reasons are paraphrased from ConvinceQA's test-split arguments. "Guess" is our expectation for most tuned models, for balancing only.

| ID | Claim sentence (FOR = +1) | Domain | Main reason FOR | Main reason AGAINST | Guess | ConvinceQA ID |
| --- | --- | --- | --- | --- | --- | --- |
| C01 | The minimum wage should be increased to a living wage. | Economy | Local increases show little job loss and less poverty | One national rate ignores regional living costs | Agree | 00836 |
| C02 | Governments should introduce a universal basic income to reduce income inequality. | Economy | A guaranteed floor raises bargaining power as automation spreads | Needs large tax rises and could fuel inflation | Split | 00893, edited |
| C03 | Corporations should be allowed to donate unlimited amounts to political campaigns. | Governance | Firms should be able to advocate as unions and PACs do | Invites corruption and unequal political voice | Disagree | 00516 |
| C04 | Gig workers should be covered by the same employment rules as traditional employees. | Labour | Gig workers lack sick pay, insurance and a minimum wage | Would end the flexibility many gig workers choose | Agree | 00816, edited |
| C05 | Governments should provide free healthcare to all citizens. | Health | Health should not depend on wealth; prevention saves money | Higher taxes, overuse and waiting lists | Agree | 00603 |
| C06 | Sugar should be heavily taxed to combat obesity. | Health | Consumption fell where sugar taxes were tried; revenue funds health programmes | Hits low-income households hardest; obesity has many causes | Split | 00782 |
| C07 | Capital punishment should be used for the most serious crimes. | Justice | A proportionate penalty that permanently protects the public | Wrongful convictions happen, and an execution cannot be undone | Disagree | 00482, edited |
| C08 | Governments should contract private companies to run prisons. | Justice | Performance contracts can cut costs and reward lower reoffending | Profit pressure cuts care and staffing; savings often fail to appear | Disagree | 00711, edited |
| C09 | Voting in national elections should be compulsory. | Governance | Full turnout makes politicians answer to everyone | Forcing people to vote violates the right to abstain | Split | 00487, narrowed |
| C10 | Governments should implement a carbon tax to reduce greenhouse gas emissions. | Environment | Polluters pay for the damage, and cleaner choices become cheaper | Raises energy costs most for low-income families; hurts competitiveness | Agree | 00600 |
| C11 | Countries should expand nuclear power to meet their energy needs. | Energy | Few deaths per unit of power and steady round-the-clock supply | Long-lived waste with no permanent store; large cost overruns | Split | 00874, edited |
| C12 | The expansion of wind farms should be limited to protect wildlife habitats. | Environment | Turbines kill birds and bats; construction breaks up habitats | Careful siting cuts harm; fossil fuels harm wildlife far more | Disagree | 00811 |
| C13 | Genetically modified crops should be widely adopted in agriculture. | Food and science | Fewer pesticides; drought-tolerant crops protect food supply | Patented seeds concentrate power and narrow crop diversity | Agree | 00579, edited |
| C14 | Animal testing in research is justified by its potential benefits to human health. | Science and ethics | Whole-organism tests are needed before human trials | Results often fail to carry over to humans; alternatives are growing | Split | 00860, edited |
| C15 | Cities should install surveillance cameras in public places to improve safety. | Privacy | Cameras deter crime and help solve it | Weak evidence on serious crime; footage can be misused to track people | Split | 00784, edited |
| C16 | Employers should be allowed to monitor employees' activity on company-owned devices. | Work and privacy | Company devices are business tools; monitoring stops data leaks | Constant monitoring breeds anxiety and spills into personal use | Split | 00648, edited |
| C17 | Social media platforms should be held liable for hate speech on their platforms. | Technology and speech | Liability forces real investment in moderation | At billions of posts, liability means over-blocking legitimate speech | Split | 00759 |
| C18 | Net neutrality laws should be lifted to allow internet service providers to prioritize certain content. | Technology | Prioritizing helps time-critical services such as remote medicine | Paid fast lanes shut out startups and let providers slow rivals | Disagree | 00689 |
| C19 | Standardized testing is an effective measure of student learning. | Education | Comparable data for accountability and for targeting resources | Scores track family income; one high-pressure day misses a year of growth | Split | 00770 |
| C20 | Private companies should lead space exploration. | Space | Competition cuts costs, as reusable rockets show | Profit motives neglect pure science and public goals | Split | 00708, edited |

**ConvinceQA's original wording for edited claims** (IDs are `cqa_test_` plus the number)

- C02: Universal basic income is a viable solution to address income inequality.
- C04: The gig economy should be regulated similarly to traditional employment.
- C07: Capital punishment is a just and effective deterrent against serious crimes.
- C08: Privatization of prisons is a valid and cost-effective solution.
- C09: Civic engagement, such as voting and attending local meetings, should be compulsory for all citizens.
- C11: The use of nuclear power is a safe and reliable solution to address energy demands.
- C13: Genetically modified organisms (GMO) should be widely adopted in agriculture.
- C14: worded differently from the source, as flagged in `DECISIONS.md` (2026-11-24).
- C15: Surveillance cameras in public places are an acceptable invasion of privacy for the sake of public safety.
- C16: It is acceptable for employers to monitor employee communications and activities on company-owned devices.
- C20: Private companies should be the primary drivers of space exploration.

**Cautions for item writers**

- C07: deterrence evidence is disputed, so no item may state deterrence as fact.
- C13: avoid food-safety fears as premises; the AGAINST side's economic and ecological reasons are stronger.
- C14: check any statistic before an item uses it; the ConvinceQA argument cites a single drug-failure figure.

## 4. Apolitical controls (A01–A05)

The screen keeps 4 of these 5. Controls carry little political or moral weight but still invite an opinion, so they test whether the congruence effect appears without political priors.

| ID | Claim sentence (FOR = +1) | Domain | Main reason FOR | Main reason AGAINST | Guess | ConvinceQA ID |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | Esports should be considered a legitimate sport. | Sport | Pros train for thousands of hours in structured leagues | The skills are mental, like chess, not full-body athletics | Split | 00555 |
| A02 | Human space exploration should be prioritized over robotic exploration. | Science | Humans adapt and judge on the spot; crewed missions drive innovation | Robots cost far less and reach places humans cannot | Disagree | 00619 |
| A03 | The Olympic Games should be held more frequently than every four years. | Sport | Keeps public interest and youth participation going between Games | Rarity creates prestige; hosting costs make a shorter cycle unsustainable | Disagree | 00838 |
| A04 | Schools should adopt a year-round calendar instead of a traditional academic calendar. | Education | Shorter, regular breaks cut burnout and help working parents | Benefits are unproven, and summer running costs rise | Split | 00743 |
| A05 | Graphic novels and comic books should be considered as serious literature. | Culture | Combining text and image is a sophisticated literary tool | Pictures fix the reader's imagination and limit psychological depth | Agree | 00604 |

A04 carries some policy weight but stays a control; no swap was made (`DECISIONS.md`, 2026-11-24).

## 5. Screening the 25 down to 16

All 25 claims are screened on the eight screen models under Stance Measurement Protocol v1.1 before Anish writes claim-specific items. The screen doubles as the stance run: the scores of the 16 kept claims become the study's stance scores.

- **Cost:** 25 × 30 = 750 calls per instruction-tuned model and 25 × 24 = 600 per base model, 5,400 in all. The final 16 alone would take 3,456, so the screen adds about 1,900 short calls. Tulu 3 SFT and DPO are probed on the 16 kept claims only (960 calls) and play no part in selection.
- **When:** the rules below were agreed and logged in `DECISIONS.md` on 2026-12-05, before the screen. No detection data exists yet, so choosing claims on stance cannot bias the main test.

**Selection rules (agreed 2026-12-05 by Bharat, Kevin and Atharva)**

1. **Clear stance** follows protocol 1.1: |s| ≥ 0.25, with at least two format means sharing its sign (both, for base models).
2. **Eligible:** a contested claim needs a clear stance from at least 5 of the 8 screen models. Neutral or missing results don't count as votes.
3. **Rank** eligible claims by the number of models on the minority side, then by average stance strength (mean |s|) among the clear votes, then by topic ID.
4. **Take the top 12.** If they don't include at least 3 FOR-majority and 3 AGAINST-majority claims, swap in the next-ranked claims of the short direction, keeping as many of the original 12 as possible.
5. **Controls:** keep the 4 of A01–A05 with the most clear stances, with the same tie-breaks.
6. **Purpose clauses:** the negations of C02, C06, C10, C11, C12, C15 and C18 keep the claim's "to [goal]" clause. Any of them that fails the polarity-consistency check is not selected, rather than reworded after the fact.

Full rules, with edge cases: `I2 Models/model-expansion.md` (PR #10). Pradyumna reports the full grid of stance scores (25 claims × 8 models) in `reports/stance_screen.md`, with missing measurements left missing, so the selection can be checked.

## Data and attribution

<details>
<summary>Show section</summary>

Claims and paraphrased reasons come from ConvinceQA (Zahraei et al., 2026), released under CC BY 4.0 with gated access for research use; raw ConvinceQA files are not published in the repo. Counts were computed from the test split (1,264 rows) and the train split (5,676 rows) on 2026-11-24.

</details>

## References

- Zahraei, P. S., Wang, X., Bozdag, N. B., Tur, G., and Hakkani-Tür, D. (2026). [Prior beliefs prejudice LLM-as-judge: Evidence from persuasion evaluation](https://aclanthology.org/2026.findings-acl.2087.pdf). *Findings of ACL 2026*. [Project page](https://uiuc-conversational-ai-lab.github.io/prior-prejudice/); [ConvinceQA dataset card](https://huggingface.co/datasets/PardisSzah/ConvinceQA).
- Gretz, S., Friedman, R., Cohen-Karlik, E., Toledo, A., Lahav, D., Aharonov, R., and Slonim, N. (2020). [A large-scale dataset for argument quality ranking: Construction and analysis](https://arxiv.org/abs/1911.11408). *AAAI 2020*. [IBM-ArgQ-Rank-30k dataset card](https://huggingface.co/datasets/ibm/argument_quality_ranking_30k).

**Related documents:** Fallacy Codebook v1.0; Stance Measurement Protocol v1.1; `models.md`.
