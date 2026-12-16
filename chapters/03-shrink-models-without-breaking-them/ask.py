"""Hush: ask a local model one question about one note."""
import sys

import ollama

MODEL = "qwen3.5:4b-q4_K_M"

# Qwen3.5 model card: non-thinking mode, general tasks.
OPTIONS = {
    "seed": 42,
    "temperature": 0.7,
    "top_p": 0.8,
    "top_k": 20,
    "presence_penalty": 1.5,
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


def main():
    if len(sys.argv) != 3:
        sys.exit('usage: python ask.py NOTE_FILE "question"')
    path, question = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        note = f.read()
    client = ollama.Client()
    print(ask(client, note, question))


if __name__ == "__main__":
    main()
