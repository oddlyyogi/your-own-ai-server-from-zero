"""Hush: ask llama-server the same questions, check every answer."""
import json
import sys
from pathlib import Path

from openai import OpenAI

import ask

URL = "http://127.0.0.1:8938/v1"
HERE = Path(__file__).parent
QUESTIONS = HERE / "questions.json"
NOTES = HERE / "notes"
NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}


def ask_server(client, note, question):
    response = client.chat.completions.create(
        model="local",
        messages=ask.build_messages(note, question),
        extra_body={**ask.OPTIONS, **NO_THINKING},
    )
    return response.choices[0].message.content


def normalize(text):
    text = text.lower().replace("\u2019", "'")
    return text.replace(",", "").replace("*", "")


def passed(answer, expect):
    found = normalize(answer)
    if "don't know" in found and "don't know" not in expect:
        return False  # a refusal is not an answer, even with the number
    return all(word in found for word in expect)


def run(client, items, notes_dir=NOTES):
    score = 0
    for item in items:
        note = (Path(notes_dir) / item["note"]).read_text()
        answer = ask_server(client, note, item["question"])
        ok = passed(answer, item["expect"])
        score += ok
        print("PASS" if ok else "FAIL", "|", item["question"])
        print("    ", " ".join(answer.split()))
    print(f"{score}/{len(items)} passed")
    return score


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "model"
    print("==", label)
    client = OpenAI(base_url=URL, api_key="none")
    items = json.loads(QUESTIONS.read_text())
    run(client, items)


if __name__ == "__main__":
    main()
