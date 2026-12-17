# Hush: our machine or a cloud API?

Every number below is one we measured on our machine (Apple M3, 16 GB,
Ollama, qwen3.5:4b-q4_K_M, thinking off) unless the row says otherwise.
One machine, other apps open: speeds swing between runs, so we give
ranges. We made no paid calls, so nothing here measures a cloud model.

## The table

| question | on our machine | cloud API |
|---|---|---|
| Quality on our 20 note questions | 4B 19/20; 2B, 9B and gemma4 e2b 18/20 | not measured (no paid calls) |
| Search: right note first / answer in top 3 | 15/20 / 18/18 | not measured |
| Tools: right tool first (17 cases) | 4B 17/17, 2B 13/17, 9B 11/17 | not measured |
| First token, one note, model unloaded | 7.29-8.50 s | not measured |
| First token, same note, model loaded | 0.10-0.11 s (repeated prompt) | not measured |
| First token, all 24 notes (10,495 tokens) | 61.60-62.07 s | not measured |
| Writing speed | 14.1-22.4 tokens/s (one note) | not measured |
| Memory | 3.1 GB at 4K context, 4.1 GB at 32K | none on our machine |
| Where the note goes | nowhere: Hush answered with the network blocked | to the provider |
| Cost per answer | electricity only (see below) | published token prices (see below) |

## Privacy

- With the network blocked by a sandbox, `ollama pull` failed and Hush
  still answered every question. Answering never needs the network.
- Ollama's local API has no login of its own, so it stays on 127.0.0.1;
  anything we share goes through our proxy with a key.
- router.py answers locally first. A note goes to a cloud API only when
  the local model cannot take it AND we passed `--allow-cloud`.

## Cost per answer (cost.py, our own arithmetic)

We timed Hush on our 20 questions (`python cost.py --measure`):
5.3 s, 695 tokens in and 52 tokens out per answer, 19/20 passed.

- Cloud: tokens x the price per million tokens, from each provider's
  published price page (prices.json, with the page and the date).
  The token counts are our model's; each provider counts its own way,
  so treat these as estimates.
- Our machine: seconds x watts x the price of electricity. We did not
  measure our machine's power draw and we do not know your electricity
  price, so cost.py takes both as inputs and prints them.
- Hardware: the price you paid divided by what each answer saves.

With example inputs (20 W, $0.30 per kWh, $1,000 of hardware; all
three are examples, not measurements: put in your own):

| cloud model | per 1,000 answers | hardware paid back after |
|---|---:|---:|
| Claude Haiku 5.5 | $0.0957 | 11,515,454 answers |
| gpt-6-luna | $0.0957 | 11,515,454 answers |
| Gemini 3.5 Flash-Lite | $0.3396 | 3,023,707 answers |
| Gemini 4 Hydrogen | $1.4361 | 700,673 answers |
| Claude Sonnet 5.5 | $1.9148 | 524,687 answers |
| gpt-6.2-sol | $1.9148 | 524,687 answers |
| Claude Opus 5.5 | $3.8296 | 261,732 answers |

Our machine at those inputs: $0.0089 per 1,000 answers. The
electricity is small; the hardware is the cost. For our short note
questions, at these example inputs, money was not the reason to
self-host; privacy was.

## When not to self-host

- The prompt does not fit: with all 24 notes, the local model refused
  at its default 4,096-token context, and at 16K it read for about 60 s.
- The machine is too small: Ollama's own guide for gemma4:e2b asks for
  8 GB of free GPU or unified memory, and says that with less it can use
  system RAM but answers may be slower. Our 9B with a huge context
  swapped our 16 GB machine until it restarted.
- Many people at once: two requests in parallel each wrote at about
  half the speed; time until both were done did not improve.
- Very few answers: if Hush answers a few questions a day, the
  hardware takes a very long time to pay back (see the cost table).
- A harder task than ours: we only measured our own 20 questions;
  a bigger model did not score higher on them, and we have no cloud
  score to compare.

## Our pick

Hush stays local: qwen3.5:4b, thinking off, 4K context. The cloud is
an opt-in for prompts the local model refuses, and is code only here.
