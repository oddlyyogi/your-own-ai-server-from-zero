"""Hush: score a local model on our own 20 questions."""
import argparse
import json
import re
import time
from pathlib import Path

import ollama

import ask
import compare

HERE = Path(__file__).parent
EVALSET = HERE / "evalset.jsonl"
RESULTS = HERE / "results.json"
TABLE = HERE / "results.md"

# Sampling from each model card.
QWEN_NO_THINK = {
    "temperature": 0.7, "top_p": 0.8, "top_k": 20, "presence_penalty": 1.5,
}
QWEN_THINK = {
    "temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 1.5,
}
GEMMA = {"temperature": 1.0, "top_p": 0.95, "top_k": 64}


def sampling(model, think):
    if model.startswith("gemma"):
        return GEMMA
    if think:
        return QWEN_THINK
    return QWEN_NO_THINK


def load_cases(path=EVALSET):
    lines = Path(path).read_text().splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def mentions(text, phrase):
    # Whole words only: "800" must not match inside "14800".
    pattern = r"(?<![\w.])" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text) is not None


def passed(answer, expect):
    found = compare.normalize(answer)
    if "don't know" in found and "don't know" not in expect:
        return False  # a refusal is not an answer
    for word in expect:
        choices = word.split("|")  # "4 tabs|four tabs": either one
        if not any(mentions(found, choice) for choice in choices):
            return False
    return True


def ask_case(client, model, case, think, ctx=None):
    note = (HERE / "notes" / case["note"]).read_text()
    options = {"seed": 42, **sampling(model, think)}
    if ctx:
        options["num_ctx"] = ctx  # room for the note AND the thinking
    return client.chat(
        model=model,
        messages=ask.build_messages(note, case["question"]),
        think=think,
        options=options,
    )


def score(client, model, cases, think=False, ctx=None):
    row = {"model": model, "think": think, "ctx": ctx,
           "passed": 0, "total": 0,
           "tokens": 0, "seconds": 0.0, "reading": 0.0,
           "thinking_chars": 0}
    start = time.perf_counter()
    for case in cases:
        response = ask_case(client, model, case, think, ctx)
        answer = response.message.content
        ok = passed(answer, case["expect"])
        row["passed"] += ok
        row["total"] += 1
        row["tokens"] += response.eval_count
        row["seconds"] += response.eval_duration / 1e9
        row["reading"] += response.prompt_eval_duration / 1e9
        row["thinking_chars"] += len(response.message.thinking or "")
        mark = "PASS" if ok else "FAIL"
        print(f"{mark} {case['id']:2} {case['kind']:11} | {case['question']}")
        stop = response.done_reason  # "length" = ran out of room
        print(f"     {response.eval_count:4} tok {stop:6} |",
              " ".join(answer.split()))
    row["wall"] = round(time.perf_counter() - start, 1)
    return row


def write_table(rows, path=TABLE):
    lines = [
        "| model | thinking | context | score | tokens | tokens/s "
        "| reading s | wall s |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        speed = r["tokens"] / r["seconds"]
        think = "on" if r["think"] else "off"
        ctx = r["ctx"] or "default"
        lines.append(
            f"| {r['model']} | {think} | {ctx} | {r['passed']}/{r['total']} "
            f"| {r['tokens']} | {speed:.1f} | {r['reading']:.1f} "
            f"| {r['wall']} |"
        )
    Path(path).write_text("\n".join(lines) + "\n")


def save(row, path=RESULTS, table=TABLE):
    rows = {}
    if Path(path).exists():
        rows = json.loads(Path(path).read_text())
    key = f"{row['model']} {row['think']} {row['ctx']} {row['total']}"
    rows[key] = row
    Path(path).write_text(json.dumps(rows, indent=2) + "\n")
    write_table(rows.values(), table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("--think", action="store_true")
    parser.add_argument("--ctx", type=int)
    parser.add_argument("--only", type=int, nargs="*")
    args = parser.parse_args()
    client = ollama.Client()
    cases = load_cases()
    if args.only:
        cases = [case for case in cases if case["id"] in args.only]
    row = score(client, args.model, cases, args.think, args.ctx)
    speed = row["tokens"] / row["seconds"]
    print(f"{row['passed']}/{row['total']} passed, {row['tokens']} tokens, "
          f"{speed:.1f} tokens/s, {row['wall']} s")
    save(row)


if __name__ == "__main__":
    main()
