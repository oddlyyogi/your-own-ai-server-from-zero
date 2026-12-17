from types import SimpleNamespace

import ollama
import pytest

import router

TOO_LONG = ("the prompt is longer than the context length "
            "currently available to the model")


class FakeLocal:
    """Stands in for ollama.Client: answers, or refuses a long prompt."""

    def __init__(self, refuse=None):
        self.refuse = refuse
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        if self.refuse:
            raise ollama.ResponseError(self.refuse, 400)
        message = SimpleNamespace(content="local answer")
        return SimpleNamespace(message=message)


class FakeCloud:
    """Stands in for openai.OpenAI: records what would have left."""

    def __init__(self):
        self.calls = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content="cloud answer")
        choice = SimpleNamespace(message=message)
        return SimpleNamespace(choices=[choice])


@pytest.fixture(autouse=True)
def cloud_model(monkeypatch):
    monkeypatch.setenv("HUSH_CLOUD_MODEL", "fake-model")


def test_a_short_note_stays_local():
    local, cloud = FakeLocal(), FakeCloud()
    where, answer = router.route(local, cloud, "note", "q", True)
    assert (where, answer) == ("local", "local answer")
    assert cloud.calls == []


def test_local_call_is_reproducible_with_a_fixed_context():
    local = FakeLocal()
    router.route(local, FakeCloud(), "note", "q")
    call = local.calls[0]
    assert call["think"] is False
    assert call["options"]["seed"] == 42
    assert call["options"]["num_ctx"] == 4096


def test_too_long_without_opt_in_sends_nothing():
    local, cloud = FakeLocal(TOO_LONG), FakeCloud()
    where, answer = router.route(local, cloud, "SECRET note", "q")
    assert where == "stopped"
    assert "Nothing was sent" in answer
    assert cloud.calls == []


def test_too_long_with_opt_in_goes_to_the_cloud():
    local, cloud = FakeLocal(TOO_LONG), FakeCloud()
    where, answer = router.route(local, cloud, "SECRET note", "q", True)
    assert (where, answer) == ("cloud", "cloud answer")
    assert cloud.calls[0]["model"] == "fake-model"
    assert "SECRET note" in cloud.calls[0]["messages"][1]["content"]


def test_opt_in_without_a_key_sends_nothing():
    local = FakeLocal(TOO_LONG)
    where, answer = router.route(local, None, "note", "q", True)
    assert where == "stopped"
    assert "No cloud key" in answer


def test_other_local_errors_are_not_sent_to_the_cloud():
    local, cloud = FakeLocal("model not found"), FakeCloud()
    with pytest.raises(ollama.ResponseError):
        router.route(local, cloud, "note", "q", True)
    assert cloud.calls == []


def test_ask_cloud_itself_refuses_without_opt_in():
    cloud = FakeCloud()
    with pytest.raises(router.Refused):
        router.ask_cloud(cloud, "m", "SECRET note", "q", False)
    assert cloud.calls == []


def test_no_key_means_no_cloud_client(monkeypatch):
    monkeypatch.delenv("HUSH_CLOUD_KEY", raising=False)
    assert router.cloud_client() is None


def test_main_without_opt_in_never_builds_a_request(monkeypatch, capsys):
    local, cloud = FakeLocal(TOO_LONG), FakeCloud()
    monkeypatch.setattr(router.ollama, "Client", lambda: local)
    monkeypatch.setattr(router, "cloud_client", lambda: cloud)
    monkeypatch.setattr("sys.argv", ["router.py", "--all", "q"])
    router.main()
    assert cloud.calls == []
    assert "[stopped]" in capsys.readouterr().out
