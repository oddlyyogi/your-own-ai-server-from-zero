import json
from types import SimpleNamespace

import pytest

import ask
import tune


def part(text, last=False):
    counts = {}
    if last:
        counts = dict(load_duration=500_000_000, prompt_eval_count=100,
                      prompt_eval_duration=250_000_000,
                      eval_count=4, eval_duration=2_000_000_000)
    return SimpleNamespace(message=SimpleNamespace(content=text), **counts)


class TooLong:
    """Stands in for an Ollama that refuses a prompt bigger than num_ctx."""

    def chat(self, **kwargs):
        raise tune.ollama.ResponseError("the prompt is longer than the "
                                        "context length", 400)

    def generate(self, **kwargs):
        pass

    def ps(self):
        return SimpleNamespace(models=[])


class FakeOllama:
    """Stands in for ollama.Client: streams words, tracks what is loaded."""

    def __init__(self, words=("a", "b", "c", "d")):
        self.words = list(words)
        self.calls = []
        self.models = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        self.models = [SimpleNamespace(model=ask.MODEL, size=3_100_000_000)]
        parts = [part(word) for word in self.words]
        return iter(parts + [part("", last=True)])

    def generate(self, model, keep_alive=None, **kwargs):
        self.calls.append({"model": model, "keep_alive": keep_alive,
                           **kwargs})
        if keep_alive == 0:
            self.models = []
        else:
            self.models = [SimpleNamespace(model=model, size=3_100_000_000)]

    def ps(self):
        return SimpleNamespace(models=self.models)


def runs(*values, key="speed"):
    return [{key: v} for v in values]


def test_measure_uses_the_engines_own_counts():
    r = tune.measure(FakeOllama(), "note", 4096)
    assert r["load"] == 0.5
    assert r["prompt"] == 100
    assert r["reading"] == 0.25
    assert r["tokens"] == 4
    assert r["speed"] == 2.0  # 4 tokens in 2 seconds
    assert r["first"] >= 0
    assert r["text"] == "abcd"


def test_every_request_is_the_same_request():
    client = FakeOllama()
    tune.measure(client, "note", 32768)
    call = client.calls[0]
    assert call["model"] == ask.MODEL
    assert call["think"] is False
    assert call["stream"] is True
    assert call["options"]["seed"] == 42
    assert call["options"]["num_ctx"] == 32768
    assert call["options"]["num_predict"] == tune.speed.MAX_TOKENS
    assert tune.speed.QUESTION in call["messages"][1]["content"]


def test_cold_runs_unload_before_every_run():
    client = FakeOllama()
    results = tune.run(client, "note", 4096, runs=2, warm=False,
                       parallel=1)
    assert len(results) == 2
    unloads = [c for c in client.calls if c.get("keep_alive") == 0]
    assert len(unloads) == 2
    assert "messages" in client.calls[-1]  # the last call is a real run


def test_warm_runs_load_once_with_a_tiny_other_request():
    client = FakeOllama()
    results = tune.run(client, "note", 4096, runs=2, warm=True,
                       parallel=1)
    assert len(results) == 2
    assert client.calls[0]["prompt"] == "Hi"
    assert client.calls[0]["options"] == {"num_ctx": 4096,
                                          "num_predict": 1}
    assert len(client.calls) == 3  # one load, then the runs back to back
    assert not [c for c in client.calls if c.get("keep_alive") == 0]


def test_parallel_sends_that_many_requests_per_run():
    client = FakeOllama()
    results = tune.run(client, "note", 4096, runs=2, warm=False,
                       parallel=3)
    assert len(results) == 6


def test_spread_is_lowest_and_highest():
    assert tune.spread(runs(20.1, 19.5, 20.4), "speed") == (19.5, 20.4)


def test_overlapping_ranges_are_no_clear_difference():
    before = runs(19.0, 21.0)
    after = runs(20.5, 22.0)
    assert tune.verdict(before, after, "speed") == "no clear difference"


def test_separate_ranges_are_a_clear_difference():
    before = runs(15.0, 16.0)
    after = runs(20.0, 21.0)
    assert tune.verdict(before, after, "speed") == "clear difference"
    assert tune.verdict(after, before, "speed") == "clear difference"


def test_all_notes_names_every_note():
    text = tune.all_notes()
    for path in (tune.HERE / "notes").glob("*.md"):
        assert f"From {path.name}:" in text


def test_main_saves_and_compares(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tune, "RESULTS", tmp_path / "tune.json")
    monkeypatch.setattr(tune.ollama, "Client", FakeOllama)
    for name in ("small", "big"):
        monkeypatch.setattr("sys.argv", ["tune.py", name, "--runs", "2"])
        tune.main()
    saved = json.loads((tmp_path / "tune.json").read_text())
    assert set(saved) == {"small", "big"}
    assert saved["small"]["size"] == 3.1
    monkeypatch.setattr("sys.argv", ["tune.py", "--compare", "small", "big"])
    tune.main()
    out = capsys.readouterr().out
    assert "small: 3.1 GB at context 4096" in out
    assert "reading: no clear difference" in out
    assert "speed: no clear difference" in out
    assert "same answer, word for word: True" in out


def test_a_name_is_required(monkeypatch):
    monkeypatch.setattr("sys.argv", ["tune.py"])
    with pytest.raises(SystemExit):
        tune.main()


def test_a_refused_request_stops_with_the_servers_words(monkeypatch):
    monkeypatch.setattr(tune.ollama, "Client", TooLong)
    monkeypatch.setattr("sys.argv", ["tune.py", "long", "--long"])
    with pytest.raises(SystemExit) as stop:
        tune.main()
    assert str(stop.value) == ("refused: the prompt is longer than "
                               "the context length")
