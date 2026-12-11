# Week 10 Writeup: AI-Native Teams (Gateway, Routing & Cost)

**Student:** Berfin Aksoy
**Repo:** https://github.com/berfinaksoyy/llm-gateway-week10

## 1. Routing and fallback config

All model calls go through one function, `call_model()` in `gateway_app.py`, which uses LiteLLM as the gateway.

| Setting | Value | Why |
|---|---|---|
| `EASY_MODEL` | `ollama/llama3.1:8b` | Sentiment is a one-word task. A small local model is enough and costs $0. |
| `HARD_MODEL` | `gemini/gemini-3.8-flash` | Explaining a bug needs a stronger model. Price: $0.75 / 1M input tokens, $3.75 / 1M output tokens (LiteLLM price table). |
| `FALLBACK_MODEL` | `ollama/llama3.1:8b` | Always available on my machine, so the app still answers when the cloud model fails. |
| Timeout | 60 s (`LLM_TIMEOUT`) | |

**Rules**
- `route("easy", ...)` uses `EASY_MODEL` and `route("hard", ...)` uses `HARD_MODEL`. An unknown task raises an error.
- **Fallback:** if the primary call raises any error (HTTP 503, 429, 404, timeout...), `call_model()` calls `FALLBACK_MODEL` once and records the error, which model really answered, and the total latency including the failed attempt.
- **Loop guard:** a fallback call never falls back again, and a model never falls back to itself. If the fallback also fails, the error is raised instead of retrying forever.
- **Keys:** the key is only read from the environment or from a local `.env` file. `.env` is in `.gitignore`, and I checked that the key is not in any committed file.
- Every model can be changed with an environment variable, without editing code.

**Fallback demo** (`results/fallback-demo.md`): (1) a model that does not exist → 404 → answered by Ollama, (2) timeout forced to 0.01 s → answered by Ollama, (3) the fallback model itself broken → the error is raised, no infinite loop.

## 2. Results (20 runs per task, from 2 runs of 10)

I ran 10 inputs per task twice (`results/run1-gemini-outage/` and `results/`). Combined table (`results/final-summary.md`):

| Route | Model | Requests | Avg latency (s) | Min / Max (s) | Avg cost / request (USD) | Quality |
|---|---|---|---|---|---|---|
| easy | `ollama/llama3.1:8b` (local) | 20 | 0.22 | 0.17 / 0.60 | 0.000000 | 16/20 labels correct |
| hard, answered by Gemini | `gemini/gemini-3.8-flash` | 8 | 17.63 | 8.83 / 34.35 | 0.003253 | correct, detailed explanations |
| hard, fell back | `ollama/llama3.1:8b` (fallback) | 12 | 27.01 | 11.10 / 70.79 | 0.000000 | answered, but by the weaker model |

**Being honest about the numbers:**
- **Gemini was unreliable that day:** only 8 of 20 hard requests were answered by Gemini. The others failed with HTTP 503 (model overloaded, 10 times) or a 60 s timeout (2 times) and were answered by the fallback, so the app never crashed. Cost and latency for Gemini are averaged only over the 8 real Gemini answers, and fallback answers are counted separately.
- **The baseline was estimated, not fully measured:** I also tried to run the 10 easy inputs on Gemini to measure "always use the strong model", but all 10 hit the free-tier daily limit (HTTP 429). So the cost of an easy request on Gemini is estimated from a real single-word request to the same model earlier that day: **$0.000216**. It is much more than the token count suggests, because the model also uses hidden "thinking" tokens.
- The free tier did not charge me. All costs are calculated with the provider's list price, as the assignment asks.
- **Easy route quality:** 16/20 correct. Two mistakes were format errors ("Excellent", "Fantastic" instead of "positive"), and two were a neutral sentence labeled "Positive".

## 3. Recommended routing policy and savings

**Policy**
1. Send short, closed-answer tasks like sentiment to the local model. They are about **80× faster** (0.22 s vs 17.6 s) and free.
2. Check the easy answer: if it is not exactly one of positive/negative/neutral, retry once or escalate that request to the strong model. This fixes the format errors for very little cost.
3. Send open-ended reasoning tasks (bug explanations) to the strong model, with the local fallback for outages. Mark fallback answers in the logs, because their quality is lower.
4. Add one retry with a short backoff for 503 before falling back, and track quota and usage, because a 429 means the whole team is blocked until the limit resets.

**Projected cost per 1,000,000 requests**

| Traffic mix (easy / hard) | Always strong model | Routed | Saving |
|---|---|---|---|
| 50% / 50% | $1,734.56 | $1,626.56 | 6% |
| 90% / 10% | $519.71 | $325.31 | 37% |

The saving depends a lot on the traffic mix. One hard request costs about 15× more than an easy one, so with a 50/50 mix most of the money is in the hard requests anyway. In a typical product, most requests are simple (classification, tagging, short answers), so the saving gets closer to the 90/10 case, plus a large latency gain.

## 4. What I learned

Model calls are shared team infrastructure, so quota and limits have to be tracked: in one afternoon I got 503, timeout and 429 errors, and with the daily limit reached, the strong model was blocked for everyone using that key. Putting every call behind one gateway function meant the API key lives in only one place (a local `.env` file read by the gateway), not in the code or in each developer's script. What surprised me most was how fast the local model was: about 0.2 seconds for the easy task compared with almost 18 seconds for Gemini, and it also costs nothing. Because of the gateway, I could change models, add the fallback and measure cost and latency without changing the two task functions.
