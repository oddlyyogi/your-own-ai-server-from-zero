"""Hush: does search find the answer to our eval questions?"""
import argparse

import ollama

import index
import score
import search


def check(client, model, chunks, vectors, case):
    """Is the right note first? Is the answer in the top 3 chunks?"""
    hits = search.search(client, model, chunks, vectors, case["question"])
    first = hits[0][1]["note"] == case["note"]
    context = "\n\n".join(chunk["text"] for _, chunk in hits)
    found = score.passed(context, case["expect"])
    return first, found, hits


def evaluate(client, model, cases, dims=None):
    chunks, vectors = index.build(client, model, dims=dims)
    firsts = founds = 0
    answerable = [c for c in cases if c["kind"] != "not-in-note"]
    for case in cases:
        first, found, hits = check(client, model, chunks, vectors, case)
        firsts += first
        if case in answerable:
            founds += found
            if not found:
                print(f"  q{case['id']} missed, top chunk:")
                print("   ", search.describe(*hits[0]))
    print(f"{model} dims {vectors.shape[1]}: right note first "
          f"{firsts}/{len(cases)}, answer in top 3 "
          f"{founds}/{len(answerable)}")
    return firsts, founds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=index.MODEL)
    parser.add_argument("--dims", type=int)
    parser.add_argument("--no-prefix", action="store_true")
    args = parser.parse_args()
    if args.no_prefix:
        index.DOC_PREFIX.clear()
        search.QUERY_PREFIX.clear()
    cases = score.load_cases("evalset.jsonl")
    evaluate(ollama.Client(), args.model, cases, args.dims)


if __name__ == "__main__":
    main()
