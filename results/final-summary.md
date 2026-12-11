# Final results (2 runs, 40 routed requests)

| Route | Model | Requests | Avg latency (s) | Min / Max (s) | Avg cost / request (USD) | Quality |
|---|---|---|---|---|---|---|
| easy | `ollama/llama3.1:8b` (local) | 20 | 0.22 | 0.17 / 0.60 | 0.000000 | 16/20 labels correct |
| hard, answered by Gemini | `gemini/gemini-3.8-flash` | 8 | 17.63 | 8.83 / 34.35 | 0.003253 | full answers in runs.csv |
| hard, fell back | `ollama/llama3.1:8b` (fallback) | 12 | 27.01 | 11.10 / 70.79 | 0.000000 | answered, but by the weaker model |

- Gemini answered **8/20** hard requests; the other 12 fell back. Fallback latency includes the failed Gemini attempt.
- Errors that triggered the fallback (all runs, incl. 10 baseline attempts): ServiceUnavailableError × 10, RateLimitError × 10, Timeout × 2.
- Easy task on the strong model (baseline): **estimated $0.000216 / request**, from a real single-word request to `gemini-3.8-flash`. The measured baseline run hit the free-tier daily limit (429).

## Projected cost per 1,000,000 requests

| Traffic mix (easy / hard) | Always strong model (USD) | Routed (USD) | Saving |
|---|---|---|---|
| 50% / 50% | 1,734.56 | 1,626.56 | 6% |
| 90% / 10% | 519.71 | 325.31 | 37% |
