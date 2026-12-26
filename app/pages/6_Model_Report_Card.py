
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import OUTCOME_LABELS
from theme import apply_theme


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Model Report Card | Bundesliga",
    page_icon="📊",
    layout="wide",
)

apply_theme()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

METRICS_FILE = PROCESSED_DIR / "model_metrics.json"
MODEL_FILE = PROCESSED_DIR / "bundesliga_probability_model.npz"


# --------------------------------------------------
# ELITE PAGE STYLING
# --------------------------------------------------

st.markdown("""
<style>

.report-hero {
    background: linear-gradient(120deg, #172554, #4C1D95);
    padding: 30px;
    border-radius: 20px;
    border: 1px solid rgba(255,255,255,0.15);
    margin-bottom: 30px;
}

.report-hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 850;
}

.report-hero p {
    color: #DCE5FF;
    font-size: 16px;
}

.section-heading {
    font-size: 23px;
    font-weight: 800;
    margin-top: 20px;
    margin-bottom: 18px;
    color: #F8FAFC;
}

.kpi-card {
    padding: 22px;
    border-radius: 17px;
    min-height: 145px;
    color: white;
    box-shadow: 0 8px 22px rgba(0,0,0,0.22);
    border: 1px solid rgba(255,255,255,0.18);
}

.kpi-label {
    font-size: 13px;
    font-weight: 750;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.kpi-value {
    font-size: 32px;
    font-weight: 850;
    margin-top: 20px;
}

.kpi-note {
    font-size: 12px;
    margin-top: 8px;
    color: rgba(255,255,255,0.85);
}

.blue-card {
    background: linear-gradient(135deg,#2563EB,#3B82F6);
}

.purple-card {
    background: linear-gradient(135deg,#7C3AED,#A855F7);
}

.green-card {
    background: linear-gradient(135deg,#059669,#10B981);
}

.orange-card {
    background: linear-gradient(135deg,#EA580C,#F59E0B);
}

.pink-card {
    background: linear-gradient(135deg,#DB2777,#EC4899);
}

.chart-container {
    background: rgba(30,41,59,0.65);
    border: 1px solid rgba(148,163,184,0.20);
    border-radius: 16px;
    padding: 14px;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# REUSABLE FUNCTIONS
# --------------------------------------------------

def render_kpi(column, title, value, note, icon, color):

    column.markdown(
        f"""
        <div class="kpi-card {color}">
            <div style="display:flex;justify-content:space-between;
                        align-items:center;">
                <span class="kpi-label">{title}</span>
                <span style="font-size:25px;">{icon}</span>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def style_chart(fig, height=420):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color="#E2E8F0",
            family="Arial"
        ),
        height=height,
        margin=dict(l=25, r=25, t=65, b=30),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        ),
    )

    return fig


def section(title):
    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="report-hero">
    <h1>📊 Bundesliga Model Report Card</h1>
    <p>
        Explore prediction accuracy, probability performance,
        model behaviour and machine learning evaluation results.
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# LOAD METRICS
# --------------------------------------------------

@st.cache_data
def load_metrics():

    with open(METRICS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


try:

    if not METRICS_FILE.exists():
        st.error(f"Metrics file not found: {METRICS_FILE}")
        st.stop()

    metrics = load_metrics()

except Exception as error:
    st.error("Unable to load model metrics.")
    st.exception(error)
    st.stop()


validation = metrics["validation_metrics"]
test = metrics["test_metrics"]


# --------------------------------------------------
# MODEL INFORMATION
# --------------------------------------------------

section("🧠 Model Information")

info1, info2, info3, info4 = st.columns(4)

render_kpi(
    info1,
    "Model",
    "Logistic",
    "Multinomial classification",
    "🤖",
    "blue-card"
)

render_kpi(
    info2,
    "Learning Rate",
    str(metrics["selected_learning_rate"]),
    "Selected parameter",
    "⚡",
    "purple-card"
)

render_kpi(
    info3,
    "Regularization",
    str(metrics["selected_regularization"]),
    "L2 regularization",
    "🛡️",
    "green-card"
)

render_kpi(
    info4,
    "Training Epochs",
    str(metrics["selected_epochs"]),
    "Selected epochs",
    "🔄",
    "orange-card"
)

st.caption(
    f"Training: {metrics['train_period'][0]}–{metrics['train_period'][1]}  |  "
    f"Validation: {metrics['validation_period'][0]}–{metrics['validation_period'][1]}  |  "
    f"Test: {metrics['test_period'][0]}–{metrics['test_period'][1]}"
)

st.divider()


# --------------------------------------------------
# TEST PERFORMANCE
# --------------------------------------------------

section("🏆 Final Test Performance")

c1, c2, c3, c4 = st.columns(4)

render_kpi(
    c1, "Accuracy",
    f"{test['accuracy'] * 100:.2f}%",
    "Correct predictions",
    "🎯", "blue-card"
)

render_kpi(
    c2, "Macro F1",
    f"{test['macro_f1']:.4f}",
    "Balanced class performance",
    "⚖️", "purple-card"
)

render_kpi(
    c3, "Brier Score",
    f"{test['brier_score']:.4f}",
    "Lower is better",
    "📉", "green-card"
)

render_kpi(
    c4, "Log Loss",
    f"{test['log_loss']:.4f}",
    "Lower is better",
    "📊", "orange-card"
)

st.caption(
    "Brier Score and Log Loss evaluate probability quality. "
    "Lower values indicate better probability predictions."
)

st.divider()


# --------------------------------------------------
# VALIDATION VS TEST
# --------------------------------------------------

section("📈 Validation vs Test Performance")

comparison = pd.DataFrame({
    "Metric": [
        "Accuracy",
        "Macro F1",
        "Brier Score",
        "Log Loss",
    ],
    "Validation": [
        validation["accuracy"],
        validation["macro_f1"],
        validation["brier_score"],
        validation["log_loss"],
    ],
    "Test": [
        test["accuracy"],
        test["macro_f1"],
        test["brier_score"],
        test["log_loss"],
    ],
})

fig = go.Figure()

fig.add_trace(go.Bar(
    name="Validation",
    x=comparison["Metric"],
    y=comparison["Validation"],
    marker_color="#8B5CF6",
))

fig.add_trace(go.Bar(
    name="Test",
    x=comparison["Metric"],
    y=comparison["Test"],
    marker_color="#06B6D4",
))

fig.update_layout(
    barmode="group",
    title="Model Performance Comparison",
)

st.plotly_chart(
    style_chart(fig, 420),
    use_container_width=True
)

st.dataframe(
    comparison.round(4),
    use_container_width=True,
    hide_index=True
)

st.divider()


# --------------------------------------------------
# CONFUSION MATRIX
# --------------------------------------------------

section("🎯 Test Confusion Matrix")

matrix = np.array(test["confusion_matrix"])

labels = [
    OUTCOME_LABELS[0],
    OUTCOME_LABELS[1],
    OUTCOME_LABELS[2],
]

fig = px.imshow(
    matrix,
    x=labels,
    y=labels,
    text_auto=True,
    color_continuous_scale=[
        "#172554",
        "#2563EB",
        "#60A5FA",
        "#BFDBFE",
    ],
    labels={
        "x": "Predicted Outcome",
        "y": "Actual Outcome",
        "color": "Matches",
    },
    title="Actual vs Predicted Match Outcomes",
)

fig.update_layout(
    xaxis_title="Predicted Outcome",
    yaxis_title="Actual Outcome",
)

st.plotly_chart(
    style_chart(fig, 480),
    use_container_width=True
)

st.caption(
    "Rows represent actual outcomes; columns represent predicted outcomes."
)

st.divider()


# --------------------------------------------------
# CLASS-WISE RECALL
# --------------------------------------------------

section("⚽ Class-wise Recall")

recall = test["class_recall"]

recall_df = pd.DataFrame({
    "Outcome": list(recall.keys()),
    "Recall": list(recall.values()),
})

fig = px.bar(
    recall_df,
    x="Outcome",
    y="Recall",
    color="Outcome",
    text=recall_df["Recall"].map(
        lambda x: f"{x * 100:.1f}%"
    ),
    color_discrete_sequence=[
        "#3B82F6",
        "#A855F7",
        "#10B981",
    ],
    title="Recall by Match Outcome",
)

fig.update_layout(
    yaxis_title="Recall",
    yaxis_tickformat=".0%",
    showlegend=False,
    yaxis_range=[0, 1],
)

st.plotly_chart(
    style_chart(fig, 400),
    use_container_width=True
)

st.dataframe(
    recall_df.assign(
        Recall=recall_df["Recall"].map(
            lambda x: f"{x * 100:.2f}%"
        )
    ),
    use_container_width=True,
    hide_index=True
)

st.divider()


# --------------------------------------------------
# PREDICTED PROBABILITY DISTRIBUTION
# --------------------------------------------------

section("🔮 Average Predicted Probabilities")

probabilities = test["average_predicted_probabilities"]

prob_df = pd.DataFrame({
    "Outcome": list(probabilities.keys()),
    "Average Probability": list(probabilities.values()),
})

fig = px.pie(
    prob_df,
    names="Outcome",
    values="Average Probability",
    hole=0.60,
    color_discrete_sequence=[
        "#3B82F6",
        "#A855F7",
        "#10B981",
    ],
    title="Average Model Probability Distribution",
)

fig.update_traces(
    textposition="inside",
    textinfo="label+percent"
)

st.plotly_chart(
    style_chart(fig, 430),
    use_container_width=True
)

st.divider()


# --------------------------------------------------
# MODEL VS BASELINE
# --------------------------------------------------

section("⚔️ Model vs Baseline")

baseline_df = pd.DataFrame({
    "Metric": ["Brier Score", "Log Loss"],
    "Baseline": [
        test["baseline_brier"],
        test["baseline_log_loss"],
    ],
    "Trained Model": [
        test["brier_score"],
        test["log_loss"],
    ],
})

fig = go.Figure()

fig.add_trace(go.Bar(
    name="Baseline",
    x=baseline_df["Metric"],
    y=baseline_df["Baseline"],
    marker_color="#F97316",
))

fig.add_trace(go.Bar(
    name="Trained Model",
    x=baseline_df["Metric"],
    y=baseline_df["Trained Model"],
    marker_color="#10B981",
))

fig.update_layout(
    barmode="group",
    title="Probability Performance vs Baseline",
)

st.plotly_chart(
    style_chart(fig, 400),
    use_container_width=True
)

st.dataframe(
    baseline_df.round(4),
    use_container_width=True,
    hide_index=True
)

st.divider()


# --------------------------------------------------
# HYPERPARAMETER TUNING
# --------------------------------------------------

section("🔬 Hyperparameter Tuning Results")

tuning_df = pd.DataFrame(metrics["tuning_results"])

fig = px.scatter(
    tuning_df,
    x="learning_rate",
    y="validation_log_loss",
    size="validation_brier",
    color="regularization",
    hover_data=[
        "validation_brier",
        "validation_log_loss",
    ],
    title="Hyperparameter Search",
    color_continuous_scale="Plasma",
)

st.plotly_chart(
    style_chart(fig, 430),
    use_container_width=True
)

st.dataframe(
    tuning_df.round(5),
    use_container_width=True,
    hide_index=True
)

st.divider()


# --------------------------------------------------
# FEATURE COEFFICIENT ANALYSIS
# --------------------------------------------------

section("🧩 Feature Coefficient Analysis")

if MODEL_FILE.exists():

    try:

        with np.load(MODEL_FILE, allow_pickle=False) as model_data:

            weights = model_data["weights"]
            feature_names = model_data["feature_names"]

        feature_names = feature_names.astype(str)

        importance = np.mean(
            np.abs(weights),
            axis=1,
        )

        importance_df = pd.DataFrame({
            "Feature": feature_names,
            "Coefficient Magnitude": importance,
        })

        importance_df = importance_df.sort_values(
            "Coefficient Magnitude",
            ascending=False,
        ).head(14)

        fig = px.bar(
            importance_df.sort_values(
                "Coefficient Magnitude"
            ),
            x="Coefficient Magnitude",
            y="Feature",
            orientation="h",
            color="Coefficient Magnitude",
            color_continuous_scale="Viridis",
            title="Average Absolute Model Coefficients",
        )

        st.plotly_chart(
            style_chart(fig, 550),
            use_container_width=True
        )

        st.caption(
            "Coefficient magnitude is descriptive, not a causal "
            "feature-importance score. Features were standardized "
            "before training."
        )

    except Exception as error:
        st.warning("Unable to read saved model coefficients.")
        st.exception(error)

else:
    st.warning("Saved model file was not found.")

st.divider()


# --------------------------------------------------
# MODEL CONFIGURATION
# --------------------------------------------------

section("⚙️ Model Configuration")

config_df = pd.DataFrame({
    "Parameter": [
        "Model",
        "Home Advantage",
        "Recent Matches",
        "Learning Rate",
        "Regularization",
        "Selected Epochs",
        "Draw Decision Bias",
        "Training Period",
        "Validation Period",
        "Test Period",
    ],
    "Value": [
        metrics["model"],
        metrics["home_advantage"],
        metrics["recent_matches"],
        metrics["selected_learning_rate"],
        metrics["selected_regularization"],
        metrics["selected_epochs"],
        metrics["draw_decision_bias"],
        str(metrics["train_period"]),
        str(metrics["validation_period"]),
        str(metrics["test_period"]),
    ],
})

st.dataframe(
    config_df,
    use_container_width=True,
    hide_index=True
)

st.success("Model Report Card loaded successfully!")
