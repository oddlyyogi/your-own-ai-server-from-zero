"""Hush: will a model fit in memory? Weights + KV cache + fixed state."""
import argparse
import json
from pathlib import Path

MIB = 1024 * 1024
GB = 1000 ** 3

# Total parameters reported by Hugging Face, vision encoder included.
PARAMS = {
    "qwen3.5-4b": 4_659_865_088,
    "qwen3.5-9b": 9_653_104_368,
}

# Bytes per stored value. q8_0 and q4_0 keep 32 values per block
# plus one 2-byte scale: 34 and 18 bytes per 32 values.
CACHE_BYTES = {"f16": 2.0, "q8_0": 34 / 32, "q4_0": 18 / 32}


def load_text_config(path):
    config = json.loads(Path(path).read_text())
    return config.get("text_config", config)


def count_full_attention(cfg):
    return cfg["layer_types"].count("full_attention")


def weights_bytes(params, bpw):
    return params * bpw / 8


def kv_bytes_per_token(cfg, cache="f16", layers=None):
    if layers is None:
        layers = count_full_attention(cfg)
    values = 2 * layers * cfg["num_key_value_heads"] * cfg["head_dim"]
    return values * CACHE_BYTES[cache]


def kv_bytes(cfg, ctx, cache="f16", layers=None):
    return kv_bytes_per_token(cfg, cache, layers) * ctx


def state_bytes(cfg):
    """Fixed linear-attention state: (recurrent, conv) in bytes."""
    layers = cfg["layer_types"].count("linear_attention")
    heads = cfg["linear_num_value_heads"]
    k_dim = cfg["linear_key_head_dim"]
    v_dim = cfg["linear_value_head_dim"]
    recurrent = layers * heads * k_dim * v_dim * 4
    key_width = cfg["linear_num_key_heads"] * k_dim
    conv_dim = 2 * key_width + heads * v_dim
    conv = layers * conv_dim * (cfg["linear_conv_kernel_dim"] - 1) * 2
    return recurrent, conv


def report(cfg, params, bpw, ctx):
    w = weights_bytes(params, bpw)
    print(f"weights  {params:,} params x {bpw} bits = {w / GB:.2f} GB")
    full = count_full_attention(cfg)
    total = cfg["num_hidden_layers"]
    print(f"KV cache {full} of {total} layers keep one per token")
    for cache in CACHE_BYTES:
        per_tok = kv_bytes_per_token(cfg, cache)
        at_ctx = kv_bytes(cfg, ctx, cache)
        print(f"  {cache:5} {per_tok:,.0f} B/token, "
              f"{at_ctx / MIB:,.0f} MiB at {ctx:,} tokens")
    recurrent, conv = state_bytes(cfg)
    print(f"state    {recurrent / MIB:.1f} MiB + {conv / MIB:.1f} MiB conv, "
          "the same at any context")
    s = recurrent + conv
    kv = kv_bytes(cfg, ctx)
    print(f"total    {(w + kv + s) / GB:.2f} GB with an f16 cache")
    wrong = kv_bytes(cfg, ctx, layers=total)
    print(f"WRONG    all {total} layers: {wrong / MIB:,.0f} MiB "
          f"= {wrong / kv:.0f}x too big")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config")
    parser.add_argument("--bpw", type=float, default=4.8944)
    parser.add_argument("--ctx", type=int, default=4096)
    args = parser.parse_args()
    name = Path(args.config).name.removesuffix(".config.json")
    report(load_text_config(args.config), PARAMS[name], args.bpw, args.ctx)


if __name__ == "__main__":
    main()
