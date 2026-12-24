# Development Journey

[← Back to README](../README.md)

This project grew in five phases. Each one started from a limitation I found in the one before.

| Phase | Focus | Result |
|---|---|---|
| 1 | Dashboard | Search, filters, KPIs and charts |
| 2 | Ask AI | Plain-English questions over the data |
| 3 | Anomaly Alerts | Unusual flights surfaced automatically |
| 4 | Metrics and tests | Consistent numbers, regression safety |
| 5 | Hardening | Correct answers, safer SQL, better usability |

## Phase 1: Static Dashboard

**Built:** a Streamlit app on a MySQL table of 15,000 flights, with search, sorting, filtering, KPI cards and charts.

**Limitation:** it could only answer questions I had coded in advance.

## Phase 2: Ask AI

**Built:** a pipeline that turns a question into SQL, runs it and explains the result.

| Challenge | Solution |
|---|---|
| AI-written SQL could damage data | Check every query before running it |
| AI could invent numbers | Explain only the rows the query returned |
| Planned Gemini models were unavailable to new users | Moved to a newer model |
| Typing the API key every session | Stored it in `.env` |

## Phase 3: Anomaly Alerts

**Built:** z-score detection on price, duration and stops, with AI explanations for the strongest cases.

**Design decision:** the data is a snapshot, not a live feed. So each flight is compared with similar flights rather than tracked over time.

| Challenge | Solution |
|---|---|
| `groupby().apply()` dropped the `Route` column | Used `agg()` and `merge()`, and added a regression test |
| AI rate limits during a batch | Added pauses and retries |
| Daily quota used up in testing | Reduced explanations per run from 12 to 8 |

## Phase 4: Metrics Layer and Testing

**Problem:** the dashboard and the AI could calculate the same number differently.

**Solution:** nine metrics, each defined once and shared by both. I also added 25 tests and replaced Streamlit's deprecated `use_container_width`.

## Phase 5: Hardening

All 25 tests passed, yet a review found real bugs. The tests had not covered how people actually use the app.

| Problem | Fix |
|---|---|
| "How many flights go from Delhi?" returned the total for all flights | Fixed metrics apply only when the whole question matches |
| The SQL check could be bypassed to reach other tables | SQL is now parsed with `sqlglot` |
| Database password written in the code | Moved to `.env` |
| Sorting or filtering cleared search results | Search kept in session state |
| Duration sorted as text | Sorted by minutes |
| Anomalies grouped by full path, hiding stop differences | Grouped by source and destination |
| Highlighted rows unreadable in dark mode | Dark text on light rows |
| No button on Ask AI | Added **Ask** |
| AI provider | Switched from Gemini to Groq (`openai/gpt-oss-120b`) |

The suite grew to **32 tests**, including the wrong-answer and bypass cases.

## What I Learned

- Passing tests only prove what they check.
- AI output needs limits enforced in code, not only in the prompt.
- Using the app like a new user finds problems that reading the code misses.

## Next Steps

- Price and date filters on search
- Cache repeated queries
- A live demo with sample data