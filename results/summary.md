| Route | Model | Runs | Answered by primary | Fell back | Avg latency (s)* | Min / Max (s)* | Avg cost / request (USD)* | Total cost (USD) | Quality |
|---|---|---|---|---|---|---|---|---|---|
| easy (routed) | `ollama/llama3.1:8b` | 10 | 10 | 0 | 0.22 | 0.17 / 0.41 | 0.000000 | 0.000000 | 8/10 |
| hard (routed) | `gemini/gemini-3.8-flash` | 10 | 5 | 5 | 21.91 | 10.30 / 34.35 | 0.003248 | 0.016241 | manual review |
| easy on strong (baseline) | `gemini/gemini-3.8-flash` | 10 | 0 | 10 | 0.00 | 0.00 / 0.00 | 0.000000 | 0.000000 | 9/10 |

\* latency and average cost are over requests answered by the primary model only; fallback answers are counted separately and cost $0.

- Cost of one request on `gemini/gemini-3.8-flash`: hard task ≈ $0.003248, easy task ≈ $0.000000.
- Per 1,000,000 requests with a 50/50 easy/hard mix: routed ≈ **$1,624.12**, always strong ≈ **$1,624.12** → saving ≈ **0.0%**.
- Per 1,000,000 requests with a 90/10 easy/hard mix: routed ≈ **$324.82**, always strong ≈ **$324.82**.
