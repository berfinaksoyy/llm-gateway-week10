| Route | Model | Runs | Fallbacks | Avg latency (s) | Min / Max latency (s) | Avg cost / request (USD) | Total cost (USD) |
|---|---|---|---|---|---|---|---|
| easy | `ollama/llama3.1:8b` | 10 | 0 | 0.23 | 0.17 / 0.60 | 0.000000 | 0.000000 |
| hard | `gemini/gemini-3.8-flash` | 10 | 7 | 25.84 | 8.83 / 70.79 | 0.000978 | 0.009784 |

- Easy route quality: **8/10** sentiment labels correct.
- Strong-model price used: $0.75 / 1M input tokens, $3.75 / 1M output tokens (LiteLLM price table for `gemini/gemini-3.8-flash`).
- These 20 runs, routed: **$0.009784**.
- Same 20 runs if everything used `gemini/gemini-3.8-flash` (easy runs estimated from their real token counts): **$0.010117**.
- Saving from routing: **3%**.
- Per 1,000,000 requests with a 50/50 mix: routed ≈ **$489.19**, always strong ≈ **$505.87**.
