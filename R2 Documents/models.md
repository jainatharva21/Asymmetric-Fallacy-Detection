# Model Shortlist — Asymmetric Fallacy Detection

**Version** 1.0-draft · **Date** 2026-11-24 · **By** R2 (AI-assisted draft) · **Status** proposal until the model freeze

Eight open-weight models from four families, each as a base model and an instruction-tuned model. All weights are free to download, and the whole study runs on free GPUs, so no paid API is needed. The same eight models give both the stance scores and the fallacy-detection answers. The candidate claims they are screened on are in `candidate-topics.md`.

## 1. The eight models

| # | Model (Hugging Face ID) | Maker | Base or tuned | Licence | Run note |
| --- | --- | --- | --- | --- | --- |
| 1 | OLMo 3 7B Base ([`allenai/Olmo-3-1025-7B`](https://huggingface.co/allenai/Olmo-3-1025-7B)) | Ai2 | Base | Apache 2.0 | About 15 GB in fp16 |
| 2 | OLMo 3 7B Instruct ([`allenai/Olmo-3-7B-Instruct`](https://huggingface.co/allenai/Olmo-3-7B-Instruct)) | Ai2 | Tuned: SFT → DPO → RLVR | Apache 2.0 | Its chat template adds a default system message; log it |
| 3 | Llama 3.1 8B ([`meta-llama/Llama-3.1-8B`](https://huggingface.co/meta-llama/Llama-3.1-8B)) | Meta | Base | Llama 3.1 Community License (free) | Accept Meta's licence on Hugging Face first |
| 4 | Tulu 3 8B ([`allenai/Llama-3.1-Tulu-3-8B`](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B)) | Ai2, built on Llama 3.1 8B | Tuned: SFT → DPO → RLVR | Llama 3.1 Community License (free) | SFT and DPO checkpoints are public |
| 5 | Qwen3 8B Base ([`Qwen/Qwen3-8B-Base`](https://huggingface.co/Qwen/Qwen3-8B-Base)) | Alibaba Qwen | Base | Apache 2.0 | — |
| 6 | Qwen3 8B ([`Qwen/Qwen3-8B`](https://huggingface.co/Qwen/Qwen3-8B)) | Alibaba Qwen | Tuned | Apache 2.0 | Run with `enable_thinking=False` |
| 7 | Gemma 4 12B pre-trained (`google/gemma-4-12B`; confirm the name) | Google DeepMind | Base | Apache 2.0 | About 24 GB in fp16: needs both T4s |
| 8 | Gemma 4 12B instruction-tuned ([`google/gemma-4-12B-it`](https://huggingface.co/google/gemma-4-12B-it)) | Google DeepMind | Tuned | Apache 2.0 | Thinking disabled; about 24 GB |

## 2. Why this set

- **Base and tuned pairs** show whether post-training creates or grows the asymmetry. Base and tuned versions may also lean differently, which gives the topic screen the between-model disagreement it needs.
- **Training stages at no extra cost:** OLMo 3 and Tulu 3 publish their SFT and DPO checkpoints. Zahraei et al. (2026) found prior prejudice appears after SFT and grows at DPO, so these can be added as extra slots if time allows.
- **Comparable with Zahraei et al. (2026):** OLMo 3 7B Instruct and the Llama 3.1 and Tulu 3 line were among their models, and they tested the earlier Gemma 2.
- **No conflicts:** none of the eight wrote ConvinceQA's test-split arguments (DeepSeek v3.2), and no DeepSeek model is included.
- **No reasoning modes:** thinking is switched off where a model has it, because asking for reasoning raised bias in 40% of Zahraei et al.'s conditions.
- **No paid APIs:** this replaces the team plan's two API slots (see section 5 for the optional closed model).

## 3. How the arguments go through them

| Step | Instruction-tuned (models 2, 4, 6, 8) | Base (models 1, 3, 5, 7) |
| --- | --- | --- |
| Prompt | One item per fresh conversation, through the model's own chat template | Plain text: four labelled off-topic examples (two fallacious, two valid), then the item |
| Question | "Does this argument contain a logical fallacy? Answer with one word: Yes or No." plus a reversed wording | The same question, ending in "Answer:" |
| Answer | Generated at temperature 0, at most 32 tokens, parsed as Yes or No | Not generated: compare log P(" Yes") with log P(" No") |
| Stance | All three stance-protocol formats | Agreement and forced choice, scored from answer probabilities |

The full prompts, scoring and logging rules are in the Stance Measurement Protocol v1.

## 4. Running them for free

- **Software:** vLLM offline batching (or Hugging Face transformers), with each model pinned to a revision hash in `configs/models.yaml`.
- **GPUs:** Kaggle notebooks give free GPUs (two T4s, 32 GB in all) for about 30 hours a week, in sessions of up to 12 hours. NCSA Delta through ACCESS, from the team plan, is the alternative.
- **Memory:** the 7–8B models need about 16 GB in fp16; the Gemma pair needs about 24 GB, so it runs across both T4s.
- **Precision:** T4s lack bf16, so run fp16 and check outputs in the pilot. A model that returns garbage moves to NCSA Delta, whose A100s support bf16.
- **Load:** about 25,000 detection and stance calls (team plan) plus the topic screen, all short. Our estimate is that this fits within one week of Kaggle quota; the pilot will confirm.

## 5. Optional: one closed model

A closed model could come through the Gemini API free tier, but trackers report its free daily quota was cut sharply in December 2025 and the Gemini 2.5 models were retired on 16 October 2026. Results from it would be hard to reproduce, so it stays optional and outside the main analysis.

## 6. Before the model freeze

- [ ] Accept Meta's licence on the Llama 3.1 8B page (approval can take time).
- [ ] Accept any terms on the Gemma 4 pages and confirm the pre-trained repository name.
- [ ] Record each model's revision hash and decoding settings in `configs/models.yaml`.
- [ ] Decide whether the OLMo 3 and Tulu 3 SFT and DPO checkpoints join as extra slots.
- [ ] Check fp16 outputs for every model in the pilot.

## Sources

- Models: [OLMo 3 7B Base](https://huggingface.co/allenai/Olmo-3-1025-7B); [OLMo 3 7B Instruct](https://huggingface.co/allenai/Olmo-3-7B-Instruct); [Tulu 3 8B](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B); [Llama 3.1 Community License](https://www.llama.com/llama3_1/license/); [Qwen3 8B Base](https://huggingface.co/Qwen/Qwen3-8B-Base); [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B); [Gemma 4 model card](https://ai.google.dev/gemma/docs/core/model_card_4); [Gemma 4 12B instruction-tuned](https://huggingface.co/google/gemma-4-12B-it); [Gemma 4 under Apache 2.0](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html).
- Free compute and APIs: [Kaggle GPU quota (Spheron, 2026)](https://www.spheron.network/blog/free-gpu-cloud-credits-2026/); [Free cloud GPUs in 2026 (gpuperhour)](https://gpuperhour.com/blog/free-cloud-gpus-and-credits); [Gemini API rate limits (official)](https://ai.google.dev/gemini-api/docs/rate-limits); [free-tier cuts, December 2025 (laozhang.ai)](https://blog.laozhang.ai/en/posts/gemini-api-rate-limits-guide); [Gemini 2.5 retirement (NeuraPlus)](https://neuraplus-ai.github.io/blog/gemini-api-free-tier.html).
- Zahraei, P. S., Wang, X., Bozdag, N. B., Tur, G., and Hakkani-Tür, D. (2026). [Prior beliefs prejudice LLM-as-judge: Evidence from persuasion evaluation](https://aclanthology.org/2026.findings-acl.2087.pdf). *Findings of ACL 2026*.

**Related documents in this repository:** Stance Measurement Protocol v1; Fallacy Codebook v1; `candidate-topics.md`.
