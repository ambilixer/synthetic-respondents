"""Prompt-variant arm: same 700 prompts as the baseline, with extra instruction sentences added
to the opening line. Everything else (personas, concepts, question, answer format) is unchanged.

V1_careful: adds a 'read carefully' instruction only.
V2_full:    adds 'read carefully' plus charlie's calculation and uncertainty instructions.
"""
import json
BASE = "You are taking part in a consumer survey. Answer as the person described below would, based on their circumstances and tastes."
V1 = BASE + " Read the product description carefully and make sure you fully understand what is being offered."
V2 = V1 + (" When evaluating price and quantity, double-check any calculations you make to ensure accuracy."
           " If you are unsure, it is okay for that to be reflected in your response.")
prompts = json.load(open("prompts.json", encoding="utf-8"))
assert all(p["prompt"].startswith(BASE) for p in prompts)
for name, opener in [("V1_careful", V1), ("V2_full", V2)]:
    out = [dict(p, prompt=p["prompt"].replace(BASE, opener, 1), variant=name) for p in prompts]
    json.dump(out, open(f"prompts_{name}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(name, len(out))
print("\nV2 example:\n" + json.load(open("prompts_V2_full.json", encoding="utf-8"))[0]["prompt"])
