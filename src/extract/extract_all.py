
import json
import time
from pathlib import Path

import requests

BASE_URL = "https://api.openligadb.de"
RAW_DIR = Path("data/raw")

RAW_DIR.mkdir(parents=True, exist_ok=True)


def fetch_api(endpoint):
    """Fetch API data with basic error handling."""

    url = f"{BASE_URL}/{endpoint}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException as error:
        print(f"ERROR: {endpoint} -> {error}")
        return None

    finally:
        time.sleep(1)


def save_json(data, filepath):
    """Save API response as raw JSON."""

    filepath.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def collect_all_data():

    leagues = ["bl1", "bl2"]
    seasons = range(2010, 2026)

    total = 0

    for league in leagues:

        for season in seasons:

            print(f"\nCollecting {league.upper()} {season}/{season+1}")

            # 1. Collect match data
            match_file = RAW_DIR / f"{league}_{season}.json"

            if match_file.exists():
                print("Match data already exists. Skipping.")
            else:
                matches = fetch_api(
                    f"getmatchdata/{league}/{season}"
                )

                if matches is not None:
                    save_json(matches, match_file)
                    print("Matches saved:", len(matches))
                    total += 1
                else:
                    print("Match download failed.")

            # 2. Collect official league table
            table_file = RAW_DIR / f"official_{league}_{season}.json"

            if table_file.exists():
                print("Official table already exists. Skipping.")
            else:
                table = fetch_api(
                    f"getbltable/{league}/{season}"
                )

                if table is not None:
                    save_json(table, table_file)
                    print("Official table saved.")
                else:
                    print("Official table download failed.")

    print("\n" + "=" * 45)
    print("DATA COLLECTION COMPLETED")
    print("New match datasets downloaded:", total)
    print("Raw data folder:", RAW_DIR.resolve())
    print("=" * 45)


if __name__ == "__main__":
    collect_all_data()
