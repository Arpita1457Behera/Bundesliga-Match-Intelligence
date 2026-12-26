
import math
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from itertools import groupby

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")

engine = create_engine(DATABASE_URL)


# ==========================================
# ELO MODEL CONFIGURATION
# ==========================================

INITIAL_RATING = 1500

TRAIN_START = 2010
TRAIN_END = 2018

TEST_START = 2019
TEST_END = 2025


# ==========================================
# EXPECTED SCORE
# ==========================================

def expected_score(home_rating, away_rating, home_advantage):

    rating_difference = (
        home_rating + home_advantage - away_rating
    )

    return 1 / (
        1 + 10 ** (-rating_difference / 400)
    )


# ==========================================
# GOAL DIFFERENCE MULTIPLIER
# ==========================================

def goal_difference_multiplier(
    goal_difference,
    rating_difference
):

    if goal_difference == 0:
        return 1.0

    return (
        math.log(goal_difference + 1)
        * (2.2 / (
            2.2 + 0.001 * abs(rating_difference)
        ))
    )


# ==========================================
# ELO RATING UPDATE
# ==========================================

def update_ratings(
    home_rating,
    away_rating,
    home_goals,
    away_goals,
    k_factor,
    home_advantage
):

    expected_home = expected_score(
        home_rating,
        away_rating,
        home_advantage
    )

    if home_goals > away_goals:
        actual_home = 1.0

    elif home_goals == away_goals:
        actual_home = 0.5

    else:
        actual_home = 0.0

    rating_difference = (
        home_rating + home_advantage - away_rating
    )

    goal_difference = abs(home_goals - away_goals)

    multiplier = goal_difference_multiplier(
        goal_difference,
        rating_difference
    )

    change = (
        k_factor
        * multiplier
        * (actual_home - expected_home)
    )

    new_home_rating = home_rating + change
    new_away_rating = away_rating - change

    return new_home_rating, new_away_rating



# ==========================================
# SIMULTANEOUS MATCH BATCH PROCESSING
# ==========================================

def iter_match_batches(matches):
    """
    Group matches with identical kickoff timestamps.
    """
    for kickoff, group in groupby(
        matches,
        key=lambda match: match["kickoff_utc"]
    ):
        yield list(group)


def calculate_batch_updates(ratings, batch, k_factor, home_advantage):
    """
    Calculate all rating changes using the ratings
    available before the batch begins.
    """

    updates = []

    for match in batch:

        home_id = match["home_team_id"]
        away_id = match["away_team_id"]

        home_before = ratings.get(home_id, INITIAL_RATING)
        away_before = ratings.get(away_id, INITIAL_RATING)

        expected_home = expected_score(
            home_before,
            away_before,
            home_advantage
        )

        home_after, away_after = update_ratings(
            home_before,
            away_before,
            match["home_goals_ft"],
            match["away_goals_ft"],
            k_factor,
            home_advantage
        )

        updates.append({
            "match": match,
            "home_id": home_id,
            "away_id": away_id,
            "home_before": home_before,
            "away_before": away_before,
            "home_after": home_after,
            "away_after": away_after,
            "expected_home": expected_home,
        })

    return updates


def apply_batch_updates(ratings, updates):
    """
    Apply all calculated changes after every match
    in the batch has been processed.
    """

    for update in updates:

        ratings[update["home_id"]] = update["home_after"]
        ratings[update["away_id"]] = update["away_after"]


# ==========================================
# LOAD MATCH DATA
# ==========================================

def load_matches():

    query = """
        SELECT
            match_id,
            league_shortcut,
            season_start_year,
            kickoff_utc,
            home_team_id,
            away_team_id,
            home_goals_ft,
            away_goals_ft
        FROM fact_match
        WHERE home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        ORDER BY kickoff_utc, match_id
    """

    with engine.connect() as conn:

        matches = conn.execute(
            text(query)
        ).mappings().all()

    return [dict(match) for match in matches]


# ==========================================
# FIT ELO PARAMETERS ON TRAINING DATA
# ==========================================


def fit_parameters(matches):

    # Chronological training and validation
    warmup_matches = [
        m for m in matches
        if 2010 <= m["season_start_year"] <= 2016
    ]

    validation_matches = [
        m for m in matches
        if 2017 <= m["season_start_year"] <= 2018
    ]

    if not warmup_matches or not validation_matches:
        raise ValueError(
            "Training or validation matches are missing!"
        )

    # Wider parameter search
    k_values = range(2, 25, 2)
    home_advantages = range(30, 81, 5) 

    best_loss = float("inf")
    best_k = None
    best_home_advantage = None

    total_combinations = (
        len(k_values) * len(home_advantages)
    )

    print("\nELO HYPERPARAMETER OPTIMIZATION")
    print("--------------------------------")
    print("Warmup matches:", len(warmup_matches))
    print("Validation matches:", len(validation_matches))
    print("Parameter combinations:", total_combinations)

    for k in k_values:

        for home_advantage in home_advantages:

            ratings = {}
            
            # Stage 1: Build historical ratings in batches

            for batch in iter_match_batches(warmup_matches):

                updates = calculate_batch_updates(
                    ratings,
                    batch,
                    k,
                    home_advantage
                )

                apply_batch_updates(ratings, updates)


            
            # Stage 2: Validate chronologically in batches

            total_loss = 0.0

            for batch in iter_match_batches(validation_matches):

                updates = calculate_batch_updates(
                    ratings,
                    batch,
                    k,
                    home_advantage
                )

                # Evaluate every match before applying any update
                for update in updates:

                    match = update["match"]

                    home_goals = match["home_goals_ft"]
                    away_goals = match["away_goals_ft"]

                    actual = (
                        1.0 if home_goals > away_goals
                        else 0.5 if home_goals == away_goals
                        else 0.0
                    )

                    total_loss += (
                        update["expected_home"] - actual
                    ) ** 2

                # Update ratings only after the complete batch
                apply_batch_updates(ratings, updates)


            validation_loss = (
                total_loss / len(validation_matches)
            )

            if validation_loss < best_loss:

                best_loss = validation_loss
                best_k = k
                best_home_advantage = home_advantage

    print("\nBEST ELO CONFIGURATION")
    print("----------------------")
    print("K Factor:", best_k)
    print("Home Advantage:", best_home_advantage)
    print("Validation Brier-style loss:", round(best_loss, 6))

    return best_k, best_home_advantage

# ==========================================
# BUILD HISTORICAL ELO RATINGS
# ==========================================


def build_elo_ratings(matches, k_factor, home_advantage):

    ratings = {}
    elo_records = []

    for batch in iter_match_batches(matches):

        updates = calculate_batch_updates(
            ratings,
            batch,
            k_factor,
            home_advantage
        )

        # Save pre-match and post-match ratings
        for update in updates:

            match_id = update["match"]["match_id"]

            elo_records.append({
                "team_id": update["home_id"],
                "match_id": match_id,
                "rating_before": round(update["home_before"], 2),
                "rating_after": round(update["home_after"], 2),
                "k_factor": k_factor
            })

            elo_records.append({
                "team_id": update["away_id"],
                "match_id": match_id,
                "rating_before": round(update["away_before"], 2),
                "rating_after": round(update["away_after"], 2),
                "k_factor": k_factor
            })

        # Apply updates after all matches in this batch
        apply_batch_updates(ratings, updates)

    return elo_records



# ==========================================
# SAVE ELO RATINGS TO POSTGRESQL
# ==========================================

def save_elo_ratings(records):

    insert_query = text("""
        INSERT INTO elo_rating (
            team_id,
            match_id,
            rating_before,
            rating_after,
            k_factor
        )
        VALUES (
            :team_id,
            :match_id,
            :rating_before,
            :rating_after,
            :k_factor
        )
    """)

    with engine.begin() as conn:

        conn.execute(text("DELETE FROM elo_rating"))

        batch_size = 5000

        for start in range(0, len(records), batch_size):

            batch = records[start:start + batch_size]

            conn.execute(insert_query, batch)

    print("\nELO RATINGS SAVED SUCCESSFULLY!")


# ==========================================
# MAIN EXECUTION
# ==========================================

def run_elo():

    print("\n================================")
    print(" BUNDESLIGA ELO RATING ENGINE")
    print("================================")

    matches = load_matches()

    print("Total finished matches:", len(matches))

    training_count = sum(
        TRAIN_START <= m["season_start_year"] <= TRAIN_END
        for m in matches
    )

    testing_count = sum(
        TEST_START <= m["season_start_year"] <= TEST_END
        for m in matches
    )

    print("Training matches:", training_count)
    print("Testing matches:", testing_count)

    # Fit parameters using training data only
    best_k, best_home_advantage = fit_parameters(matches)

    # Build chronological ratings
    records = build_elo_ratings(
        matches,
        best_k,
        best_home_advantage
    )

    # Save results
    save_elo_ratings(records)

    print("\nTotal Elo records:", len(records))
    print("Elo modelling completed successfully!")


if __name__ == "__main__":
    run_elo()
