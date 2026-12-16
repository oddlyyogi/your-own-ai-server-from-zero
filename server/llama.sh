#!/bin/sh
# Start llama-server with the key from .env, never on the command line.
set -a
. "$(dirname "$0")/../.env"
set +a
LLAMA_API_KEY=$HUSH_API_KEY exec llama-server \
  -m ~/models/Qwen3.5-4B-Q4_K_M.gguf -c 4096 --port 8938 "$@"
