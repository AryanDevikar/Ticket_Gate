import json
import os
import statistics
import sys
import time
from collections import Counter

from pydantic import ValidationError

from app import MODEL, Ticket, classify

path = sys.argv[1] if len(sys.argv) > 1 else "tests.jsonl"
with open(path, encoding="utf-8") as f:
    cases = [json.loads(line) for line in f if line.strip()]

classify(Ticket(text="warm-up"))  # exclude model load time
valid = category = intent = 0
total, correct, confusions = Counter(), Counter(), Counter()
times, predictions = [], []

for case in cases:
    start = time.perf_counter()
    try:
        result = classify(Ticket(text=case["text"]))
    except ValidationError:
        result = None
    times.append(time.perf_counter() - start)

    got = result.intent if result else "invalid"
    hit = got == case["intent"]
    predictions.append({"text": case["text"], "want": case["intent"], "got": got})
    valid += result is not None
    category += bool(result) and result.category == case["category"]
    intent += hit
    if not hit:
        confusions[(case["intent"], got)] += 1
    # flags: Z = typos, Q = colloquial, W = offensive language
    for flag in set("ZQW") & set(case["flags"]):
        total[flag] += 1
        correct[flag] += hit

n = len(cases)
p95 = statistics.quantiles(times, n=20, method="inclusive")[-1]

print(f"Model: {MODEL}  Data: {path} ({n} cases)")
print(f"Valid JSON: {valid/n:.1%}")
print(f"Category accuracy: {category/n:.1%}")
print(f"Intent accuracy: {intent/n:.1%}")
for flag, label in (("Z", "typos"), ("Q", "colloquial"), ("W", "offensive")):
    if total[flag]:
        print(f"  with {label}: {correct[flag]/total[flag]:.1%} ({total[flag]} cases)")
print(f"p95 latency: {p95:.2f}s")
print("Top confusions (expected -> got):")
for (want, got), count in confusions.most_common(8):
    print(f"  {count}x {want} -> {got}")

failures = []
if valid / n < 0.98: failures.append("valid JSON below 98%")
if category / n < 0.90: failures.append("category accuracy below 90%")
if intent / n < 0.85: failures.append("intent accuracy below 85%")
if p95 > 6: failures.append("p95 latency above 6s")

if os.getenv("RESULTS"):
    with open(os.environ["RESULTS"], "w", encoding="utf-8") as f:
        json.dump({"model": MODEL, "valid": valid / n, "category": category / n,
                   "intent": intent / n, "p95": p95, "failures": failures,
                   "predictions": predictions}, f)

print("FAIL: " + "; ".join(failures) if failures else "PASS")
sys.exit(1 if failures else 0)