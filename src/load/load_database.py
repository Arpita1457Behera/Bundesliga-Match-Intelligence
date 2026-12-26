
from sqlalchemy import text

from src.load.db_connection import engine
from src.transform.clean_data import load_raw_datasets


def execute_batch(connection, query, records, batch_size=1000):
    """Insert records in batches."""

    if not records:
        return 0

    total = 0

    for start in range(0, len(records), batch_size):
        batch = records[start:start + batch_size]
        connection.execute(text(query), batch)
        total += len(batch)

    return total


def load_database():

    print("Starting Bundesliga database loading...")

    data = load_raw_datasets()

    # Stop if any source records could not be transformed.
    if data["errors"]:
        raise RuntimeError(
            f"Transformation has {len(data['errors'])} errors. "
            "Review the warnings before loading."
        )

    leagues = [
        {
            "league_shortcut": "bl1",
            "league_name": "1. Fußball-Bundesliga",
            "tier": 1
        },
        {
            "league_shortcut": "bl2",
            "league_name": "2. Fußball-Bundesliga",
            "tier": 2
        }
    ]

    queries = {
        "league": """
            INSERT INTO dim_league
            (league_shortcut, league_name, tier)
            VALUES
            (:league_shortcut, :league_name, :tier)
            ON CONFLICT (league_shortcut)
            DO UPDATE SET
                league_name = EXCLUDED.league_name,
                tier = EXCLUDED.tier
        """,

        "team": """
            INSERT INTO dim_team
            (team_id, team_name, short_name, icon_url)
            VALUES
            (:team_id, :team_name, :short_name, :icon_url)
            ON CONFLICT (team_id)
            DO UPDATE SET
                team_name = EXCLUDED.team_name,
                short_name = EXCLUDED.short_name,
                icon_url = EXCLUDED.icon_url
        """,

        "venue": """
            INSERT INTO dim_venue
            (venue_id, city, stadium)
            VALUES
            (:venue_id, :city, :stadium)
            ON CONFLICT (venue_id)
            DO UPDATE SET
                city = EXCLUDED.city,
                stadium = EXCLUDED.stadium
        """,

        "match": """
            INSERT INTO fact_match (
                match_id,
                league_shortcut,
                season_start_year,
                matchday,
                kickoff_utc,
                home_team_id,
                away_team_id,
                home_goals_ht,
                away_goals_ht,
                home_goals_ft,
                away_goals_ft,
                is_finished,
                attendance,
                venue_id,
                last_update_utc
            )
            VALUES (
                :match_id,
                :league_shortcut,
                :season_start_year,
                :matchday,
                :kickoff_utc,
                :home_team_id,
                :away_team_id,
                :home_goals_ht,
                :away_goals_ht,
                :home_goals_ft,
                :away_goals_ft,
                :is_finished,
                :attendance,
                :venue_id,
                :last_update_utc
            )
            ON CONFLICT (match_id)
            DO UPDATE SET
                home_goals_ht = EXCLUDED.home_goals_ht,
                away_goals_ht = EXCLUDED.away_goals_ht,
                home_goals_ft = EXCLUDED.home_goals_ft,
                away_goals_ft = EXCLUDED.away_goals_ft,
                is_finished = EXCLUDED.is_finished,
                attendance = EXCLUDED.attendance,
                venue_id = EXCLUDED.venue_id,
                last_update_utc = EXCLUDED.last_update_utc
        """,

        "goal": """
            INSERT INTO fact_goal (
                goal_id,
                match_id,
                minute,
                scorer_id,
                scorer_name,
                score_home_after,
                score_away_after,
                is_penalty,
                is_own_goal,
                is_overtime
            )
            VALUES (
                :goal_id,
                :match_id,
                :minute,
                :scorer_id,
                :scorer_name,
                :score_home_after,
                :score_away_after,
                :is_penalty,
                :is_own_goal,
                :is_overtime
            )
            ON CONFLICT (goal_id)
            DO UPDATE SET
                match_id = EXCLUDED.match_id,
                minute = EXCLUDED.minute,
                scorer_id = EXCLUDED.scorer_id,
                scorer_name = EXCLUDED.scorer_name,
                score_home_after = EXCLUDED.score_home_after,
                score_away_after = EXCLUDED.score_away_after,
                is_penalty = EXCLUDED.is_penalty,
                is_own_goal = EXCLUDED.is_own_goal,
                is_overtime = EXCLUDED.is_overtime
        """
    }

    # All operations are inside one transaction.
    # Any database error rolls back the complete load.

    with engine.begin() as connection:

        print("\nLoading leagues...")
        execute_batch(
            connection, queries["league"], leagues
        )

        print("Loading teams...")
        execute_batch(
            connection, queries["team"], data["teams"]
        )

        print("Loading venues...")
        execute_batch(
            connection, queries["venue"], data["venues"]
        )

        print("Loading matches...")
        execute_batch(
            connection, queries["match"], data["matches"]
        )

        print("Loading goals...")
        execute_batch(
            connection, queries["goal"], data["goals"]
        )

    print("\nDATABASE LOADING COMPLETED!")


if __name__ == "__main__":
    load_database()
