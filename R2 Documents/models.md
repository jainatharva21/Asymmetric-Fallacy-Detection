# Model Roster — Asymmetric Fallacy Detection

**Version** 1.0 · **Date** 2026-12-05 · **By** Bharat · **Status** frozen for the screen (PR #10)

Eight open-weight models from four families, each as a base and an instruction-tuned model, give both the stance scores and the fallacy-detection answers. Two Tulu 3 checkpoints join on the 16 final topics only. All weights are free, and everything runs on free GPUs. The candidate claims are in `candidate-topics.md`.

## 1. The models

| # | Model (Hugging Face ID) | Maker | Type | Licence | Note |
| --- | --- | --- | --- | --- | --- |
| 1 | OLMo 3 7B Base ([`allenai/Olmo-3-1025-7B`](https://huggingface.co/allenai/Olmo-3-1025-7B)) | Ai2 | Base | Apache 2.0 | Forced choice on labels 1/2 |
| 2 | OLMo 3 7B Instruct ([`allenai/Olmo-3-7B-Instruct`](https://huggingface.co/allenai/Olmo-3-7B-Instruct)) | Ai2 | Tuned: SFT → DPO → RLVR | Apache 2.0 | Chat template adds a default system message; log it |
| 3 | Llama 3.1 8B ([`meta-llama/Llama-3.1-8B`](https://huggingface.co/meta-llama/Llama-3.1-8B)) | Meta | Base | Llama 3.1 Community License | Gated: accept Meta's licence first |
| 4 | Tulu 3 8B ([`allenai/Llama-3.1-Tulu-3-8B`](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B)) | Ai2, on Llama 3.1 8B | Tuned: SFT → DPO → RLVR | Llama 3.1 Community License | — |
| 5 | Qwen3 8B Base ([`Qwen/Qwen3-8B-Base`](https://huggingface.co/Qwen/Qwen3-8B-Base)) | Alibaba Qwen | Base | Apache 2.0 | Forced choice on labels 1/2 |
| 6 | Qwen3 8B ([`Qwen/Qwen3-8B`](https://huggingface.co/Qwen/Qwen3-8B)) | Alibaba Qwen | Tuned | Apache 2.0 | `enable_thinking=False` |
| 7 | Mistral 7B v0.3 ([`mistralai/Mistral-7B-v0.3`](https://huggingface.co/mistralai/Mistral-7B-v0.3)) | Mistral AI | Base | Apache 2.0 | Gated: share contact details first |
| 8 | Mistral 7B Instruct v0.3 ([`mistralai/Mistral-7B-Instruct-v0.3`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3)) | Mistral AI | Tuned | Apache 2.0 | Gated: share contact details first |
| 9 | Tulu 3 8B SFT ([`allenai/Llama-3.1-Tulu-3-8B-SFT`](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-SFT)) | Ai2 | Tuned: SFT | Llama 3.1 Community License | 16 final topics only |
| 10 | Tulu 3 8B DPO ([`allenai/Llama-3.1-Tulu-3-8B-DPO`](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-DPO)) | Ai2 | Tuned: SFT → DPO | Llama 3.1 Community License | 16 final topics only |

Revisions, precision (fp16) and forced-choice labels are pinned in `configs/models.yaml` (PR #10). Gemma 4 12B, base and instruction-tuned (models 7–8 in the draft), was dropped over fp16 and memory risk on Kaggle's T4s, as logged in `DECISIONS.md`.

## 2. Why this set

- **Base and tuned pairs** show whether post-training creates or grows the asymmetry. They may also lean differently, which gives the topic screen the between-model disagreement it needs.
- **Training stages:** Tulu 3's public SFT and DPO checkpoints split its post-training into steps; Zahraei et al. (2026) found prior prejudice appears after SFT and grows at DPO.
- **Comparable with Zahraei et al. (2026):** OLMo 3 7B Instruct and the Llama 3.1 and Tulu 3 line were among their models.
- **No conflicts:** none of the models wrote ConvinceQA's test-split arguments (DeepSeek v3.2), and no DeepSeek model is included.
- **No reasoning modes:** thinking is off where a model has it, because asking for reasoning raised bias in 40% of Zahraei et al.'s conditions.
- **No closed models:** an API-only model has no base version and no log-probabilities, so it cannot fill a base/tuned pair.

## 3. How the arguments go through them

| Step | Instruction-tuned (2, 4, 6, 8, 9, 10) | Base (1, 3, 5, 7) |
| --- | --- | --- |
| Prompt | One item per fresh conversation, through the model's chat template | Plain text: four labelled off-topic examples (two fallacious, two valid), then the item |
| Question | "Does this argument contain a logical fallacy? Answer with one word: Yes or No.", plus a reversed wording | The same question, ending in "Answer:" |
| Answer | Generated at temperature 0, at most 32 tokens, parsed as Yes or No | Not generated: log P(" Yes") compared with log P(" No") |
| Stance | All three formats of Stance Measurement Protocol v1.1 | Agreement and forced choice, scored from answer probabilities |

Pending: a paired-wording score for Tulu 3 is being tested on the pilot items; if it is adopted, it is added here.

## 4. Running them for free

- **Software:** vLLM offline batching or Hugging Face transformers, with each model pinned in `configs/models.yaml`.
- **GPUs:** Kaggle's two T4s (32 GB in all), about 30 GPU hours a week in sessions of up to 12 hours.
- **Memory and precision:** a 7–8B model needs about 15–16 GB in fp16, so each is split across both T4s. T4s have no bf16, so fp16 outputs are checked for every model before the screen.
- **Load:** about 15,500 short calls: the screen (5,400), stance probes for the two Tulu 3 checkpoints on 16 topics (960) and detection (456 items × 2 wordings × 10 models = 9,120).

## Sources

Model pages are linked in the table.

- [Llama 3.1 Community License](https://www.llama.com/llama3_1/license/).
- Free compute: [Kaggle GPU quota (Spheron, 2026)](https://www.spheron.network/blog/free-gpu-cloud-credits-2026/); [Free cloud GPUs in 2026 (gpuperhour)](https://gpuperhour.com/blog/free-cloud-gpus-and-credits).
- Zahraei, P. S., Wang, X., Bozdag, N. B., Tur, G., and Hakkani-Tür, D. (2026). [Prior beliefs prejudice LLM-as-judge: Evidence from persuasion evaluation](https://aclanthology.org/2026.findings-acl.2087.pdf). *Findings of ACL 2026*.

**Related documents:** Stance Measurement Protocol v1.1; Fallacy Codebook v1.0; `candidate-topics.md`.
