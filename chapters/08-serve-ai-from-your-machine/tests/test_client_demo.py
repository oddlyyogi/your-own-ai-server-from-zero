from types import SimpleNamespace

import client_demo
from test_speed import FakeStream


class FakeModels:
    def list(self):
        return [SimpleNamespace(id="qwen3.5:4b-q4_K_M")]


def test_model_names():
    client = SimpleNamespace(models=FakeModels())
    assert client_demo.model_names(client) == ["qwen3.5:4b-q4_K_M"]


def test_stream_answer_prints_and_returns(capsys):
    client = FakeStream(["The ", "wifi ", "stops ", "at 23:00."])
    text = client_demo.stream_answer(client, "m", "note", "When?")
    assert text == "The wifi stops at 23:00."
    assert capsys.readouterr().out == "The wifi stops at 23:00.\n"
    call = client.calls[0]
    assert call["stream"] is True
    assert call["seed"] == 42
    assert "When?" in call["messages"][1]["content"]


def test_every_server_is_local():
    for url, _ in client_demo.SERVERS.values():
        assert url.startswith("http://127.0.0.1:")
