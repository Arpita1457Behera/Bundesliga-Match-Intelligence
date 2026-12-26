
import json
import re
from pathlib import Path
from datetime import datetime, timezone


RAW_DIR = Path("data/raw")


def safe_int(value):
    """Convert values to integers safely."""
    if value is None or value == "":
        return None

    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def parse_datetime(match):
    """Get a timezone-aware UTC match datetime."""

    value = (
        match.get("matchDateTimeUTC")
        or match.get("matchDateTime")
    )

    if not value:
        raise ValueError(
            f"Missing match datetime: {match.get('matchID')}"
        )

    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


def parse_minute(value):
    """Handle normal and added-time goal minutes."""

    if value is None:
        return None

    match = re.search(r"\d+", str(value))

    return int(match.group()) if match else None


def identify_results(match_results):

    halftime = None
    fulltime = None

    for result in match_results or []:

        name = (result.get("resultName") or "").lower()
        kind = (result.get("resultTypeKind") or "").lower()
        description = (
            result.get("resultDescription") or ""
        ).lower()

        # Identify halftime using names and descriptions
        if (
            "halftime" in kind
            or name in ("halbzeit", "halbzeitergebnis")
            or "ersten halbzeit" in description
        ):
            halftime = result

        # Identify fulltime using names and descriptions
        elif (
            "after90minutes" in kind
            or name == "endergebnis"
            or "offiziellen spielzeit" in description
        ):
            fulltime = result

    # Compatibility fallback for different historical API formats
    if fulltime is None:
        fulltime = next(
            (
                r for r in match_results or []
                if r.get("resultTypeID") == 2
            ),
            None
        )

    if fulltime is None:
        fulltime = next(
            (
                r for r in match_results or []
                if r.get("resultTypeID") == 0
            ),
            None
        )

    if halftime is None:
        halftime = next(
            (
                r for r in match_results or []
                if r.get("resultTypeID") == 1
            ),
            None
        )

    return halftime or {}, fulltime or {}


def transform_match(match, league, season):

    # Extract halftime and fulltime results by resultTypeID
    halftime, fulltime = identify_results(
    match.get("matchResults", [])
)

    team1 = match.get("team1") or {}
    team2 = match.get("team2") or {}
    location = match.get("location") or {}
    group = match.get("group") or {}

    home_id = safe_int(team1.get("teamId"))
    away_id = safe_int(team2.get("teamId"))

    if home_id is None or away_id is None:
        raise ValueError(
            f"Missing team ID for match {match.get('matchID')}"
        )

    match_id = safe_int(match.get("matchID"))

    if match_id is None:
        raise ValueError("Missing match ID")

    matchday = safe_int(group.get("groupOrderID"))

    if matchday is None or not 1 <= matchday <= 34:
        raise ValueError(
            f"Invalid matchday for match {match_id}: {matchday}"
        )

    # Team records
    teams = [
        {
            "team_id": home_id,
            "team_name": team1.get("teamName") or "Unknown",
            "short_name": team1.get("shortName"),
            "icon_url": team1.get("teamIconUrl")
        },
        {
            "team_id": away_id,
            "team_name": team2.get("teamName") or "Unknown",
            "short_name": team2.get("shortName"),
            "icon_url": team2.get("teamIconUrl")
        }
    ]

    # Venue record
    venue_id = safe_int(location.get("locationID"))

    venue = None

    if venue_id is not None:
        venue = {
            "venue_id": venue_id,
            "city": location.get("locationCity"),
            "stadium": location.get("locationStadium")
        }

    # Match record
    match_record = {
        "match_id": match_id,
        "league_shortcut": league,
        "season_start_year": season,
        "matchday": matchday,
        "kickoff_utc": parse_datetime(match),
        "home_team_id": home_id,
        "away_team_id": away_id,

        "home_goals_ht": safe_int(
            halftime.get("pointsTeam1")
        ),
        "away_goals_ht": safe_int(
            halftime.get("pointsTeam2")
        ),

        "home_goals_ft": safe_int(
            fulltime.get("pointsTeam1")
        ),
        "away_goals_ft": safe_int(
            fulltime.get("pointsTeam2")
        ),

        "is_finished": bool(
            match.get("matchIsFinished")
        ),

        "attendance": safe_int(
            match.get("numberOfViewers")
        ),

        "venue_id": venue_id,

        "last_update_utc": (
            datetime.fromisoformat(
                match["lastUpdateDateTime"].replace(
                    "Z", "+00:00"
                )
            )
            if match.get("lastUpdateDateTime")
            else None
        )
    }

    # Goal records
    goals = []

    for goal in match.get("goals") or []:

        goal_id = safe_int(goal.get("goalID"))

        if goal_id is None:
            continue

        score_home = safe_int(goal.get("scoreTeam1"))
        score_away = safe_int(goal.get("scoreTeam2"))

        if score_home is None or score_away is None:
            continue

        goals.append({
            "goal_id": goal_id,
            "match_id": match_id,
            "minute": parse_minute(
                goal.get("matchMinute")
            ),
            "scorer_id": safe_int(
                goal.get("goalGetterID")
            ),
            "scorer_name": goal.get("goalGetterName"),
            "score_home_after": score_home,
            "score_away_after": score_away,
            "is_penalty": bool(goal.get("isPenalty")),
            "is_own_goal": bool(goal.get("isOwnGoal")),
            "is_overtime": bool(goal.get("isOvertime"))
        })

    return teams, venue, match_record, goals


def load_raw_datasets():

    all_teams = {}
    all_venues = {}
    all_matches = {}
    all_goals = {}

    errors = []

    for league in ["bl1", "bl2"]:

        for season in range(2010, 2026):

            filepath = RAW_DIR / f"{league}_{season}.json"

            if not filepath.exists():
                errors.append(f"Missing file: {filepath}")
                continue

            with open(filepath, encoding="utf-8") as file:
                matches = json.load(file)

            for match in matches:

                try:
                    teams, venue, match_record, goals = (
                        transform_match(match, league, season)
                    )

                    for team in teams:
                        all_teams[team["team_id"]] = team

                    if venue:
                        all_venues[venue["venue_id"]] = venue

                    all_matches[match_record["match_id"]] = (
                        match_record
                    )

                    for goal in goals:
                        all_goals[goal["goal_id"]] = goal

                except (ValueError, TypeError, KeyError) as error:
                    errors.append(
                        f"{league} {season}, "
                        f"match {match.get('matchID')}: {error}"
                    )

    print("\nTRANSFORMATION SUMMARY")
    print("Teams:", len(all_teams))
    print("Venues:", len(all_venues))
    print("Matches:", len(all_matches))
    print("Goals:", len(all_goals))
    print("Errors:", len(errors))

    for error in errors[:20]:
        print("WARNING:", error)

    return {
        "teams": list(all_teams.values()),
        "venues": list(all_venues.values()),
        "matches": list(all_matches.values()),
        "goals": list(all_goals.values()),
        "errors": errors
    }


if __name__ == "__main__":
    data = load_raw_datasets()
