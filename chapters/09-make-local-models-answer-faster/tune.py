"""Hush: time one setting several times and show the spread."""
import argparse
import json
import threading
import time
from pathlib import Path

import ollama

import ask
import speed

HERE = Path(__file__).parent
RESULTS = HERE / "tune.json"
NS = 1_000_000_000  # Ollama counts time in nanoseconds


def all_notes():
    parts = []
    for path in sorted((HERE / "notes").glob("*.md")):
        parts.append(f"From {path.name}:\n{path.read_text()}")
    return "\n\n".join(parts)


def measure(client, note, ctx, keep_alive="5m"):
    start = time.perf_counter()
    first = None
    words = []
    stream = client.chat(
        model=ask.MODEL,
        messages=ask.build_messages(note, speed.QUESTION),
        think=False,
        stream=True,
        keep_alive=keep_alive,
        options={**ask.OPTIONS, "num_ctx": ctx,
                 "num_predict": speed.MAX_TOKENS},
    )
    for part in stream:
        if part.message.content:
            if first is None:
                first = time.perf_counter()  # first visible token
            words.append(part.message.content)
        last = part  # the last part carries the engine's own counts
    return {
        "load": last.load_duration / NS,
        "prompt": last.prompt_eval_count,
        "reading": last.prompt_eval_duration / NS,
        "first": first - start,
        "tokens": last.eval_count,
        "speed": last.eval_count / (last.eval_duration / NS),
        "text": "".join(words),
    }


def loaded(client):
    return [m for m in client.ps().models if m.model == ask.MODEL]


def warm_up(client, ctx):
    """Load the model with a tiny, different request."""
    client.generate(model=ask.MODEL, prompt="Hi", think=False,
                    options={"num_ctx": ctx, "num_predict": 1})


def unload(client):
    client.generate(model=ask.MODEL, keep_alive=0)
    while loaded(client):
        time.sleep(0.2)


def together(client, note, ctx, n):
    """Send n requests at the same moment; return their results."""
    results = [None] * n

    def one(i):
        try:
            results[i] = measure(client, note, ctx)
        except ollama.ResponseError as error:
            results[i] = error  # raised below, in the main thread

    threads = [threading.Thread(target=one, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for r in results:
        if isinstance(r, Exception):
            raise r
    return results


def show(i, r):
    print(f"run {i}: load {r['load']:.2f} s, {r['prompt']} prompt tokens "
          f"read in {r['reading']:.2f} s, first token {r['first']:.2f} s, "
          f"{r['tokens']} tokens at {r['speed']:.1f} tokens/s")


def spread(results, key):
    values = [r[key] for r in results]
    return min(values), max(values)


def verdict(a, b, key):
    low_a, high_a = spread(a, key)
    low_b, high_b = spread(b, key)
    if high_a < low_b or high_b < low_a:
        return "clear difference"
    return "no clear difference"  # inside the run-to-run spread


def run(client, note, ctx, runs, warm, parallel):
    if warm:
        warm_up(client, ctx)
    results = []
    for i in range(runs):
        if not warm:
            unload(client)  # every run starts from nothing
        batch = together(client, note, ctx, parallel)
        for r in batch:
            results.append(r)
            show(len(results), r)
    return results


def summary(name, saved):
    first = spread(saved["runs"], "first")
    speed_range = spread(saved["runs"], "speed")
    print(f"{name}: {saved['size']:.1f} GB at context {saved['ctx']}, "
          f"first token {first[0]:.2f}-{first[1]:.2f} s, "
          f"{speed_range[0]:.1f}-{speed_range[1]:.1f} tokens/s")


def compare(a, b):
    saved = json.loads(RESULTS.read_text())
    summary(a, saved[a])
    summary(b, saved[b])
    for key in ("first", "reading", "speed"):
        print(f"{key}: {verdict(saved[a]['runs'], saved[b]['runs'], key)}")
    same = saved[a]["runs"][0]["text"] == saved[b]["runs"][0]["text"]
    print("same answer, word for word:", same)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", help="a label for this setting")
    parser.add_argument("--ctx", type=int, default=4096)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--warm", action="store_true",
                        help="keep the model loaded between runs")
    parser.add_argument("--long", action="store_true", help="all notes")
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--compare", nargs=2, metavar="NAME")
    args = parser.parse_args()
    if args.compare:
        compare(*args.compare)
        return
    if not args.name:
        parser.error("give the setting a name, or use --compare")
    client = ollama.Client()
    note = all_notes() if args.long else speed.NOTE.read_text()
    try:
        runs = run(client, note, args.ctx, args.runs,
                   args.warm, args.parallel)
    except ollama.ResponseError as error:
        raise SystemExit(f"refused: {error.error}")
    size = sum(m.size for m in loaded(client)) / 1e9
    saved = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    saved[args.name] = {"ctx": args.ctx, "size": size, "runs": runs}
    RESULTS.write_text(json.dumps(saved, indent=1))
    summary(args.name, saved[args.name])


if __name__ == "__main__":
    main()
