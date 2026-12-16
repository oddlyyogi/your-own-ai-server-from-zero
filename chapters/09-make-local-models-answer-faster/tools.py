"""Hush: tools the model may call. All local, all read-only."""
from datetime import date
from pathlib import Path

import jsonschema

import search

NOTES = Path("notes")


def tool(name, description, properties, required):
    """One tool in the format Ollama's /api/chat expects."""
    parameters = {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": parameters,
        },
    }


TEXT = {"type": "string", "minLength": 1}
DAY = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}

TOOLS = [
    tool("search_notes", "Find the note sections closest to a question.",
         {"query": TEXT}, ["query"]),
    tool("read_note", "Read one whole note by its file name.",
         {"name": {"type": "string", "pattern": r"^[a-z0-9-]+\.md$"}},
         ["name"]),
    tool("list_notes", "List note files from one month, e.g. 2026-03.",
         {"month": {"type": "string", "pattern": r"^\d{4}-\d{2}$"}},
         ["month"]),
    tool("days_between", "Count the days from one date to another.",
         {"start": DAY, "end": DAY}, ["start", "end"]),
]


def search_notes(client, query):
    model, chunks, vectors = search.load()
    hits = search.search(client, model, chunks, vectors, query)
    parts = []
    for _, chunk in hits:
        parts.append(f"From {chunk['note']}:\n{chunk['text']}")
    return "\n\n".join(parts)


def read_note(client, name):
    path = NOTES / name
    if not path.is_file():
        return f"Error: no note named {name}. Find names with a tool."
    return path.read_text(encoding="utf-8")


def list_notes(client, month):
    names = sorted(p.name for p in NOTES.glob(f"{month}-*.md"))
    return "\n".join(names) or f"No notes from {month}."


def days_between(client, start, end):
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return f"{days} days"


FUNCTIONS = {
    "search_notes": search_notes,
    "read_note": read_note,
    "list_notes": list_notes,
    "days_between": days_between,
}


def schema_for(name):
    for t in TOOLS:
        if t["function"]["name"] == name:
            return t["function"]["parameters"]
    return None


def run_tool(client, name, args):
    """Check the call, run it, and always return text for the model."""
    schema = schema_for(name)
    if schema is None:
        return f"Error: there is no tool named {name}."
    try:
        jsonschema.validate(args, schema)
    except jsonschema.ValidationError as error:
        return f"Error: bad arguments for {name}: {error.message}"
    try:
        return FUNCTIONS[name](client, **args)
    except ValueError as error:  # e.g. 2026-02-30
        return f"Error: {error}"
