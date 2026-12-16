"""Hush: what a quantized file stores, shown on one block of 32 weights."""
import json
import sys
from pathlib import Path

import numpy as np

BLOCK = Path(__file__).parent / "models" / "block32.json"
PARAMS = 4.21e9  # Qwen3.5-4B text model, as llama-bench reports it


def quantize(weights, bits):
    """One scale per block, then a small whole number per weight."""
    levels = 2 ** (bits - 1) - 1  # 127 for 8 bits, 7 for 4 bits
    scale = np.abs(weights).max() / levels
    ints = np.round(weights / scale).astype(np.int8)
    return np.float16(scale), ints


def dequantize(scale, ints):
    return ints.astype(np.float32) * np.float32(scale)


def block_bytes(bits, count=32):
    return count * bits // 8 + 2  # the weights, plus a 2-byte fp16 scale


def bits_per_weight(size_bytes, params):
    return size_bytes * 8 / params


def show_block(weights, bits):
    scale, ints = quantize(weights, bits)
    error = np.abs(dequantize(scale, ints) - weights).max()
    share = error / np.abs(weights).max() * 100
    size = block_bytes(bits)
    print(f"{bits}-bit  scale {float(scale):.8f} (fp16)")
    print("        ints", " ".join(str(i) for i in ints[:8]), "...")
    print(f"        {size} bytes for 32 weights = {size * 8 / 32} bits each")
    print(f"        worst error {error:.6f} = {share:.2f} % of the largest")


def show_files(paths, params=PARAMS):
    for path in paths:
        size = Path(path).stat().st_size
        bpw = bits_per_weight(size, params)
        print(f"{Path(path).name:26} {size:>14,} bytes {bpw:6.2f} bpw")


def main():
    data = json.loads(BLOCK.read_text())
    weights = np.array(data["weights"], dtype=np.float32)
    print("weights", " ".join(f"{w:.4f}" for w in weights[:6]), "...")
    show_block(weights, 8)
    show_block(weights, 4)
    show_files(sys.argv[1:])


if __name__ == "__main__":
    main()
