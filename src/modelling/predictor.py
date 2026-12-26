import os
import json
from pathlib import Path
from collections import defaultdict, deque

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

HOME_ADVANTAGE = 50

TRAIN_START = 2010
TRAIN_END = 2016
VALIDATION_START = 2017
VALIDATION_END = 2018
TEST_START = 2019
TEST_END = 2025

RECENT_MATCHES = 5
DEFAULT_POINTS = 1.35
DEFAULT_GOALS_FOR = 1.40
DEFAULT_GOALS_AGAINST = 1.40

OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTCOME_NAMES = ["Home Win", "Draw", "Away Win"]
PROBABILITY_COLUMNS = [
    "home_win_probability",
    "draw_probability",
    "away_win_probability",
]


# ============================================================
# LOAD DATA
# ============================================================

def load_prediction_data():
    query = """
        SELECT
            m.match_id,
            m.league_shortcut,
            m.season_start_year,
            m.kickoff_utc,
            m.home_team_id,
            m.away_team_id,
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
        ORDER BY m.kickoff_utc, m.match_id
    """

    with engine.connect() as conn:
        result = conn.execute(text(query))
        data = pd.DataFrame(result.fetchall(), columns=result.keys())

    if data.empty:
        raise ValueError("No finished matches with both pre-match ELO ratings were found.")

    required = [
        "match_id", "league_shortcut", "season_start_year", "kickoff_utc",
        "home_team_id", "away_team_id", "home_goals_ft", "away_goals_ft",
        "home_elo", "away_elo",
    ]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f"Missing required database columns: {missing}")

    numeric_columns = [
        "season_start_year", "home_goals_ft", "away_goals_ft",
        "home_elo", "away_elo",
    ]
    for column in numeric_columns:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=required).copy()
    data = data.sort_values(["kickoff_utc", "match_id"]).reset_index(drop=True)

    if data["match_id"].duplicated().any():
        raise ValueError("Duplicate match_id values found after joining ELO ratings.")

    if (data["home_team_id"] == data["away_team_id"]).any():
        raise ValueError("A match contains the same home and away team.")

    return data


# ============================================================
# OUTCOME LABELS
# 0 = Home Win, 1 = Draw, 2 = Away Win
# ============================================================

def get_actual_outcome(home_goals, away_goals):
    if home_goals > away_goals:
        return 0
    if home_goals == away_goals:
        return 1
    return 2


def get_outcomes(data):
    return np.array(
        [
            get_actual_outcome(home, away)
            for home, away in zip(data["home_goals_ft"], data["away_goals_ft"])
        ],
        dtype=int,
    )


# ============================================================
# LEAKAGE-SAFE HISTORICAL FEATURES
# Every feature for a match uses only matches played BEFORE it.
# ============================================================

def prepare_features(data):
    data = data.sort_values(["kickoff_utc", "match_id"]).reset_index(drop=True)

    # Each team's history stores (points, goals_for, goals_against).
    histories = defaultdict(lambda: deque(maxlen=RECENT_MATCHES))
    feature_rows = []

    def recent_average(history, position, default):
        if not history:
            return default
        return float(np.mean([item[position] for item in history]))

    # Process identical kickoff timestamps as a batch. This prevents a match
    # result from another simultaneous match leaking into its features.
    for _, kickoff_group in data.groupby("kickoff_utc", sort=True):
        group_matches = list(kickoff_group.itertuples(index=False))

        # First create every feature row using only history from earlier kickoffs.
        for match in group_matches:
            home_history = list(histories[match.home_team_id])
            away_history = list(histories[match.away_team_id])

            home_points = recent_average(home_history, 0, DEFAULT_POINTS)
            away_points = recent_average(away_history, 0, DEFAULT_POINTS)
            home_goals_for = recent_average(
                home_history, 1, DEFAULT_GOALS_FOR
            )
            away_goals_for = recent_average(
                away_history, 1, DEFAULT_GOALS_FOR
            )
            home_goals_against = recent_average(
                home_history, 2, DEFAULT_GOALS_AGAINST
            )
            away_goals_against = recent_average(
                away_history, 2, DEFAULT_GOALS_AGAINST
            )

            elo_difference = (
                float(match.home_elo)
                + HOME_ADVANTAGE
                - float(match.away_elo)
            )

            feature_rows.append(
                [
                    float(match.home_elo) / 400.0,
                    float(match.away_elo) / 400.0,
                    elo_difference / 400.0,
                    abs(elo_difference) / 400.0,
                    (elo_difference / 400.0) ** 2,
                    1.0 if match.league_shortcut == "bl2" else 0.0,
                    home_points / 3.0,
                    away_points / 3.0,
                    home_goals_for / 3.0,
                    away_goals_for / 3.0,
                    home_goals_against / 3.0,
                    away_goals_against / 3.0,
                    len(home_history) / RECENT_MATCHES,
                    len(away_history) / RECENT_MATCHES,
                ]
            )

        # Only after all features for this kickoff are created do we update
        # team histories with results from this kickoff group.
        for match in group_matches:
            home_goals = float(match.home_goals_ft)
            away_goals = float(match.away_goals_ft)

            if home_goals > away_goals:
                home_points_value, away_points_value = 3.0, 0.0
            elif home_goals == away_goals:
                home_points_value, away_points_value = 1.0, 1.0
            else:
                home_points_value, away_points_value = 0.0, 3.0

            histories[match.home_team_id].append(
                (home_points_value, home_goals, away_goals)
            )
            histories[match.away_team_id].append(
                (away_points_value, away_goals, home_goals)
            )

    feature_names = [
        "home_elo_scaled",
        "away_elo_scaled",
        "elo_difference",
        "absolute_elo_difference",
        "squared_elo_difference",
        "league_bl2",
        "home_recent_points",
        "away_recent_points",
        "home_recent_goals_for",
        "away_recent_goals_for",
        "home_recent_goals_against",
        "away_recent_goals_against",
        "home_history_coverage",
        "away_history_coverage",
    ]

    X = np.asarray(feature_rows, dtype=float)

    if not np.isfinite(X).all():
        raise ValueError("Non-finite values found in engineered features.")

    return X, feature_names


# ============================================================
# NUMPY MULTINOMIAL LOGISTIC REGRESSION
# ============================================================

class NumPyMultinomialLogisticRegression:
    def __init__(
        self,
        learning_rate=0.01,
        epochs=2000,
        regularization=0.01,
        patience=150,
    ):
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.regularization = regularization
        self.patience = patience

        self.weights = None
        self.bias = None
        self.feature_mean = None
        self.feature_std = None
        self.classes_ = np.array([0, 1, 2])
        self.best_validation_loss = None
        self.best_epoch = None

    @staticmethod
    def softmax(logits):
        logits = logits - np.max(logits, axis=1, keepdims=True)
        exp_values = np.exp(logits)
        return exp_values / np.sum(exp_values, axis=1, keepdims=True)

    @staticmethod
    def cross_entropy(probabilities, y):
        selected = probabilities[np.arange(len(y)), y]
        return float(-np.mean(np.log(np.clip(selected, 1e-15, 1.0))))

    def _transform(self, X):
        X = np.asarray(X, dtype=float)
        return (X - self.feature_mean) / self.feature_std

    def fit(self, X, y, X_validation=None, y_validation=None):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)

        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("Invalid training feature/target shapes.")
        if not np.isin(y, self.classes_).all():
            raise ValueError("Targets must be encoded as 0, 1, or 2.")

        self.feature_mean = np.mean(X, axis=0)
        self.feature_std = np.std(X, axis=0)
        self.feature_std[self.feature_std < 1e-12] = 1.0
        X_scaled = self._transform(X)

        if X_validation is not None:
            X_validation = self._transform(X_validation)
            y_validation = np.asarray(y_validation, dtype=int)

        n_samples, n_features = X_scaled.shape
        n_classes = 3
        Y = np.eye(n_classes)[y]

        self.weights = np.zeros((n_features, n_classes))
        self.bias = np.zeros(n_classes)

        beta1, beta2, epsilon = 0.9, 0.999, 1e-8
        m_w = np.zeros_like(self.weights)
        v_w = np.zeros_like(self.weights)
        m_b = np.zeros_like(self.bias)
        v_b = np.zeros_like(self.bias)

        best_loss = float("inf")
        best_weights = self.weights.copy()
        best_bias = self.bias.copy()
        epochs_without_improvement = 0

        for iteration in range(1, self.epochs + 1):
            logits = X_scaled @ self.weights + self.bias
            probabilities = self.softmax(logits)
            error = probabilities - Y

            dw = (X_scaled.T @ error) / n_samples
            dw += self.regularization * self.weights
            db = np.mean(error, axis=0)

            m_w = beta1 * m_w + (1 - beta1) * dw
            v_w = beta2 * v_w + (1 - beta2) * (dw ** 2)
            m_b = beta1 * m_b + (1 - beta1) * db
            v_b = beta2 * v_b + (1 - beta2) * (db ** 2)

            m_w_hat = m_w / (1 - beta1 ** iteration)
            v_w_hat = v_w / (1 - beta2 ** iteration)
            m_b_hat = m_b / (1 - beta1 ** iteration)
            v_b_hat = v_b / (1 - beta2 ** iteration)

            self.weights -= (
                self.learning_rate * m_w_hat
                / (np.sqrt(v_w_hat) + epsilon)
            )
            self.bias -= (
                self.learning_rate * m_b_hat
                / (np.sqrt(v_b_hat) + epsilon)
            )

            if X_validation is not None:
                validation_probabilities = self.softmax(
                    X_validation @ self.weights + self.bias
                )
                validation_loss = self.cross_entropy(
                    validation_probabilities, y_validation
                )

                if validation_loss < best_loss - 1e-6:
                    best_loss = validation_loss
                    best_weights = self.weights.copy()
                    best_bias = self.bias.copy()
                    self.best_epoch = iteration
                    epochs_without_improvement = 0
                else:
                    epochs_without_improvement += 1

                if epochs_without_improvement >= self.patience:
                    break

        if X_validation is not None:
            self.weights = best_weights
            self.bias = best_bias
            self.best_validation_loss = best_loss
        else:
            self.best_epoch = self.epochs

        return self

    def predict_proba(self, X):
        if self.weights is None:
            raise RuntimeError("Model has not been fitted.")
        X_scaled = self._transform(X)
        return self.softmax(X_scaled @ self.weights + self.bias)

    def predict(self, X):
        return np.argmax(self.predict_proba(X), axis=1)


# ============================================================
# MODEL SELECTION USING VALIDATION DATA ONLY
# ============================================================

def fit_probability_model(training_data, validation_data, X_all):
    train_indices = training_data.index.to_numpy()
    validation_indices = validation_data.index.to_numpy()

    X_train = X_all[train_indices]
    X_validation = X_all[validation_indices]
    y_train = get_outcomes(training_data)
    y_validation = get_outcomes(validation_data)

    configurations = [
        (0.01, 0.001),
        (0.01, 0.01),
        (0.01, 0.1),
        (0.03, 0.001),
        (0.03, 0.01),
        (0.03, 0.1),
    ]

    best_model = None
    best_score = float("inf")
    results = []

    print("\nVALIDATION HYPERPARAMETER SEARCH")
    print("--------------------------------")

    for learning_rate, regularization in configurations:
        candidate = NumPyMultinomialLogisticRegression(
            learning_rate=learning_rate,
            epochs=2500,
            regularization=regularization,
            patience=150,
        )
        candidate.fit(
            X_train,
            y_train,
            X_validation,
            y_validation,
        )

        validation_probabilities = candidate.predict_proba(X_validation)
        validation_log_loss = candidate.cross_entropy(
            validation_probabilities, y_validation
        )

        validation_one_hot = np.eye(3)[y_validation]
        validation_brier = float(
            np.mean(
                np.sum(
                    (validation_probabilities - validation_one_hot) ** 2,
                    axis=1,
                )
            )
        )

        results.append(
            {
                "learning_rate": learning_rate,
                "regularization": regularization,
                "validation_log_loss": validation_log_loss,
                "validation_brier": validation_brier,
            }
        )

        print(
            f"LR={learning_rate:.3f}, "
            f"reg={regularization:.3f}, "
            f"log_loss={validation_log_loss:.5f}, "
            f"brier={validation_brier:.5f}"
        )

        # Log loss is the primary selection metric.
        if validation_log_loss < best_score:
            best_score = validation_log_loss
            best_model = candidate

    print("\nBEST VALIDATION MODEL")
    print("Validation log loss:", round(best_score, 5))
    print("Selected learning rate:", best_model.learning_rate)
    print("Selected regularization:", best_model.regularization)
    print("Selected training epochs:", best_model.best_epoch)

    # Refit using training + validation data with selected settings.
    # Final test data remains completely untouched.
    combined_data = pd.concat(
        [training_data, validation_data]
    ).sort_values(["kickoff_utc", "match_id"])

    combined_indices = combined_data.index.to_numpy()
    X_combined = X_all[combined_indices]
    y_combined = get_outcomes(combined_data)

    final_model = NumPyMultinomialLogisticRegression(
        learning_rate=best_model.learning_rate,
        epochs=max(best_model.best_epoch or 1, 1),
        regularization=best_model.regularization,
        patience=200,
    )
    
    final_model.fit(X_combined, y_combined)

    # Tune classification decision using validation predictions.
    validation_probabilities = best_model.predict_proba(
        X_validation
    )

    draw_bias = select_draw_bias(
        validation_probabilities,
        y_validation
    )

    return final_model, results, best_model, draw_bias




def calculate_macro_f1(y_true, y_pred):
    f1_scores = []

    for class_id in range(3):
        tp = np.sum((y_true == class_id) & (y_pred == class_id))
        fp = np.sum((y_true != class_id) & (y_pred == class_id))
        fn = np.sum((y_true == class_id) & (y_pred != class_id))

        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        f1_scores.append(f1)

    return float(np.mean(f1_scores))


def select_draw_bias(probabilities, y_true):
    """
    Select a draw decision adjustment using validation data only.
    Original probabilities remain unchanged.
    """

    log_probabilities = np.log(
        np.clip(probabilities, 1e-15, 1.0)
    )

    best_bias = 0.0
    best_f1 = -1.0
    best_accuracy = -1.0

    for bias in np.linspace(-0.5, 0.8, 131):

        adjusted = log_probabilities.copy()
        adjusted[:, 1] += bias

        predictions = np.argmax(adjusted, axis=1)

        macro_f1 = calculate_macro_f1(
            y_true, predictions
        )

        accuracy = np.mean(predictions == y_true)

        if (
            macro_f1 > best_f1 + 1e-12
            or (
                abs(macro_f1 - best_f1) <= 1e-12
                and accuracy > best_accuracy
            )
        ):
            best_f1 = macro_f1
            best_accuracy = accuracy
            best_bias = float(bias)

    print("\nDRAW DECISION CALIBRATION")
    print("-------------------------")
    print("Selected draw bias:", round(best_bias, 3))
    print("Validation macro F1:", round(best_f1, 5))
    print("Validation accuracy:", round(best_accuracy, 5))

    return best_bias


# ============================================================
# GENERATE PREDICTIONS
# ============================================================


def generate_predictions(data, X, model, draw_bias=0.0):

    probabilities = model.predict_proba(X)

    # Apply decision adjustment without changing probabilities.
    adjusted_logits = np.log(
        np.clip(probabilities, 1e-15, 1.0)
    )

    adjusted_logits[:, 1] += draw_bias

    predicted_indices = np.argmax(
        adjusted_logits, axis=1
    )

    actual_indices = get_outcomes(data)

    predictions = data[
        [
            "match_id",
            "league_shortcut",
            "season_start_year",
            "home_team_id",
            "away_team_id",
            "home_goals_ft",
            "away_goals_ft",
            "home_elo",
            "away_elo",
        ]
    ].copy()

    predictions = predictions.rename(
        columns={
            "league_shortcut": "league",
            "season_start_year": "season",
            "home_goals_ft": "home_goals",
            "away_goals_ft": "away_goals",
        }
    )

    predictions["home_win_probability"] = probabilities[:, 0]
    predictions["draw_probability"] = probabilities[:, 1]
    predictions["away_win_probability"] = probabilities[:, 2]

    predictions["predicted_outcome"] = [
        OUTCOME_NAMES[index] for index in predicted_indices
    ]
    predictions["actual_outcome"] = [
        OUTCOME_NAMES[index] for index in actual_indices
    ]
    predictions["correct_prediction"] = (
        predicted_indices == actual_indices
    )

    return predictions.reset_index(drop=True)


# ============================================================
# MODEL EVALUATION
# ============================================================

def evaluate_model(predictions, training_data, dataset_name="TEST"):
    y_true = np.array(
        [OUTCOME_NAMES.index(value) for value in predictions["actual_outcome"]],
        dtype=int,
    )
    y_pred = np.array(
        [OUTCOME_NAMES.index(value) for value in predictions["predicted_outcome"]],
        dtype=int,
    )
    probabilities = predictions[PROBABILITY_COLUMNS].to_numpy(dtype=float)

    if not np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-6):
        raise ValueError("Predicted probabilities do not sum to 1.")

    accuracy = float(np.mean(y_true == y_pred))
    one_hot = np.eye(3)[y_true]

    brier_score = float(
        np.mean(np.sum((probabilities - one_hot) ** 2, axis=1))
    )
    log_loss_value = float(
        -np.mean(
            np.log(
                np.clip(
                    probabilities[np.arange(len(y_true)), y_true],
                    1e-15,
                    1.0,
                )
            )
        )
    )

    # Training-frequency baseline, estimated without test labels.
    train_y = get_outcomes(training_data)
    class_counts = np.bincount(train_y, minlength=3)
    baseline_probabilities = class_counts / class_counts.sum()
    baseline_matrix = np.tile(baseline_probabilities, (len(y_true), 1))

    baseline_brier = float(
        np.mean(np.sum((baseline_matrix - one_hot) ** 2, axis=1))
    )
    baseline_log_loss = float(
        -np.mean(
            np.log(
                np.clip(
                    baseline_matrix[np.arange(len(y_true)), y_true],
                    1e-15,
                    1.0,
                )
            )
        )
    )

    confusion = np.zeros((3, 3), dtype=int)
    for actual, predicted in zip(y_true, y_pred):
        confusion[actual, predicted] += 1

    recalls = []
    f1_scores = []
    for class_index in range(3):
        tp = confusion[class_index, class_index]
        actual_count = confusion[class_index, :].sum()
        predicted_count = confusion[:, class_index].sum()

        recall = tp / actual_count if actual_count else 0.0
        precision = tp / predicted_count if predicted_count else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        recalls.append(float(recall))
        f1_scores.append(float(f1))

    macro_f1 = float(np.mean(f1_scores))

    print(f"\n{dataset_name} MODEL EVALUATION")
    print("================================")
    print("Matches evaluated:", len(y_true))
    print("Accuracy:", round(accuracy * 100, 2), "%")
    print("Brier score:", round(brier_score, 5))
    print("Log loss:", round(log_loss_value, 5))
    print("Macro F1:", round(macro_f1, 5))

    print("\nBASELINE COMPARISON")
    print("Baseline Brier:", round(baseline_brier, 5))
    print("Baseline Log loss:", round(baseline_log_loss, 5))

    print("\nCONFUSION MATRIX")
    print("Rows = actual; columns = predicted")
    print(pd.DataFrame(
        confusion,
        index=OUTCOME_NAMES,
        columns=OUTCOME_NAMES,
    ))

    print("\nCLASS-WISE RECALL")
    for name, recall in zip(OUTCOME_NAMES, recalls):
        print(f"{name}: {recall * 100:.2f}%")

    print("\nPREDICTION DISTRIBUTION")
    print(predictions["predicted_outcome"].value_counts())

    print("\nACTUAL DISTRIBUTION")
    print(predictions["actual_outcome"].value_counts())

    print("\nAVERAGE PREDICTED PROBABILITIES")
    for column, name in zip(PROBABILITY_COLUMNS, OUTCOME_NAMES):
        print(f"{name}: {predictions[column].mean():.4f}")

    return {
        "dataset": dataset_name,
        "matches_evaluated": int(len(y_true)),
        "accuracy": accuracy,
        "brier_score": brier_score,
        "log_loss": log_loss_value,
        "macro_f1": macro_f1,
        "baseline_brier": baseline_brier,
        "baseline_log_loss": baseline_log_loss,
        "class_recall": dict(zip(OUTCOME_NAMES, recalls)),
        "confusion_matrix": confusion.tolist(),
        "average_predicted_probabilities": {
            name: float(predictions[column].mean())
            for column, name in zip(PROBABILITY_COLUMNS, OUTCOME_NAMES)
        },
    }


# ============================================================
# MAIN EXECUTION
# ============================================================

def run_predictor():
    print("\n======================================")
    print(" BUNDESLIGA MATCH PREDICTION ENGINE")
    print("======================================")

    data = load_prediction_data()
    print("\nTotal matches loaded:", len(data))

    # Reset to a simple positional index so feature rows and splits align.
    data = data.reset_index(drop=True)

    training_data = data[
        data["season_start_year"].between(TRAIN_START, TRAIN_END)
    ].copy()

    validation_data = data[
        data["season_start_year"].between(
            VALIDATION_START, VALIDATION_END
        )
    ].copy()

    testing_data = data[
        data["season_start_year"].between(TEST_START, TEST_END)
    ].copy()

    print("Training matches:", len(training_data))
    print("Validation matches:", len(validation_data))
    print("Testing matches:", len(testing_data))

    if training_data.empty or validation_data.empty or testing_data.empty:
        raise ValueError(
            "Training, validation, or testing data is empty. "
            "Check season_start_year values and configuration."
        )

    if not (
        training_data["season_start_year"].max()
        < validation_data["season_start_year"].min()
        and validation_data["season_start_year"].max()
        < testing_data["season_start_year"].min()
    ):
        raise ValueError("Chronological train/validation/test split is invalid.")

    # Build all historical features in chronological order.
    # Feature generation uses only prior matches, never current/future results.
    X_all, feature_names = prepare_features(data)

    train_indices = training_data.index.to_numpy()
    validation_indices = validation_data.index.to_numpy()
    test_indices = testing_data.index.to_numpy()

    X_train = X_all[train_indices]
    X_validation = X_all[validation_indices]
    X_test = X_all[test_indices]

    print("\nFeature count:", len(feature_names))
    print("Features:", feature_names)

    model, tuning_results, validation_model, draw_bias = fit_probability_model(
        training_data,
        validation_data,
        X_all,
    )

    # Evaluate validation using the selected model trained ONLY on training data.
    validation_predictions = generate_predictions(
        validation_data, X_validation, validation_model, draw_bias
    )
    validation_metrics = evaluate_model(
        validation_predictions,
        training_data,
        "VALIDATION",
    )

    # Final test evaluation is performed once after model selection.
    test_predictions = generate_predictions(
        testing_data, X_test, model, draw_bias
    )
    test_metrics = evaluate_model(
        test_predictions,
        pd.concat([training_data, validation_data]),
        "FINAL TEST",
    )

    prediction_file = OUTPUT_DIR / "bundesliga_test_predictions.csv"
    test_predictions.to_csv(prediction_file, index=False)

    validation_file = OUTPUT_DIR / "bundesliga_validation_predictions.csv"
    validation_predictions.to_csv(validation_file, index=False)

    model_file = OUTPUT_DIR / "bundesliga_probability_model.npz"
    np.savez(
        model_file,
        weights=model.weights,
        bias=model.bias,
        feature_mean=model.feature_mean,
        feature_std=model.feature_std,
        feature_names=np.array(feature_names, dtype=str),
        classes=model.classes_,
        draw_decision_bias=draw_bias,
    )

    results = {
        "model": "NumPy Multinomial Logistic Regression",
        "home_advantage": HOME_ADVANTAGE,
        "recent_matches": RECENT_MATCHES,
        "train_period": [TRAIN_START, TRAIN_END],
        "validation_period": [VALIDATION_START, VALIDATION_END],
        "test_period": [TEST_START, TEST_END],
        "feature_names": feature_names,
        "selected_learning_rate": model.learning_rate,
        "selected_regularization": model.regularization,
        "selected_epochs": model.epochs,
        "tuning_results": tuning_results,
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "draw_decision_bias": draw_bias,
    }

    metrics_file = OUTPUT_DIR / "model_metrics.json"
    with open(metrics_file, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\nFILES SAVED")
    print("----------------------------")
    print(prediction_file)
    print(validation_file)
    print(model_file)
    print(metrics_file)

    print("\nPREDICTION ENGINE COMPLETED!")


if __name__ == "__main__":
    run_predictor()
