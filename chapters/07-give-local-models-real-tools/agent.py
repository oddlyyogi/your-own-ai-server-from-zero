"""Hush: let a local model call our read-only tools, step by step."""
import argparse
import json

import jsonschema
import ollama

import ask
import tools

MAX_STEPS = 5
OPTIONS = {**ask.OPTIONS, "num_ctx": 8192}  # room for whole notes

SYSTEM_TOOLS = (
    "You answer questions about Mira's notes, written by Mira as 'I'. "
    "Use the tools to look things up. Never guess a note's file name. "
    "Answer in one or two sentences and name the note file."
)

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "sources"],
    "additionalProperties": False,
}


def run(client, question, model=ask.MODEL, show=print):
    messages = [
        {"role": "system", "content": SYSTEM_TOOLS},
        {"role": "user", "content": question},
    ]
    for step in range(1, MAX_STEPS + 1):
        response = client.chat(
            model=model,
            messages=messages,
            tools=tools.TOOLS,
            think=False,
            options=OPTIONS,
        )
        message = response.message
        messages.append(message)
        if not message.tool_calls:
            return message.content, messages
        for call in message.tool_calls:
            name = call.function.name
            args = dict(call.function.arguments)
            result = tools.run_tool(client, name, args)
            show(f"step {step}: {name} {json.dumps(args)}")
            show("   -> " + result.splitlines()[0][:70])
            messages.append(
                {"role": "tool", "tool_name": name, "content": result}
            )
    return f"Stopped after {MAX_STEPS} steps.", messages


def check_answer(text):
    """Parse and validate. Raises if the model broke the schema."""
    data = json.loads(text)
    jsonschema.validate(data, ANSWER_SCHEMA)
    for name in data["sources"]:
        if not (tools.NOTES / name).is_file():
            raise ValueError(f"no note named {name}")
    return data


def as_json(client, messages, model=ask.MODEL, tries=2):
    request = "Give the final answer as JSON: answer, sources."
    messages = messages + [{"role": "user", "content": request}]
    for _ in range(tries):
        response = client.chat(
            model=model,
            messages=messages,
            format=ANSWER_SCHEMA,  # Ollama constrains the output
            think=False,
            options=OPTIONS,
        )
        text = response.message.content
        try:
            return check_answer(text)
        except (ValueError, jsonschema.ValidationError) as error:
            print(f"invalid: {error}")
            retry = f"That was not valid: {error}. Try again."
            messages += [response.message,
                         {"role": "user", "content": retry}]
    raise ValueError(f"no valid answer after {tries} tries")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--model", default=ask.MODEL)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    client = ollama.Client()
    answer, messages = run(client, args.question, args.model)
    if args.json:
        answer = json.dumps(as_json(client, messages, args.model))
    print(answer)


if __name__ == "__main__":
    main()
