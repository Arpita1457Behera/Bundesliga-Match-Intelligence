
import streamlit as st
import pandas as pd
import plotly.express as px

from db import run_query
from theme import apply_theme


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Team Profile | Bundesliga",
    page_icon="🏟️",
    layout="wide"
)

apply_theme()


# ==================================================
# ELITE PAGE STYLING
# ==================================================

st.markdown("""
<style>

.block-container {
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

/* HERO */
.team-hero {
    background: linear-gradient(
        120deg,
        #14213D,
        #243B65 55%,
        #392B70
    );
    padding: 32px 35px;
    border-radius: 18px;
    border: 1px solid rgba(255,255,255,0.12);
    margin-bottom: 30px;
    box-shadow: 0 10px 35px rgba(0,0,0,0.2);
}

.team-hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 850;
    margin: 0;
}

.team-hero p {
    color: #C5D2E8;
    font-size: 16px;
    margin-top: 10px;
}

/* SECTION HEADINGS */
.section-heading {
    color: #F1F5F9;
    font-size: 23px;
    font-weight: 750;
    margin-top: 20px;
    margin-bottom: 18px;
}

/* KPI CARDS */
.team-kpi {
    padding: 21px;
    min-height: 140px;
    border-radius: 16px;
    color: white;
    border: 1px solid rgba(255,255,255,0.17);
    box-shadow: 0 8px 24px rgba(0,0,0,0.2);
    transition: all 0.25s ease;
}

.team-kpi:hover {
    transform: translateY(-5px);
    box-shadow: 0 14px 30px rgba(60,120,255,0.2);
}

.kpi-label {
    font-size: 12px;
    font-weight: 750;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.kpi-value {
    font-size: 34px;
    font-weight: 850;
    margin-top: 15px;
}

.kpi-note {
    font-size: 12px;
    margin-top: 5px;
    opacity: 0.85;
}

/* CARD COLORS */
.kpi-blue {
    background: linear-gradient(135deg, #1769FF, #4895FF);
}

.kpi-purple {
    background: linear-gradient(135deg, #7028D9, #A855F7);
}

.kpi-green {
    background: linear-gradient(135deg, #07845F, #10B981);
}

.kpi-orange {
    background: linear-gradient(135deg, #D65A12, #F59E0B);
}

.kpi-red {
    background: linear-gradient(135deg, #BE3455, #F05270);
}

.kpi-cyan {
    background: linear-gradient(135deg, #087EAA, #22B8CF);
}

.kpi-indigo {
    background: linear-gradient(135deg, #4338CA, #818CF8);
}

.kpi-pink {
    background: linear-gradient(135deg, #BE185D, #EC4899);
}

/* FILTER CONTAINER */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: rgba(148,163,184,0.25);
    border-radius: 15px;
}

/* TABLE */
div[data-testid="stDataFrame"] {
    border: 1px solid rgba(148,163,184,0.2);
    border-radius: 12px;
    overflow: hidden;
}

/* DOWNLOAD BUTTON */
.stDownloadButton button {
    background: linear-gradient(90deg, #1769FF, #7545DC);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    padding: 10px 22px;
}

.stDownloadButton button:hover {
    color: white;
    border: 1px solid #A5B4FC;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# HERO HEADER
# ==================================================

st.markdown("""
<div class="team-hero">
    <h1>🏟️ Bundesliga Team Profile</h1>
    <p>
        Discover team performance, scoring records,
        match results and seasonal statistics.
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# HELPER FUNCTION FOR KPI CARDS
# ==================================================

def show_kpi(label, value, note, color, icon):

    st.markdown(f"""
    <div class="team-kpi {color}">
    <div style="
    display:flex;
    justify-content:space-between;
    align-items:center;
    ">
    <span class="kpi-label">{label}</span>
    <span style="font-size:25px;">{icon}</span>
    </div>
    <div class="kpi-value">{value}</div>
    <div class="kpi-note">{note}</div>
    </div>""", unsafe_allow_html=True)


# ==================================================
# MAIN APPLICATION
# ==================================================

try:

    # --------------------------------------------------
    # LOAD FILTER OPTIONS
    # --------------------------------------------------

    teams = run_query("""
        SELECT team_id, team_name
        FROM dim_team
        ORDER BY team_name
    """)

    seasons = run_query("""
        SELECT DISTINCT season_start_year
        FROM fact_match
        ORDER BY season_start_year DESC
    """)

    leagues = run_query("""
        SELECT league_shortcut, league_name
        FROM dim_league
        ORDER BY tier
    """)

    if teams.empty or seasons.empty or leagues.empty:
        st.warning("Required team, season or league data is missing.")
        st.stop()


    # --------------------------------------------------
    # FILTER PANEL
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">🎯 Team Selection</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):

        col1, col2, col3 = st.columns(3)

        with col1:
            team_name = st.selectbox(
                "Select Team",
                teams["team_name"].tolist()
            )

        with col2:
            season = st.selectbox(
                "Select Season",
                [int(x) for x in seasons["season_start_year"]]
            )

        with col3:
            league_name = st.selectbox(
                "Select League",
                leagues["league_name"].tolist()
            )


    # --------------------------------------------------
    # SELECTED VALUES
    # --------------------------------------------------

    team_id = int(
        teams.loc[
            teams["team_name"] == team_name,
            "team_id"
        ].iloc[0]
    )

    league_code = leagues.loc[
        leagues["league_name"] == league_name,
        "league_shortcut"
    ].iloc[0]


    # --------------------------------------------------
    # LOAD MATCH DATA
    # --------------------------------------------------

    matches = run_query("""
        SELECT
            m.match_id,
            m.kickoff_utc,
            m.matchday,
            ht.team_name AS home_team,
            at.team_name AS away_team,
            m.home_team_id,
            m.away_team_id,
            m.home_goals_ft,
            m.away_goals_ft
        FROM fact_match m
        JOIN dim_team ht
            ON m.home_team_id = ht.team_id
        JOIN dim_team at
            ON m.away_team_id = at.team_id
        WHERE
            m.season_start_year = :season
            AND m.league_shortcut = :league
            AND m.is_finished = TRUE
            AND (
                m.home_team_id = :team_id
                OR m.away_team_id = :team_id
            )
        ORDER BY m.kickoff_utc
    """, {
        "season": season,
        "league": league_code,
        "team_id": team_id
    })


    # --------------------------------------------------
    # TEAM HEADER
    # --------------------------------------------------

    st.markdown("---")

    st.markdown(f"""
    <div style="
    background:linear-gradient(120deg,#172554,#312E81);
    padding:22px 26px;
    border-radius:15px;
    border:1px solid rgba(255,255,255,0.12);
    margin-bottom:22px;
    ">
    <div style="
    color:#A5B4FC;
    font-size:12px;
    font-weight:750;
    letter-spacing:1.5px;
    ">
    SELECTED CLUB
    </div>
    <div style="
    color:white;
    font-size:29px;
    font-weight:850;
    margin-top:8px;
">
    ⚽ {team_name}
    </div>
    <div style="
    color:#CBD5E1;
    margin-top:5px;
">
    {league_name} | {season}-{season + 1}
    </div>
</div>""", unsafe_allow_html=True)


    if matches.empty:
        st.info(
            "No completed matches found for this team, "
            "league and season. Try another selection."
        )
        st.stop()


    # ==================================================
    # PERFORMANCE CALCULATIONS
    # ==================================================

    matches["goals_for"] = matches.apply(
        lambda r: (
            r["home_goals_ft"]
            if r["home_team_id"] == team_id
            else r["away_goals_ft"]
        ),
        axis=1
    )

    matches["goals_against"] = matches.apply(
        lambda r: (
            r["away_goals_ft"]
            if r["home_team_id"] == team_id
            else r["home_goals_ft"]
        ),
        axis=1
    )

    matches["result"] = matches.apply(
        lambda r: (
            "Win" if r["goals_for"] > r["goals_against"]
            else "Loss" if r["goals_for"] < r["goals_against"]
            else "Draw"
        ),
        axis=1
    )


    # --------------------------------------------------
    # CALCULATE STATISTICS
    # --------------------------------------------------

    total_matches = len(matches)

    wins = int((matches["result"] == "Win").sum())
    draws = int((matches["result"] == "Draw").sum())
    losses = int((matches["result"] == "Loss").sum())

    goals_for = int(matches["goals_for"].sum())
    goals_against = int(matches["goals_against"].sum())

    goal_difference = goals_for - goals_against

    points = wins * 3 + draws

    win_rate = wins / total_matches * 100

    avg_goals = goals_for / total_matches
    avg_conceded = goals_against / total_matches


    # ==================================================
    # KPI DASHBOARD
    # ==================================================

    st.markdown(
        '<div class="section-heading">📊 Season Performance</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        show_kpi(
            "Matches Played",
            f"{total_matches:,}",
            "Completed fixtures",
            "kpi-blue",
            "⚽"
        )

    with c2:
        show_kpi(
            "Points",
            f"{points:,}",
            "League points earned",
            "kpi-purple",
            "🏆"
        )

    with c3:
        show_kpi(
            "Win Rate",
            f"{win_rate:.1f}%",
            "Percentage of matches won",
            "kpi-green",
            "📈"
        )

    with c4:
        show_kpi(
            "Goal Difference",
            f"{goal_difference:+d}",
            "Goals scored minus conceded",
            "kpi-orange",
            "🎯"
        )


    st.markdown("<div style='height:15px'></div>", unsafe_allow_html=True)

    c5, c6, c7, c8 = st.columns(4)

    with c5:
        show_kpi(
            "Wins",
            f"{wins}",
            "Victories",
            "kpi-green",
            "🥇"
        )

    with c6:
        show_kpi(
            "Draws",
            f"{draws}",
            "Shared points",
            "kpi-cyan",
            "🤝"
        )

    with c7:
        show_kpi(
            "Losses",
            f"{losses}",
            "Matches lost",
            "kpi-red",
            "📉"
        )

    with c8:
        show_kpi(
            "Goals Scored",
            f"{goals_for}",
            f"{avg_goals:.2f} goals per match",
            "kpi-pink",
            "⚽"
        )


    # ==================================================
    # CHART 1: RESULT DISTRIBUTION
    # ==================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">🏆 Match Result Analysis</div>',
        unsafe_allow_html=True
    )

    result_data = pd.DataFrame({
        "Result": ["Wins", "Draws", "Losses"],
        "Matches": [wins, draws, losses]
    })

    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:

        fig = px.pie(
            result_data,
            names="Result",
            values="Matches",
            hole=0.62,
            color="Result",
            color_discrete_map={
                "Wins": "#10B981",
                "Draws": "#22B8CF",
                "Losses": "#F05270"
            },
            title="Win / Draw / Loss Distribution"
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
            marker=dict(line=dict(color="#111827", width=2))
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            title_font_size=17,
            legend_title_text="Match Result",
            margin=dict(t=65, b=20, l=20, r=20),
            height=380
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


    # ==================================================
    # GOAL STATISTICS
    # ==================================================

    with col_chart2:

        goal_summary = pd.DataFrame({
            "Metric": ["Goals Scored", "Goals Conceded"],
            "Goals": [goals_for, goals_against]
        })

        fig_goals = px.bar(
            goal_summary,
            x="Metric",
            y="Goals",
            color="Metric",
            text="Goals",
            color_discrete_map={
                "Goals Scored": "#3B82F6",
                "Goals Conceded": "#F97316"
            },
            title="Scoring vs Conceding"
        )

        fig_goals.update_traces(
            textposition="outside",
            marker_line_width=0
        )

        fig_goals.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            title_font_size=17,
            showlegend=False,
            yaxis_title="Total Goals",
            xaxis_title="",
            margin=dict(t=65, b=35, l=20, r=20),
            height=380
        )

        st.plotly_chart(
            fig_goals,
            use_container_width=True
        )


    # ==================================================
    # GOAL PERFORMANCE BY MATCHDAY
    # ==================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">📈 Goal Performance by Matchday</div>',
        unsafe_allow_html=True
    )

    goal_data = matches[[
        "matchday",
        "goals_for",
        "goals_against"
    ]].copy()

    goal_data = goal_data.rename(columns={
        "matchday": "Matchday",
        "goals_for": "Goals Scored",
        "goals_against": "Goals Conceded"
    })

    goal_data = goal_data.dropna(subset=["Matchday"])

    goal_data["Matchday"] = goal_data["Matchday"].astype(int)

    goal_data = goal_data.groupby(
        "Matchday",
        as_index=False
    ).sum(numeric_only=True)

    goal_long = goal_data.melt(
        id_vars="Matchday",
        var_name="Metric",
        value_name="Goals"
    )

    fig2 = px.bar(
        goal_long,
        x="Matchday",
        y="Goals",
        color="Metric",
        barmode="group",
        color_discrete_map={
            "Goals Scored": "#3B82F6",
            "Goals Conceded": "#F97316"
        },
        title="Goals Scored vs Conceded Across Matchdays"
    )

    fig2.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        title_font_size=17,
        xaxis_title="Matchday",
        yaxis_title="Goals",
        margin=dict(t=65, b=35, l=20, r=20),
        height=430,
        legend_title_text=""
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )


    # ==================================================
    # RECENT FORM
    # ==================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">🔥 Recent Team Form</div>',
        unsafe_allow_html=True
    )

    recent = matches.tail(5).copy()

    form_colors = {
        "Win": "#10B981",
        "Draw": "#22B8CF",
        "Loss": "#F05270"
    }

    form_html = """<div style="
    display:flex;
    gap:12px;
    flex-wrap:wrap;
    align-items:center;
    background:rgba(30,41,59,0.65);
    border:1px solid rgba(255,255,255,0.1);
    padding:20px;
    border-radius:15px;">"""

    for _, row in recent.iterrows():

        result = row["result"]
        color = form_colors[result]

        form_html += f"""<div style="
        width:48px;
        height:48px;
        border-radius:13px;
        background:{color};
        display:flex;
        align-items:center;
        justify-content:center;
        color:white;
        font-size:19px;
        font-weight:850;
        box-shadow:0 5px 15px rgba(0,0,0,0.2);
        ">
        {result[0]}</div>zx"""

    form_html += "</div>"

    st.markdown(form_html, unsafe_allow_html=True)

    st.caption(
        "Most recent five completed matches, shown from oldest to newest. "
        "W = Win, D = Draw, L = Loss."
    )


    # ==================================================
    # MATCH HISTORY
    # ==================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">📋 Team Match History</div>',
        unsafe_allow_html=True
    )

    history = matches[[
        "kickoff_utc",
        "matchday",
        "home_team",
        "home_goals_ft",
        "away_goals_ft",
        "away_team",
        "result"
    ]].copy()

    history["kickoff_utc"] = pd.to_datetime(
        history["kickoff_utc"]
    ).dt.strftime("%d %b %Y")

    history = history.rename(columns={
        "kickoff_utc": "Date",
        "matchday": "Matchday",
        "home_team": "Home Team",
        "home_goals_ft": "Home Goals",
        "away_goals_ft": "Away Goals",
        "away_team": "Away Team",
        "result": "Team Result"
    })

    st.dataframe(
        history,
        use_container_width=True,
        hide_index=True,
        height=450
    )

    csv = history.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download Team Match History",
        data=csv,
        file_name=f"{team_name.replace(' ', '_')}_match_history.csv",
        mime="text/csv"
    )

    st.caption(
        f"Showing {total_matches} completed matches "
        f"for {team_name}."
    )


except Exception as error:

    st.error("Unable to load team profile.")
    st.exception(error)
