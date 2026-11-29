"""Run the pinned stance models one checkpoint at a time on Kaggle."""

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
    parser.add_argument("phase", choices=("pilot", "screen", "final-topics-only"))
    parser.add_argument("--topics", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--protocol-version", required=True)
    parser.add_argument("--model", help="Run only this exact model ID")
    args = parser.parse_args()
    if args.phase != "pilot" and "draft" in args.protocol_version.lower():
        parser.error("use the frozen protocol version for a research run")
    if torch.cuda.device_count() < 2:
        parser.error("select the GPU T4 x2 accelerator in the notebook")
    config = yaml.safe_load((ROOT / "configs/models.yaml").read_text())
    models = config["final_topics_only" if args.phase == "final-topics-only" else "screen"]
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
            )
            cmd = [
                sys.executable, str(ROOT / "I2 Models/run_stance.py"),
                "--topics", str(args.topics), "--output", str(output),
                "--model", row["id"], "--revision", row["revision"],
                "--model-type", row["type"], "--protocol-version", args.protocol_version,
                "--require-cuda",
            ]
            if args.phase == "pilot":
                for topic in PILOT_IDS:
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
