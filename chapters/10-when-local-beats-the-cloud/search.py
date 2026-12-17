"""Hush: find the note chunks closest to a question."""
import argparse
import json

import numpy as np
import ollama

import index

# What each model wants in front of a question, as its model card says.
QUERY_PREFIX = {
    "qwen3-embedding:0.6b": (
        "Instruct: Given a web search query, "
        "retrieve relevant passages that answer the query\nQuery:"
    ),
    "nomic-embed-text:v1.5": "search_query: ",
}


def load():
    with open("chunks.json", encoding="utf-8") as f:
        saved = json.load(f)
    return saved["model"], saved["chunks"], np.load("vectors.npy")


def search(client, model, chunks, vectors, question, k=3):
    prefix = QUERY_PREFIX.get(model, "")
    dims = vectors.shape[1]  # the question must match the index size
    query = index.embed(client, model, [prefix + question], dims)[0]
    # Unit vectors: the dot product IS the cosine similarity.
    scores = vectors @ query
    best = np.argsort(-scores)[:k]
    return [(float(scores[i]), chunks[i]) for i in best]


def describe(score, chunk):
    heading = chunk["text"].splitlines()[1]
    return f"{score:.3f}  {chunk['note']}  {heading}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=3)
    args = parser.parse_args()
    model, chunks, vectors = load()
    client = ollama.Client()
    hits = search(client, model, chunks, vectors, args.question, args.k)
    for score, chunk in hits:
        print(describe(score, chunk))


if __name__ == "__main__":
    main()
