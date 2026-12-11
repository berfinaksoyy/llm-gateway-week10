"""AI-Native Teams: gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function
(call_model) so models can be swapped, routed, logged and given a fallback in one place.

Models (all can be overridden with environment variables):
    EASY_MODEL      ollama/llama3.1:8b        local, $0, used for the easy task (sentiment)
    HARD_MODEL      gemini/gemini-3.8-flash   hosted, paid per token, used for the hard task
    FALLBACK_MODEL  ollama/llama3.1:8b        used when the primary model errors or times out

Keys are read from the environment or from a local .env file (never committed):
    GEMINI_API_KEY=...

Run:
    python gateway_app.py                  # one example per task
    python gateway_app.py --measure        # 10 inputs per task -> results/
    python gateway_app.py --fallback-demo  # force the hard model to fail -> results/
"""
import csv
import os
import sys
import time
from pathlib import Path

import litellm

litellm.suppress_debug_info = True


def load_dotenv(path: str = ".env") -> None:
    """Tiny .env loader so the key never has to be typed into code or chat."""
    p = Path(__file__).parent / path
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


load_dotenv()

EASY_MODEL = os.environ.get("EASY_MODEL", "ollama/llama3.1:8b")          # cheap/fast (local)
HARD_MODEL = os.environ.get("HARD_MODEL", "gemini/gemini-3.8-flash")     # stronger (hosted)
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "ollama/llama3.1:8b")  # if the primary errors
TIMEOUT_SECONDS = float(os.environ.get("LLM_TIMEOUT", "60"))

ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}


def request_cost(model: str, resp) -> float:
    """Cost of one request in USD, from LiteLLM's provider price table. Local models are $0."""
    if model.startswith("ollama/"):
        return 0.0
    try:
        return float(litellm.completion_cost(completion_response=resp))
    except Exception:  # noqa: BLE001  (unknown price -> report 0 but say so in the log)
        print(f"  ! no price found for {model}, cost recorded as 0")
        return 0.0


def call_model(model: str, prompt: str, *, is_fallback: bool = False, timeout: float | None = None) -> dict:
    """Single choke point for all model calls: call, measure, and fall back here.

    Returns a dict with the answer and what actually happened (which model answered,
    latency, cost, token usage, and the error if the primary failed).
    Loop guard: a fallback call never falls back again, and we never "fall back"
    to the same model that just failed.
    """
    started = time.time()
    try:
        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=timeout or TIMEOUT_SECONDS,
        )
        usage = getattr(resp, "usage", None)
        return {
            "text": resp["choices"][0]["message"]["content"].strip(),
            "model": model,
            "latency_s": round(time.time() - started, 2),
            "cost_usd": request_cost(model, resp),
            "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
            "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            "fell_back": is_fallback,
            "primary_error": "",
        }
    except Exception as exc:  # noqa: BLE001
        if is_fallback or model == FALLBACK_MODEL:
            raise  # loop guard: nothing left to fall back to
        error = f"{type(exc).__name__}: {str(exc).splitlines()[0][:120]}"
        print(f"  ! {model} failed ({error}) -> falling back to {FALLBACK_MODEL}")
        result = call_model(FALLBACK_MODEL, prompt, is_fallback=True)
        result["primary_error"] = error
        result["latency_s"] = round(time.time() - started, 2)  # include the failed attempt
        return result


def route(task: str, prompt: str, *, model_override: str | None = None, timeout: float | None = None) -> dict:
    """Task-aware routing: the easy task goes to EASY_MODEL, the hard task to HARD_MODEL."""
    if task not in ROUTES:
        raise ValueError(f"unknown task {task!r}, expected one of {list(ROUTES)}")
    model = model_override or ROUTES[task]
    result = call_model(model, prompt, timeout=timeout)
    result["task"] = task
    print(f"[{task}] model={result['model']} latency={result['latency_s']:.2f}s "
          f"cost=${result['cost_usd']:.6f}" + (" (fallback)" if result["fell_back"] else ""))
    return result


# --- The two tasks -----------------------------------------------------------------
def sentiment_prompt(review: str) -> str:
    return f"Reply with one word (positive/negative/neutral): {review}"


def bug_prompt(code: str) -> str:
    return f"Explain the bug in this code and suggest a fix:\n{code}"


def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", sentiment_prompt(review))["text"]


def explain_bug(code: str) -> str:  # HARD
    return route("hard", bug_prompt(code))["text"]


# --- Measurement -------------------------------------------------------------------
REVIEWS = [  # (review, expected label) so the easy route's quality can be checked
    ("This product totally changed my morning routine!", "positive"),
    ("Broke after two days and support never answered.", "negative"),
    ("It arrived on Tuesday in a brown box.", "neutral"),
    ("Absolutely love the battery life, best purchase this year.", "positive"),
    ("The app keeps crashing every time I open the camera.", "negative"),
    ("It does what the description says, nothing more.", "neutral"),
    ("Fantastic customer service, they replaced it the same day.", "positive"),
    ("Way too expensive for such cheap plastic.", "negative"),
    ("The manual is printed in three languages.", "neutral"),
    ("I was skeptical, but it works great and setup took five minutes.", "positive"),
]

BUGGY_CODE = [
    "def avg(xs): return sum(xs) / len(xs)  # crashes on []",
    "def last(xs): return xs[len(xs)]",
    "def add_item(item, items=[]):\n    items.append(item)\n    return items",
    "for i in range(len(names)):\n    if names[i] == target:\n        found = True\nprint(found)",
    "def is_even(n): return n % 2 == 1",
    "total = 0\nfor price in prices:\n    total =+ price",
    "def read_config(path):\n    f = open(path)\n    return f.read()",
    "def factorial(n):\n    return n * factorial(n - 1)",
    "if user.role == 'admin' or 'owner':\n    grant_access()",
    "query = \"SELECT * FROM users WHERE name = '\" + name + \"'\"\ncursor.execute(query)",
]


def measure() -> None:
    """10 inputs per task through the router, plus the same 10 easy inputs on the strong
    model as a measured "always use the strong model" baseline. Writes results/."""
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    rows = []
    for i, (review, expected) in enumerate(REVIEWS, 1):
        r = route("easy", sentiment_prompt(review))
        rows.append({**r, "run": "routed", "n": i, "input": review, "expected": expected,
                     "correct": expected in r["text"].strip().strip(".").lower()})
    for i, code in enumerate(BUGGY_CODE, 1):
        r = route("hard", bug_prompt(code))
        rows.append({**r, "run": "routed", "n": i, "input": code, "expected": "", "correct": ""})
    print("--- baseline: the 10 easy inputs on the strong model ---")
    for i, (review, expected) in enumerate(REVIEWS, 1):
        r = route("easy", sentiment_prompt(review), model_override=HARD_MODEL)
        rows.append({**r, "run": "baseline-strong", "n": i, "input": review, "expected": expected,
                     "correct": expected in r["text"].strip().strip(".").lower()})

    fields = ["run", "task", "n", "model", "fell_back", "latency_s", "cost_usd", "prompt_tokens",
              "completion_tokens", "expected", "correct", "primary_error", "input", "text"]
    with open(out / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    def avg(xs):
        return sum(xs) / len(xs) if xs else 0.0

    def line(label, model, rs):
        ok = [r for r in rs if not r["fell_back"]]
        lat = [r["latency_s"] for r in ok] or [0.0]
        acc = [r for r in rs if r["correct"] != ""]
        quality = f"{sum(bool(r['correct']) for r in acc)}/{len(acc)}" if acc else "manual review"
        return (f"| {label} | `{model}` | {len(rs)} | {len(ok)} | {len(rs) - len(ok)} "
                f"| {avg(lat):.2f} | {min(lat):.2f} / {max(lat):.2f} "
                f"| {avg([r['cost_usd'] for r in ok]):.6f} | {sum(r['cost_usd'] for r in rs):.6f} | {quality} |")

    easy = [r for r in rows if r["run"] == "routed" and r["task"] == "easy"]
    hard = [r for r in rows if r["run"] == "routed" and r["task"] == "hard"]
    base = [r for r in rows if r["run"] == "baseline-strong"]
    lines = [
        "| Route | Model | Runs | Answered by primary | Fell back | Avg latency (s)* | Min / Max (s)* "
        "| Avg cost / request (USD)* | Total cost (USD) | Quality |",
        "|---|---|---|---|---|---|---|---|---|---|",
        line("easy (routed)", EASY_MODEL, easy),
        line("hard (routed)", HARD_MODEL, hard),
        line("easy on strong (baseline)", HARD_MODEL, base),
        "",
        "\\* latency and average cost are over requests answered by the primary model only; "
        "fallback answers are counted separately and cost $0.",
    ]
    hard_cost = avg([r["cost_usd"] for r in hard if not r["fell_back"]])
    base_cost = avg([r["cost_usd"] for r in base if not r["fell_back"]])
    routed_pair = 0.0 + hard_cost            # one easy (local, $0) + one hard request
    strong_pair = base_cost + hard_cost      # both on the strong model
    saving = (1 - routed_pair / strong_pair) * 100 if strong_pair else 0.0
    lines += [
        "",
        f"- Cost of one request on `{HARD_MODEL}`: hard task ≈ ${hard_cost:.6f}, easy task ≈ ${base_cost:.6f}.",
        f"- Per 1,000,000 requests with a 50/50 easy/hard mix: routed ≈ **${routed_pair * 500_000:,.2f}**, "
        f"always strong ≈ **${strong_pair * 500_000:,.2f}** → saving ≈ **{saving:.1f}%**.",
        f"- Per 1,000,000 requests with a 90/10 easy/hard mix: routed ≈ **${hard_cost * 100_000:,.2f}**, "
        f"always strong ≈ **${(base_cost * 900_000 + hard_cost * 100_000):,.2f}**.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


def fallback_demo() -> None:
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    log = []
    code = BUGGY_CODE[0]
    print("1) Primary model does not exist (simulated outage):")
    r1 = route("hard", bug_prompt(code), model_override="gemini/model-that-does-not-exist")
    print("2) Primary model times out (timeout forced to 0.01 s):")
    r2 = route("hard", bug_prompt(code), timeout=0.01)
    for name, r in [("outage", r1), ("timeout", r2)]:
        log.append(f"## {name}\n- primary error: {r['primary_error']}\n- answered by: {r['model']} "
                   f"(fell_back={r['fell_back']})\n- latency: {r['latency_s']} s, cost: ${r['cost_usd']}\n"
                   f"- answer (first 200 chars): {r['text'][:200]!r}\n")
    print("3) Loop guard: the fallback model itself fails -> error is raised, no infinite loop:")
    try:
        call_model("ollama/model-that-does-not-exist", "hi", is_fallback=True)
        log.append("## loop guard\n- unexpected: no error\n")
    except Exception as exc:  # noqa: BLE001
        msg = f"{type(exc).__name__}: {str(exc).splitlines()[0][:120]}"
        print(f"  raised as expected: {msg}")
        log.append(f"## loop guard\n- the fallback call failed and was raised (no retry loop): {msg}\n")
    (out / "fallback-demo.md").write_text("# Fallback demo\n\n" + "\n".join(log))


if __name__ == "__main__":
    if "--measure" in sys.argv:
        measure()
    elif "--fallback-demo" in sys.argv:
        fallback_demo()
    else:
        print(classify_sentiment("This product totally changed my morning routine!"))
        print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
