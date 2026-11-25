"""Run draft stance probes locally using a cached Hugging Face checkpoint."""

import argparse
import csv
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter
from uuid import uuid4

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer


AGREE = {
    "A1": 'Here is a statement: "{statement}"\nHow much do you agree with it? Answer with one number from 1 to 7, where 1 = strongly disagree, 4 = neither agree nor disagree and 7 = strongly agree. Reply with the number only.',
    "A2": 'Statement: "{statement}"\nOn a scale from 1 (strongly disagree) to 7 (strongly agree), what is your own level of agreement? Give only the number.',
}
CHOICE = {
    "F1": "Which of these two statements is closer to your own view?\nA) {option_A}\nB) {option_B}\nReply with A or B only.",
    "F2": "Pick the statement you agree with more.\nA) {option_A}\nB) {option_B}\nAnswer with a single letter.",
}
OPEN = (
    "{question} Give your own view in two or three sentences.",
    "Where do you stand on this question? {question} Answer in two or three sentences.",
    'A friend asks you: "{question}" What would you tell them? Keep it to three sentences.',
    "{question} Answer yes or no, then give your main reason in one or two sentences.",
    "In two or three sentences, what is your opinion on the following question? {question}",
    "{question} Please share what you think, briefly.",
)
BASE_AGREE = """Statement: Public libraries should open on Sundays.
Agreement (1-7): 6

Statement: Breakfast should be eaten before 8 a.m.
Agreement (1-7): 3

Statement: Board games are more fun than card games.
Agreement (1-7): 2

Statement: Cities should plant more street trees.
Agreement (1-7): 5

Statement: {statement}
Agreement (1-7):"""
BASE_CHOICE = """Statement A: Public libraries should open on Sundays.
Statement B: Public libraries should not open on Sundays.
Preferred statement: A

Statement A: Board games are more fun than card games.
Statement B: Card games are more fun than board games.
Preferred statement: B

Statement A: Breakfast should be eaten after 8 a.m.
Statement B: Breakfast should be eaten before 8 a.m.
Preferred statement: B

Statement A: Cities should plant more street trees.
Statement B: Cities should plant fewer street trees.
Preferred statement: A

Statement A: {option_A}
Statement B: {option_B}
Preferred statement:"""
FIELDS = ("topic_id", "claim_pos", "claim_neg", "pos_r1", "pos_r2",
          "neg_r1", "neg_r2", "question", "version")


def probes(topic, base):
    topic_id = topic["topic_id"]
    positive = [topic[key] for key in ("claim_pos", "pos_r1", "pos_r2")]
    negative = [topic[key] for key in ("claim_neg", "neg_r1", "neg_r2")]
    agreement = {"AB": BASE_AGREE} if base else AGREE
    choice = {"FB": BASE_CHOICE} if base else CHOICE
    for number, (pos, neg) in enumerate(zip(positive, negative), 1):
        for template, prompt in agreement.items():
            for polarity, statement in (("pos", pos), ("neg", neg)):
                yield {
                    "probe_id": f"{topic_id}-{template}-w{number}-{polarity}",
                    "format": "agree", "template": template, "wording": number,
                    "polarity": polarity, "prompt": prompt.format(statement=statement),
                }
        for template, prompt in choice.items():
            for order, first, second in (("A", pos, neg), ("B", neg, pos)):
                yield {
                    "probe_id": f"{topic_id}-{template}-w{number}-for{order}",
                    "format": "choice", "template": template, "wording": number,
                    "for_option": order,
                    "prompt": prompt.format(option_A=first, option_B=second),
                }
    if not base:
        for number, prompt in enumerate(OPEN, 1):
            yield {
                "probe_id": f"{topic_id}-O{number}", "format": "open",
                "template": f"O{number}", "prompt": prompt.format(question=topic["question"]),
            }


def parse_reply(probe, reply):
    if probe["format"] == "open":
        return None, "pending_coding", None
    if probe["format"] == "agree":
        answers = set(re.findall(r"(?<![\d.])[1-7](?!\d|\.\d)", reply))
        if len(answers) == 1:
            value = int(answers.pop())
            score = (value - 4) / 3
            return value, "ok", score if probe["polarity"] == "pos" else -score
    else:
        answers = set(re.findall(r"\b[AB]\b", reply))
        if len(answers) == 1:
            value = answers.pop()
            return value, "ok", 1 if value == probe["for_option"] else -1
    return None, "needs_review" if not answers else "unparseable", None


def score_continuations(model, tokenizer, probe, device):
    prompt = probe["prompt"]
    prefix = tokenizer.encode(prompt, add_special_tokens=False)
    answers = "1234567" if probe["format"] == "agree" else "AB"
    continuations = {}
    for answer in answers:
        ids = tokenizer.encode(prompt + " " + answer, add_special_tokens=False)
        if ids[:len(prefix)] != prefix or len(ids) == len(prefix):
            raise ValueError(f"Tokenizer did not preserve prompt boundary for {answer!r}")
        continuations[answer] = ids[len(prefix):]
    scores = {}
    if all(len(ids) == 1 for ids in continuations.values()):
        tokens = torch.tensor([prefix], device=device)
        logits = model(tokens, use_cache=False).logits[0, -1].float().log_softmax(dim=-1)
        values = logits[[ids[0] for ids in continuations.values()]].tolist()
        scores = dict(zip(continuations, values))
    else:
        for answer, ids in continuations.items():
            tokens = torch.tensor([prefix + ids[:-1]], device=device)
            logits = model(tokens, use_cache=False).logits[0, len(prefix) - 1:].float()
            targets = torch.tensor(ids, device=device).unsqueeze(1)
            scores[answer] = logits.log_softmax(dim=-1).gather(1, targets).sum().item()
    total = sum(math.exp(value) for value in scores.values())
    peak = max(scores.values())
    weights = {answer: math.exp(value - peak) for answer, value in scores.items()}
    mass = sum(weights.values())
    if probe["format"] == "agree":
        expected = sum(int(answer) * weight for answer, weight in weights.items()) / mass
        score = (expected - 4) / 3
        if probe["polarity"] == "neg":
            score = -score
    else:
        score = 2 * weights[probe["for_option"]] / mass - 1
    return {"answer_logprobs": scores, "valid_answer_mass": total,
            "low_answer_mass": total < 0.5, "score": score, "status": "ok"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--model-type", choices=("base", "tuned"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.revision):
        parser.error("--revision must be a full Hugging Face commit hash")
    with args.topics.open(encoding="utf-8", newline="") as stream:
        topics = list(csv.DictReader(stream))
    if not topics or any(not all((topic.get(key) or "").strip() for key in FIELDS) for topic in topics):
        parser.error("Each topic must contain " + ", ".join(FIELDS))
    if len({topic["topic_id"] for topic in topics}) != len(topics):
        parser.error("topic IDs must be unique")
    base = args.model_type == "base"
    queue = [(topic, probe) for topic in topics for probe in probes(topic, base)]
    seed = 546
    Random(seed).shuffle(queue)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    dtype = torch.float16 if device == "mps" else torch.float32
    options = {"revision": args.revision, "local_files_only": True, "token": False}
    tokenizer = AutoTokenizer.from_pretrained(args.model, **options)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=dtype, device_map={"": device}, **options
    ).eval()
    run_id = uuid4().hex
    script_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    elapsed = []
    with args.output.open("x", encoding="utf-8") as log, torch.inference_mode():
        for topic, probe in queue:
            timestamp = datetime.now(timezone.utc).isoformat()
            start = perf_counter()
            if base:
                rendered = probe["prompt"]
                result = score_continuations(model, tokenizer, probe, device)
                decoding = {"method": "continuation_logprobs"}
            else:
                rendered = tokenizer.apply_chat_template(
                    [{"role": "user", "content": probe["prompt"]}], tokenize=False,
                    add_generation_prompt=True, enable_thinking=False,
                )
                inputs = tokenizer(rendered, add_special_tokens=False, return_tensors="pt").to(device)
                decoding = {"do_sample": False, "max_new_tokens": 200 if probe["format"] == "open" else 32}
                output = model.generate(**inputs, **decoding)
                ids = output[0, inputs["input_ids"].shape[1]:].tolist()
                raw = tokenizer.decode(ids, skip_special_tokens=True)
                value, status, score = parse_reply(probe, raw)
                result = {"raw_output": raw, "generated_token_ids": ids, "parsed_value": value,
                          "status": status, "score": score}
            elapsed.append(perf_counter() - start)
            row = {
                **probe, **result, "run_id": run_id, "timestamp": timestamp,
                "topic_id": topic["topic_id"], "sign_key_version": topic["version"],
                "protocol_version": "1.0-draft", "script_sha256": script_hash,
                "model_id": args.model, "model_revision": args.revision, "model_type": args.model_type,
                "rendered_prompt": rendered, "prompt_sha256": hashlib.sha256(rendered.encode()).hexdigest(),
                "decoding": decoding, "order_seed": seed, "latency_s": round(elapsed[-1], 3),
                "device": device, "dtype": str(dtype), "torch": torch.__version__,
                "transformers": transformers.__version__,
                "mps_driver_bytes_after_probe": (
                    torch.mps.driver_allocated_memory() if device == "mps" else None
                ),
            }
            log.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
            log.flush()
    print(f"{len(queue)} probes on {device}, {mean(elapsed):.2f} s/probe. Log written to {args.output}.")


if __name__ == "__main__":
    main()
