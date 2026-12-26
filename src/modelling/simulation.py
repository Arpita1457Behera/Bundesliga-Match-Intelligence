
import os

import numpy as np
import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

engine = create_engine(DATABASE_URL)

N_SIMULATIONS = 10_000
INITIAL_RATING = 1500.0
HOME_ADVANTAGE = 50.0

MODEL_TRAIN_START = 2010
MODEL_TRAIN_END = 2018

RANDOM_SEED = 42


# ============================================================
# LOAD HISTORICAL MATCHES AND PRE-MATCH ELO
# ============================================================

def load_model_training_data():

    query = """
        SELECT
            m.match_id,
            m.season_start_year,
            m.home_goals_ft,
            m.away_goals_ft,
            eh.rating_before AS home_elo,
            ea.rating_before AS away_elo
        FROM fact_match m
        JOIN elo_rating eh
            ON m.match_id = eh.match_id
           AND m.home_team_id = eh.team_id
        JOIN elo_rating ea
            ON m.match_id = ea.match_id
           AND m.away_team_id = ea.team_id
        WHERE m.is_finished = TRUE
          AND m.home_goals_ft IS NOT NULL
          AND m.away_goals_ft IS NOT NULL
          AND m.season_start_year BETWEEN
              :start_year AND :end_year
        ORDER BY m.kickoff_utc, m.match_id
    """

    with engine.connect() as conn:
        data = pd.read_sql(
            text(query),
            conn,
            params={
                "start_year": MODEL_TRAIN_START,
                "end_year": MODEL_TRAIN_END,
            },
        )

    if data.empty:
        raise ValueError("No training matches found.")

    return data


# ============================================================
# FIT POISSON GOAL MODEL
# ============================================================

def fit_poisson_regression(X, y):

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)

    beta = np.zeros(X.shape[1], dtype=float)
    beta[0] = np.log(max(y.mean(), 0.1))

    for _ in range(100):

        eta = np.clip(X @ beta, -5, 5)
        mu = np.exp(eta)

        weights = np.maximum(mu, 1e-8)

        z = eta + (y - mu) / weights

        lhs = X.T @ (weights[:, None] * X)
        rhs = X.T @ (weights * z)

        new_beta = np.linalg.solve(
            lhs + np.eye(X.shape[1]) * 1e-8,
            rhs,
        )

        if np.max(np.abs(new_beta - beta)) < 1e-8:
            beta = new_beta
            break

        beta = new_beta

    return beta


def fit_goal_model():

    data = load_model_training_data()

    elo_difference = (
        data["home_elo"].to_numpy(dtype=float)
        + HOME_ADVANTAGE
        - data["away_elo"].to_numpy(dtype=float)
    ) / 400.0

    X = np.column_stack([
        np.ones(len(data)),
        elo_difference,
    ])

    home_beta = fit_poisson_regression(
        X,
        data["home_goals_ft"].to_numpy(),
    )

    away_beta = fit_poisson_regression(
        X,
        data["away_goals_ft"].to_numpy(),
    )

    return home_beta, away_beta


# ============================================================
# LOAD SELECTED HISTORICAL SEASON
# ============================================================

def load_season_data(league, season, matchday):

    query = """
        SELECT
            m.match_id,
            m.league_shortcut,
            m.season_start_year,
            m.matchday,
            m.kickoff_utc,
            m.home_team_id,
            m.away_team_id,
            m.home_goals_ft,
            m.away_goals_ft,
            m.is_finished,
            eh.rating_before AS home_elo,
            ea.rating_before AS away_elo,
            eh.rating_after AS home_elo_after,
            ea.rating_after AS away_elo_after
        FROM fact_match m
        LEFT JOIN elo_rating eh
            ON m.match_id = eh.match_id
           AND m.home_team_id = eh.team_id
        LEFT JOIN elo_rating ea
            ON m.match_id = ea.match_id
           AND m.away_team_id = ea.team_id
        WHERE m.league_shortcut = :league
          AND m.season_start_year = :season
        ORDER BY m.matchday, m.kickoff_utc, m.match_id
    """

    with engine.connect() as conn:
        data = pd.read_sql(
            text(query),
            conn,
            params={
                "league": league,
                "season": season,
            },
        )

    if data.empty:
        raise ValueError("No matches found for this season.")

    if not 1 <= matchday <= 33:
        raise ValueError("Matchday must be between 1 and 33.")

    played = data[
        (data["matchday"] <= matchday)
        & (data["is_finished"])
    ].copy()

    remaining = data[
        data["matchday"] > matchday
    ].copy()

    if played.empty:
        raise ValueError("No completed matches before this checkpoint.")

    if remaining.empty:
        raise ValueError("No remaining fixtures after this checkpoint.")

    if not remaining["is_finished"].all():
        raise ValueError(
            "This version supports completed historical seasons only."
        )

    return data, played, remaining


# ============================================================
# BUILD STANDINGS AT CHECKPOINT
# ============================================================

def calculate_standings(played):

    teams = sorted(set(
        played["home_team_id"].tolist()
        + played["away_team_id"].tolist()
    ))

    table = {
        team: {
            "played": 0,
            "points": 0,
            "goals_for": 0,
            "goals_against": 0,
        }
        for team in teams
    }

    for match in played.itertuples():

        home = int(match.home_team_id)
        away = int(match.away_team_id)

        hg = int(match.home_goals_ft)
        ag = int(match.away_goals_ft)

        table[home]["played"] += 1
        table[away]["played"] += 1

        table[home]["goals_for"] += hg
        table[home]["goals_against"] += ag

        table[away]["goals_for"] += ag
        table[away]["goals_against"] += hg

        if hg > ag:
            table[home]["points"] += 3
        elif hg < ag:
            table[away]["points"] += 3
        else:
            table[home]["points"] += 1
            table[away]["points"] += 1

    return table


# ============================================================
# GET ELO RATINGS AS OF CHECKPOINT
# ============================================================


def get_checkpoint_ratings(data, matchday):

    checkpoint = data[
        (data["matchday"] <= matchday)
        & (data["is_finished"])
    ].copy()

    home_ratings = checkpoint[
        ["home_team_id", "matchday", "kickoff_utc", "home_elo_after"]
    ].rename(columns={
        "home_team_id": "team_id",
        "home_elo_after": "rating",
    })

    away_ratings = checkpoint[
        ["away_team_id", "matchday", "kickoff_utc", "away_elo_after"]
    ].rename(columns={
        "away_team_id": "team_id",
        "away_elo_after": "rating",
    })

    snapshots = pd.concat(
        [home_ratings, away_ratings],
        ignore_index=True,
    )

    snapshots = snapshots.sort_values(
        ["matchday", "kickoff_utc"]
    )

    latest = (
        snapshots.groupby("team_id")
        .tail(1)
        .set_index("team_id")["rating"]
        .to_dict()
    )

    return latest



# ============================================================
# SIMULATE REMAINING FIXTURES
# ============================================================

def run_monte_carlo(
    league,
    season,
    matchday,
    n_sims=N_SIMULATIONS,
    seed=RANDOM_SEED,
):

    if n_sims <= 0:
        raise ValueError("Number of simulations must be positive.")

    data, played, remaining = load_season_data(
        league,
        season,
        matchday,
    )

    standings = calculate_standings(played)

    teams = sorted(standings.keys())
    team_index = {
        team: index for index, team in enumerate(teams)
    }

    ratings = get_checkpoint_ratings(data, matchday)

    missing_ratings = [
        team for team in teams if team not in ratings
    ]

    if missing_ratings:
        raise ValueError(
            f"Missing checkpoint ELO ratings: {missing_ratings}"
        )

    home_beta, away_beta = fit_goal_model()

    home_ids = remaining["home_team_id"].to_numpy(dtype=int)
    away_ids = remaining["away_team_id"].to_numpy(dtype=int)

    home_indices = np.array(
        [team_index[t] for t in home_ids]
    )

    away_indices = np.array(
        [team_index[t] for t in away_ids]
    )

    differences = np.array([
        (
            ratings[h]
            + HOME_ADVANTAGE
            - ratings[a]
        ) / 400.0
        for h, a in zip(home_ids, away_ids)
    ])

    X_future = np.column_stack([
        np.ones(len(remaining)),
        differences,
    ])

    home_lambdas = np.clip(
        np.exp(X_future @ home_beta),
        0.05,
        5.0,
    )

    away_lambdas = np.clip(
        np.exp(X_future @ away_beta),
        0.05,
        5.0,
    )

    base_points = np.array([
        standings[t]["points"] for t in teams
    ])

    rng = np.random.default_rng(seed)

    final_points = np.tile(
        base_points,
        (n_sims, 1),
    )

    for start in range(0, len(remaining), 100):

        end = min(start + 100, len(remaining))

        hg = rng.poisson(
            home_lambdas[start:end],
            size=(n_sims, end - start),
        )

        ag = rng.poisson(
            away_lambdas[start:end],
            size=(n_sims, end - start),
        )

        home_pts = (
            (hg > ag) * 3
            + (hg == ag) * 1
        )

        away_pts = (
            (ag > hg) * 3
            + (hg == ag) * 1
        )

        for j in range(end - start):

            final_points[:, home_indices[start + j]] += (
                home_pts[:, j]
            )

            final_points[:, away_indices[start + j]] += (
                away_pts[:, j]
            )

    order = np.argsort(
        -final_points,
        axis=1,
        kind="stable",
    )

    title_counts = np.zeros(len(teams))
    top4_counts = np.zeros(len(teams))
    relegation_counts = np.zeros(len(teams))

    for position in range(len(teams)):

        team_positions = order[:, position]

        if position == 0:
            np.add.at(title_counts, team_positions, 1)

        if position < 4:
            np.add.at(top4_counts, team_positions, 1)

        if position >= len(teams) - 3:
            np.add.at(
                relegation_counts,
                team_positions,
                1,
            )

    results = pd.DataFrame({
        "team_id": teams,
        "expected_points": final_points.mean(axis=0),
        "p_title": title_counts / n_sims,
        "p_top4": top4_counts / n_sims,
        "p_relegation": relegation_counts / n_sims,
    })

    results["expected_points"] = results[
        "expected_points"
    ].round(1)

    for column in [
        "p_title",
        "p_top4",
        "p_relegation",
    ]:
        results[column] = results[column].round(4)

    results["league_shortcut"] = league
    results["season_start_year"] = season
    results["as_of_matchday"] = matchday
    results["n_sims"] = n_sims

    return results


# ============================================================
# SAVE RESULTS TO POSTGRESQL
# ============================================================

def save_simulation_results(results):

    query = text("""
        INSERT INTO sim_results (
            league_shortcut,
            season_start_year,
            as_of_matchday,
            team_id,
            expected_points,
            p_title,
            p_top4,
            p_relegation,
            n_sims
        )
        VALUES (
            :league_shortcut,
            :season_start_year,
            :as_of_matchday,
            :team_id,
            :expected_points,
            :p_title,
            :p_top4,
            :p_relegation,
            :n_sims
        )
        ON CONFLICT (
            league_shortcut,
            season_start_year,
            as_of_matchday,
            team_id
        )
        DO UPDATE SET
            expected_points = EXCLUDED.expected_points,
            p_title = EXCLUDED.p_title,
            p_top4 = EXCLUDED.p_top4,
            p_relegation = EXCLUDED.p_relegation,
            n_sims = EXCLUDED.n_sims,
            run_at = NOW()
    """)

    records = results.to_dict(orient="records")

    with engine.begin() as conn:
        conn.execute(query, records)


# ============================================================
# RUN SIMULATION
# ============================================================

def run_simulation(
    league,
    season,
    matchday,
    n_sims=N_SIMULATIONS,
):

    results = run_monte_carlo(
        league=league,
        season=season,
        matchday=matchday,
        n_sims=n_sims,
    )

    save_simulation_results(results)

    return results


if __name__ == "__main__":

    output = run_simulation(
        league="bl1",
        season=2025,
        matchday=20,
        n_sims=N_SIMULATIONS,
    )

    print("\nSIMULATION COMPLETED")
    print(output.sort_values(
        "expected_points",
        ascending=False,
    ).to_string(index=False))
