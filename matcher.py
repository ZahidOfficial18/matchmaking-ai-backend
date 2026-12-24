import json

with open("fake_profiles.json", "r", encoding="utf-8") as f:
    profiles = json.load(f)

# Pretend user request
min_height_cm = 165
wanted_interests = {"hiking", "coffee"}
wanted_style = "casual"

results = []
for p in profiles:
    # Hard rule: skip if shorter than minimum height
    if p["height_cm"] < min_height_cm:
        continue

    # Score by shared interests + style match
    overlap = len(set(p["interests"]) & wanted_interests)
    style_bonus = 1 if p["style"] == wanted_style else 0
    score = overlap * 2 + style_bonus

    results.append((score, p))

results.sort(key=lambda item: item[0], reverse=True)

for score, p in results:
    print(f"{p['name']} ({p['city']}, {p['height_cm']} cm) -> score: {score}")