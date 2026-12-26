
import streamlit as st


def apply_theme():

    st.markdown(
        """
        <style>

        /* =========================================
           1. GLOBAL BACKGROUND
        ========================================= */

        .stApp {
            background:
                radial-gradient(
                    circle at 10% 10%,
                    rgba(37, 99, 235, 0.13),
                    transparent 30%
                ),
                radial-gradient(
                    circle at 90% 80%,
                    rgba(124, 58, 237, 0.12),
                    transparent 30%
                ),
                linear-gradient(
                    135deg,
                    #080E1B,
                    #101827,
                    #0B1220
                );

            color: #F8FAFC;
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        [data-testid="stMain"] {
            background: transparent;
        }

        .block-container {
            padding-top: 2.5rem;
            padding-bottom: 3rem;
            max-width: 1450px;
        }


        /* =========================================
           2. SIDEBAR
        ========================================= */

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #111C30,
                #17243B,
                #101827
            );

            border-right: 1px solid rgba(148, 163, 184, 0.16);
        }

        [data-testid="stSidebar"] * {
            color: #E2E8F0;
        }

        [data-testid="stSidebar"] a:hover {
            color: #60A5FA !important;
        }


        /* =========================================
           3. HEADINGS
        ========================================= */

        h1 {
            color: #FFFFFF !important;
            font-weight: 850 !important;
            letter-spacing: -1.2px;
        }

        h2 {
            color: #F1F5F9 !important;
            font-weight: 750 !important;
        }

        h3 {
            color: #CBD5E1 !important;
            font-weight: 700 !important;
        }

        p {
            color: #CBD5E1;
        }


        /* =========================================
           4. MULTI-COLOR KPI CARDS
        ========================================= */

        [data-testid="stHorizontalBlock"]
        [data-testid="column"]:nth-child(1)
        [data-testid="stMetric"] {
            background: linear-gradient(
                135deg,
                #123B72,
                #2478D4
            );
            border: 1px solid #3989E5;
        }

        [data-testid="stHorizontalBlock"]
        [data-testid="column"]:nth-child(2)
        [data-testid="stMetric"] {
            background: linear-gradient(
                135deg,
                #51258A,
                #934BE0
            );
            border: 1px solid #A66AEF;
        }

        [data-testid="stHorizontalBlock"]
        [data-testid="column"]:nth-child(3)
        [data-testid="stMetric"] {
            background: linear-gradient(
                135deg,
                #075B50,
                #10A889
            );
            border: 1px solid #19C5A0;
        }

        [data-testid="stHorizontalBlock"]
        [data-testid="column"]:nth-child(4)
        [data-testid="stMetric"] {
            background: linear-gradient(
                135deg,
                #85420F,
                #E58B28
            );
            border: 1px solid #F2A443;
        }

        [data-testid="stMetric"] {
            border-radius: 18px;
            padding: 23px;
            min-height: 130px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.22);
            transition: all 0.25s ease;
        }

        [data-testid="stMetric"]:hover {
            transform: translateY(-5px);
            box-shadow: 0 14px 30px rgba(0,0,0,0.3);
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] p {
            color: #FFFFFF !important;
            font-size: 14px !important;
            font-weight: 600 !important;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] div {
            color: #FFFFFF !important;
            font-size: 32px !important;
            font-weight: 800 !important;
        }


        /* =========================================
           5. BUTTONS
        ========================================= */

        .stButton > button {
            background: linear-gradient(
                135deg,
                #2563EB,
                #7C3AED
            );

            color: white !important;
            border: none;
            border-radius: 12px;
            padding: 10px 22px;
            font-weight: 700;
            transition: all 0.25s ease;
        }

        .stButton > button:hover {
            background: linear-gradient(
                135deg,
                #3B82F6,
                #9333EA
            );

            transform: translateY(-2px);
            box-shadow: 0 8px 22px rgba(59,130,246,0.3);
        }


        /* =========================================
           6. INPUTS AND SELECTBOXES
        ========================================= */

        .stSelectbox div[data-baseweb="select"] > div,
        .stMultiSelect div[data-baseweb="select"] > div,
        .stTextInput input,
        .stNumberInput input {
            background: #1E293B !important;
            color: #F8FAFC !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
        }

        label {
            color: #CBD5E1 !important;
            font-weight: 600 !important;
        }


        /* =========================================
           7. DATA TABLES
        ========================================= */

        [data-testid="stDataFrame"],
        [data-testid="stTable"] {
            border: 1px solid #334155;
            border-radius: 14px;
            overflow: hidden;
        }


        /* =========================================
           8. CHART CONTAINERS
        ========================================= */

        [data-testid="stPlotlyChart"] {
            background: rgba(30, 41, 59, 0.55);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 18px;
            padding: 12px;
        }


        /* =========================================
           9. ALERTS AND NOTIFICATIONS
        ========================================= */

        [data-testid="stAlert"] {
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.2);
        }


        /* =========================================
           10. DIVIDERS
        ========================================= */

        hr {
            border-color: rgba(148, 163, 184, 0.2);
            margin-top: 28px;
            margin-bottom: 28px;
        }


        /* =========================================
           11. EXPANDERS
        ========================================= */

        [data-testid="stExpander"] {
            background: rgba(30, 41, 59, 0.65);
            border: 1px solid #334155;
            border-radius: 14px;
        }


        /* =========================================
           12. FOOTER
        ========================================= */

        footer {
            visibility: hidden;
        }

        #MainMenu {
            visibility: hidden;
        }


        /* =========================================
           13. SCROLLBAR
        ========================================= */

        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }

        ::-webkit-scrollbar-track {
            background: #0B1220;
        }

        ::-webkit-scrollbar-thumb {
            background: #475569;
            border-radius: 10px;
        }

        ::-webkit-scrollbar-thumb:hover {
            background: #3B82F6;
        }

        </style>
        """,
        unsafe_allow_html=True
    )
