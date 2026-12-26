
import json
from pathlib import Path

import numpy as np

import streamlit as st
from db import run_query


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

MODEL_PATH = PROCESSED_DIR / "bundesliga_probability_model.npz"
METRICS_PATH = PROCESSED_DIR / "model_metrics.json"

OUTCOME_NAMES = ["Home Win", "Draw", "Away Win"]


@st.cache_resource
def load_saved_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    if not METRICS_PATH.exists():
        raise FileNotFoundError(f"Metrics not found: {METRICS_PATH}")

    model = np.load(MODEL_PATH, allow_pickle=False)

    required_keys = [
        "weights",
        "bias",
        "feature_mean",
        "feature_std",
        "classes",
        "draw_decision_bias",
    ]

    missing = [key for key in required_keys if key not in model.files]

    if missing:
        raise ValueError(f"Missing model parameters: {missing}")

    weights = model["weights"]
    bias = model["bias"]
    feature_mean = model["feature_mean"]
    feature_std = model["feature_std"]
    classes = model["classes"].astype(int)
    draw_bias = float(model["draw_decision_bias"])

    if weights.shape != (14, 3):
        raise ValueError(f"Unexpected model weight shape: {weights.shape}")

    if not np.array_equal(classes, np.array([0, 1, 2])):
        raise ValueError(f"Unexpected model classes: {classes}")

    with open(METRICS_PATH, "r", encoding="utf-8") as file:
        metrics = json.load(file)

    return {
        "weights": weights,
        "bias": bias,
        "feature_mean": feature_mean,
        "feature_std": feature_std,
        "draw_bias": draw_bias,
        "metrics": metrics,
    }


def get_latest_elo(team_id):

    data = run_query("""
        SELECT er.rating_after
        FROM elo_rating er
        JOIN fact_match m
            ON er.match_id = m.match_id
        WHERE er.team_id = :team_id
        ORDER BY m.kickoff_utc DESC, m.match_id DESC
        LIMIT 1
    """, {"team_id": team_id})

    if data.empty:
        return 1500.0

    return float(data.iloc[0]["rating_after"])


def get_recent_form(team_id):

    data = run_query("""
        SELECT
            kickoff_utc,
            match_id,

            CASE
                WHEN home_team_id = :team_id
                    THEN home_goals_ft
                ELSE away_goals_ft
            END AS goals_for,

            CASE
                WHEN home_team_id = :team_id
                    THEN away_goals_ft
                ELSE home_goals_ft
            END AS goals_against,

            CASE
                WHEN home_team_id = :team_id
                     AND home_goals_ft > away_goals_ft THEN 3
                WHEN home_team_id = :team_id
                     AND home_goals_ft = away_goals_ft THEN 1
                WHEN away_team_id = :team_id
                     AND away_goals_ft > home_goals_ft THEN 3
                WHEN away_team_id = :team_id
                     AND away_goals_ft = home_goals_ft THEN 1
                ELSE 0
            END AS points

        FROM fact_match

        WHERE
            (home_team_id = :team_id OR away_team_id = :team_id)
            AND is_finished = TRUE
            AND home_goals_ft IS NOT NULL
            AND away_goals_ft IS NOT NULL

        ORDER BY kickoff_utc DESC, match_id DESC
        LIMIT 5
    """, {"team_id": team_id})

    return data


def recent_average(data, column, default):

    if data.empty:
        return float(default)

    return float(data[column].mean())


def build_features(home_team_id, away_team_id, league_code):

    home_elo = get_latest_elo(home_team_id)
    away_elo = get_latest_elo(away_team_id)

    home_history = get_recent_form(home_team_id)
    away_history = get_recent_form(away_team_id)

    elo_difference = home_elo + 50 - away_elo

    features = [
        home_elo / 400.0,
        away_elo / 400.0,
        elo_difference / 400.0,
        abs(elo_difference) / 400.0,
        (elo_difference / 400.0) ** 2,
        1.0 if str(league_code).lower() == "bl2" else 0.0,

        recent_average(home_history, "points", 1.35) / 3.0,
        recent_average(away_history, "points", 1.35) / 3.0,

        recent_average(home_history, "goals_for", 1.40) / 3.0,
        recent_average(away_history, "goals_for", 1.40) / 3.0,

        recent_average(home_history, "goals_against", 1.40) / 3.0,
        recent_average(away_history, "goals_against", 1.40) / 3.0,

        len(home_history) / 5.0,
        len(away_history) / 5.0,
    ]

    return np.asarray(features, dtype=float), home_elo, away_elo


def predict_match(home_team_id, away_team_id, league_code):

    if home_team_id == away_team_id:
        raise ValueError("Home and away teams must be different.")

    model = load_saved_model()

    features, home_elo, away_elo = build_features(
        home_team_id,
        away_team_id,
        league_code
    )

    scaled_features = (
        features - model["feature_mean"]
    ) / model["feature_std"]

    logits = (
        scaled_features @ model["weights"]
        + model["bias"]
    )

    # Original probabilities are kept unchanged.
    stable_logits = logits - np.max(logits)
    exp_values = np.exp(stable_logits)
    probabilities = exp_values / exp_values.sum()

    # Draw bias changes the predicted class only.
    decision_logits = logits.copy()
    decision_logits[1] += model["draw_bias"]

    predicted_index = int(np.argmax(decision_logits))

    return {
        "home_elo": home_elo,
        "away_elo": away_elo,
        "probabilities": probabilities,
        "predicted_outcome": OUTCOME_NAMES[predicted_index],
        "draw_bias": model["draw_bias"],
        "home_history_count": min(
            len(get_recent_form(home_team_id)), 5
        ),
        "away_history_count": min(
            len(get_recent_form(away_team_id)), 5
        ),
    }
