import json
import re
import os
import pandas as pd
import plotly.express as px
import requests
import sqlglot
from dotenv import load_dotenv
from sqlglot import exp
from urllib.parse import quote_plus
from sqlalchemy import create_engine

load_dotenv()


def get_engine():
    user = os.environ.get("DB_USER", "root")
    password = quote_plus(os.environ["DB_PASSWORD"])
    return create_engine(f"mysql+pymysql://{user}:{password}@localhost:3306/flights")


def run_sql(sql, engine):
    # no_parameters stops "%" (as in DATE_FORMAT or LIKE) being read as a placeholder
    with engine.connect() as conn:
        result = conn.exec_driver_sql(sql, execution_options={"no_parameters": True})
        return pd.DataFrame(result.fetchall(), columns=list(result.keys()))


SCHEMA_DESCRIPTION = """
Table: flights
Columns:
  - airline (VARCHAR)
  - date_of_journey (DATE)
  - Source (VARCHAR)
  - destination (VARCHAR)
  - route (VARCHAR)
  - dep_time (TIME)
  - Arrival_time (TIME)
  - Duration (VARCHAR)
  - Total_stops (VARCHAR)
  - Price (INT)
"""

ALLOWED_TABLES = {"flights"}

GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


BLOCKED_FUNCTIONS = {"load_file", "sleep", "benchmark", "get_lock"}


def is_safe_select(sql):
    """Allows one plain SELECT that reads only the flights table."""
    if any(mark in sql for mark in ("/*", "--", "#")):
        return False
    try:
        statements = sqlglot.parse(sql.strip().rstrip(";"), read="mysql")
    except sqlglot.errors.SqlglotError:
        return False
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        return False
    tree = statements[0]
    if tree.args.get("into") or tree.find(exp.With):
        return False
    for table in tree.find_all(exp.Table):
        if table.db or table.name.lower() not in ALLOWED_TABLES:
            return False
    return not any(f.name.lower() in BLOCKED_FUNCTIONS
                   for f in tree.find_all(exp.Anonymous))


def call_llm(prompt, max_tokens=1000):
    """Calls the Groq API and returns the generated text."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set")

    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_completion_tokens": max_tokens,
    }
    if "gpt-oss" in GROQ_MODEL:
        payload["reasoning_effort"] = "low"

    try:
        response = requests.post(
            GROQ_API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30,
        )
        data = response.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError("Could not get a response from Groq")

    if not data.get("choices"):
        message = data.get("error", {}).get("message", str(data))
        raise RuntimeError(f"Groq API error {response.status_code}: {message}")

    text = data["choices"][0]["message"].get("content")
    if not text:
        reason = data["choices"][0].get("finish_reason", "unknown reason")
        raise RuntimeError(f"Groq returned no text (finish reason: {reason})")
    return text


def question_to_sql(question):
    prompt = f"""You write MySQL SELECT queries only.

Schema:
{SCHEMA_DESCRIPTION}

Rules:
- If the question asks to delete, change or add data, return only: NOT_ALLOWED
- Only use the table and columns listed above.
- Only write a single SELECT statement. No semicolons, no comments.
- Use standard MySQL syntax.
- Return ONLY the raw SQL, nothing else.
- If the question asks "which X has the highest/most/lowest/best Y" (a
  superlative question about a category), you MUST group by that category
  column, aggregate Y, order by the aggregate, and use LIMIT 1. Never just
  aggregate the whole table into a single number for these questions.
- If the question asks for a ranking or "top N", group by the category and
  use ORDER BY ... LIMIT N.

Example:
Question: Which route has the highest average price?
SQL: SELECT CONCAT(Source, ' -> ', destination) AS trip, ROUND(AVG(Price), 0) AS avg_price FROM flights GROUP BY trip ORDER BY avg_price DESC LIMIT 1

Example:
Question: What's the average price overall?
SQL: SELECT ROUND(AVG(Price), 0) AS avg_price FROM flights

Question: {question}
SQL:"""
    sql = call_llm(prompt, max_tokens=1000).strip()
    sql = re.sub(r"^```sql|```$|^```", "", sql.strip(), flags=re.MULTILINE).strip()
    return sql


def explain_result(question, df):
    sample = df.head(20).to_dict(orient="records")
    prompt = f"""A user asked: "{question}"

The query returned this data (showing up to 20 rows):
{json.dumps(sample, default=str)}

Write a short, plain-English answer (2-4 sentences) directly addressing
the question, using only these numbers. Do not invent any data not shown here.
If the data doesn't fully answer the question, say so."""
    try:
        return call_llm(prompt, max_tokens=1000).strip()
    except Exception as e:
        # Don't let a raw exception leak into the UI.
        print(f"[explain_result] Groq call failed: {e}")
        return "I couldn't generate an explanation right now, but the data above is accurate."


def make_chart(df):
    if df.empty or df.shape[1] < 2:
        return None
    x_col = df.columns[0]
    y_col = df.columns[1]
    try:
        if pd.api.types.is_numeric_dtype(df[y_col]):
            if df.shape[0] <= 15:
                return px.bar(df, x=x_col, y=y_col)
            return px.line(df, x=x_col, y=y_col)
    except Exception:
        return None
    return None


def ask_question(question, engine):
    # Known metrics use their official SQL, so answers match the dashboard
    from metrics_layer import match_question_to_metric, METRICS

    matched_key = match_question_to_metric(question)

    if matched_key:
        sql = METRICS[matched_key]["sql"].strip()
        try:
            df = run_sql(sql, engine)
        except Exception as e:
            return {
                "sql": sql,
                "data": pd.DataFrame(),
                "explanation": f"The query failed to run: {e}",
                "chart": None,
            }
        explanation = explain_result(question, df)
        chart = make_chart(df)
        return {"sql": sql, "data": df, "explanation": explanation, "chart": chart}

    try:
        sql = question_to_sql(question)
    except RuntimeError as e:
        return {
            "sql": "",
            "data": pd.DataFrame(),
            "explanation": f"The AI service is unavailable: {e}",
            "chart": None,
        }

    if not is_safe_select(sql):
        return {
            "sql": sql,
            "data": pd.DataFrame(),
            "explanation": "I can only read data, not change it. Try asking a question about the flights.",
            "chart": None,
        }

    try:
        df = run_sql(sql, engine)
    except Exception as e:
        return {
            "sql": sql,
            "data": pd.DataFrame(),
            "explanation": f"The query failed to run: {e}",
            "chart": None,
        }

    explanation = explain_result(question, df)
    chart = make_chart(df)

    return {"sql": sql, "data": df, "explanation": explanation, "chart": chart}