
import streamlit as st
import pandas as pd

from db import run_query
from theme import apply_theme


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Time Machine | Bundesliga",
    page_icon="📅",
    layout="wide"
)

apply_theme()


# --------------------------------------------------
# PAGE-SPECIFIC STYLING
# --------------------------------------------------

st.markdown("""
<style>

.block-container {
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

/* HERO HEADER */
.hero-banner {
    background: linear-gradient(
        120deg,
        #14213D 0%,
        #243B65 55%,
        #392B70 100%
    );
    padding: 32px 35px;
    border-radius: 18px;
    border: 1px solid rgba(255,255,255,0.12);
    margin-bottom: 30px;
    box-shadow: 0 10px 35px rgba(0,0,0,0.20);
}

.hero-title {
    color: #FFFFFF;
    font-size: 36px;
    font-weight: 800;
    margin-bottom: 8px;
}

.hero-subtitle {
    color: #C5D2E8;
    font-size: 16px;
}

/* SECTION HEADINGS */
.section-heading {
    font-size: 23px;
    font-weight: 750;
    color: #F1F5F9;
    margin-top: 20px;
    margin-bottom: 18px;
}

/* KPI CARDS */
.kpi-card {
    padding: 20px;
    min-height: 135px;
    margin-bottom: 5px;
    border-radius: 16px;
    color: white;
    border: 1px solid rgba(255,255,255,0.18);
    box-shadow: 0 8px 24px rgba(0,0,0,0.18);
    transition: all 0.25s ease;
}

.kpi-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 14px 30px rgba(60,120,255,0.20);
}

.kpi-label {
    font-size: 13px;
    font-weight: 750;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.kpi-value {
    font-size: 34px;
    font-weight: 850;
    margin-top: 17px;
}

.kpi-description {
    font-size: 12px;
    margin-top: 5px;
    opacity: 0.85;
}

.kpi-blue {
    background: linear-gradient(135deg, #1769FF, #4895FF);
}

.kpi-purple {
    background: linear-gradient(135deg, #7028D9, #A855F7);
}

.kpi-orange {
    background: linear-gradient(135deg, #D65A12, #F59E0B);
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

/* FILTER PANEL */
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

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HERO HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero-banner">
    <div class="hero-title">
        📅 Bundesliga Time Machine
    </div>
    <div class="hero-subtitle">
        Explore historical fixtures, revisit legendary matchdays
        and analyse Bundesliga history across both divisions.
    </div>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# LOAD FILTER OPTIONS
# --------------------------------------------------

try:

    leagues = run_query("""
        SELECT league_shortcut, league_name
        FROM dim_league
        ORDER BY tier
    """)

    seasons = run_query("""
        SELECT DISTINCT season_start_year
        FROM fact_match
        ORDER BY season_start_year DESC
    """)

    if leagues.empty or seasons.empty:
        st.warning("No league or season data found.")
        st.stop()

    league_options = {"All Leagues": None}

    for _, row in leagues.iterrows():
        league_options[row["league_name"]] = row["league_shortcut"]

    season_options = ["All Seasons"] + [
        int(year) for year in seasons["season_start_year"]
    ]


    # --------------------------------------------------
    # FILTER PANEL
    # --------------------------------------------------

    st.markdown(
        '<div class="section-heading">🎯 Match Filters</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):

        col1, col2, col3 = st.columns(3)

        with col1:
            selected_league = st.selectbox(
                "Select League",
                list(league_options.keys())
            )

        with col2:
            selected_season = st.selectbox(
                "Select Season",
                season_options
            )

        with col3:
            selected_matchday = st.selectbox(
                "Select Matchday",
                ["All Matchdays"] + list(range(1, 35))
            )

        search_team = st.text_input(
            "🔍 Search Team",
            placeholder="Enter a team name..."
        )

    league_code = league_options[selected_league]

    season_value = (
        None if selected_season == "All Seasons"
        else selected_season
    )

    matchday_value = (
        None if selected_matchday == "All Matchdays"
        else selected_matchday
    )


    # --------------------------------------------------
    # FETCH MATCHES
    # --------------------------------------------------

    matches = run_query("""
        SELECT
            m.match_id,
            m.kickoff_utc,
            l.league_name,
            m.season_start_year,
            m.matchday,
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
        WHERE
    (
        CAST(:league AS TEXT) IS NULL
        OR m.league_shortcut = CAST(:league AS TEXT)
    )
    AND (
        CAST(:season AS INTEGER) IS NULL
        OR m.season_start_year = CAST(:season AS INTEGER)
    )
    AND (
        CAST(:matchday AS INTEGER) IS NULL
        OR m.matchday = CAST(:matchday AS INTEGER)
    )
    AND (
        CAST(:search AS TEXT) = ''
        OR ht.team_name ILIKE CAST(:search_pattern AS TEXT)
        OR at.team_name ILIKE CAST(:search_pattern AS TEXT)
    )
        ORDER BY m.kickoff_utc DESC
    """, {
        "league": league_code,
        "season": season_value,
        "matchday": matchday_value,
        "search": search_team.strip(),
        "search_pattern": f"%{search_team.strip()}%"
    })


    # --------------------------------------------------
    # KPI SUMMARY
    # --------------------------------------------------

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">📊 Historical Match Overview</div>',
        unsafe_allow_html=True
    )

    total = len(matches)

    if total:
        finished = int(
            matches["is_finished"].fillna(False).astype(bool).sum()
        )
    else:
        finished = 0

    other = total - finished

    kpi1, kpi2, kpi3 = st.columns(3)

    with kpi1:
        st.markdown(f"""
        <div class="kpi-card kpi-blue">
            <div class="kpi-label">⚽ Matches Found</div>
            <div class="kpi-value">{total:,}</div>
            <div class="kpi-description">Fixtures matching your filters</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi2:
        st.markdown(f"""
        <div class="kpi-card kpi-purple">
            <div class="kpi-label">🏆 Completed Matches</div>
            <div class="kpi-value">{finished:,}</div>
            <div class="kpi-description">Matches with completed results</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi3:
        st.markdown(f"""
        <div class="kpi-card kpi-orange">
            <div class="kpi-label">📅 Other Matches</div>
            <div class="kpi-value">{other:,}</div>
            <div class="kpi-description">Fixtures not marked completed</div>
        </div>
        """, unsafe_allow_html=True)


    # --------------------------------------------------
    # MATCH HISTORY TABLE
    # --------------------------------------------------

    st.markdown("---")

    st.markdown(
        '<div class="section-heading">⚽ Match History</div>',
        unsafe_allow_html=True
    )

    if not matches.empty:

        display_matches = matches.copy()

        display_matches["kickoff_utc"] = pd.to_datetime(
            display_matches["kickoff_utc"]
        ).dt.strftime("%d %b %Y")

        display_matches["Score"] = display_matches.apply(
            lambda row: (
                f"{int(row['home_goals_ft'])} - "
                f"{int(row['away_goals_ft'])}"
                if pd.notna(row["home_goals_ft"])
                and pd.notna(row["away_goals_ft"])
                else "—"
            ),
            axis=1
        )

        display_matches = display_matches.rename(columns={
            "match_id": "Match ID",
            "kickoff_utc": "Date",
            "league_name": "League",
            "season_start_year": "Season",
            "matchday": "Matchday",
            "home_team": "Home Team",
            "away_team": "Away Team",
            "is_finished": "Completed"
        })

        st.dataframe(
            display_matches[
                [
                    "Match ID",
                    "Date",
                    "League",
                    "Season",
                    "Matchday",
                    "Home Team",
                    "Score",
                    "Away Team",
                    "Completed"
                ]
            ],
            use_container_width=True,
            hide_index=True,
            height=480
        )

        # DOWNLOAD
        csv = display_matches.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇️ Download Match History",
            data=csv,
            file_name="bundesliga_match_history.csv",
            mime="text/csv"
        )

        st.caption(
            f"Showing {total:,} matches based on your selected filters."
        )

    else:
        st.info("No matches found. Try changing your filters.")


except Exception as error:

    st.error("Unable to load historical match data.")
    st.exception(error)
