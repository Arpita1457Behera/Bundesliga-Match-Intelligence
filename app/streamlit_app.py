import textwrap

import pandas as pd
import streamlit as st

from config import APP_TITLE, APP_ICON, PAGE_LAYOUT
from db import test_connection, run_query
from theme import apply_theme


st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout=PAGE_LAYOUT,
    initial_sidebar_state="expanded"
)

apply_theme()


# ---------------- SIDEBAR ----------------

st.sidebar.title("⚽ Bundesliga")
st.sidebar.caption("Match Intelligence Platform")
st.sidebar.divider()
st.sidebar.success("Analytics Dashboard")

# ---------------- HEADER ----------------

st.title("⚽ Bundesliga Match Intelligence")
st.markdown(
    "Your central hub for football statistics, "
    "match predictions and league analytics."
)

st.divider()

# ---------------- DATABASE STATUS ----------------

connected, message = test_connection()

if not connected:
    st.error("Database connection failed")
    st.code(message)
    st.stop()

st.success("PostgreSQL connected successfully")

# ---------------- KPI QUERIES ----------------

try:
    match_stats = run_query("""
        SELECT
            COUNT(*) AS total_matches,
            COUNT(*) FILTER (
                WHERE is_finished = TRUE
            ) AS completed_matches,
            COUNT(*) FILTER (
                WHERE is_finished = FALSE
            ) AS upcoming_matches
        FROM fact_match
    """)

    team_stats = run_query("""
        SELECT COUNT(*) AS total_teams
        FROM dim_team
    """)

    league_stats = run_query("""
        SELECT COUNT(*) AS total_leagues
        FROM dim_league
    """)

    total_matches = int(match_stats.iloc[0]["total_matches"])
    completed_matches = int(match_stats.iloc[0]["completed_matches"])
    upcoming_matches = int(match_stats.iloc[0]["upcoming_matches"])
    total_teams = int(team_stats.iloc[0]["total_teams"])
    total_leagues = int(league_stats.iloc[0]["total_leagues"])

    
    # ---------------- KPI CARDS ----------------

    st.subheader("League Overview")

    kpi_data = [
        {
            "title": "TOTAL MATCHES",
            "value": f"{total_matches:,}",
            "subtitle": "Matches in database",
            "icon": "⚽",
            "gradient": "linear-gradient(135deg, #155EEF, #3985FF)",
            "glow": "rgba(57,133,255,0.25)"
        },
        {
            "title": "COMPLETED MATCHES",
            "value": f"{completed_matches:,}",
            "subtitle": "Finished fixtures",
            "icon": "🏆",
            "gradient": "linear-gradient(135deg, #7028D9, #A855F7)",
            "glow": "rgba(168,85,247,0.25)"
        },
        {
            "title": "UPCOMING MATCHES",
            "value": f"{upcoming_matches:,}",
            "subtitle": "Remaining fixtures",
            "icon": "📅",
            "gradient": "linear-gradient(135deg, #047857, #10B981)",
            "glow": "rgba(16,185,129,0.25)"
        },
        {
            "title": "TEAMS",
            "value": f"{total_teams:,}",
            "subtitle": "Across both leagues",
            "icon": "👥",
            "gradient": "linear-gradient(135deg, #C05A13, #F59E0B)",
            "glow": "rgba(245,158,11,0.25)"
        }
    ]

    columns = st.columns(4, gap="medium")

    
    
    for column, item in zip(columns, kpi_data):
        with column:
            card_html = f"""
    <div style="background:{item['gradient']};padding:16px 18px;border-radius:14px;min-height:125px;box-shadow:0 8px 20px {item['glow']};border:1px solid rgba(255,255,255,0.2);">
    <div style="display:flex;justify-content:space-between;align-items:center;">
    <span style="color:white;font-size:13px;font-weight:700;letter-spacing:1px;">{item['title']}</span>
    <span style="font-size:25px;">{item['icon']}</span>
    </div>
    <div style="color:white;font-size:30px;font-weight:850;margin-top:12px;">{item['value']}</div>
    <div style="color:rgba(255,255,255,0.85);font-size:12px;margin-top:5px;">{item['subtitle']}</div>
    </div>
    """
            st.markdown(card_html, unsafe_allow_html=True)

    st.caption(f"Leagues available: {total_leagues}")
    st.divider()



    # ---------------- RECENT MATCHES ----------------

    st.subheader("Recent Matches")

    recent_matches = run_query("""
        SELECT
            m.kickoff_utc,
            l.league_name,
            ht.team_name AS home_team,
            at.team_name AS away_team,
            m.home_goals_ft,
            m.away_goals_ft,
            m.is_finished
        FROM fact_match m
        JOIN dim_league l
            ON m.league_shortcut = l.league_shortcut
        JOIN dim_team ht
            ON m.home_team_id = ht.team_id
        JOIN dim_team at
            ON m.away_team_id = at.team_id
        WHERE m.is_finished = TRUE
        ORDER BY m.kickoff_utc DESC
        LIMIT 10
    """)

    if not recent_matches.empty:
        recent_matches["kickoff_utc"] = pd.to_datetime(
            recent_matches["kickoff_utc"]
        ).dt.strftime("%d %b %Y")

        recent_matches = recent_matches.rename(columns={
            "kickoff_utc": "Date",
            "league_name": "League",
            "home_team": "Home Team",
            "away_team": "Away Team",
            "home_goals_ft": "Home Goals",
            "away_goals_ft": "Away Goals"
        })

        st.dataframe(
            recent_matches[
                ["Date", "League", "Home Team", "Home Goals",
                 "Away Goals", "Away Team"]
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No completed matches found.")

except Exception as error:
    st.error("Unable to load dashboard statistics.")
    st.exception(error)

st.divider()

st.caption("Bundesliga Match Intelligence | Powered by PostgreSQL")
