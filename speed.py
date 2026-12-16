"""Hush: measure tokens/s the same way on any OpenAI-style engine."""
import argparse
import statistics
import time
from pathlib import Path

from openai import OpenAI

import ask

# engine name -> (base URL, model name the server expects)
ENGINES = {
    "llama.cpp": ("http://127.0.0.1:8938/v1", "local"),
    "ollama": ("http://127.0.0.1:11434/v1", "hush-q4"),
    "mlx": ("http://127.0.0.1:9438/v1", "default_model"),
}
HERE = Path(__file__).parent
NOTE = HERE / "notes" / "2026-12-08-kestrel-project-retrospective.md"
QUESTION = "Summarize this note in ten bullet points."
MAX_TOKENS = 256


def measure(client, model, note, question=QUESTION):
    start = time.perf_counter()
    first = None
    usage = None
    stream = client.chat.completions.create(
        model=model,
        messages=ask.build_messages(note, question),
        max_tokens=MAX_TOKENS,
        stream=True,
        stream_options={"include_usage": True},
        **ask.V1_OPTIONS,
    )
    for chunk in stream:
        if chunk.usage:
            usage = chunk.usage  # the engine's own token counts
        if chunk.choices and chunk.choices[0].delta.content:
            if first is None:
                first = time.perf_counter()  # first visible token
    end = time.perf_counter()
    tokens = usage.completion_tokens
    return {
        "prompt": usage.prompt_tokens,
        "tokens": tokens,
        "first": first - start,
        "speed": (tokens - 1) / (end - first),
    }


def run(client, model, note, runs):
    measure(client, model, "Hello.", "Say hi.")  # warm-up: load the model
    results = []
    for i in range(runs):
        r = measure(client, model, note)
        results.append(r)
        print(f"run {i + 1}: {r['prompt']} prompt tokens, "
              f"first token {r['first']:.2f} s, "
              f"{r['tokens']} tokens at {r['speed']:.1f} tokens/s")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=ENGINES)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    url, model = ENGINES[args.engine]
    client = OpenAI(base_url=url, api_key="none")
    results = run(client, model, NOTE.read_text(), args.runs)
    speed = statistics.median(r["speed"] for r in results)
    print(f"| {args.engine} | {results[0]['first']:.2f} s "
          f"| {speed:.1f} tokens/s |")


if __name__ == "__main__":
    main()
