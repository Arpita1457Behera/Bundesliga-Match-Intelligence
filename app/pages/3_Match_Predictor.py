
import streamlit as st
import pandas as pd
import plotly.express as px
import textwrap

from db import run_query
from predictor_service import predict_match, load_saved_model
from theme import apply_theme


st.set_page_config(
    page_title="Match Predictor | Bundesliga",
    page_icon="🤖",
    layout="wide"
)

apply_theme()


# ---------------- CUSTOM PAGE STYLING ----------------

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.predictor-hero {
    background: linear-gradient(120deg, #172554, #312E81, #581C87);
    padding: 28px 32px;
    border-radius: 18px;
    border: 1px solid rgba(255,255,255,0.12);
    margin-bottom: 28px;
}

.predictor-hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 850;
    margin: 0;
}

.predictor-hero p {
    color: #CBD5E1;
    margin-top: 10px;
    font-size: 15px;
}

.section-heading {
    color: #F8FAFC;
    font-size: 23px;
    font-weight: 800;
    margin-top: 25px;
    margin-bottom: 15px;
}

.selection-panel {
    background: rgba(30,41,59,0.72);
    border: 1px solid rgba(148,163,184,0.2);
    padding: 22px;
    border-radius: 16px;
    margin-bottom: 20px;
}

.probability-card {
    padding: 22px;
    border-radius: 16px;
    min-height: 145px;
    color: white;
    box-shadow: 0 8px 22px rgba(0,0,0,0.18);
}

.probability-card h4 {
    font-size: 13px;
    letter-spacing: 1px;
    margin: 0;
    color: rgba(255,255,255,0.9);
}

.probability-card .value {
    font-size: 34px;
    font-weight: 850;
    margin-top: 20px;
}

.home-card {
    background: linear-gradient(135deg,#2563EB,#3B82F6);
}

.draw-card {
    background: linear-gradient(135deg,#7C3AED,#A855F7);
}

.away-card {
    background: linear-gradient(135deg,#059669,#10B981);
}

.prediction-banner {
    background: linear-gradient(110deg,#064E3B,#047857);
    border: 1px solid rgba(52,211,153,0.35);
    border-radius: 15px;
    padding: 22px;
    margin: 20px 0;
    color: white;
}

.info-card {
    background: rgba(30,41,59,0.8);
    border: 1px solid rgba(148,163,184,0.2);
    border-radius: 14px;
    padding: 18px;
}

.info-label {
    color: #94A3B8;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
}

.info-value {
    color: white;
    font-size: 25px;
    font-weight: 800;
    margin-top: 8px;
}

div[data-testid="stButton"] button {
    border-radius: 12px;
    font-weight: 750;
    min-height: 48px;
}

div[data-testid="stSelectbox"] {
    background: rgba(30, 41, 59, 0.45);
    border-radius: 12px;
}

div[data-testid="stSelectbox"] label {
    color: #CBD5E1;
    font-weight: 650;
}

div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- HERO ----------------

st.markdown("""
<div class="predictor-hero">
    <h1>🤖 Bundesliga Match Predictor</h1>
    <p>
        Discover match probabilities, compare team strength
        and forecast Bundesliga outcomes using machine learning.
    </p>
</div>
""", unsafe_allow_html=True)


# ---------------- LOAD MODEL AND DATA ----------------

try:

    model = load_saved_model()
    metrics = model["metrics"]

    teams = run_query("""
        SELECT team_id, team_name
        FROM dim_team
        ORDER BY team_name
    """)

    leagues = run_query("""
        SELECT league_shortcut, league_name
        FROM dim_league
        ORDER BY tier
    """)

    if teams.empty or leagues.empty:
        st.warning("Team or league data is unavailable.")
        st.stop()

    team_names = teams["team_name"].tolist()


    # ---------------- MATCH SELECTION ----------------

    st.markdown(
        '<div class="section-heading">⚽ Build Your Match</div>',
        unsafe_allow_html=True
    )


    col1, col2 = st.columns(2)

    with col1:
        home_team = st.selectbox(
            "🏠 Home Team",
            team_names,
            key="predictor_home"
        )

    with col2:

        away_options = [
            name for name in team_names
            if name != home_team
        ]

        away_team = st.selectbox(
            "✈️ Away Team",
            away_options,
            key="predictor_away"
        )

    league_name = st.selectbox(
        "🏆 Select Competition",
        leagues["league_name"].tolist()
    )

    st.caption(
        "The model uses each team's latest available ELO rating "
        "and recent completed match history."
    )


    league_code = leagues.loc[
        leagues["league_name"] == league_name,
        "league_shortcut"
    ].iloc[0]

    home_id = int(
        teams.loc[
            teams["team_name"] == home_team,
            "team_id"
        ].iloc[0]
    )

    away_id = int(
        teams.loc[
            teams["team_name"] == away_team,
            "team_id"
        ].iloc[0]
    )


    # ---------------- PREDICTION BUTTON ----------------

    if st.button(
        "⚡ ANALYZE & PREDICT MATCH",
        type="primary",
        use_container_width=True
    ):

        with st.spinner("Analyzing team performance..."):

            result = predict_match(
                home_id,
                away_id,
                league_code
            )

            st.session_state["match_prediction"] = {
                "home_team": home_team,
                "away_team": away_team,
                "league": league_name,
                "result": result
            }


    # ---------------- DISPLAY PREDICTION ----------------

    if "match_prediction" in st.session_state:

        prediction = st.session_state["match_prediction"]
        result = prediction["result"]

        # Avoid displaying an old prediction after changing selections.
        if (
            prediction["home_team"] != home_team
            or prediction["away_team"] != away_team
            or prediction["league"] != league_name
        ):
            st.info("Your selections have changed. Run the prediction again.")
            st.stop()

        probabilities = result["probabilities"]

        st.divider()

        st.markdown(
            '<div class="section-heading">🏆 Match Prediction Result</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"""
            <div class="prediction-banner">
                <div style="font-size:12px;font-weight:750;
                            letter-spacing:1.5px;color:#A7F3D0;">
                    MODEL PREDICTION
                </div>
                <div style="font-size:25px;font-weight:850;margin-top:8px;">
                    {prediction["home_team"]}
                    <span style="color:#A7F3D0;"> VS </span>
                    {prediction["away_team"]}
                </div>
                <div style="font-size:18px;margin-top:14px;">
                    Predicted Outcome:
                    <b>{result["predicted_outcome"]}</b>
                </div>
                <div style="color:#D1FAE5;margin-top:5px;">
                    {prediction["league"]}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


        # ---------------- PROBABILITY CARDS ----------------

        st.markdown(
            '<div class="section-heading">📊 Outcome Probabilities</div>',
            unsafe_allow_html=True
        )

        cards = [
            ("HOME WIN", probabilities[0], "home-card", "🏠"),
            ("DRAW", probabilities[1], "draw-card", "🤝"),
            ("AWAY WIN", probabilities[2], "away-card", "✈️")
        ]

        cols = st.columns(3)

        for col, (label, value, css_class, icon) in zip(cols, cards):

            html = textwrap.dedent(f"""
            <div class="probability-card {css_class}">
                <div style="display:flex;justify-content:space-between;">
                    <h4>{label}</h4>
                    <span style="font-size:23px;">{icon}</span>
                </div>
                <div class="value">{value * 100:.2f}%</div>
            </div>
            """)

            with col:
                st.markdown(html, unsafe_allow_html=True)


        # ---------------- PROBABILITY CHART ----------------

        st.markdown(
            '<div class="section-heading">📈 Probability Breakdown</div>',
            unsafe_allow_html=True
        )

        probability_data = pd.DataFrame({
            "Outcome": ["Home Win", "Draw", "Away Win"],
            "Probability": probabilities * 100
        })

        fig = px.bar(
            probability_data,
            x="Outcome",
            y="Probability",
            color="Outcome",
            text_auto=".2f",
            color_discrete_map={
                "Home Win": "#3B82F6",
                "Draw": "#A855F7",
                "Away Win": "#10B981"
            }
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title="Probability (%)",
            xaxis_title="",
            yaxis_range=[0, 100],
            showlegend=False,
            margin=dict(l=10,r=10,t=25,b=10),
            font=dict(color="#E2E8F0")
        )

        fig.update_traces(
            textposition="outside",
            marker_line_width=0
        )

        st.plotly_chart(fig, use_container_width=True)


        # ---------------- ELO COMPARISON ----------------

        st.markdown(
            '<div class="section-heading">⚡ Team Strength Comparison</div>',
            unsafe_allow_html=True
        )

        elo1, elo2 = st.columns(2)

        with elo1:
            st.markdown(
                f"""
                <div class="info-card">
                    <div class="info-label">🏠 HOME TEAM ELO</div>
                    <div class="info-value">{result["home_elo"]:.2f}</div>
                    <div style="color:#94A3B8;margin-top:5px;">
                        {prediction["home_team"]}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with elo2:
            st.markdown(
                f"""
                <div class="info-card">
                    <div class="info-label">✈️ AWAY TEAM ELO</div>
                    <div class="info-value">{result["away_elo"]:.2f}</div>
                    <div style="color:#94A3B8;margin-top:5px;">
                        {prediction["away_team"]}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )


        # ---------------- MODEL INFORMATION ----------------

        st.markdown(
            '<div class="section-heading">🧠 Prediction Model Details</div>',
            unsafe_allow_html=True
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Draw Decision Bias",
            f'{result["draw_bias"]:.2f}'
        )

        c2.metric(
            "Home Recent Matches",
            result["home_history_count"]
        )

        c3.metric(
            "Away Recent Matches",
            result["away_history_count"]
        )

        st.info(
            "The draw decision bias adjusts the predicted class only. "
            "The displayed probabilities remain the original model probabilities."
        )

    else:

        st.info(
            "Select your home team, away team and competition, "
            "then click Analyze & Predict Match."
        )


except Exception as error:

    st.error("Unable to generate match prediction.")
    st.exception(error)
