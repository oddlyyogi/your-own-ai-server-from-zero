"""Hush: does the model pick the right tool with the right arguments?"""
import argparse
import json
from pathlib import Path

import ollama

import agent
import ask
import score

CASES = Path(__file__).parent / "toolcases.jsonl"


def first_call(messages):
    calls = messages[2].tool_calls or []  # the model's first reply
    if not calls:
        return "none", {}
    return calls[0].function.name, dict(calls[0].function.arguments)


def check(case, messages, answer):
    name, args = first_call(messages)
    tool_ok = name in case["tool"].split("|")
    args_ok = tool_ok
    for key, value in case["args"].items():
        args_ok = args_ok and str(args.get(key)) == value
    tool_turns = [m for m in messages[2:] if isinstance(m, dict)]
    errors = [m for m in tool_turns if m["content"].startswith("Error")]
    return {
        "id": case["id"], "first": name, "args": args,
        "tool_ok": tool_ok, "args_ok": args_ok,
        "answer_ok": score.passed(answer, case["expect"]),
        "steps": len(messages) - 2 - len(tool_turns),
        "errors": len(errors), "answer": answer,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=ask.MODEL)
    parser.add_argument("--only", type=int, nargs="*")
    args = parser.parse_args()
    client = ollama.Client()
    rows = []
    for case in score.load_cases(CASES):
        if args.only and case["id"] not in args.only:
            continue
        answer, messages = agent.run(
            client, case["question"], args.model, show=lambda s: None
        )
        row = check(case, messages, answer)
        rows.append(row)
        marks = ["ok " if row[k] else "NO "
                 for k in ("tool_ok", "args_ok", "answer_ok")]
        print(f"{row['id']:>2} {''.join(marks)} steps {row['steps']} "
              f"errors {row['errors']}  {row['first']} "
              f"{json.dumps(row['args'])[:60]}")
    for key in ("tool_ok", "args_ok", "answer_ok"):
        total = sum(row[key] for row in rows)
        print(f"{key}: {total}/{len(rows)}")


if __name__ == "__main__":
    main()
