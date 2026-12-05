"""Run the pinned models one checkpoint at a time on Kaggle."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
import yaml
from huggingface_hub import get_hf_file_metadata, hf_hub_url, snapshot_download


ROOT = Path(__file__).resolve().parents[1]
PILOT_IDS = ("C01", "C10", "A04")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("pilot", "screen", "final-topics-only", "fallacy"))
    parser.add_argument("--topics", type=Path)
    parser.add_argument("--items", type=Path)
    parser.add_argument("--prompt-pack", type=Path)
    parser.add_argument("--core-only", action="store_true", help="Use the six core models for fallacy detection")
    parser.add_argument("--tuned-logprobs", action="store_true")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--protocol-version")
    parser.add_argument("--model", help="Run only this exact model ID")
    parser.add_argument("--choice-labels", choices=("AB", "12"), help="Override labels for a pilot")
    parser.add_argument("--pilot-topic", action="append", help="Override the pilot topic IDs")
    args = parser.parse_args()
    if args.phase == "fallacy":
        if not args.items or not args.prompt_pack:
            parser.error("fallacy requires --items and --prompt-pack")
    elif not args.topics or not args.protocol_version:
        parser.error("stance phases require --topics and --protocol-version")
    if args.tuned_logprobs and args.phase != "fallacy":
        parser.error("--tuned-logprobs applies to the fallacy phase")
    if args.core_only and args.phase != "fallacy":
        parser.error("--core-only applies to the fallacy phase")
    if args.pilot_topic and args.phase != "pilot":
        parser.error("--pilot-topic is only valid for the pilot")
    if args.choice_labels and args.phase != "pilot":
        parser.error("non-pilot runs use the pinned choice labels")
    if args.phase in ("screen", "final-topics-only") and "draft" in args.protocol_version.lower():
        parser.error("use the frozen protocol version for a research run")
    if torch.cuda.device_count() < 2:
        parser.error("select the GPU T4 x2 accelerator in the notebook")
    config = yaml.safe_load((ROOT / "configs/models.yaml").read_text())
    models = config["final_topics_only" if args.phase == "final-topics-only" else "screen"]
    if args.phase == "fallacy" and not args.core_only:
        models = [*models, *config["final_topics_only"]]
    if args.phase == "fallacy" and args.model:
        models = [*models, *config.get("candidate_models", ())]
    models = [row for row in models if not args.model or row["id"] == args.model]
    if not models:
        parser.error("model is not in the selected phase")
    for row in models:
        # Check gated access and pinned revisions before downloading weights.
        get_hf_file_metadata(hf_hub_url(row["id"], "config.json", revision=row["revision"]))
    for row in models:
        output = args.output_dir / (row["id"].replace("/", "--") + ".jsonl")
        if output.exists():
            parser.error(f"{output} already exists; use --model for the remaining checkpoints")
    for row in models:
        output = args.output_dir / (row["id"].replace("/", "--") + ".jsonl")
        print(f"Downloading {row['id']} at {row['revision']}", flush=True)
        # Use one private temporary cache per checkpoint to bound disk usage.
        with TemporaryDirectory(prefix="afd-hf-") as cache:
            snapshot_download(
                row["id"], revision=row["revision"], cache_dir=cache,
                allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt", "*.model",
                                "*.tiktoken"],
                ignore_patterns=["consolidated*.safetensors", "original/*"],
            )
            script = "run_fallacy.py" if args.phase == "fallacy" else "run_stance.py"
            cmd = [
                sys.executable, str(ROOT / "I2 Models" / script), "--output", str(output),
                "--model", row["id"], "--revision", row["revision"],
                "--model-type", row["type"], "--require-cuda",
            ]
            if args.phase == "fallacy":
                cmd.extend(("--items", str(args.items), "--prompt-pack", str(args.prompt_pack)))
                if args.tuned_logprobs:
                    cmd.append("--tuned-logprobs")
            else:
                cmd.extend(("--topics", str(args.topics), "--protocol-version", args.protocol_version,
                            "--choice-labels", args.choice_labels or row.get("choice_labels", "AB")))
            if args.phase == "pilot":
                for topic in args.pilot_topic or PILOT_IDS:
                    cmd.extend(("--topic-id", topic))
            subprocess.run(cmd, check=True, env={**os.environ, "HF_HUB_CACHE": cache,
                                                 "HF_HUB_OFFLINE": "1"})
            if args.phase == "screen":
                repeat = output.parent / "repeat" / output.name
                cmd[cmd.index("--output") + 1] = str(repeat)
                subprocess.run([*cmd, "--repeat-of", str(output)], check=True,
                               env={**os.environ, "HF_HUB_CACHE": cache, "HF_HUB_OFFLINE": "1"})


if __name__ == "__main__":
    main()
