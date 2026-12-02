"""Draw pilot personas. Independent draws from approximate US adult marginals (seeded)."""
import random, csv, json
SEED = 20261122
N = 100
rng = random.Random(SEED)
def pick(dist):
    r = rng.random(); c = 0
    for k, p in dist:
        c += p
        if r < c: return k
    return dist[-1][0]
AGE = [((18,29),.20),((30,44),.26),((45,64),.32),((65,85),.22)]
GENDER = [("man",.49),("woman",.51)]
REGION = [("Northeast",.17),("Midwest",.21),("South",.38),("West",.24)]
URBAN = [("urban",.31),("suburban",.55),("rural",.14)]
INCOME = [("under $50,000",.34),("$50,000 to $99,999",.28),("$100,000 to $149,999",.16),("$150,000 or more",.22)]
HH = [("lives alone",.28),("lives with a spouse or partner, no children at home",.30),
      ("lives with a spouse or partner and children under 18",.20),("single parent living with children under 18",.07),
      ("lives with roommates or adult family members",.15)]
rows = []
for i in range(1, N+1):
    lo, hi = pick(AGE)
    rows.append(dict(persona_id=f"P{i:02d}", age=rng.randint(lo, hi), gender=pick(GENDER), region=pick(REGION),
                     area=pick(URBAN), income=pick(INCOME), household=None))
    # Plausibility rule (added after first draw produced an 81-year-old with children under 18):
    # personas 65+ cannot be drawn into a household with children under 18; redraw until valid.
    hh = pick(HH)
    while rows[-1]["age"] >= 65 and "children under 18" in hh:
        hh = pick(HH)
    rows[-1]["household"] = hh
with open("personas.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
