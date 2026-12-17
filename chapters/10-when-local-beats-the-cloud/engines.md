# Same model, three engines

speed.py on our machine: the same request to every engine, the Kestrel
retrospective, "Summarize this note in ten bullet points.", seed 42,
thinking off, at most 256 tokens. Each engine ran twice, restarted between.
One machine, one day: these numbers swing from run to run.

| engine | first token, cold | writing |
|---|---|---|
| llama.cpp | 2.16 s | 16.7 tokens/s |
| llama.cpp | 7.47 s | 10.9 tokens/s |
| ollama | 3.21 s | 15.9 tokens/s |
| ollama | 11.27 s | 15.3 tokens/s |
| mlx | 5.93 s | 21.0 tokens/s |
| mlx | 6.24 s | 22.5 tokens/s |

llama.cpp and Ollama ran the same file: our Qwen3.5-4B-Q4_K_M.gguf.
MLX ran a different 4-bit file: mlx-community's Qwen3.5-4B-4bit.
