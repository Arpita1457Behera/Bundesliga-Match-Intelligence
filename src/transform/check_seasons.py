
import json
from pathlib import Path

raw_dir = Path("data/raw")

for league in ["bl1", "bl2"]:

    print(f"\n{'='*45}")
    print(league.upper())
    print("="*45)

    for season in range(2010, 2026):

        path = raw_dir / f"{league}_{season}.json"

        if not path.exists():
            print(season, "FILE MISSING")
            continue

        with open(path, encoding="utf-8") as file:
            matches = json.load(file)

        finished = sum(
            1 for match in matches
            if match.get("matchIsFinished") is True
        )

        complete = len(matches) == 306 and finished == 306

        print(
            f"{season}/{season+1}: "
            f"Matches={len(matches)}, "
            f"Finished={finished}, "
            f"Complete={complete}"
        )
