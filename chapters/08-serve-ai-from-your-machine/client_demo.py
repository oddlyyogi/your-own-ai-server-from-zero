"""Hush: any app with an OpenAI client can now ask our local model."""
import argparse
from pathlib import Path

from openai import AuthenticationError, OpenAI

import ask
from server import proxy

# server name -> (base URL, model name it expects)
SERVERS = {
    "ollama": ("http://127.0.0.1:11434/v1", "qwen3.5:4b-q4_K_M"),
    "proxy": ("http://127.0.0.1:9438/v1", "qwen3.5:4b-q4_K_M"),
    "llama.cpp": ("http://127.0.0.1:8938/v1", "local"),
}
NOTE = Path(__file__).parent / "notes" / "2026-01-27-router-and-wifi-setup.md"
QUESTION = "When does the visitor wifi turn off?"


def model_names(client):
    return [model.id for model in client.models.list()]


def stream_answer(client, model, note, question):
    stream = client.chat.completions.create(
        model=model,
        messages=ask.build_messages(note, question),
        stream=True,
        **ask.V1_OPTIONS,
    )
    parts = []
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            text = chunk.choices[0].delta.content
            print(text, end="", flush=True)  # words appear as they come
            parts.append(text)
    print()
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", choices=SERVERS)
    parser.add_argument("--wrong-key", action="store_true")
    args = parser.parse_args()
    url, model = SERVERS[args.server]
    key = "ollama"  # Ollama needs some value but ignores it
    if args.server != "ollama":
        key = proxy.load_key()
    if args.wrong_key:
        key = "hush-not-the-right-key"
    client = OpenAI(base_url=url, api_key=key, max_retries=0)
    try:
        print("models:", ", ".join(model_names(client)))
        stream_answer(client, model, NOTE.read_text(), QUESTION)
    except AuthenticationError as error:
        print("refused:", error.status_code, error.body)


if __name__ == "__main__":
    main()
