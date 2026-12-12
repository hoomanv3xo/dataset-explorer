# Dataset explorer

Upload a CSV and explore it: paginated sortable table, per-column stats and charts, and a correlation heatmap.
Flask + pandas backend, Vue 3 frontend (Vite).

## Run (Windows)
1. `setup-dataset-explorer.bat` (once)
2. `run-dataset-explorer.bat` (every time)

## Manual
```bash
# terminal 1
pip install -r backend/requirements.txt
python backend/app.py

# terminal 2
cd frontend && npm install && npm run dev
```

## API
| Endpoint | Purpose |
| --- | --- |
| `POST /api/upload` | upload a CSV, returns the dataset summary |
| `GET /api/sample` | load a built-in sample dataset |
| `GET /api/datasets` | list loaded datasets (each is also a SQL table) |
| `DELETE /api/datasets/<id>` | remove a dataset |
| `POST /api/query` | run a read-only SQL query across datasets, saved as a new dataset |
| `GET /api/datasets/<id>/rows` | paginated, sortable rows |
| `GET /api/datasets/<id>/column/<name>` | stats and histogram or top values |
| `GET /api/datasets/<id>/correlation` | numeric correlation matrix |
| `GET /api/datasets/<id>/scatter?x=&y=&color=` | points for a scatter plot (max 800) |
| `GET /api/datasets/<id>/aggregate?group=&metric=&agg=` | group-by with mean/median/sum/min/max/count |
| `POST /api/datasets/<id>/model` | train a random forest for a target column, returns metrics and importances |

## Ideas to extend
- Swap the CSS bars for Chart.js or ECharts
- Column filters and a text search
- Scatter plot of any two numeric columns
- Download a cleaned CSV (drop duplicates, fill missing values)
- Pinia store, Vue Router (`/datasets/:id/columns`), and Vitest tests
- Persist datasets in SQLite instead of memory

## SQL joins
Every dataset is a table named after its file (`sales.csv` becomes `sales`). The SQL tab runs a read-only
SQLite query over them and saves the result as a new dataset you can explore, chart or model.

```sql
SELECT r.region, r.manager, ROUND(SUM(s.revenue)) AS revenue, r.quarterly_target
FROM sample_sales s
JOIN sample_regions r ON s.region = r.region
GROUP BY r.region
ORDER BY revenue DESC
```
Only SELECT/WITH is allowed, queries stop after 10 seconds, and results are capped at 100,000 rows.
RIGHT and FULL joins need SQLite 3.39 or newer (check with `python -c "import sqlite3; print(sqlite3.sqlite_version)"`).
