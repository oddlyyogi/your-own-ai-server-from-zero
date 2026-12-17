import json

import jsonschema
import pytest

import agent
from fakechat import ScriptedChat, call, reply


def quiet(line):
    pass


def test_answer_without_tools_ends_the_loop():
    client = ScriptedChat(reply("84"))
    answer, messages = agent.run(client, "12 times 7?", show=quiet)
    assert answer == "84"
    sent = client.calls[0]
    assert sent["tools"] is agent.tools.TOOLS
    assert sent["think"] is False
    assert sent["options"]["seed"] == 42


def test_tool_result_goes_back_to_the_model():
    client = ScriptedChat(
        reply("", call("days_between", start="2026-10-02",
                       end="2026-12-08")),
        reply("67 days."),
    )
    answer, messages = agent.run(client, "How many days?", show=quiet)
    assert answer == "67 days."
    tool_turn = messages[3]
    assert tool_turn == {"role": "tool", "tool_name": "days_between",
                         "content": "67 days"}
    assert len(client.calls) == 2  # the second call carried it


def test_a_bad_call_gets_the_error_and_a_second_chance():
    client = ScriptedChat(
        reply("", call("list_notes", month="March 2026")),
        reply("", call("list_notes", month="2026-03")),
        reply("Two notes."),
    )
    answer, messages = agent.run(client, "March notes?", show=quiet)
    assert answer == "Two notes."
    assert messages[3]["content"].startswith("Error: bad arguments")


def test_the_step_limit_stops_a_loop():
    looping = [reply("", call("list_notes", month="2026-03"))
               for _ in range(agent.MAX_STEPS)]
    client = ScriptedChat(*looping)
    answer, _ = agent.run(client, "loop", show=quiet)
    assert answer == f"Stopped after {agent.MAX_STEPS} steps."
    assert len(client.calls) == agent.MAX_STEPS


def test_steps_are_shown():
    lines = []
    client = ScriptedChat(
        reply("", call("days_between", start="2026-01-01",
                       end="2026-01-02")),
        reply("1 day."),
    )
    agent.run(client, "q", show=lines.append)
    assert lines[0] == ('step 1: days_between '
                        '{"start": "2026-01-01", "end": "2026-01-02"}')
    assert lines[1] == "   -> 1 days"


def test_check_answer_accepts_real_notes(notes, monkeypatch):
    monkeypatch.setattr(agent.tools, "NOTES", notes)
    text = json.dumps({"answer": "23:00", "sources": ["a-wifi.md"]})
    assert agent.check_answer(text)["answer"] == "23:00"


@pytest.mark.parametrize("text", [
    '```json\n{"answer": "x", "sources": []}\n```',
    '{"answer": "x"}',
    '{"answer": "x", "sources": [], "confidence": 1}',
    '{"answer": "x", "sources": ["made-up.md"]}',
])
def test_check_answer_rejects(text, notes, monkeypatch):
    monkeypatch.setattr(agent.tools, "NOTES", notes)
    with pytest.raises((ValueError, jsonschema.ValidationError)):
        agent.check_answer(text)


def test_as_json_sends_the_schema_and_retries(notes, monkeypatch):
    monkeypatch.setattr(agent.tools, "NOTES", notes)
    good = {"answer": "23:00", "sources": ["a-wifi.md"]}
    client = ScriptedChat(
        reply('{"answer": "23:00", "sources": ["wifi.md"]}'),
        reply(json.dumps(good)),
    )
    assert agent.as_json(client, [], tries=2) == good
    assert client.calls[0]["format"] == agent.ANSWER_SCHEMA
    retry = client.calls[1]["messages"][-1]["content"]
    assert retry.startswith("That was not valid: no note named wifi.md")


def test_as_json_gives_up(notes, monkeypatch):
    monkeypatch.setattr(agent.tools, "NOTES", notes)
    client = ScriptedChat(reply("nope"), reply("still nope"))
    with pytest.raises(ValueError, match="no valid answer after 2"):
        agent.as_json(client, [], tries=2)
