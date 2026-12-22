"""
Tests for the core logic. They don't touch the database or call Groq.

Run:  pytest test_project.py -v
"""

import pandas as pd
import pytest

from anomaly_detection import (
    parse_duration_to_minutes,
    parse_stops_to_int,
    compute_zscores,
    flag_anomalies,
)
from metrics_layer import match_question_to_metric
from nl_query_layer import is_safe_select


# 1. Duration parsing

def test_parse_duration_hours_and_minutes():
    assert parse_duration_to_minutes("2h 50m") == 170

def test_parse_duration_hours_only():
    assert parse_duration_to_minutes("5h") == 300

def test_parse_duration_minutes_only():
    assert parse_duration_to_minutes("45m") == 45

def test_parse_duration_missing_value_returns_none():
    assert parse_duration_to_minutes(None) is None

def test_parse_duration_handles_uppercase():
    assert parse_duration_to_minutes("2H 30M") == 150


# 2. Stops parsing

def test_parse_stops_nonstop():
    assert parse_stops_to_int("non-stop") == 0

def test_parse_stops_one():
    assert parse_stops_to_int("1 stop") == 1

def test_parse_stops_multiple():
    assert parse_stops_to_int("2 stops") == 2

def test_parse_stops_missing_value_returns_none():
    assert parse_stops_to_int(None) is None


# 3. Severity scoring

def make_fake_flights():
    """5 normal flights plus 1 planted anomaly."""
    data = {
        "Airline": ["IndiGo"] * 6,
        "Route": ["DEL-BOM"] * 6,
        "Price": [5000, 5200, 4900, 5100, 5300, 15000],
        "Duration": ["2h 30m", "2h 45m", "2h 20m", "2h 35m", "2h 40m", "6h 10m"],
        "Total_stops": ["non-stop", "non-stop", "non-stop", "non-stop", "non-stop", "2 stops"],
    }
    return pd.DataFrame(data)

def test_severity_high_when_all_three_factors_flagged():
    df = compute_zscores(make_fake_flights())
    anomalies = flag_anomalies(df, z_threshold=1.5, min_route_size=5)
    assert len(anomalies) == 1
    assert anomalies.iloc[0]["Price"] == 15000
    assert anomalies.iloc[0]["Severity"] == "High"

def test_normal_flights_are_not_flagged():
    df = compute_zscores(make_fake_flights())
    anomalies = flag_anomalies(df, z_threshold=1.5, min_route_size=5)
    assert {5000, 5200, 4900, 5100, 5300}.isdisjoint(set(anomalies["Price"]))

def test_route_column_survives_the_pipeline():
    df = compute_zscores(make_fake_flights())
    assert "Route" in df.columns

def test_small_routes_are_skipped():
    data = {
        "Airline": ["IndiGo", "IndiGo"],
        "Route": ["DEL-GOA", "DEL-GOA"],
        "Price": [5000, 50000],
        "Duration": ["2h", "2h"],
        "Total_stops": ["non-stop", "non-stop"],
    }
    df = compute_zscores(pd.DataFrame(data))
    anomalies = flag_anomalies(df, z_threshold=1.5, min_route_size=5)
    assert len(anomalies) == 0


# 4. Metric matching

def test_matches_average_price():
    assert match_question_to_metric("What is the average price?") == "avg_price"

def test_matches_total_flights():
    assert match_question_to_metric("How many total flights are there?") == "total_flights"

def test_matches_busiest_route():
    assert match_question_to_metric("What is the busiest route?") == "busiest_route"

def test_no_match_returns_none_for_unrelated_question():
    assert match_question_to_metric("Show me flights from Mumbai to Delhi under 5000") is None

def test_matching_is_case_insensitive():
    assert match_question_to_metric("WHAT IS THE AVERAGE PRICE?") == "avg_price"

def test_filtered_question_is_not_a_metric():
    assert match_question_to_metric("How many flights go from Delhi?") is None

def test_price_per_airline_picks_the_grouped_metric():
    q = "What is the average price per airline?"
    assert match_question_to_metric(q) == "avg_price_by_airline"


# 5. SQL safety check

def test_accepts_plain_select():
    assert is_safe_select("SELECT * FROM flights WHERE Price > 5000") is True

def test_rejects_insert():
    assert is_safe_select("INSERT INTO flights VALUES (1,2,3)") is False

def test_rejects_delete():
    assert is_safe_select("DELETE FROM flights WHERE Price > 5000") is False

def test_rejects_drop_table():
    assert is_safe_select("DROP TABLE flights") is False

def test_rejects_stacked_queries():
    assert is_safe_select("SELECT * FROM flights; DROP TABLE flights") is False

def test_rejects_queries_on_other_tables():
    assert is_safe_select("SELECT * FROM users") is False

def test_rejects_non_select_statement():
    assert is_safe_select("UPDATE flights SET Price = 0") is False

@pytest.mark.parametrize("sql", [
    "SELECT * FROM `mysql`.`user`",
    "SELECT * FROM flights, mysql.user",
    "SELECT LOAD_FILE('/etc/passwd')",
    "SELECT SLEEP(1000)",
])
def test_rejects_bypass_attempts(sql):
    assert is_safe_select(sql) is False

def test_accepts_extract():
    assert is_safe_select("SELECT EXTRACT(MONTH FROM date_of_journey) FROM flights") is True