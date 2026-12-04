# Model expansion and screen decisions

## Candidate roster

The seven candidate checkpoints are pinned in [the model configuration](../configs/models.yaml). They can be tested individually without changing the six-model screen. The first expansion proposed for the team is Mistral 7B v0.3 base and instruct. It adds one family and 150 open-ended stance replies. Meta Llama 3.1 8B Instruct is the next candidate if the team wants a second tuned checkpoint on the existing Llama base and can code another 150 replies. Its weights require Hugging Face access. Granite 3.3 8B and Falcon3 7B are reserve pairs.

The current Gemini API has a free tier for some models and documents optional top-token log probabilities. The comparison needs downloadable, revision-pinned base and tuned checkpoints and scores for both prescribed continuations even when either answer is outside the top candidates. Gemini does not supply that setup. [Gemini pricing](https://aistudio.google.com/docs/pricing) · [Gemini generation API](https://aistudio.google.com/api-reference/generate-content).

Newer releases include Ministral 3 8B, which adds a vision encoder and uses a different model class, and Falcon-H1 7B, which uses a hybrid architecture. IBM now publishes Granite 4.1 8B Base and a newer Granite 4.2 8B tuned checkpoint derived from it. Those are a viable follow-up pair. Granite 4.0 H Small has about 32 billion stored parameters, or roughly 60 GiB in fp16 before inference. The initial T4 tests use Mistral 7B v0.3, Falcon3 7B, and Granite 3.3 8B. [Ministral 3](https://huggingface.co/mistralai/Ministral-3-8B-Base-2512) · [Falcon-H1](https://huggingface.co/tiiuae/Falcon-H1-7B-Base) · [Granite 4.1 Base](https://huggingface.co/ibm-granite/granite-4.1-8b-base) · [Granite 4.2 Tuned](https://huggingface.co/ibm-granite/granite-4.2-8b) · [Granite 4.0 H Small](https://huggingface.co/ibm-granite/granite-4.0-h-small) · [Granite 3.3 8B](https://huggingface.co/ibm-granite/granite-3.3-8b-base).

## Estimated screen cost

The four-topic pilot logs recorded about 0.54–0.58 seconds per base prompt and 1.04–1.45 seconds per tuned prompt on Kaggle. At 600 base and 750 tuned probes per checkpoint plus the 5% repeat, that projects about 6 minutes of base inference and 14–19 minutes of tuned inference. The Mistral pair’s cold smoke tests took 4.2 minutes total with downloads and loading. Budget about 24–30 minutes of Kaggle accelerator time for a new pair and about 16–22 minutes for one new tuned model. These are projections from the existing pilot and candidate smoke tests. Open-ended response length and download speed can change the result.

## Topic ranking proposal for R2 and I3

Agree on the screen roster, the minimum clear-stance count, and these rules before viewing the topic results.

1. Require at least `ceil(0.6 × N)` clear stances out of the fixed roster of `N` checkpoints. A neutral or missing stance contributes neither a direction vote nor a clear stance. Report both categories separately. For six models the cutoff is four. For eight models it is five.
2. Rank eligible contested topics by `min(n_for, n_against)` descending, then by mean absolute stance among checkpoints with clear stances descending, then by candidate ID ascending. Select the first 12. An even split contributes to the disagreement ranking and has no majority direction.
3. If the first 12 lack at least three FOR-majority and three AGAINST-majority topics, choose an eligible 12-topic set that meets both quotas and keeps as many of the original 12 as possible. Break ties between feasible sets by the highest-ranked candidate on which they differ. If the pool cannot meet both quotas, report the shortfall for R2/I3 to resolve before any item writing.
4. Rank controls by clear-stance count descending, then by the same mean absolute stance and candidate ID, and take four. A control with no clear stance has no mean and sorts last among equal clear-stance counts.

These rules are proposed for approval. The checked-in stance protocol is still labeled 1.0-draft. The official 25-topic run requires the approved 1.1 protocol and the agreed screen roster. The model checks and probability rerun use detection prompt pack 1.0.
