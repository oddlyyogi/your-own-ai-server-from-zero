from types import SimpleNamespace

import speed


def chunk(text=None, usage=None):
    choices = []
    if text is not None:
        delta = SimpleNamespace(content=text)
        choices = [SimpleNamespace(delta=delta)]
    return SimpleNamespace(choices=choices, usage=usage)


class FakeStream:
    """Stands in for openai.OpenAI with stream=True: yields chunks."""

    def __init__(self, words):
        self.words = words
        self.calls = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def create(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(prompt_tokens=100,
                                completion_tokens=len(self.words))
        chunks = [chunk(word) for word in self.words]
        return iter(chunks + [chunk(usage=usage)])


def test_every_engine_has_a_local_url_and_our_ports():
    urls = [url for url, model in speed.ENGINES.values()]
    assert all(url.startswith("http://127.0.0.1:") for url in urls)
    assert ":8938/" in speed.ENGINES["llama.cpp"][0]
    assert ":11434/" in speed.ENGINES["ollama"][0]
    assert ":9438/" in speed.ENGINES["mlx"][0]
    assert speed.NOTE.exists()


def test_measure_counts_with_the_engines_usage():
    client = FakeStream(["a", "b", "c", "d"])
    r = speed.measure(client, "local", "note")
    assert r["prompt"] == 100
    assert r["tokens"] == 4
    assert r["first"] >= 0
    assert r["speed"] > 0


def test_every_request_is_the_same_request():
    client = FakeStream(["a", "b"])
    speed.measure(client, "local", "note")
    call = client.calls[0]
    assert call["max_tokens"] == speed.MAX_TOKENS
    assert call["seed"] == 42
    assert call["stream"] is True
    assert call["stream_options"] == {"include_usage": True}
    assert call["extra_body"]["chat_template_kwargs"] == {
        "enable_thinking": False}
    assert speed.QUESTION in call["messages"][1]["content"]


def test_run_warms_up_then_measures(capsys):
    client = FakeStream(["a", "b", "c"])
    results = speed.run(client, "hush-q4", "note", runs=2)
    assert len(results) == 2
    assert len(client.calls) == 3  # one warm-up + two runs
    out = capsys.readouterr().out
    assert "run 2: 100 prompt tokens" in out
