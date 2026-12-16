import json
from types import SimpleNamespace

import compare


class FakeOpenAI:
    """Stands in for openai.OpenAI: records calls, returns replies."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.replies.pop(0))
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_questions_file_is_valid():
    items = json.loads(compare.QUESTIONS.read_text())
    assert len(items) == 5
    for item in items:
        assert (compare.NOTES / item["note"]).exists()
        assert item["expect"]


def test_passed_ignores_commas_bold_and_curly_quotes():
    assert compare.passed("At **4,180 km**, 38.50 EUR", ["4180", "38.50"])
    assert compare.passed("I don\u2019t know.", ["don't know"])
    assert not compare.passed("4,180 km", ["4180", "38.50"])


def test_a_refusal_is_not_an_answer():
    answer = "I don't know. The note says 176 hours."
    assert not compare.passed(answer, ["176"])


def test_ask_server_turns_thinking_off_and_sends_seed():
    client = FakeOpenAI(["ok"])
    assert compare.ask_server(client, "note", "q") == "ok"
    body = client.calls[0]["extra_body"]
    assert body["seed"] == 42
    assert body["chat_template_kwargs"] == {"enable_thinking": False}


def test_run_counts_passes(tmp_path, capsys):
    (tmp_path / "a.md").write_text("Gus gets 600 ml.")
    items = [
        {"note": "a.md", "question": "Water?", "expect": ["600 ml"]},
        {"note": "a.md", "question": "Phone?", "expect": ["don't know"]},
    ]
    client = FakeOpenAI(["600 ml", "It is 555-0101."])
    assert compare.run(client, items, notes_dir=tmp_path) == 1
    out = capsys.readouterr().out
    assert "PASS | Water?" in out
    assert "FAIL | Phone?" in out
    assert "1/2 passed" in out
