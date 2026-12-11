# LLM Gateway & Routing (Week 10)

Two LLM tasks go through one gateway function (`call_model` in `gateway_app.py`) using LiteLLM:

| Task | Route | Model |
|---|---|---|
| Sentiment (easy) | `EASY_MODEL` | `ollama/llama3.1:8b` (local, $0) |
| Bug explanation (hard) | `HARD_MODEL` | `gemini/gemini-3.8-flash` (hosted) |
| Any primary error or timeout | `FALLBACK_MODEL` | `ollama/llama3.1:8b` |

## Setup
1. Install [Ollama](https://ollama.com) and run `ollama pull llama3.1:8b`.
2. Create a virtual environment and install the dependencies:

       python3 -m venv .venv && source .venv/bin/activate
       pip install -r requirements.txt

3. Create a `.env` file (it is in `.gitignore` and is never committed):

       GEMINI_API_KEY=your-key-here

## Run
- `python gateway_app.py`: one example per task
- `python gateway_app.py --fallback-demo`: simulated outage, forced timeout and loop guard (writes `results/fallback-demo.md`)
- `python gateway_app.py --measure`: 10 inputs per task plus a strong-model baseline (writes `results/runs.csv` and `results/summary.md`)
- `python analyze.py`: combines both runs (writes `results/final-summary.md`)

Optional environment variables: `EASY_MODEL`, `HARD_MODEL`, `FALLBACK_MODEL`, `LLM_TIMEOUT` (default 60 s).
