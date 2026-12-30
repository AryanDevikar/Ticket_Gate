"""Write report.md comparing the pull request's results with main's."""
import json


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


base, new = load("baseline.json"), load("candidate.json")
verdict = "FAIL: " + "; ".join(new["failures"]) if new["failures"] else "PASS"
lines = [f"## Eval gate: {verdict}", "",
         "| Metric | main | this PR | change |", "|---|---|---|---|",
         f"| Model | {base['model']} | {new['model']} | |"]

for key, label in (("intent", "Intent accuracy"), ("category", "Category accuracy"),
                   ("valid", "Valid JSON")):
    change = (new[key] - base[key]) * 100
    lines.append(f"| {label} | {base[key]:.1%} | {new[key]:.1%} | {change:+.1f} pts |")
lines.append(f"| p95 latency | {base['p95']:.2f}s | {new['p95']:.2f}s | "
             f"{new['p95'] - base['p95']:+.2f}s |")

before = {p["text"]: p["got"] == p["want"] for p in base["predictions"]}
broke = [p for p in new["predictions"] if before[p["text"]] and p["got"] != p["want"]]
fixed = [p for p in new["predictions"] if not before[p["text"]] and p["got"] == p["want"]]

lines += ["", f"**Newly broken: {len(broke)}. Newly fixed: {len(fixed)}.**"]
if broke:
    lines += ["", "| Newly broken ticket | expected | got |", "|---|---|---|"]
    lines += [f"| {p['text']} | {p['want']} | {p['got']} |" for p in broke[:15]]
    if len(broke) > 15:
        lines += ["", f"Showing 15 of {len(broke)}."]

with open("report.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")