# ⚽ Bundesliga Match Intelligence

An interactive football analytics and match prediction platform built using Python, Streamlit, PostgreSQL and Machine Learning.

## 🚀 Live Application

[Open Bundesliga Match Intelligence](https://bundesliga-match-intelligence-9dd9bhxhvsjzuagrswwmmw.streamlit.app/)

## 📌 Project Overview

Bundesliga Match Intelligence is a data-driven analytics dashboard designed to explore historical Bundesliga matches, analyse team performance, predict match outcomes and simulate championship probabilities.

The platform combines historical football data, ELO rating systems and a Multinomial Logistic Regression model to provide interactive insights into Bundesliga matches.

## ✨ Key Features

- **Time Machine:** Explore historical Bundesliga matches by league, season and matchday.
- **Team Profile:** Analyse team performance, wins, draws, losses and goals.
- **Match Predictor:** Predict home wins, draws and away wins using machine learning.
- **Title Race:** Explore championship, top-four and relegation probabilities using season simulations.
- **Home Advantage Lab:** Analyse the impact of playing at home.
- **Model Report Card:** Evaluate model performance using classification metrics.
- **Data Health:** Monitor database tables and data quality.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Dashboard | Streamlit |
| Database | PostgreSQL |
| Database Hosting | Neon |
| Data Analysis | Pandas, NumPy |
| Visualisation | Plotly |
| Machine Learning | Multinomial Logistic Regression |
| Rating System | ELO Rating |
| Database Connectivity | SQLAlchemy, Psycopg |

## 🧠 Machine Learning

The project uses a Multinomial Logistic Regression model to predict three possible match outcomes:

- Home Win
- Draw
- Away Win

ELO ratings, recent team form and historical match statistics are used as predictive features.

## 🗄️ Database

The PostgreSQL database contains tables for:

- Match information
- Team information
- League information
- Venue information
- Goal records
- ELO ratings
- Simulation results
- Data quality and ETL logs

The cloud database is hosted using Neon PostgreSQL.

## ⚙️ Run Locally

**1. Clone the repository**

```bash
git clone https://github.com/Arpita1457Behera/Bundesliga-Match-Intelligence
cd bundesliga-match-intelligence
```

**2. Create a virtual environment**

```bash
python -m venv venv
```

**3. Activate the environment**

Windows:

```bash
venv\Scripts\activate
```

**4. Install dependencies**

```bash
pip install -r requirements.txt
```

**5. Configure the database**

Create a `.env` file in the project root:

```env
DATABASE_URL=YOUR_POSTGRESQL_CONNECTION_STRING
```

**6. Run the application**

```bash
streamlit run app/streamlit_app.py
```

Adjust the application path if your main Streamlit file is located elsewhere.

## 🔐 Security

- Database credentials are stored in environment variables or Streamlit Secrets.
- Sensitive configuration files are excluded from Git.
- Database access is managed through PostgreSQL credentials.

## 👩‍💻 Author

**Arpita Behera**

Bundesliga Match Intelligence — Football Analytics & Machine Learning Project.