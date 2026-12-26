import streamlit as st
import pandas as pd
import plotly.express as px

from db import run_query
from theme import apply_theme


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Title Race | Bundesliga",
    page_icon="🏆",
    layout="wide"
)

apply_theme()


# ---------------- CUSTOM COMPONENTS ----------------

def render_hero():
    st.markdown("""
    <div style="
        background: linear-gradient(115deg, #172B65, #54218A);
        padding: 35px 38px;
        border-radius: 20px;
        border: 1px solid rgba(255,255,255,0.13);
        margin-bottom: 30px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.18);
    ">
        <div style="
            color: #D8DFFF;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 2px;
            margin-bottom: 12px;
        ">BUNDESLIGA ANALYTICS / SEASON SIMULATOR</div>
        <div style="
            color: white;
            font-size: 34px;
            font-weight: 850;
            margin-bottom: 12px;
        ">🏆 The Title Race</div>
        <div style="
            color: #E0E7FF;
            font-size: 16px;
        ">
            Explore championship probabilities, expected points,
            European qualification and relegation predictions.
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_kpi(title, value, note, icon, gradient):
    st.markdown(f"""
    <div style="
        background: {gradient};
        padding: 23px;
        border-radius: 17px;
        min-height: 155px;
        border: 1px solid rgba(255,255,255,0.2);
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
    ">
        <div style="
            display: flex;
            justify-content: space-between;
            align-items: center;
        ">
            <span style="
                color: white;
                font-size: 12px;
                font-weight: 800;
                letter-spacing: 1px;
            ">{title.upper()}</span>
            <span style="font-size: 25px;">{icon}</span>
        </div>
        <div style="
            color: white;
            font-size: 25px;
            font-weight: 850;
            margin-top: 20px;
            line-height: 1.3;
            overflow-wrap: anywhere;
        ">{value}</div>
        <div style="
            color: rgba(255,255,255,0.85);
            font-size: 12px;
            margin-top: 8px;
        ">{note}</div>
    </div>
    """, unsafe_allow_html=True)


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
            gridcolor="rgba(255,255,255,0.08)",
            zerolinecolor="rgba(255,255,255,0.1)"
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.08)",
            zerolinecolor="rgba(255,255,255,0.1)"
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )
    return fig


# ---------------- PAGE HEADER ----------------

render_hero()


try:

    # ---------------- LOAD AVAILABLE SIMULATIONS ----------------

    available = run_query("""
        SELECT DISTINCT
            s.league_shortcut,
            l.league_name,
            s.season_start_year,
            s.as_of_matchday
        FROM sim_results s
        JOIN dim_league l
            ON s.league_shortcut = l.league_shortcut
        ORDER BY
            s.season_start_year DESC,
            s.as_of_matchday DESC,
            s.league_shortcut
    """)

    if available.empty:
        st.warning(
            "No simulation results are available yet. "
            "Run your title race simulation and save its results "
            "to the sim_results table."
        )
        st.stop()


    # ---------------- FILTER SECTION ----------------

    st.subheader("🎯 Simulation Filters")

    

    col1, col2, col3 = st.columns(3)

    league_options = (
        available[["league_shortcut", "league_name"]]
        .drop_duplicates()
        .sort_values("league_name")
    )

    with col1:
        selected_league_name = st.selectbox(
            "🏟️ Select League",
            league_options["league_name"].tolist()
        )

    selected_league_code = league_options.loc[
        league_options["league_name"] == selected_league_name,
        "league_shortcut"
    ].iloc[0]

    league_data = available[
        available["league_shortcut"] == selected_league_code
    ]

    with col2:
        seasons = sorted(
            league_data["season_start_year"].unique().tolist(),
            reverse=True
        )

        selected_season = st.selectbox(
            "📅 Select Season",
            [int(x) for x in seasons]
        )

    season_data = league_data[
        league_data["season_start_year"] == selected_season
    ]

    with col3:
        matchdays = sorted(
            season_data["as_of_matchday"].unique().tolist(),
            reverse=True
        )

        selected_matchday = st.selectbox(
            "⚽ Simulation After Matchday",
            [int(x) for x in matchdays]
        )


    # ---------------- FETCH SIMULATION ----------------

    simulation = run_query("""
        SELECT
            s.team_id,
            t.team_name,
            s.expected_points,
            s.p_title,
            s.p_top4,
            s.p_relegation,
            s.n_sims,
            s.run_at
        FROM sim_results s
        JOIN dim_team t
            ON s.team_id = t.team_id
        WHERE
            s.league_shortcut = :league
            AND s.season_start_year = :season
            AND s.as_of_matchday = :matchday
        ORDER BY
            s.expected_points DESC,
            t.team_name
    """, {
        "league": selected_league_code,
        "season": selected_season,
        "matchday": selected_matchday
    })

    if simulation.empty:
        st.warning("No results found for this simulation selection.")
        st.stop()


    # ---------------- PREPARE DATA ----------------

    simulation["p_title_pct"] = simulation["p_title"] * 100
    simulation["p_top4_pct"] = simulation["p_top4"] * 100
    simulation["p_relegation_pct"] = (
        simulation["p_relegation"] * 100
    )

    latest_run = pd.to_datetime(
        simulation["run_at"].max(),
        utc=True
    )

    champion = simulation.loc[
        simulation["p_title"].idxmax()
    ]

    top_four = simulation.loc[
        simulation["p_top4"].idxmax()
    ]

    relegation_risk = simulation.loc[
        simulation["p_relegation"].idxmax()
    ]


    # ---------------- SIMULATION OVERVIEW ----------------

    st.divider()

    st.subheader("📊 Simulation Overview")

    st.caption(
        f"Snapshot: {latest_run.strftime('%d %b %Y, %H:%M UTC')} "
        f"| {selected_league_name} | {selected_season}-"
        f"{selected_season + 1} | After Matchday {selected_matchday}"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_kpi(
            "Teams Analysed",
            f"{len(simulation)}",
            "Clubs in this simulation",
            "⚽",
            "linear-gradient(135deg,#1769E8,#398BFA)"
        )

    with c2:
        render_kpi(
            "Title Favourite",
            champion["team_name"],
            f"{champion['p_title_pct']:.1f}% title probability",
            "🏆",
            "linear-gradient(135deg,#7525CF,#A44BEA)"
        )

    with c3:
        render_kpi(
            "Top-4 Favourite",
            top_four["team_name"],
            f"{top_four['p_top4_pct']:.1f}% top-four probability",
            "⭐",
            "linear-gradient(135deg,#00866A,#10B98A)"
        )

    with c4:
        render_kpi(
            "Relegation Risk",
            relegation_risk["team_name"],
            f"{relegation_risk['p_relegation_pct']:.1f}% relegation probability",
            "⚠️",
            "linear-gradient(135deg,#D65B12,#F49B17)"
        )

    st.info(
        f"Simulation based on "
        f"{int(simulation['n_sims'].max()):,} runs per team."
    )


    # ---------------- TITLE PROBABILITY ----------------

    st.divider()

    st.subheader("🏆 Title Winning Probability")

    title_chart = simulation.sort_values(
        "p_title_pct",
        ascending=True
    )

    fig1 = px.bar(
        title_chart,
        x="p_title_pct",
        y="team_name",
        orientation="h",
        text=title_chart["p_title_pct"].map(
            lambda x: f"{x:.1f}%"
        ),
        color="p_title_pct",
        color_continuous_scale=["#273B79", "#536DFE", "#B45BFA"],
        title="Probability of Winning the League"
    )

    fig1.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig1.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Title Probability (%)",
        yaxis_title="",
        xaxis_range=[
            0,
            max(5, simulation["p_title_pct"].max() * 1.2)
        ]
    )

    st.plotly_chart(
        style_chart(fig1, max(400, len(simulation) * 28)),
        use_container_width=True
    )


    # ---------------- EXPECTED POINTS ----------------

    st.divider()

    st.subheader("📈 Expected Final Points")

    points_chart = simulation.sort_values(
        "expected_points",
        ascending=True
    )

    fig2 = px.bar(
        points_chart,
        x="expected_points",
        y="team_name",
        orientation="h",
        text=points_chart["expected_points"].map(
            lambda x: f"{x:.1f}"
        ),
        color="expected_points",
        color_continuous_scale=["#1769E8", "#0BBF9A", "#F5A623"],
        title="Expected Final League Points"
    )

    fig2.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig2.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Expected Points",
        yaxis_title="",
        xaxis_range=[
            0,
            max(10, simulation["expected_points"].max() * 1.2)
        ]
    )

    st.plotly_chart(
        style_chart(fig2, max(400, len(simulation) * 28)),
        use_container_width=True
    )


    # ---------------- TOP FOUR AND RELEGATION ----------------

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("⭐ Top-Four Probability")

        top4_chart = simulation.sort_values(
            "p_top4_pct",
            ascending=True
        )

        fig3 = px.bar(
            top4_chart,
            x="p_top4_pct",
            y="team_name",
            orientation="h",
            color="p_top4_pct",
            color_continuous_scale=["#174C83", "#087F8C", "#18C89A"],
            title="Chance of Finishing in Top Four"
        )

        fig3.update_layout(
            coloraxis_showscale=False,
            xaxis_title="Probability (%)",
            yaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig3, max(400, len(simulation) * 28)),
            use_container_width=True
        )

    with col2:

        st.subheader("⚠️ Relegation Probability")

        relegation_chart = simulation.sort_values(
            "p_relegation_pct",
            ascending=True
        )

        fig4 = px.bar(
            relegation_chart,
            x="p_relegation_pct",
            y="team_name",
            orientation="h",
            color="p_relegation_pct",
            color_continuous_scale=["#F6C453", "#F28B35", "#D93F54"],
            title="Chance of Relegation"
        )

        fig4.update_layout(
            coloraxis_showscale=False,
            xaxis_title="Probability (%)",
            yaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig4, max(400, len(simulation) * 28)),
            use_container_width=True
        )


    # ---------------- TEAM COMPARISON ----------------

    st.divider()

    st.subheader("⚔️ Team Comparison")

    default_teams = simulation.nlargest(
        min(4, len(simulation)),
        "expected_points"
    )["team_name"].tolist()

    selected_teams = st.multiselect(
        "Select teams to compare",
        simulation["team_name"].tolist(),
        default=default_teams
    )

    if selected_teams:

        comparison = simulation[
            simulation["team_name"].isin(selected_teams)
        ]

        comparison_long = comparison.melt(
            id_vars="team_name",
            value_vars=[
                "p_title_pct",
                "p_top4_pct",
                "p_relegation_pct"
            ],
            var_name="Metric",
            value_name="Probability"
        )

        comparison_long["Metric"] = comparison_long[
            "Metric"
        ].map({
            "p_title_pct": "Title",
            "p_top4_pct": "Top Four",
            "p_relegation_pct": "Relegation"
        })

        fig5 = px.bar(
            comparison_long,
            x="team_name",
            y="Probability",
            color="Metric",
            barmode="group",
            text_auto=".1f",
            color_discrete_map={
                "Title": "#8B5CF6",
                "Top Four": "#10B981",
                "Relegation": "#F97316"
            },
            title="Compare Team Probabilities"
        )

        fig5.update_layout(
            xaxis_title="Team",
            yaxis_title="Probability (%)",
            yaxis_range=[0, 100]
        )

        st.plotly_chart(
            style_chart(fig5, 430),
            use_container_width=True
        )

    else:
        st.info("Select at least one team to see the comparison.")


    # ---------------- COMPLETE STANDINGS ----------------

    st.divider()

    st.subheader("📋 Complete Simulation Standings")

    display = simulation[[
        "team_name",
        "expected_points",
        "p_title_pct",
        "p_top4_pct",
        "p_relegation_pct",
        "n_sims"
    ]].copy()

    display.columns = [
        "Team",
        "Expected Points",
        "Title Probability (%)",
        "Top-4 Probability (%)",
        "Relegation Probability (%)",
        "Simulations"
    ]

    display = display.sort_values(
        "Expected Points",
        ascending=False
    ).reset_index(drop=True)

    display.index += 1
    display.index.name = "Rank"

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=False,
        column_config={
            "Expected Points": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Title Probability (%)": st.column_config.ProgressColumn(
                min_value=0,
                max_value=100,
                format="%.1f%%"
            ),
            "Top-4 Probability (%)": st.column_config.ProgressColumn(
                min_value=0,
                max_value=100,
                format="%.1f%%"
            ),
            "Relegation Probability (%)": st.column_config.ProgressColumn(
                min_value=0,
                max_value=100,
                format="%.1f%%"
            )
        }
    )

    csv = display.to_csv().encode("utf-8")

    st.download_button(
        "⬇️ Download Simulation Results",
        data=csv,
        file_name="bundesliga_title_race.csv",
        mime="text/csv"
    )


    # ---------------- FOOTER ----------------

    st.divider()

    st.caption(
        "Bundesliga Match Intelligence | "
        "Monte Carlo Simulation Analytics"
    )


except Exception as error:

    st.error("Unable to load title race simulation.")
    st.exception(error)