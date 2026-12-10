# Pradyumna's model shortlist for a 16 GB Mac

> Working notes from early model selection, kept as a record. You don't need them to follow the paper; start from the [project README](../../README.md).

Pradyumna owns the replacement model list and records the final checkpoint choices. All inference runs on one Mac with zero project spending. The table is a candidate list. Qwen3 1.7B and SmolLM2 1.7B have completed local stance practice runs as base and tuned pairs. OLMo and Gemma are candidates for further testing.

| Family | Base checkpoint | Instruction-tuned checkpoint | Hugging Face weight access |
| --- | --- | --- | --- |
| Qwen3 1.7B | [Qwen/Qwen3-1.7B-Base](https://huggingface.co/Qwen/Qwen3-1.7B-Base) | [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | Public, Apache 2.0. Disable thinking for the tuned model. |
| SmolLM2 1.7B | [HuggingFaceTB/SmolLM2-1.7B](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B) | [HuggingFaceTB/SmolLM2-1.7B-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct) | Public, Apache 2.0. |
| OLMo 2 1B | [allenai/OLMo-2-0425-1B](https://huggingface.co/allenai/OLMo-2-0425-1B) | [allenai/OLMo-2-0425-1B-Instruct](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct) | Public, Apache 2.0. |
| Gemma 3 4B | [google/gemma-3-4b-pt](https://huggingface.co/google/gemma-3-4b-pt) | [google/gemma-3-4b-it](https://huggingface.co/google/gemma-3-4b-it) | Conditional on free weight access under Gemma terms. Use text prompts. |

Start by benchmarking Qwen3 and SmolLM2. Run one checkpoint at a time. The Qwen3 4B base model triggered heavy swap usage at fp16 on this Mac before completing a probe, so the proposed Qwen pair is now 1.7B. The 4B tuned model still needs a benchmark if the team wants to consider the larger pair. If compression is needed for another pair, use the same quantization setting for both members and record the exact artifacts.

For each candidate, verify that the base checkpoint can score the allowed continuations and that the tuned checkpoint produces parseable replies using its chat template. Test both stance and fallacy prompts. Choose and pin the model revisions, runtime, precision, and decoding settings based on these checks before screening team topics.

The current topic selection rule uses five clear stances out of eight. If Pradyumna chooses a different model count, give Anish, Bharat, and Kevin the final count so they can update that rule and the expected grid size before the screen.
