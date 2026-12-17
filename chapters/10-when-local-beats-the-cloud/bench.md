# Qwen3.5-4B: BF16 vs Q8_0 vs Q4_K_M on our machine

Apple M3, 16 GB unified memory. llama.cpp 1.1.1 (build 12977).
Other apps were open; numbers are for this machine on this day.

## Files (ls -l, llama-quantize)

| file | bytes | llama-quantize BPW |
|---|---:|---:|
| Qwen3.5-4B-BF16.gguf | 8,424,393,664 | 16.0037 |
| Qwen3.5-4B-Q8_0.gguf | 4,482,403,264 | 8.5054 |
| Qwen3.5-4B-Q4_K_M.gguf | 2,708,804,544 | 5.1317 |

## Speed: llama-bench (pp512 = read 512 tokens, tg128 = write 128)

```
M=~/models
llama-bench -m $M/Qwen3.5-4B-BF16.gguf -r 2
llama-bench -m $M/Qwen3.5-4B-Q8_0.gguf -m $M/Qwen3.5-4B-Q4_K_M.gguf -r 3
```

| model                          |       size |     params |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | --------------: | -------------------: |
| qwen35 4B BF16                 |   7.84 GiB |     4.21 B |           pp512 |        334.20 ± 0.94 |
| qwen35 4B BF16                 |   7.84 GiB |     4.21 B |           tg128 |          9.97 ± 0.02 |
| qwen35 4B Q8_0                 |   4.16 GiB |     4.21 B |           pp512 |        304.48 ± 9.65 |
| qwen35 4B Q8_0                 |   4.16 GiB |     4.21 B |           tg128 |         17.93 ± 0.06 |
| qwen35 4B Q4_K - Medium        |   2.51 GiB |     4.21 B |           pp512 |        268.13 ± 2.97 |
| qwen35 4B Q4_K - Medium        |   2.51 GiB |     4.21 B |           tg128 |         25.25 ± 1.36 |

## Answers: the same 5 questions (compare.py, seed 42, thinking off)

| question | BF16 | Q8_0 | Q4_K_M |
|---|---|---|---|
| plant water (600 ml, 9 days) | PASS | PASS (same words as BF16) | PASS |
| Kestrel hours (176) | PASS | PASS (shorter) | FAIL: "I don't know" |
| contrast issues (23, 21) | PASS | PASS (one word differs) | PASS |
| bike chain (4,180 km, 38.50) | PASS | PASS (same words as BF16) | PASS |
| dentist's phone (not in note) | PASS | PASS (same words as BF16) | PASS |
| score | 5/5 | 5/5 | 4/5 |

## What we keep

Q4_K_M for everyday use: a third of the size, and the least memory;
one answer in five changed in a way we can see. Q8_0 when answers matter more
than speed: its answers were nearly word for word the BF16 answers.
BF16 did not fit next to our other apps on the GPU without swapping.
