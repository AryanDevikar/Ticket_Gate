"""Build fixed, balanced test sets from the Bitext customer support dataset."""
import csv
import io
import json
import random
import urllib.request
from collections import defaultdict

URL = ("https://raw.githubusercontent.com/bitext/"
       "customer-support-llm-chatbot-training-dataset/main/data/"
       "Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv")

text = urllib.request.urlopen(URL).read().decode("utf-8")
by_intent = defaultdict(list)
seen = set()
for row in csv.DictReader(io.StringIO(text)):
    if row["instruction"] not in seen:
        seen.add(row["instruction"])
        by_intent[row["intent"]].append(row)

rng = random.Random(42)
dev, tests = [], []
for intent in sorted(by_intent):
    picked = rng.sample(by_intent[intent], 15)
    dev += picked[:5]      # tune the prompt on these
    tests += picked[5:]    # the gate: do not tune on these

for name, rows in (("dev.jsonl", dev), ("tests.jsonl", tests)):
    with open(name, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"text": r["instruction"], "category": r["category"],
                                "intent": r["intent"], "flags": r["flags"]}) + "\n")
    print(f"{name}: {len(rows)} cases")

mapping = {intent: rows[0]["category"] for intent, rows in sorted(by_intent.items())}
with open("intents.json", "w", encoding="utf-8") as f:
    json.dump(mapping, f, indent=2)
print(f"intents.json: {len(mapping)} intents")