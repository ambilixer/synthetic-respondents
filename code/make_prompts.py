"""Local full run: build one respondent prompt per persona x concept (100 personas x 7 concepts = 700).
Same template and concept text as the Claude pilot, plus two price-ladder cells (A at $0.99 and $1.49)."""
import csv, json
CONCEPTS = {
 "A": "Kettle-cooked potato chips. Available in 5 flavors: sea salt, BBQ, sour cream & onion, salt & vinegar, and jalapeño. $2.49 per 2 oz bag. Sold at most grocery stores, convenience stores, and Target.",
 "B": "Kettle-cooked potato chips. Available in 1 flavor: sea salt. $2.49 per 2 oz bag. Sold only at select specialty grocery stores.",
 "C": "Kettle-cooked potato chips. Available in 1 flavor: sea salt. $7.99 per 2 oz bag. Sold only online, with a minimum order of 12 bags. Ships in 2 to 3 weeks.",
 # A_SS added 2026-11-22 as follow-up 1: same as A, but size described as single-serve instead of "2 oz"
 "A_SS": "Kettle-cooked potato chips. Available in 5 flavors: sea salt, BBQ, sour cream & onion, salt & vinegar, and jalapeño. $2.49 per single-serve bag (the size sold at checkout counters and in vending machines). Sold at most grocery stores, convenience stores, and Target.",
 # Price ladder cells added for the local run: identical to A except price
 "A099": "Kettle-cooked potato chips. Available in 5 flavors: sea salt, BBQ, sour cream & onion, salt & vinegar, and jalapeño. $0.99 per 2 oz bag. Sold at most grocery stores, convenience stores, and Target.",
 "A149": "Kettle-cooked potato chips. Available in 5 flavors: sea salt, BBQ, sour cream & onion, salt & vinegar, and jalapeño. $1.49 per 2 oz bag. Sold at most grocery stores, convenience stores, and Target.",
 "A2X": "Kettle-cooked potato chips. Available in 5 flavors: sea salt, BBQ, sour cream & onion, salt & vinegar, and jalapeño. $4.99 per 2 oz bag. Sold at most grocery stores, convenience stores, and Target.",
}
TEMPLATE = """You are taking part in a consumer survey. Answer as the person described below would, based on their circumstances and tastes.

About you: {age}-year-old {gender}, lives in {area_phrase} area in the {region}, household income {income}, {household}.

Please read this product description: {concept}

How likely would you be to buy this product?
1 = Definitely would buy, 2 = Probably would buy, 3 = Might or might not buy, 4 = Probably would not buy, 5 = Definitely would not buy

Reply in exactly this format: ANSWER: <number> REASON: <one sentence>"""
personas = list(csv.DictReader(open("personas.csv")))
out = []
for p in personas:
    for cid, ctext in CONCEPTS.items():
        out.append(dict(cell=f"{p['persona_id']}-{cid}", persona_id=p["persona_id"], concept=cid,
                        prompt=TEMPLATE.format(concept=ctext, area_phrase=("an " if p["area"]=="urban" else "a ")+p["area"], **p)))
json.dump(out, open("prompts.json","w"), indent=1)
json.dump(CONCEPTS, open("concepts.json","w"), indent=1)
print(len(out), "prompts written")
