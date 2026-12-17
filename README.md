# Your Own AI Server: your-own-ai-server-from-zero

[![ci](https://github.com/oddlyyogi/your-own-ai-server-from-zero/actions/workflows/ci.yml/badge.svg)](https://github.com/oddlyyogi/your-own-ai-server-from-zero/actions/workflows/ci.yml)

The code for the **Your Own AI Server** video course. One project, **Hush** (a private notes assistant that never
phones home), grows chapter by chapter: a first offline chat with Ollama, memory maths for models and the KV cache,
quantizing a model ourselves with llama.cpp, picking a model with our own eval set, one model in three engines,
offline search over our notes, tool calling, serving an OpenAI-compatible API safely, speed tuning, and deciding when
local beats the cloud. Python 3.14, Ollama 0.40.22, llama.cpp 1.1.1, Qwen3.5 and Gemma 4 (Apache 2.0).

The root of this repository is the newest version of Hush; each chapter's version is in `chapters/`:

- [1. A Model That Never Phones Home](chapters/01-a-model-that-never-phones-home)
- [2. Will It Fit in RAM?](chapters/02-will-it-fit-in-ram)
- [3. Shrink Models Without Breaking Them](chapters/03-shrink-models-without-breaking-them)
- [4. Pick the Right Open Model](chapters/04-pick-the-right-open-model)
- [5. Same Model, Three Engines](chapters/05-same-model-three-engines)
- [6. Search Your Notes Offline](chapters/06-search-your-notes-offline)
- [7. Give Local Models Real Tools](chapters/07-give-local-models-real-tools)
- [8. Serve AI From Your Machine](chapters/08-serve-ai-from-your-machine)
- [9. Make Local Models Answer Faster](chapters/09-make-local-models-answer-faster)
- [10. When Local Beats the Cloud](chapters/10-when-local-beats-the-cloud)

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
python ask.py notes/2026-01-27-router-and-wifi-setup.md "When does the visitor wifi turn off?"
```

Every chapter folder is a complete project: `cd chapters/03-shrink-models-without-breaking-them` and run the same
commands. The tests use fake model clients, so `pytest -q` needs no model and no network; that is also what CI runs.
Model files (GGUF, MLX) are never stored here.

## License

MIT for the code. The models keep their own licences (Qwen3.5 and Gemma 4: Apache 2.0).
