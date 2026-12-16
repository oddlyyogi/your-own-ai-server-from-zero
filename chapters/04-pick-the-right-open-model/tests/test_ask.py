from types import SimpleNamespace

import ask


class FakeClient:
    """Stands in for ollama.Client: records the call, returns a reply."""

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.reply)
        return SimpleNamespace(message=message)


def test_messages_hold_note_and_question():
    messages = ask.build_messages("Gus gets 600 ml.", "How much water?")
    assert messages[0]["role"] == "system"
    assert "Gus gets 600 ml." in messages[1]["content"]
    assert "How much water?" in messages[1]["content"]


def test_ask_returns_the_reply_text():
    client = FakeClient("600 ml every 9 days.")
    assert ask.ask(client, "note", "q") == "600 ml every 9 days."


def test_ask_is_reproducible_and_not_thinking():
    client = FakeClient("ok")
    ask.ask(client, "note", "q")
    call = client.calls[0]
    assert call["model"] == "qwen3.5:4b-q4_K_M"
    assert call["think"] is False
    assert call["options"]["seed"] == 42
    assert call["options"]["temperature"] == 0.7


def test_main_reads_the_note_file(tmp_path, monkeypatch, capsys):
    note = tmp_path / "note.md"
    note.write_text("The guest wifi turns off at 23:00.")
    fake = FakeClient("23:00")
    monkeypatch.setattr(ask.ollama, "Client", lambda: fake)
    monkeypatch.setattr("sys.argv", ["ask.py", str(note), "When?"])
    ask.main()
    assert capsys.readouterr().out.strip() == "23:00"
    sent = fake.calls[0]["messages"][1]["content"]
    assert "23:00" in sent


def test_main_without_arguments_prints_usage(monkeypatch):
    monkeypatch.setattr("sys.argv", ["ask.py"])
    try:
        ask.main()
    except SystemExit as stop:
        assert "usage" in str(stop.code)
    else:
        raise AssertionError("expected SystemExit")
