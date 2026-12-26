
import json
import time
from pathlib import Path

import requests

BASE_URL = "https://api.openligadb.de"

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)


def get_data(endpoint):

    url = f"{BASE_URL}/{endpoint}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException as error:

        print(f"API Error: {error}")
        return None

    finally:
        time.sleep(1)


if __name__ == "__main__":

    matches = get_data("getmatchdata/bl1/2024")

    if matches:

        print("Total matches:", len(matches))

        print("\nFirst complete match object:")

        print(json.dumps(matches[0], indent=2))

        output = RAW_DIR / "bl1_2024.json"

        output.write_text(
            json.dumps(matches, indent=2),
            encoding="utf-8"
        )

        print("\nRaw data saved successfully!")
