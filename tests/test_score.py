import json
from types import SimpleNamespace

import score


class FakeOllama:
    """Stands in for ollama.Client: records calls, returns replies."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.replies.pop(0), thinking="")
        return SimpleNamespace(
            message=message,
            eval_count=10,
            eval_duration=500_000_000,
            prompt_eval_duration=100_000_000,
            done_reason="stop",
        )


def test_evalset_has_20_cases_and_every_note_exists():
    cases = score.load_cases()
    assert len(cases) == 20
    for case in cases:
        assert (score.HERE / "notes" / case["note"]).exists()
        assert case["expect"]
    kinds = {case["kind"] for case in cases}
    assert {"middle", "old-vs-new", "not-in-note"} <= kinds


def test_a_number_inside_a_bigger_number_does_not_count():
    answer = "The total went up to **14,800 EUR**."
    assert not score.passed(answer, ["banner", "800"])
    assert score.passed("A banner, for 800 EUR.", ["banner", "800"])


def test_choices_and_refusals():
    assert score.passed("It has **4** tabs.", ["4 tabs|four tabs"])
    assert score.passed("At 8:40.", ["08:40|8:40"])
    assert not score.passed("I don't know. Maybe 176.", ["176"])
    assert score.passed("I don’t know.", ["don't know"])


def test_sampling_follows_each_model_card():
    assert score.sampling("qwen3.5:4b-q4_K_M", False)["temperature"] == 0.7
    assert score.sampling("qwen3.5:4b-q4_K_M", True)["temperature"] == 1.0
    assert score.sampling("gemma4:e2b-it-qat", False)["top_k"] == 64


def test_score_sends_seed_and_think(capsys):
    cases = score.load_cases()[:2]
    client = FakeOllama(["23:00 every night.", "I don't know."])
    row = score.score(client, "qwen3.5:2b-q4_K_M", cases, think=True)
    assert client.calls[0]["think"] is True
    assert client.calls[0]["options"]["seed"] == 42
    assert "num_ctx" not in client.calls[0]["options"]
    assert row["passed"] == 1 and row["total"] == 2
    assert row["tokens"] == 20 and row["seconds"] == 1.0
    assert "FAIL" in capsys.readouterr().out


def test_save_writes_json_and_table(tmp_path):
    row = {"model": "m", "think": False, "ctx": None, "passed": 3, "total": 4,
           "tokens": 100, "seconds": 4.0, "reading": 1.0, "wall": 6.0}
    score.save(row, tmp_path / "results.json", tmp_path / "results.md")
    saved = json.loads((tmp_path / "results.json").read_text())
    assert saved["m False None 4"]["passed"] == 3
    table = (tmp_path / "results.md").read_text()
    assert "| m | off | default | 3/4 | 100 | 25.0 | 1.0 | 6.0 |" in table


def test_ctx_is_passed_only_when_asked():
    case = score.load_cases()[0]
    client = FakeOllama(["23:00"])
    score.ask_case(client, "qwen3.5:4b-q4_K_M", case, True, ctx=16384)
    assert client.calls[0]["options"]["num_ctx"] == 16384
