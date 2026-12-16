# Making Hush answer faster

tune.py on our machine (16 GB of memory), Ollama 0.40.22,
qwen3.5:4b-q4_K_M. Every run asks "Summarize this note in ten bullet
points." with seed 42, thinking off, at most 256 tokens. Load, reading
and writing times are Ollama's own counts; "first token" is what our
program waited. Unless a row says "warm", the model is unloaded before
every run, so each run loads it and reads the whole prompt again.
"No clear difference" = the ranges of the runs overlap.
One machine, one day, other apps open: speeds swing between runs.

## Context size: memory, not speed (one note, 1,662 tokens)

| num_ctx | ollama ps SIZE | first token | writing |
|---:|---:|---|---|
| 4,096 | 3.1 GB | 7.29-8.50 s | 14.1-22.4 tokens/s |
| 32,768 | 4.1 GB | 9.59-11.60 s | 11.3-17.1 tokens/s |
| 65,536 | 5.2 GB | 8.62-9.42 s | 14.7-20.4 tokens/s |

4,096 vs 65,536: first token: clear difference,
reading: no clear difference, writing: no clear difference.
4,096 vs 32,768: first token: clear difference,
reading: clear difference, writing: no clear difference.
The answer was the same, word for word: yes.

## The prompt sets the first-token time

| prompt | num_ctx | reading | first token | writing |
|---|---:|---|---|---|
| one note, 1,662 tokens | 4,096 | 5.76-7.15 s | 7.29-8.50 s | 14.1-22.4 tokens/s |
| all notes, 10,495 tokens | 16,384 | 60.45-60.52 s | 61.60-62.07 s | 11.9-12.4 tokens/s |
| all notes | 4,096 | refused | | |

One note vs all notes: first token: clear difference,
reading: clear difference, writing: clear difference.
At 4,096 our version refused: "the prompt is longer than the context
length currently available to the model".

## Warm vs cold, and the repeated prompt

| run | load | reading | first token |
|---|---|---|---|
| cold, one note | 1.07-2.31 s | 5.76-7.15 s | 7.29-8.50 s |
| warm, new prompt | 0.00 s | 8.09 s | 8.12 s |
| warm, same prompt again | 0.00 s | 0.09-0.10 s | 0.10-0.11 s |
| warm, all notes, new | 0.00 s | 56.74 s | 56.81 s |
| warm, all notes, again | 0.00 s | 0.12 s | 0.17 s |

Keeping the model loaded saves the load. Reading a new prompt is the
bigger wait; the very same prompt again was read in a fraction of a
second (the server log: a prompt cache, the same tokens reused).

## KV cache type (all notes, num_ctx 32,768)

| OLLAMA_KV_CACHE_TYPE | KV cache (log) | SIZE | reading | writing |
|---|---:|---:|---|---|
| f16 | 1,024 MiB | 4.2 GB | 57.44-62.29 s | 11.9-12.4 tokens/s |
| q8_0 | 544 MiB | 3.7 GB | 59.03-60.30 s | 12.4-12.6 tokens/s |
| q4_0 | 288 MiB | 3.5 GB | 55.45-67.11 s | 12.1-13.4 tokens/s |

f16 vs q8_0: first token: no clear difference,
reading: no clear difference, writing: clear difference.
f16 vs q4_0: first token: no clear difference,
reading: no clear difference, writing: no clear difference.
Each cache type answered in its own words. On this one question the
q4_0 answer held a number that is in none of our notes.

## Flash attention (one note, num_ctx 4,096)

| OLLAMA_FLASH_ATTENTION | SIZE | reading | writing |
|---|---:|---|---|
| unset (auto) | 3.1 GB | 7.23-7.73 s | 15.9-18.0 tokens/s |
| 0 (off) | 7.9 GB | 6.71-8.92 s | 14.8-16.6 tokens/s |
| 0, with a q8_0 cache | did not load | | |

auto vs off: first token: no clear difference,
reading: no clear difference, writing: no clear difference.
The answer: different wording.
A quantized cache needs flash attention: keep it on auto.

## Two requests at once (one note, OLLAMA_NUM_PARALLEL)

| slots | SIZE | first token | writing, each | both done |
|---:|---:|---|---|---|
| 1 | 3.1 GB | 7.80-23.90 s | 15.5-19.2 tokens/s | 35.4-40.4 s |
| 2 | 3.4 GB | 11.10-18.56 s | 8.4-11.1 tokens/s | 39.3-43.6 s |

"Both done" is our own arithmetic: first token + 256 tokens at the
measured speed, for the later of the two requests.
1 vs 2 slots: first token: no clear difference,
reading: clear difference, writing: clear difference.
Time until both were done: no clear difference.
