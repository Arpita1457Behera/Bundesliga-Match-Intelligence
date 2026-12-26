import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text

from db import get_engine
from theme import apply_theme


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Home Advantage Lab | Bundesliga",
    page_icon="🏟️",
    layout="wide"
)

apply_theme()

engine = get_engine()


# ---------------- CUSTOM COMPONENTS ----------------

def render_hero():
    st.markdown("""<div style="
    background: linear-gradient(115deg,#064E6E,#087F8C,#174D85);
    padding: 35px 38px;
    border-radius: 20px;
    border: 1px solid rgba(255,255,255,0.15);
    margin-bottom: 30px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.18);
"><div style="
    color:#C7F9FF;
    font-size:12px;
    font-weight:800;
    letter-spacing:2px;
    margin-bottom:12px;
    ">BUNDESLIGA ANALYTICS / VENUE INTELLIGENCE</div>
    <div style="
    color:white;
    font-size:34px;
    font-weight:850;
    margin-bottom:12px;
    ">🏟️ Home Advantage Lab</div>
    <div style="
    color:#D7F4FA;
    font-size:16px;
    ">
    Discover the power of home ground advantage through
    historical goals, match outcomes and team performance.
    </div>
    </div>""", unsafe_allow_html=True)


def render_kpi(title, value, note, icon, gradient):
    st.markdown(f"""
    <div style="
    background:{gradient};
    padding:18px 22px;
    border-radius:17px;
    min-height:125px;
    border:1px solid rgba(255,255,255,0.2);
    box-shadow:0 8px 20px rgba(0,0,0,0.15);
    ">
    <div style="
    display:flex;
    justify-content:space-between;
    align-items:center;
    ">
    <span style="
        color:white;
        font-size:12px;
        font-weight:800;
        letter-spacing:1px;
    ">{title.upper()}</span>
    <span style="font-size:25px;">{icon}</span>
    </div>
    <div style="
        color:white;
        font-size:30px;
        font-weight:850;
        margin-top:20px;
    ">{value}</div>
    <div style="
        color:rgba(255,255,255,0.85);
        font-size:12px;
        margin-top:8px;
    ">{note}</div>
</div>""", unsafe_allow_html=True)


def style_chart(fig, height=430):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial",
            color="#DCE6F5"
        ),
        title_font=dict(
            size=18,
            color="white"
        ),
        height=height,
        margin=dict(l=15, r=25, t=65, b=35),
        xaxis=dict(
            gridcolor="rgba(255,255,255,0.08)"
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.08)"
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )
    return fig


# ---------------- HEADER ----------------

render_hero()


# ---------------- LOAD DATA ----------------

@st.cache_data(ttl=300)
def load_home_advantage_data():

    query = """
        SELECT
            m.match_id,
            m.league_shortcut,
            m.season_start_year,
            m.home_team_id,
            m.away_team_id,
            ht.team_name AS home_team,
            m.home_goals_ft,
            m.away_goals_ft,
            m.kickoff_utc
        FROM fact_match m
        JOIN dim_team ht
            ON m.home_team_id = ht.team_id
        WHERE m.is_finished = TRUE
          AND m.home_goals_ft IS NOT NULL
          AND m.away_goals_ft IS NOT NULL
        ORDER BY m.kickoff_utc
    """

    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


try:
    df = load_home_advantage_data()

    if df.empty:
        st.warning("No completed matches found.")
        st.stop()

except Exception as e:
    st.error("Unable to load match data.")
    st.exception(e)
    st.stop()


# ---------------- PREPARE DATA ----------------

df["result"] = "Draw"

df.loc[
    df["home_goals_ft"] > df["away_goals_ft"],
    "result"
] = "Home Win"

df.loc[
    df["home_goals_ft"] < df["away_goals_ft"],
    "result"
] = "Away Win"


# ---------------- FILTERS ----------------

st.divider()

st.subheader("🎯 Match Filters")

league_labels = {
    "bl1": "1. Fußball-Bundesliga",
    "bl2": "2. Fußball-Bundesliga"
}

league_options = sorted(df["league_shortcut"].unique())

filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    selected_leagues = st.multiselect(
        "🏆 Select Leagues",
        options=league_options,
        default=league_options,
        format_func=lambda x: league_labels.get(x, x)
    )

filtered = df[
    df["league_shortcut"].isin(selected_leagues)
].copy()

season_options = sorted(
    filtered["season_start_year"].unique()
)

with filter_col2:
    selected_seasons = st.multiselect(
        "📅 Select Seasons",
        options=season_options,
        default=season_options
    )

filtered = filtered[
    filtered["season_start_year"].isin(selected_seasons)
].copy()

if filtered.empty:
    st.warning("No matches available for these filters.")
    st.stop()


# ---------------- KPI CALCULATIONS ----------------

total_matches = len(filtered)

home_wins = int((filtered["result"] == "Home Win").sum())
draws = int((filtered["result"] == "Draw").sum())
away_wins = int((filtered["result"] == "Away Win").sum())

home_win_rate = home_wins / total_matches * 100
draw_rate = draws / total_matches * 100
away_win_rate = away_wins / total_matches * 100

avg_home_goals = filtered["home_goals_ft"].mean()
avg_away_goals = filtered["away_goals_ft"].mean()

goal_advantage = avg_home_goals - avg_away_goals


# ---------------- KPI CARDS ----------------

st.divider()

st.subheader("📊 Home Advantage Overview")

c1, c2, c3, c4 = st.columns(4)

with c1:
    render_kpi(
        "Total Matches",
        f"{total_matches:,}",
        "Completed fixtures analysed",
        "⚽",
        "linear-gradient(135deg,#1769E8,#398BFA)"
    )

with c2:
    render_kpi(
        "Home Win Rate",
        f"{home_win_rate:.1f}%",
        f"{home_wins:,} home victories",
        "🏆",
        "linear-gradient(135deg,#00866A,#10B98A)"
    )

with c3:
    render_kpi(
        "Average Home Goals",
        f"{avg_home_goals:.2f}",
        "Goals scored by home teams",
        "🥅",
        "linear-gradient(135deg,#7525CF,#A44BEA)"
    )

with c4:
    render_kpi(
        "Goal Advantage",
        f"{goal_advantage:+.2f}",
        "Home goals minus away goals",
        "📈",
        "linear-gradient(135deg,#D65B12,#F49B17)"
    )


# ---------------- OUTCOME DISTRIBUTION ----------------

st.divider()

st.subheader("⚽ Match Outcome Distribution")

col1, col2 = st.columns([1.2, 0.8])

with col1:

    outcome_data = pd.DataFrame({
        "Outcome": ["Home Wins", "Draws", "Away Wins"],
        "Matches": [home_wins, draws, away_wins]
    })

    fig = px.pie(
        outcome_data,
        names="Outcome",
        values="Matches",
        hole=0.58,
        color="Outcome",
        color_discrete_map={
            "Home Wins": "#10B981",
            "Draws": "#8B5CF6",
            "Away Wins": "#F97316"
        },
        title="Home Win vs Draw vs Away Win"
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    st.plotly_chart(
        style_chart(fig, 390),
        use_container_width=True
    )

with col2:

    st.markdown("### Outcome Breakdown")

    render_kpi(
        "Home Wins",
        f"{home_win_rate:.1f}%",
        f"{home_wins:,} matches",
        "🏠",
        "linear-gradient(135deg,#087F5B,#10B981)"
    )

    st.markdown("<div style='height:12px'></div>",
                unsafe_allow_html=True)

    render_kpi(
        "Draws",
        f"{draw_rate:.1f}%",
        f"{draws:,} matches",
        "🤝",
        "linear-gradient(135deg,#6336B8,#9561E8)"
    )

    st.markdown("<div style='height:12px'></div>",
                unsafe_allow_html=True)

    render_kpi(
        "Away Wins",
        f"{away_win_rate:.1f}%",
        f"{away_wins:,} matches",
        "✈️",
        "linear-gradient(135deg,#C45119,#ED8730)"
    )


# ---------------- GOAL COMPARISON ----------------

st.divider()

st.subheader("🥅 Home vs Away Goal Performance")

goal_data = pd.DataFrame({
    "Venue": ["Home Teams", "Away Teams"],
    "Average Goals": [
        avg_home_goals,
        avg_away_goals
    ]
})

fig = px.bar(
    goal_data,
    x="Venue",
    y="Average Goals",
    color="Venue",
    text_auto=".2f",
    color_discrete_map={
        "Home Teams": "#0EA5E9",
        "Away Teams": "#A855F7"
    },
    title="Average Goals per Match"
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    showlegend=False,
    yaxis_title="Average Goals",
    xaxis_title=""
)

st.plotly_chart(
    style_chart(fig, 430),
    use_container_width=True
)


# ---------------- SEASON-WISE ADVANTAGE ----------------

st.divider()

st.subheader("📈 Home Advantage Across Seasons")

season_data = (
    filtered.groupby(
        ["season_start_year", "league_shortcut"]
    )
    .agg(
        home_goals=("home_goals_ft", "mean"),
        away_goals=("away_goals_ft", "mean"),
        home_wins=(
            "result",
            lambda x: (x == "Home Win").sum()
        ),
        matches=("match_id", "count")
    )
    .reset_index()
)

season_data["home_win_rate"] = (
    season_data["home_wins"]
    / season_data["matches"]
    * 100
)

season_data["goal_advantage"] = (
    season_data["home_goals"]
    - season_data["away_goals"]
)

season_data["League"] = (
    season_data["league_shortcut"]
    .map(league_labels)
    .fillna(season_data["league_shortcut"])
)

fig = px.line(
    season_data,
    x="season_start_year",
    y="goal_advantage",
    color="League",
    markers=True,
    line_shape="spline",
    title="Home Goal Advantage by Season",
    labels={
        "season_start_year": "Season Start Year",
        "goal_advantage": "Home Goal Advantage",
        "League": "League"
    },
    color_discrete_sequence=["#38BDF8", "#C084FC"]
)

fig.add_hline(
    y=0,
    line_dash="dash",
    line_color="rgba(255,255,255,0.4)"
)

st.plotly_chart(
    style_chart(fig, 450),
    use_container_width=True
)


# ---------------- LEAGUE COMPARISON ----------------

st.divider()

st.subheader("🏆 League Comparison")

league_data = (
    filtered.groupby("league_shortcut")
    .agg(
        home_goals=("home_goals_ft", "mean"),
        away_goals=("away_goals_ft", "mean"),
        matches=("match_id", "count")
    )
    .reset_index()
)

league_data["goal_advantage"] = (
    league_data["home_goals"]
    - league_data["away_goals"]
)

league_data["League"] = (
    league_data["league_shortcut"]
    .map(league_labels)
    .fillna(league_data["league_shortcut"])
)

fig = px.bar(
    league_data,
    x="League",
    y="goal_advantage",
    color="League",
    text_auto=".2f",
    color_discrete_sequence=["#0EA5E9", "#A855F7"],
    title="Home Goal Advantage by League"
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    showlegend=False,
    yaxis_title="Goal Advantage",
    xaxis_title=""
)

st.plotly_chart(
    style_chart(fig, 400),
    use_container_width=True
)


# ---------------- TEAM-WISE PERFORMANCE ----------------

st.divider()

st.subheader("⭐ Team-wise Home Performance")

team_data = (
    filtered.groupby(
        ["home_team_id", "home_team"]
    )
    .agg(
        matches=("match_id", "count"),
        goals_scored=("home_goals_ft", "mean"),
        goals_conceded=("away_goals_ft", "mean"),
        home_wins=(
            "result",
            lambda x: (x == "Home Win").sum()
        )
    )
    .reset_index()
)

team_data["home_win_rate"] = (
    team_data["home_wins"]
    / team_data["matches"]
    * 100
)

team_data["team_goal_advantage"] = (
    team_data["goals_scored"]
    - team_data["goals_conceded"]
)

team_data = team_data.sort_values(
    "home_win_rate",
    ascending=False
)

fig = px.bar(
    team_data.head(15).sort_values("home_win_rate"),
    x="home_win_rate",
    y="home_team",
    orientation="h",
    color="home_win_rate",
    text=team_data.head(15).sort_values(
        "home_win_rate"
    )["home_win_rate"].map(lambda x: f"{x:.1f}%"),
    color_continuous_scale=["#155E75", "#0EA5E9", "#67E8F9"],
    title="Top 15 Teams by Home Win Rate",
    labels={
        "home_win_rate": "Home Win Rate (%)",
        "home_team": "Team"
    }
)

fig.update_traces(
    textposition="outside",
    cliponaxis=False
)

fig.update_layout(
    coloraxis_showscale=False,
    xaxis_range=[0, 110],
    yaxis_title=""
)

st.plotly_chart(
    style_chart(fig, 550),
    use_container_width=True
)


# ---------------- SEASON STATISTICS TABLE ----------------

st.divider()

st.subheader("📋 Season-wise Statistics")

display_season = season_data[[
    "season_start_year",
    "League",
    "matches",
    "home_goals",
    "away_goals",
    "home_win_rate",
    "goal_advantage"
]].copy()

display_season.columns = [
    "Season",
    "League",
    "Matches",
    "Average Home Goals",
    "Average Away Goals",
    "Home Win Rate (%)",
    "Goal Advantage"
]

st.dataframe(
    display_season,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Average Home Goals": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Average Away Goals": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Home Win Rate (%)": st.column_config.NumberColumn(
            format="%.1f%%"
        ),
        "Goal Advantage": st.column_config.NumberColumn(
            format="%+.2f"
        )
    }
)


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "Bundesliga Match Intelligence | "
    "Home Advantage Analytics"
)