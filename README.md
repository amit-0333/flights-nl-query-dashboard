<div align="center">

# ✈️ Indian Flight Analytics

**Search flights, explore trends, ask questions in plain English and catch unusual fares.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-database-4479A1?logo=mysql&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-gpt--oss--120b-F55036)
![Tests](https://img.shields.io/badge/tests-32-2EA44F)

[Features](#-features) • [How it works](#-how-it-works) • [Setup](#-getting-started) • [Development story](docs/DEVELOPMENT.md)

![Home page](docs/screenshots/home.png)

</div>

## 📌 Overview

A dashboard over **15,000 flight records** covering **10 airlines, 20 cities and 380 routes** from 2019 to 2025. It combines a classic analytics dashboard with two AI features that stay grounded in the database:

- **Ask AI** turns a question into SQL and shows you the query it ran.
- **Anomaly Alerts** finds outliers with statistics, then uses AI only to explain them.

## ✨ Features

### 🔎 Check Flights

Search any city pair, sort by price or duration and filter by airline. The cheapest option is highlighted.

![Check Flights](docs/screenshots/check_flights.png)

### 📊 Analytics

Key figures, airline share, average fares, busiest airports and routes, and flights over time.

![Analytics overview](docs/screenshots/analytics-1.png)
![Airports, routes and trends](docs/screenshots/analytics-2.png)

### 🤖 Ask AI

Type a question and get a plain-English answer, the SQL behind it, the result table and, where useful, a chart.

![Ask AI](docs/screenshots/ask-ai.png)

Try:

- *Which airline has the most flights from Delhi?*
- *What is the cheapest flight from Delhi to Cochin?*
- *What is the average price per airline?*

### 🚨 Anomaly Alerts

Flags flights whose price, duration or stops are far from normal for the same city pair, and explains each one.

![Anomaly Alerts](docs/screenshots/anomaly.png)

## ⚙️ How It Works

```mermaid
flowchart LR
    Q["Your question"] --> M{"Known metric?"}
    M -- Yes --> F["Fixed SQL"]
    M -- No --> G["Groq writes SQL"]
    G --> S{"Safe SELECT?"}
    S -- No --> R["Refused"]
    S -- Yes --> D[("MySQL")]
    F --> D
    D --> E["Groq explains the result"]
```

**Metrics layer.** Nine common metrics, such as total flights and busiest route, have one official SQL definition. A question that matches one exactly uses that SQL, so the answer agrees with the dashboard.

**Anomaly detection.** Each flight is scored on price, duration and stops:

| Setting | Value |
|---|---|
| Comparison group | Same source and destination |
| Flagged when | More than 2 standard deviations from the group average |
| Severity | Low, Medium or High for 1, 2 or 3 flagged factors |
| Minimum group size | 5 flights |
| Explained by AI | Top 8 |

## 🔒 Safety

- AI-written SQL is parsed and must be a single `SELECT` on the `flights` table.
- SQL comments and functions such as `SLEEP` and `LOAD_FILE` are blocked.
- Requests to change or delete data are refused.
- Credentials live in `.env`, which is never committed.
- A read-only database user adds a second layer of protection.

## 🚀 Getting Started

You need **Python 3.10+**, **MySQL** and a [Groq API key](https://console.groq.com/keys).

**1. Install**

```bash
git clone https://github.com/amit-0333/flights-nl-query-dashboard.git
cd flights-nl-query-dashboard
pip install -r requirements.txt
```

**2. Create the database**

The dataset is not included. Create the table, then import your own flight data.

```sql
CREATE DATABASE flights;
USE flights;

CREATE TABLE flights (
    airline          VARCHAR(50),
    date_of_journey  DATE,
    Source           VARCHAR(50),
    destination      VARCHAR(50),
    route            VARCHAR(255),
    dep_time         TIME,
    Arrival_time     TIME,
    Duration         VARCHAR(20),   -- e.g. 3h 45min
    Total_stops      VARCHAR(20),   -- e.g. non-stop, 1 stop
    Additional_info  VARCHAR(255),
    Price            INT
);
```

Recommended: a read-only user for the app.

```sql
CREATE USER 'flights_reader'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT SELECT ON flights.flights TO 'flights_reader'@'localhost';
```

**3. Configure**

Create a `.env` file in the project folder (see `env.example`):

```
DB_USER=root
DB_PASSWORD=your-mysql-password
GROQ_API_KEY=your-groq-api-key
```

Use `DB_USER=flights_reader` and its password if you created that user.

**4. Run**

```bash
streamlit run app.py
```

## 🧪 Tests

```bash
pytest test_project.py -v
```

32 tests cover text parsing, anomaly scoring, metric matching and SQL safety. They need no database or API key.

## 📁 Project Structure

```
├── app.py                 # Streamlit interface
├── mydb.py                # Database queries
├── nl_query_layer.py      # Question to SQL, safety check, Groq calls
├── metrics_layer.py       # Official metric definitions
├── anomaly_detection.py   # Outlier detection
├── test_project.py        # Tests
└── docs/
    ├── DEVELOPMENT.md     # How the project was built
    └── screenshots/
```

## 👤 Author

**Amit** · [GitHub](https://github.com/amit-0333)