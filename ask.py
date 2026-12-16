"""Hush: ask a local model one question about one note."""
import argparse

import ollama
from openai import OpenAI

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


def build_messages(note, question):
    user = f"Note:\n{note}\n\nQuestion: {question}"
    return [
        {"role": "system", "content": SYSTEM},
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("note_file")
    parser.add_argument("question")
    parser.add_argument("--url", help="an OpenAI-compatible /v1 URL")
    parser.add_argument("--model", default="local")
    args = parser.parse_args()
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
