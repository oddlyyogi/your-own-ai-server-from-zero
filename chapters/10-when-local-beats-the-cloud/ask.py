"""Hush: ask a local model about one note, or about all of them."""
import argparse

import ollama
from openai import OpenAI

import search

MODEL = "qwen3.5:4b-q4_K_M"

# Qwen3.5 model card: non-thinking mode, general tasks.
OPTIONS = {
    "seed": 42,
    "temperature": 0.7,
    "top_p": 0.8,
    "top_k": 20,
    "presence_penalty": 1.5,
}

# The same settings for any OpenAI-compatible engine.
V1_OPTIONS = {
    "seed": 42,
    "temperature": 0.7,
    "top_p": 0.8,
    "presence_penalty": 1.5,
    "extra_body": {
        "top_k": 20,
        "chat_template_kwargs": {"enable_thinking": False},
        "reasoning_effort": "none",
    },
}

SYSTEM = (
    "You answer questions about the user's note. "
    "Use only the note. "
    "If the note does not contain the answer, say: I don't know."
)


SYSTEM_NOTES = (
    "You answer questions about Mira's notes, written by Mira as 'I'. "
    "Use only the notes below. "
    "Name the note file your answer comes from. "
    "If the notes do not contain the answer, say: I don't know."
)


def build_messages(note, question, system=SYSTEM):
    user = f"Note:\n{note}\n\nQuestion: {question}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def ask(client, note, question):
    response = client.chat(
        model=MODEL,
        messages=build_messages(note, question),
        think=False,
        options=OPTIONS,
    )
    return response.message.content


def ask_v1(client, model, note, question):
    response = client.chat.completions.create(
        model=model,
        messages=build_messages(note, question),
        **V1_OPTIONS,
    )
    return response.choices[0].message.content


def ask_notes(client, question, hits):
    parts = []
    for _, chunk in hits:
        parts.append(f"From {chunk['note']}:\n{chunk['text']}")
    context = "\n\n".join(parts)
    response = client.chat(
        model=MODEL,
        messages=build_messages(context, question, SYSTEM_NOTES),
        think=False,
        options=OPTIONS,
    )
    return response.message.content


def ask_all(client, question):
    model, chunks, vectors = search.load()
    hits = search.search(client, model, chunks, vectors, question)
    print(ask_notes(client, question, hits))
    print("\nSources:")
    for score, chunk in hits:
        print(search.describe(score, chunk))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("note_file", nargs="?")
    parser.add_argument("question")
    parser.add_argument("--url", help="an OpenAI-compatible /v1 URL")
    parser.add_argument("--model", default="local")
    args = parser.parse_args()
    if args.note_file is None:
        ask_all(ollama.Client(), args.question)
        return
    with open(args.note_file, encoding="utf-8") as f:
        note = f.read()
    if args.url:
        client = OpenAI(base_url=args.url, api_key="none")
        print(ask_v1(client, args.model, note, args.question))
    else:
        client = ollama.Client()
        print(ask(client, note, args.question))


if __name__ == "__main__":
    main()
