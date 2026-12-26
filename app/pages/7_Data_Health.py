
import pandas as pd
import plotly.express as px
import streamlit as st

from sqlalchemy import inspect, text

from db import get_engine
from theme import apply_theme


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Data Health | Bundesliga",
    page_icon="🩺",
    layout="wide"
)

apply_theme()

engine = get_engine()


# ==================================================
# ELITE PAGE STYLING
# ==================================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* HERO */
.health-hero {
    background: linear-gradient(
        120deg,
        #172554,
        #312E81,
        #581C87
    );
    padding: 32px 35px;
    border-radius: 20px;
    border: 1px solid rgba(255,255,255,0.14);
    margin-bottom: 28px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}

.health-hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 850;
    margin-bottom: 10px;
}

.health-hero p {
    color: #DCE5FF;
    font-size: 15px;
    margin: 0;
}

/* SECTION HEADINGS */
.section-heading {
    font-size: 23px;
    font-weight: 800;
    color: #F8FAFC;
    margin-top: 20px;
    margin-bottom: 18px;
}

/* KPI CARDS */
.health-kpi {
    padding: 22px;
    border-radius: 16px;
    min-height: 145px;
    color: white;
    border: 1px solid rgba(255,255,255,0.18);
    box-shadow: 0 8px 22px rgba(0,0,0,0.2);
    transition: transform 0.2s ease;
}

.health-kpi:hover {
    transform: translateY(-4px);
}

.kpi-label {
    font-size: 12px;
    font-weight: 750;
    letter-spacing: 1px;
}

.kpi-value {
    font-size: 32px;
    font-weight: 850;
    margin-top: 18px;
}

.kpi-note {
    font-size: 12px;
    margin-top: 7px;
    opacity: 0.85;
}

/* KPI COLORS */
.kpi-blue {
    background: linear-gradient(135deg,#1769E8,#398BFA);
}

.kpi-purple {
    background: linear-gradient(135deg,#7028D9,#A855F7);
}

.kpi-green {
    background: linear-gradient(135deg,#07845F,#10B981);
}

.kpi-orange {
    background: linear-gradient(135deg,#D65A12,#F59E0B);
}

.kpi-cyan {
    background: linear-gradient(135deg,#087EAA,#22B8CF);
}

/* TABLE */
div[data-testid="stDataFrame"] {
    border: 1px solid rgba(148,163,184,0.22);
    border-radius: 12px;
    overflow: hidden;
}

/* FILTERS */
div[data-baseweb="select"] > div {
    border-radius: 10px;
}

/* EXPANDER */
div[data-testid="stExpander"] {
    border: 1px solid rgba(148,163,184,0.2);
    border-radius: 12px;
}

/* DOWNLOAD BUTTON */
.stDownloadButton button {
    background: linear-gradient(90deg,#1769FF,#7545DC);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# REUSABLE FUNCTIONS
# ==================================================

def section(title):
    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )


def render_kpi(column, title, value, note, icon, color):

    column.markdown(
        f"""
        <div class="health-kpi {color}">
        <div style="
        display:flex;
        justify-content:space-between;
        align-items:center;
        ">
        <span class="kpi-label">{title.upper()}</span>
        <span style="font-size:24px;">{icon}</span>
        </div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def style_chart(fig, height=430):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial",
            color="#DCE6F5"
        ),
        height=height,
        margin=dict(l=20, r=25, t=65, b=35),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )

    return fig


# ==================================================
# HERO HEADER
# ==================================================

st.markdown("""
<div class="health-hero">
    <h1>🩺 Bundesliga Data Health</h1>
    <p>
        Monitor database integrity, match coverage, ELO records
        and the reliability of your football analytics pipeline.
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# LOAD DATABASE INFORMATION
# ==================================================

@st.cache_data(ttl=300)
def load_database_health():

    db_engine = get_engine()
    inspector = inspect(db_engine)

    tables = inspector.get_table_names(schema="public")

    table_records = []

    with db_engine.connect() as conn:

        for table in tables:

            # Table names are quoted and escaped before use.
            safe_table = table.replace('"', '""')

            count = conn.execute(
                text(
                    f'SELECT COUNT(*) FROM public."{safe_table}"'
                )
            ).scalar_one()

            table_records.append({
                "Table": table,
                "Records": int(count)
            })

    return tables, pd.DataFrame(
        table_records,
        columns=["Table", "Records"]
    )


try:

    tables, table_df = load_database_health()

except Exception as error:

    st.error("Unable to inspect the PostgreSQL database.")
    st.exception(error)
    st.stop()


# ==================================================
# DATABASE OVERVIEW
# ==================================================

section("🗄️ Database Overview")

total_tables = len(table_df)

total_records = (
    int(table_df["Records"].sum())
    if not table_df.empty
    else 0
)

c1, c2, c3 = st.columns(3)

render_kpi(
    c1,
    "Database Tables",
    f"{total_tables:,}",
    "Public database tables",
    "🗂️",
    "kpi-blue"
)

render_kpi(
    c2,
    "Total Records",
    f"{total_records:,}",
    "Records across inspected tables",
    "📊",
    "kpi-purple"
)

render_kpi(
    c3,
    "Database Connection",
    "Connected",
    "PostgreSQL connection available",
    "🟢",
    "kpi-green"
)


# ==================================================
# TABLE INVENTORY
# ==================================================

st.divider()

section("📋 Database Table Inventory")

if not table_df.empty:

    inventory = table_df.sort_values(
        "Records",
        ascending=False
    )

    st.dataframe(
        inventory,
        use_container_width=True,
        hide_index=True,
        height=300
    )

    fig = px.bar(
        inventory.sort_values("Records"),
        x="Records",
        y="Table",
        orientation="h",
        color="Records",
        color_continuous_scale=[
            "#172554",
            "#2563EB",
            "#38BDF8",
            "#A78BFA"
        ],
        title="Records Stored by Database Table"
    )

    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Number of Records",
        yaxis_title=""
    )

    st.plotly_chart(
        style_chart(
            fig,
            max(400, len(table_df) * 38)
        ),
        use_container_width=True
    )

else:

    st.warning("No public database tables were found.")


# ==================================================
# MATCH DATA QUALITY
# ==================================================

st.divider()

section("🔍 Match Data Quality")

if "fact_match" not in tables:

    st.warning("The fact_match table was not found.")

else:

    @st.cache_data(ttl=300)
    def load_match_quality():

        query = """
            SELECT
                COUNT(*) AS total_matches,

                COUNT(*) FILTER (
                    WHERE is_finished = TRUE
                ) AS completed_matches,

                COUNT(*) FILTER (
                    WHERE is_finished = FALSE
                ) AS unfinished_matches,

                COUNT(*) FILTER (
                    WHERE match_id IS NULL
                ) AS missing_match_ids,

                COUNT(*) FILTER (
                    WHERE kickoff_utc IS NULL
                ) AS missing_dates,

                COUNT(*) FILTER (
                    WHERE home_team_id IS NULL
                       OR away_team_id IS NULL
                ) AS missing_team_ids,

                COUNT(*) FILTER (
                    WHERE league_shortcut IS NULL
                ) AS missing_leagues,

                COUNT(*) FILTER (
                    WHERE season_start_year IS NULL
                ) AS missing_seasons,

                COUNT(*) FILTER (
                    WHERE is_finished = TRUE
                      AND (
                          home_goals_ft IS NULL
                          OR away_goals_ft IS NULL
                      )
                ) AS completed_matches_missing_goals,

                COUNT(*) FILTER (
                    WHERE home_team_id = away_team_id
                ) AS same_team_matches

            FROM fact_match
        """

        with get_engine().connect() as conn:
            return pd.read_sql(
                text(query),
                conn
            ).iloc[0]


    @st.cache_data(ttl=300)
    def load_duplicate_count():

        query = """
            SELECT COUNT(*)
            FROM (
                SELECT match_id
                FROM fact_match
                WHERE match_id IS NOT NULL
                GROUP BY match_id
                HAVING COUNT(*) > 1
            ) duplicates
        """

        with get_engine().connect() as conn:
            return conn.execute(
                text(query)
            ).scalar_one()


    try:

        quality = load_match_quality()
        duplicate_count = load_duplicate_count()

        q1, q2, q3 = st.columns(3)

        render_kpi(
            q1,
            "Total Matches",
            f"{int(quality['total_matches']):,}",
            "Match records in fact_match",
            "⚽",
            "kpi-blue"
        )

        render_kpi(
            q2,
            "Completed Matches",
            f"{int(quality['completed_matches']):,}",
            "Matches with finished status",
            "🏆",
            "kpi-green"
        )

        render_kpi(
            q3,
            "Unfinished Matches",
            f"{int(quality['unfinished_matches']):,}",
            "Matches not marked completed",
            "📅",
            "kpi-orange"
        )

        checks = {
            "Missing Match IDs": int(
                quality["missing_match_ids"]
            ),
            "Missing Kickoff Dates": int(
                quality["missing_dates"]
            ),
            "Missing Team IDs": int(
                quality["missing_team_ids"]
            ),
            "Missing League Values": int(
                quality["missing_leagues"]
            ),
            "Missing Season Values": int(
                quality["missing_seasons"]
            ),
            "Completed Matches Missing Goals": int(
                quality["completed_matches_missing_goals"]
            ),
            "Matches with Same Home and Away Team": int(
                quality["same_team_matches"]
            ),
            "Duplicate Match IDs": int(duplicate_count)
        }

        check_df = pd.DataFrame({
            "Quality Check": list(checks.keys()),
            "Issue Count": list(checks.values())
        })

        st.markdown("### Data Quality Checks")

        st.dataframe(
            check_df,
            use_container_width=True,
            hide_index=True
        )

        issue_count = sum(checks.values())

        if issue_count == 0:

            st.success(
                "All match data quality checks passed!"
            )

        else:

            st.warning(
                f"{issue_count:,} data quality issue(s) detected. "
                "Review the checks above."
            )

    except Exception as error:

        st.error("Unable to calculate match data quality.")
        st.exception(error)


# ==================================================
# SEASON AND LEAGUE COVERAGE
# ==================================================

st.divider()

section("📈 Season and League Coverage")


@st.cache_data(ttl=300)
def load_season_coverage():

    query = """
        SELECT
            league_shortcut,
            season_start_year,
            COUNT(*) AS total_matches,

            COUNT(*) FILTER (
                WHERE is_finished = TRUE
            ) AS completed_matches,

            COUNT(*) FILTER (
                WHERE is_finished = FALSE
            ) AS unfinished_matches

        FROM fact_match

        GROUP BY league_shortcut, season_start_year

        ORDER BY season_start_year DESC, league_shortcut
    """

    with get_engine().connect() as conn:
        return pd.read_sql(text(query), conn)


if "fact_match" in tables:

    try:

        coverage = load_season_coverage()

        st.dataframe(
            coverage,
            use_container_width=True,
            hide_index=True,
            height=350
        )

        fig = px.line(
            coverage.sort_values("season_start_year"),
            x="season_start_year",
            y="completed_matches",
            color="league_shortcut",
            markers=True,
            line_shape="spline",
            color_discrete_sequence=[
                "#38BDF8",
                "#A78BFA"
            ],
            title="Completed Matches Across Seasons"
        )

        fig.update_layout(
            xaxis_title="Season Start Year",
            yaxis_title="Completed Matches",
            legend_title="League"
        )

        st.plotly_chart(
            style_chart(fig, 430),
            use_container_width=True
        )

    except Exception as error:

        st.warning("Unable to load season coverage.")
        st.exception(error)


# ==================================================
# ELO TABLE HEALTH
# ==================================================

st.divider()

section("⚽ ELO Rating Data Health")

elo_tables = [
    table for table in tables
    if "elo" in table.lower()
]

if elo_tables:

    elo_data = table_df[
        table_df["Table"].isin(elo_tables)
    ].sort_values(
        "Records",
        ascending=False
    )

    st.dataframe(
        elo_data,
        use_container_width=True,
        hide_index=True
    )

    total_elo_records = int(
        elo_data["Records"].sum()
    )

    st.success(
        f"Found {len(elo_tables)} ELO-related table(s) "
        f"containing {total_elo_records:,} records."
    )

else:

    st.warning("No ELO-related tables were found.")


# ==================================================
# DATABASE SCHEMA EXPLORER
# ==================================================

st.divider()

section("🔧 Database Schema Explorer")

if tables:

    selected_table = st.selectbox(
        "Select a database table",
        options=tables
    )

    if selected_table:

        inspector = inspect(engine)

        columns = inspector.get_columns(
            selected_table,
            schema="public"
        )

        schema_df = pd.DataFrame([
            {
                "Column": column["name"],
                "Data Type": str(column["type"]),
                "Nullable": column["nullable"],
                "Primary Key": column.get(
                    "primary_key",
                    False
                )
            }
            for column in columns
        ])

        st.dataframe(
            schema_df,
            use_container_width=True,
            hide_index=True
        )

        with st.expander("View table details"):

            st.write(f"**Table:** {selected_table}")
            st.write(f"**Total Columns:** {len(columns)}")

else:

    st.warning("No database tables available for inspection.")


# ==================================================
# PIPELINE HEALTH SUMMARY
# ==================================================

st.divider()

section("🚀 Pipeline Health Summary")

st.info(
    "This dashboard provides database-level health checks. "
    "A successful connection and populated tables do not "
    "by themselves guarantee that every pipeline stage is correct."
)

if "fact_match" in tables:
    st.success("Match fact table detected.")

if "elo_rating" in tables:
    st.success("ELO rating table detected.")

if "sim_results" in tables:
    st.success("Simulation results table detected.")

st.markdown("""
<div style="
    background:linear-gradient(110deg,#172554,#312E81);
    padding:20px;
    border-radius:14px;
    text-align:center;
    border:1px solid rgba(255,255,255,0.12);
">
    <div style="
        color:white;
        font-size:17px;
        font-weight:800;
    ">
        ⚽ Bundesliga Match Intelligence
    </div>
    <div style="
        color:#CBD5E1;
        font-size:12px;
        margin-top:7px;
    ">
        Data Health & Pipeline Monitoring
    </div>
</div>
""", unsafe_allow_html=True)
