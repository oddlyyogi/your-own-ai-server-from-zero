"""Hush: cut every note into chunks and embed them, all offline."""
import argparse
import json
from pathlib import Path

import numpy as np
import ollama

MODEL = "nomic-embed-text:v1.5"

# What each model wants in front of a document, as its model card says.
DOC_PREFIX = {
    "qwen3-embedding:0.6b": "",
    "nomic-embed-text:v1.5": "search_document: ",
}


def split_note(path):
    """One chunk per '## ' section, each starting with the note's title."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ")
    sections = [[]]
    for line in lines[1:]:
        if line.startswith("## "):
            sections.append([])
        sections[-1].append(line)
    chunks = []
    for section in sections:
        body = "\n".join(section).strip()
        if body:
            text = title + "\n" + body
            chunks.append({"note": path.name, "text": text})
    return chunks


def embed(client, model, texts, dims=None):
    """Ollama returns unit-length vectors. dims=None: full size."""
    response = client.embed(model=model, input=texts, dimensions=dims)
    return np.array(response.embeddings, dtype=np.float32)


def build(client, model, folder="notes", dims=None):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        chunks += split_note(path)
    prefix = DOC_PREFIX.get(model, "")
    texts = [prefix + chunk["text"] for chunk in chunks]
    return chunks, embed(client, model, texts, dims)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--dims", type=int)
    args = parser.parse_args()
    client = ollama.Client()
    chunks, vectors = build(client, args.model, dims=args.dims)
    np.save("vectors.npy", vectors)
    with open("chunks.json", "w", encoding="utf-8") as f:
        json.dump({"model": args.model, "chunks": chunks}, f, indent=1)
    print(f"{len(chunks)} chunks, vectors {vectors.shape}, {args.model}")


if __name__ == "__main__":
    main()
