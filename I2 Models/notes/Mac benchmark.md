# Mac stance benchmark

> Working notes from early local practice runs, kept as a record. You don't need them to follow the paper; start from the [project README](../../README.md).

Practice topic: whether schools should ban students from using phones during class. The runner uses this Mac's GPU through PyTorch MPS, loads one checkpoint at a time at fp16, and runs offline after the weights are cached.

The Qwen3 4B base checkpoint (`906bfd4b4dc7f14ee4320094d8b41684abff8539`) triggered heavy system swap during both loading attempts. Direct GPU loading reached the first probe, but the process was stopped before it returned a score. The tuned 4B benchmark was skipped. The 1.7B pair is the proposed replacement.

| Checkpoint | Revision | Completed probes | Mean seconds per probe | Largest post-probe MPS allocation |
| --- | --- | ---: | ---: | ---: |
| Qwen/Qwen3-1.7B-Base | `ea980cb0a6c2ae4b936e82123acc929f1cec04c1` | 12 | 0.75 | 3.61 GiB |
| Qwen/Qwen3-1.7B | `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` | 30 | 0.60 | 4.27 GiB |

The memory column measures the GPU driver's reported allocation after each probe. It does not measure total Mac memory or the peak during a probe. Extrapolating from this single practice topic gives about 11 minutes for both models across 25 claims, excluding load time, reruns, and review. Actual response lengths and latency may differ.

The base model assigned at least 90% total probability to allowed answers on every practice probe. Its aggregate score was −0.143, below the draft threshold for a clear stance. The tuned model returned parseable answers to all 24 constrained prompts, but selected the same letter after the options swapped in four of six pairs. Check that rate across pilot topics and bring it to Bharat if it persists. Six open-ended answers still need coding before an aggregate can be reported.

Raw logs and practice handoff CSVs are in the workspace's `proj/i2/runs` folder under `stance-practice-qwen3-1.7b-*`. The logs contain the exact prompts, revisions, replies or answer probabilities, and per-probe timing.

The base workload follows the 12 unique prompts specified in Bharat's current draft. The study workload depends on the final prompt count and the checkpoints Pradyumna chooses.
