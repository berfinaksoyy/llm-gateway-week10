"""Combine both measurement runs into one honest results table: results/final-summary.md

Run 1: results/run1-gemini-outage/runs.csv  (20 routed runs)
Run 2: results/runs.csv                      (20 routed runs + 10 baseline attempts)

Cost and latency of the strong model are computed only from requests that Gemini really
answered. Requests that fell back to the local model are counted separately.
The baseline ("easy task on the strong model") could not be measured in run 2 because the
free tier's daily limit was reached (HTTP 429), so it is estimated from a real single-word
request to the same model made earlier the same day (EASY_ON_STRONG_USD).
"""
import csv
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent / "results"
EASY_ON_STRONG_USD = 0.000216  # measured: "Say OK" -> "OK" on gemini/gemini-3.8-flash, 2026-12-11


def load(path, default_run="routed"):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        r.setdefault("run", default_run)
        r["latency_s"] = float(r["latency_s"])
        r["cost_usd"] = float(r["cost_usd"])
        r["fell_back"] = r["fell_back"] == "True"
    return rows


def avg(xs):
    return sum(xs) / len(xs) if xs else 0.0


rows = load(HERE / "run1-gemini-outage" / "runs.csv") + load(HERE / "runs.csv")
routed = [r for r in rows if r["run"] == "routed"]
easy = [r for r in routed if r["task"] == "easy"]
hard = [r for r in routed if r["task"] == "hard"]
hard_ok = [r for r in hard if not r["fell_back"]]
hard_fb = [r for r in hard if r["fell_back"]]
base = [r for r in rows if r["run"] == "baseline-strong"]

easy_lat = [r["latency_s"] for r in easy]
ok_lat = [r["latency_s"] for r in hard_ok]
fb_lat = [r["latency_s"] for r in hard_fb]
hard_cost = avg([r["cost_usd"] for r in hard_ok])
correct = sum(r["correct"] == "True" for r in easy)
errors = Counter(r["primary_error"].split(":")[0] for r in hard_fb + base if r["fell_back"])

lines = [
    "# Final results (2 runs, 40 routed requests)",
    "",
    "| Route | Model | Requests | Avg latency (s) | Min / Max (s) | Avg cost / request (USD) | Quality |",
    "|---|---|---|---|---|---|---|",
    f"| easy | `ollama/llama3.1:8b` (local) | {len(easy)} | {avg(easy_lat):.2f} | {min(easy_lat):.2f} / {max(easy_lat):.2f} "
    f"| 0.000000 | {correct}/{len(easy)} labels correct |",
    f"| hard, answered by Gemini | `gemini/gemini-3.8-flash` | {len(hard_ok)} | {avg(ok_lat):.2f} | {min(ok_lat):.2f} / {max(ok_lat):.2f} "
    f"| {hard_cost:.6f} | full answers in runs.csv |",
    f"| hard, fell back | `ollama/llama3.1:8b` (fallback) | {len(hard_fb)} | {avg(fb_lat):.2f} | {min(fb_lat):.2f} / {max(fb_lat):.2f} "
    f"| 0.000000 | answered, but by the weaker model |",
    "",
    f"- Gemini answered **{len(hard_ok)}/{len(hard)}** hard requests; the other {len(hard_fb)} fell back. "
    f"Fallback latency includes the failed Gemini attempt.",
    f"- Errors that triggered the fallback (all runs, incl. {len(base)} baseline attempts): "
    + ", ".join(f"{k} × {v}" for k, v in errors.most_common()) + ".",
    f"- Easy task on the strong model (baseline): **estimated ${EASY_ON_STRONG_USD:.6f} / request**, from a real "
    f"single-word request to `gemini-3.8-flash`. The measured baseline run hit the free-tier daily limit (429).",
    "",
    "## Projected cost per 1,000,000 requests",
    "",
    "| Traffic mix (easy / hard) | Always strong model (USD) | Routed (USD) | Saving |",
    "|---|---|---|---|",
]
for e in (0.5, 0.9):
    h = 1 - e
    strong = (e * EASY_ON_STRONG_USD + h * hard_cost) * 1_000_000
    routed_cost = (h * hard_cost) * 1_000_000
    lines.append(f"| {e:.0%} / {h:.0%} | {strong:,.2f} | {routed_cost:,.2f} | {(1 - routed_cost / strong) * 100:.0f}% |")

(HERE / "final-summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
