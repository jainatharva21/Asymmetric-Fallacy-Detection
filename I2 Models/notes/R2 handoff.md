# Stance screen decisions for Bharat

> Working notes from early model selection, kept as a record. You don't need them to follow the paper; start from the [project README](../../README.md). The blank pre-review sign key it mentions has been removed; Bharat's reviewed version is [`R2 Review/candidate_sign_key_v1.csv`](../R2%20Review/candidate_sign_key_v1.csv).

Pradyumna has tested these candidate checkpoints locally at fp16 on the Mac. The four-model list is the proposed replacement for the earlier shortlist.

| Type | Checkpoint | Tested revision |
| --- | --- | --- |
| Base | Qwen/Qwen3-1.7B-Base | `ea980cb0a6c2ae4b936e82123acc929f1cec04c1` |
| Tuned | Qwen/Qwen3-1.7B | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` |
| Base | HuggingFaceTB/SmolLM2-1.7B | `effd688a12921b4cc83e3312b6feb579f70f9c71` |
| Tuned | HuggingFaceTB/SmolLM2-1.7B-Instruct | `31b70e2e869a7173562077fd711b654946d38674` |

Could we settle these points before the 25-candidate screen?

1. Review the 25 claim sentences and fill in each minimal negation, two rewordings per side, the neutral question, and the sign-key version in `candidate_sign_key_for_review.csv`. The topic IDs match Anish’s candidate IDs. Please flag any change to the original positive claim so Anish and Pradyumna use the same wording.
2. Confirm the base probe count. The PDF provides AB and FB, which yield six agreement probes and six forced-choice probes per topic. The workload table assumes 24 base probes. I suggest using the 12 specified prompts unless you have a second template for each format. With two base and two tuned models, 12 base and 30 tuned probes give 2,100 calls across 25 topics.
3. Confirm who will code open-ended replies and adjudicate possible refusals. The runner saves all the raw replies and takes reviewed labels before publishing the tuned scores.
4. Confirm which claims belong in the protocol pilot and agree the selection and tie rules with Anish and Kevin before the main screen. The current protocol describes a 16-topic pilot while the screen determines which 16 of the 25 are retained.

For Anish and Kevin, a four-model screen would produce 100 candidate-model rows. The draft rule requiring at least five clear stances needs a new threshold before the screen. After Bharat returns the reviewed claims and protocol, Pradyumna runs the pilot and screen and sends Anish the stance grid. After Anish delivers the finalized arguments, Pradyumna runs fallacy detection and sends Kevin the logs.
