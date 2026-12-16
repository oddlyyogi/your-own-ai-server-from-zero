import json

import numpy as np

import quantdemo


def real_block():
    data = json.loads(quantdemo.BLOCK.read_text())
    return data, np.array(data["weights"], dtype=np.float32)


def test_block_has_32_weights():
    data, weights = real_block()
    assert weights.shape == (32,)


def test_q8_matches_what_llama_quantize_wrote():
    data, weights = real_block()
    scale, ints = quantdemo.quantize(weights, 8)
    stored = data["llama_quantize_q8_0"]
    assert float(scale) == stored["scale"]
    assert ints.tolist() == stored["ints"]


def test_largest_weight_gets_the_largest_int():
    data, weights = real_block()
    scale, ints = quantdemo.quantize(weights, 8)
    assert np.abs(ints).max() == 127
    scale, ints = quantdemo.quantize(weights, 4)
    assert np.abs(ints).max() == 7


def test_round_trip_error_grows_at_4_bits():
    data, weights = real_block()
    errors = {}
    for bits in (8, 4):
        back = quantdemo.dequantize(*quantdemo.quantize(weights, bits))
        errors[bits] = np.abs(back - weights).max()
    assert errors[8] < 0.0002
    assert errors[4] > 10 * errors[8]


def test_block_bytes_and_bits_per_weight():
    assert quantdemo.block_bytes(8) == 34
    assert quantdemo.block_bytes(4) == 18
    assert quantdemo.bits_per_weight(34, 32) == 8.5


def test_show_files_prints_bpw(tmp_path, capsys):
    fake = tmp_path / "tiny.gguf"
    fake.write_bytes(b"x" * 34)
    quantdemo.show_files([fake], params=32)
    assert "8.50 bpw" in capsys.readouterr().out
