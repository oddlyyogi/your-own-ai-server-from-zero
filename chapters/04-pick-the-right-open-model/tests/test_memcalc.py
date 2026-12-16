import sys
from pathlib import Path

import pytest

import memcalc

MIB = 1024 * 1024
MODELS = Path(__file__).parent.parent / "models"
CONFIG_4B = str(MODELS / "qwen3.5-4b.config.json")
CONFIG_9B = str(MODELS / "qwen3.5-9b.config.json")


@pytest.fixture(params=[CONFIG_4B, CONFIG_9B])
def cfg(request):
    return memcalc.load_text_config(request.param)


def test_only_8_of_32_layers_are_full_attention(cfg):
    assert memcalc.count_full_attention(cfg) == 8
    assert cfg["num_hidden_layers"] == 32


def test_kv_per_token_is_32_kib_at_f16(cfg):
    assert memcalc.kv_bytes_per_token(cfg) == 32 * 1024


@pytest.mark.parametrize("ctx, f16, q8, q4", [
    (4096, 128, 68, 36),
    (32768, 1024, 544, 288),
])
def test_kv_cache_matches_hand_arithmetic(cfg, ctx, f16, q8, q4):
    assert memcalc.kv_bytes(cfg, ctx, "f16") == f16 * MIB
    assert memcalc.kv_bytes(cfg, ctx, "q8_0") == q8 * MIB
    assert memcalc.kv_bytes(cfg, ctx, "q4_0") == q4 * MIB


def test_wrong_all_layers_figure_is_4x(cfg):
    assert memcalc.kv_bytes(cfg, 4096, layers=32) == 512 * MIB
    assert memcalc.kv_bytes(cfg, 32768, layers=32) == 4096 * MIB


def test_fixed_state_is_48_mib_plus_small_conv(cfg):
    recurrent, conv = memcalc.state_bytes(cfg)
    assert recurrent == 48 * MIB
    assert round(conv / MIB, 1) == 1.1


def test_weights_at_q4_k_m():
    w4 = memcalc.weights_bytes(memcalc.PARAMS["qwen3.5-4b"], 4.8944)
    w9 = memcalc.weights_bytes(memcalc.PARAMS["qwen3.5-9b"], 4.8944)
    assert round(w4 / 1e9, 2) == 2.85
    assert round(w9 / 1e9, 1) == 5.9


def test_flat_config_without_text_config(tmp_path):
    path = tmp_path / "tiny.config.json"
    path.write_text('{"layer_types": ["full_attention"], '
                    '"num_key_value_heads": 1, "head_dim": 4}')
    cfg = memcalc.load_text_config(path)
    assert memcalc.kv_bytes_per_token(cfg) == 2 * 1 * 1 * 4 * 2


def test_main_prints_the_report(monkeypatch, capsys):
    argv = ["memcalc.py", CONFIG_4B, "--ctx", "32768"]
    monkeypatch.setattr(sys, "argv", argv)
    memcalc.main()
    out = capsys.readouterr().out
    assert "8 of 32 layers" in out
    assert "1,024 MiB at 32,768 tokens" in out
    assert "4x too big" in out
