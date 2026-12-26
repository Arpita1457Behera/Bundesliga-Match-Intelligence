
import json

with open("data/raw/bl2_2011.json", encoding="utf-8") as file:
    matches = json.load(file)

match = next(
    m for m in matches
    if m["matchID"] == 14346
)

print("MATCH:", match["team1"]["teamName"],
      "vs", match["team2"]["teamName"])

print("\nOFFICIAL RESULT:")

for result in match.get("matchResults", []):
    if result.get("resultName") == "Endergebnis":
        print(result)

print("\nALL ORIGINAL GOAL EVENTS:")

for index, goal in enumerate(match.get("goals", []), 1):
    print(f"\nGOAL EVENT {index}")
    print(json.dumps(goal, indent=2, ensure_ascii=False))
