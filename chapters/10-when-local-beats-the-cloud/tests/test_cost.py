import json
from types import SimpleNamespace

import pytest

import cost

PRICE = {"name": "fake", "input": 2.0, "output": 10.0}


def run(seconds, prompt, output, passed=True):
    return {"id": 1, "seconds": seconds, "prompt": prompt,
            "output": output, "passed": passed}


def test_cloud_cost_uses_the_price_per_million():
    # 1,000 in at $2 per million + 100 out at $10 per million
    assert cost.cloud_cost(1000, 100, PRICE) == pytest.approx(0.003)


def test_local_cost_is_seconds_times_watts():
    # 30 W for 120 s = 1 Wh = 0.001 kWh; at $0.50 per kWh
    assert cost.local_cost(120, 30, 0.50) == pytest.approx(0.0005)


def test_break_even_divides_hardware_by_the_saving():
    text = cost.break_even(1000, 0.003, 0.001)
    assert "500,000 answers" in text


def test_break_even_never_when_local_costs_more():
    assert cost.break_even(1000, 0.001, 0.002).startswith("never")


def test_report_without_power_says_unknown(capsys):
    prices = {"checked": "today", "models": [PRICE]}
    cost.report([run(6, 1000, 100), run(4, 1000, 100, False)], prices)
    out = capsys.readouterr().out
    assert "passed 1/2" in out
    assert "5.0 s, 1000 tokens in, 100 tokens out" in out
    assert "unknown" in out
    assert "$3.0000 per 1,000" in out


def test_report_with_inputs_shows_break_even(capsys):
    prices = {"checked": "today", "models": [PRICE]}
    cost.report([run(120, 1000, 100)], prices, 30, 0.5, 1000)
    out = capsys.readouterr().out
    assert "$0.5000 per 1,000 answers" in out
    assert "paid back after 400,000 answers" in out


class FakeClient:
    def chat(self, **kwargs):
        message = SimpleNamespace(content="It turns off at 23:00.",
                                  thinking=None)
        return SimpleNamespace(message=message, prompt_eval_count=300,
                               eval_count=12)


def test_measure_records_tokens_and_grade():
    case = {"id": 1, "note": "2026-01-27-router-and-wifi-setup.md",
            "question": "q", "expect": ["23:00"]}
    runs = cost.measure(FakeClient(), [case])
    assert runs[0]["prompt"] == 300
    assert runs[0]["output"] == 12
    assert runs[0]["passed"] is True


def test_price_file_names_its_sources():
    prices = json.loads(cost.PRICES.read_text())
    assert prices["checked"]
    for price in prices["models"]:
        assert price["source"].startswith("https://")
        assert price["input"] > 0 and price["output"] > 0
