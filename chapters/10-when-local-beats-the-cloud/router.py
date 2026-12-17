"""Hush: answer on our machine first; the cloud only if we allow it."""
import argparse
import os

import ollama
from openai import OpenAI

import ask
import tune

LOCAL_CTX = 4096  # what Ollama gave the 4B on our machine
TOO_LONG = "longer than the context length"


class Refused(Exception):
    """Raised instead of sending a note to the cloud without opt-in."""


def ask_local(client, note, question):
    options = {**ask.OPTIONS, "num_ctx": LOCAL_CTX}
    response = client.chat(
        model=ask.MODEL,
        messages=ask.build_messages(note, question),
        think=False,
        options=options,
    )
    return response.message.content


def ask_cloud(client, model, note, question, allow_cloud):
    # The last gate before a note leaves our machine.
    if not allow_cloud:
        raise Refused("the note stays here: no --allow-cloud")
    response = client.chat.completions.create(
        model=model,
        messages=ask.build_messages(note, question),
    )
    return response.choices[0].message.content


def cloud_client():
    # Code only in this project: with no key set, nothing is sent.
    key = os.environ.get("HUSH_CLOUD_KEY")
    if not key:
        return None
    url = os.environ["HUSH_CLOUD_URL"]
    return OpenAI(base_url=url, api_key=key)


def route(local, cloud, note, question, allow_cloud=False):
    try:
        return "local", ask_local(local, note, question)
    except ollama.ResponseError as error:
        if TOO_LONG not in str(error):
            raise
    if not allow_cloud:
        return "stopped", "Too long for the local model. Nothing was sent."
    if cloud is None:
        return "stopped", "No cloud key is set. Nothing was sent."
    model = os.environ["HUSH_CLOUD_MODEL"]
    return "cloud", ask_cloud(cloud, model, note, question, allow_cloud)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("note_file", nargs="?")
    parser.add_argument("question")
    parser.add_argument("--all", action="store_true", help="every note")
    parser.add_argument("--allow-cloud", action="store_true")
    args = parser.parse_args()
    if args.all:
        note = tune.all_notes()
    else:
        with open(args.note_file, encoding="utf-8") as f:
            note = f.read()
    where, answer = route(ollama.Client(), cloud_client(), note,
                          args.question, args.allow_cloud)
    print(f"[{where}] {answer}")
    print(f"note size: {len(note):,} characters")


if __name__ == "__main__":
    main()
