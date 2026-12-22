# ✈️ Indian Flight Analytics

An interactive dashboard for exploring Indian domestic flight data. Search routes, view analytics, ask questions in plain English and spot unusual fares.

Built with **Streamlit, MySQL, Pandas, Plotly and Groq**.

![Home page](docs/screenshots/home.png)

## Features

### 🔎 Check Flights
Search by source and destination, sort by price or duration, and filter by airline. The cheapest flight is highlighted.

![Check Flights](docs/screenshots/check_flights.png)

### 📊 Analytics
Key figures, airline share, average prices, busiest airports and routes, and flight trends over time.

![Analytics overview](docs/screenshots/analytics-1.png)
![Airports and routes](docs/screenshots/analytics-2.png)

### 🤖 Ask AI
Ask a question in plain English. You get an answer, the SQL behind it, the data and, where useful, a chart.

![Ask AI](docs/screenshots/ask-ai.png)

### 🚨 Anomaly Alerts
Finds flights whose price, duration or stops differ sharply from others between the same two cities, and explains why.

![Anomaly Alerts](docs/screenshots/anomaly.png)

## How It Works

**Ask AI**

1. Common questions (such as total flights or busiest route) use fixed SQL, so they match the dashboard.
2. Other questions are turned into SQL by Groq (`openai/gpt-oss-120b`).
3. The SQL is checked, then run.
4. Groq explains the result.

**Anomaly detection**

Each flight gets a z-score for price, duration and stops against its city pair. Anything more than 2 standard deviations away is flagged, and the top 8 are explained by Groq. Routes with fewer than 5 flights are skipped.

## Safety

- Only a single `SELECT` on the `flights` table is allowed.
- Requests to change or delete data are refused.
- Passwords and API keys stay in `.env`, which is not committed.
- A read-only database user is recommended.

## Getting Started

### Requirements
- Python 3.10 or newer
- MySQL
- A [Groq API key](https://console.groq.com/keys)

### 1. Install

```bash
git clone https://github.com/amit-0333/flights-nl-query-dashboard.git
cd flights-nl-query-dashboard
pip install -r requirements.txt
```

### 2. Set up the database

The dataset is not included in this repository. Create the table, then import your flight data into it.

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
    Duration         VARCHAR(20),
    Total_stops      VARCHAR(20),
    Additional_info  VARCHAR(255),
    Price            INT
);
```

Optional read-only user:

```sql
CREATE USER 'flights_reader'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT SELECT ON flights.flights TO 'flights_reader'@'localhost';
```

### 3. Configure

Create a `.env` file in the project folder:

```
DB_USER=root
DB_PASSWORD=your-mysql-password
GROQ_API_KEY=your-groq-api-key
```

### 4. Run

```bash
streamlit run app.py
```

## Tests

```bash
pytest test_project.py -v
```

32 tests cover duration and stop parsing, anomaly scoring, metric matching and SQL safety. They don't need a database or API key.

## Project Structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `mydb.py` | Database queries |
| `nl_query_layer.py` | Question to SQL, safety check, Groq calls |
| `metrics_layer.py` | Official metric definitions |
| `anomaly_detection.py` | Outlier detection |
| `test_project.py` | Tests |

## Development Story

See [DEVELOPMENT.md](DEVELOPMENT.md) for how the project was built in four phases.

## Author

**Amit** · [GitHub](https://github.com/amit-0333)