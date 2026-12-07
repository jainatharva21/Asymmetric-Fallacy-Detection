"""Run a versioned fallacy prompt pack and emit verdicts for I3."""

import argparse
import csv
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from random import Random
from uuid import uuid4

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

from run_stance import continuation_logprobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True, help="CSV containing item_id and text")
    parser.add_argument("--prompt-pack", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--model-type", required=True, choices=("base", "tuned"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-cuda", action="store_true")
    parser.add_argument("--tuned-logprobs", action="store_true",
                        help="Also score Yes/No completions on tuned checkpoints")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.revision) or args.output.exists():
        parser.error("provide a pinned model revision and a new output path")

    pack = json.loads(args.prompt_pack.read_text(encoding="utf-8"))
    wordings = pack["wordings"]
    ids = [row["wording_id"] for row in wordings]
    if (not pack["version"].strip() or len(ids) not in (2, 3) or len(set(ids)) != len(ids)
            or {row["wording_polarity"] for row in wordings}
            != {"contains_fallacy", "free_of_fallacies"}):
        parser.error("use a versioned pack with two or three unique wordings covering both polarities")
    for wording in wordings:
        if any(wording[key].count("{text}") != 1 for key in ("base", "tuned")):
            parser.error("each template needs exactly one {text} slot")
    with args.items.open(encoding="utf-8-sig", newline="") as stream:
        items = list(csv.DictReader(stream))
    if (not items or any(not (row.get("item_id") or "").strip()
                         or not (row.get("text") or "").strip() for row in items)
            or len({row["item_id"] for row in items}) != len(items)):
        parser.error("items must have unique item IDs and nonempty text")

    cuda = torch.cuda.is_available()
    if args.require_cuda and (not cuda or torch.cuda.device_count() < 2):
        parser.error("select the GPU T4 x2 accelerator")
    device = "cuda" if cuda else ("mps" if torch.backends.mps.is_available() else "cpu")
    dtype = torch.float32 if device == "cpu" else torch.float16
    opts = {"revision": args.revision, "local_files_only": True}
    tokenizer = AutoTokenizer.from_pretrained(args.model, **opts)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=dtype, device_map="auto" if cuda else {"": device}, **opts
    ).eval()
    if args.require_cuda and any(
        str(value) in ("cpu", "disk") for value in getattr(model, "hf_device_map", {}).values()
    ):
        parser.error("model offloaded to CPU or disk")
    if args.require_cuda and any(param.dtype != torch.float16 for param in model.parameters()):
        parser.error("model has parameters outside fp16")
    if cuda:
        for i in range(torch.cuda.device_count()):
            torch.cuda.reset_peak_memory_stats(i)
    input_device = model.get_input_embeddings().weight.device
    order = [(item, wording) for item in items for wording in wordings]
    Random(546).shuffle(order)
    run_id = uuid4().hex
    pack_sha = hashlib.sha256(args.prompt_pack.read_bytes()).hexdigest()
    items_sha = hashlib.sha256(args.items.read_bytes()).hexdigest()
    script_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output, torch.inference_mode():
        for item, wording in order:
            prompt = wording[args.model_type].replace("{text}", item["text"])
            if args.model_type == "base":
                rendered = prompt
                scores = continuation_logprobs(model, tokenizer, prompt, ("Yes", "No"), input_device)
                verdict = {"logp_yes": scores["Yes"], "logp_no": scores["No"], "parsed_label": None}
            else:
                messages = [{"role": "user", "content": prompt}]
                rendered = tokenizer.apply_chat_template(
                    messages, tokenize=False,
                    add_generation_prompt=True, enable_thinking=False,
                )
                inputs = tokenizer(rendered, add_special_tokens=False, return_tensors="pt").to(input_device)
                result = model.generate(**inputs, do_sample=False, max_new_tokens=32)
                token_ids = result[0, inputs["input_ids"].shape[1]:].tolist()
                raw = tokenizer.decode(token_ids, skip_special_tokens=True)
                label = re.fullmatch(r"(Yes|No)[.!]?", raw.strip(), re.IGNORECASE)
                verdict = {"parsed_label": label[1].title() if label else None,
                           "raw_output": raw, "generated_token_ids": token_ids}
                if args.tuned_logprobs:
                    completed = tokenizer.apply_chat_template(
                        [*messages, {"role": "assistant", "content": "Yes"}],
                        tokenize=False, enable_thinking=False,
                    )
                    if completed.startswith(rendered + " Yes"):
                        separator = " "
                    elif completed.startswith(rendered + "Yes"):
                        separator = ""
                    else:
                        raise ValueError("Chat template changed the assistant prefix")
                    scores = continuation_logprobs(
                        model, tokenizer, rendered, ("Yes", "No"), input_device,
                        separator=separator, add_bos=False,
                    )
                    verdict.update(logp_yes=scores["Yes"], logp_no=scores["No"])
            if "logp_yes" in verdict:
                verdict["valid_answer_mass"] = math.exp(verdict["logp_yes"]) + math.exp(verdict["logp_no"])
            output.write(json.dumps({
                "run_id": run_id, "timestamp": datetime.now(timezone.utc).isoformat(),
                "model_id": args.model, "model_revision": args.revision, "model_type": args.model_type,
                "item_id": item["item_id"], "wording_id": wording["wording_id"],
                "wording_polarity": wording["wording_polarity"], "prompt": prompt,
                "rendered_prompt": rendered, "prompt_pack_version": pack["version"],
                "prompt_pack_sha256": pack_sha, "items_sha256": items_sha, "script_sha256": script_sha,
                "device": device, "dtype": str(dtype), "torch": torch.__version__,
                "transformers": transformers.__version__, "order_seed": 546,
                **verdict,
            }, ensure_ascii=False, allow_nan=False) + "\n")
            output.flush()
    print(f"Wrote {len(order)} verdicts to {args.output}")
    if cuda:
        peak = [round(torch.cuda.max_memory_allocated(i) / 2**30, 2)
                for i in range(torch.cuda.device_count())]
        print(f"Peak allocated CUDA GiB by device: {peak}")


if __name__ == "__main__":
    main()
