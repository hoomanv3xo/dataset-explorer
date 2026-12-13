# Dataset Explorer

Upload CSV files, explore them, join them with SQL, and train a quick machine learning model, all in the browser.

![Vue](https://img.shields.io/badge/Vue-3-42b883?logo=vuedotjs&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4+-f7931e?logo=scikitlearn&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-in--memory-003b57?logo=sqlite&logoColor=white)

A full-stack portfolio project: a **Vue 3** frontend (Vite, Composition API) talking to a **Flask + pandas** backend. It started as a way to practice calling APIs from Vue and grew into a small data analysis tool.

<!-- Add screenshots here, for example:
![Data tab](docs/data.png)
![Model tab](docs/model.png)
![SQL query](docs/query.png)
![SQL join](docs/join.png)

-->

## Features

| Tab | What it does |
| --- | --- |
| **Data** | Paginated table with server-side sorting. Missing values are shown as dashes. |
| **Columns** | Per-column profile: count, mean, std, quartiles and a distribution for numeric columns, top values for categorical ones. |
| **Scatter** | Pick any two numeric columns, optionally color by a category. Hand-drawn SVG chart with axes, legend and the correlation coefficient. Large datasets are sampled to 800 points. |
| **Group by** | Pivot-style aggregation: mean, median, sum, min, max or count of a column, grouped by any other column. |
| **Correlations** | Heatmap of the correlation matrix for all numeric columns. |
| **Model** | Choose a target column and train a random forest. It picks classification or regression automatically and reports held-out metrics, a baseline to beat, a cross-validated score and the most important columns. |
| **SQL** | Every uploaded file is a table. Write a `JOIN` (or any read-only `SELECT`) across them. The result is saved as a new dataset you can explore, chart or model. |

Other details:

- Load several datasets at once and switch between them.
- Drag and drop upload, plus built-in sample data (two related tables, so you can try a join straight away).
- Datasets survive a page refresh because the server holds them in memory.

## Tech stack

- **Frontend:** Vue 3 (`<script setup>`), Vite, plain CSS. No chart library: the scatter plot, bars and heatmap are built from SVG and CSS.
- **Backend:** Flask, pandas, NumPy, scikit-learn, and Python's built-in `sqlite3`.
- **Dev proxy:** Vite forwards `/api` requests to Flask, so the browser only talks to one origin.

## Getting started

### Requirements

- Python 3.10 or newer
- Node.js 18 or newer (or install it inside a virtual environment with [`nodeenv`](https://github.com/ekalinin/nodeenv), which the Windows scripts below do for you)

### Windows (one-click scripts)

1. Run `setup-dataset-explorer.bat` once. It creates a `.venv`, installs the Python packages and Node 20 into it, and runs `npm install`.
2. Run `run-dataset-explorer.bat` any time after. It starts the Flask API in one window and the Vue dev server (and your browser) in another.

### Manual setup (any OS)

```bash
git clone https://github.com/hoomanv3xo/dataset-explorer.git
cd dataset-explorer

# Terminal 1: backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/app.py

# Terminal 2: frontend
cd frontend
npm install
npm run dev
```

Open the URL Vite prints, usually <http://localhost:5173>. The API runs on port 5000.

## Joining datasets with SQL

Each dataset becomes a table named after its file (`sales.csv` becomes `sales`). Click **Try sample data**, open the **SQL** tab and run:

```sql
SELECT r.region, r.manager, ROUND(SUM(s.revenue)) AS revenue, r.quarterly_target
FROM sample_sales s
JOIN sample_regions r ON s.region = r.region
GROUP BY r.region
ORDER BY revenue DESC
```

The result appears as a new dataset, so you can chart it or train a model on it. Column names with spaces need double quotes, for example `s."Order Date"`.

**Query rules**

- Only `SELECT` queries (including `WITH`) are allowed, and each one runs in a throwaway in-memory SQLite database, so your data cannot be changed.
- Queries stop after 10 seconds. Results are capped at 100,000 rows.
- `RIGHT` and `FULL` joins need SQLite 3.39 or newer. `INNER` and `LEFT` joins work on any version.

## How the model tab works

1. Rows with a missing target are dropped, and the data is sampled down to 5,000 rows if it is larger.
2. Text, boolean and low-cardinality whole-number targets are treated as **classification**. Everything else is **regression**.
3. Constant columns and ID-like text columns (nearly every value unique) are skipped as features.
4. Numeric columns are median-imputed and categorical columns are one-hot encoded.
5. A random forest (100 trees) is trained on 80% of the rows and scored on the other 20%, alongside a naive baseline (most common class, or the average) and a 3-fold cross-validated score.
6. Feature importances for one-hot columns are summed back into their original column.

It is meant as a quick baseline for exploring what drives a column, not a tuned model. Watch for target leakage: predicting a column that is calculated from the others will score suspiciously well.

## API

| Method and path | Purpose |
| --- | --- |
| `POST /api/upload` | Upload a CSV (max 10 MB) and get its summary |
| `GET /api/sample` and `/api/sample/regions` | Load the built-in sample tables |
| `GET /api/datasets` | List loaded datasets |
| `DELETE /api/datasets/<id>` | Remove a dataset |
| `GET /api/datasets/<id>/rows` | Paginated, sortable rows |
| `GET /api/datasets/<id>/column/<name>` | Column statistics and distribution |
| `GET /api/datasets/<id>/scatter` | Points for a scatter plot (`x`, `y`, optional `color`) |
| `GET /api/datasets/<id>/aggregate` | Group-by (`group`, `metric`, `agg`) |
| `GET /api/datasets/<id>/correlation` | Correlation matrix of the numeric columns |
| `POST /api/datasets/<id>/model` | Train a model for a `target` column |
| `POST /api/query` | Run a read-only SQL query across datasets |

## Project structure

```
dataset-explorer/
├── backend/
│   ├── app.py                  # Flask API: upload, profiling, SQL, model
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── vite.config.js          # dev proxy: /api -> Flask
│   └── src/
│       ├── App.vue             # dataset chips, tabs, state
│       ├── api.js              # fetch helpers
│       ├── style.css
│       └── components/
│           ├── UploadPanel.vue
│           ├── DataTable.vue
│           ├── ColumnPanel.vue
│           ├── ScatterPlot.vue
│           ├── GroupBy.vue
│           ├── CorrelationMatrix.vue
│           ├── ModelPanel.vue
│           └── SqlPanel.vue
├── setup-dataset-explorer.bat  # one-time Windows setup
└── run-dataset-explorer.bat    # start API and frontend
```

## Limitations

- Datasets are stored in memory, so restarting the server clears them.
- Single user, no authentication. It is a local development tool, and Flask runs in debug mode, so it should not be exposed to the internet as is.
- Uploads are limited to 10 MB per file.

## Roadmap

- [ ] Save datasets to SQLite so they persist
- [ ] Column filters that apply across every tab
- [ ] A prediction form that uses the trained model
- [ ] Data cleaning actions (drop duplicates, fill missing values) and a cleaned CSV download
- [ ] Chart.js or ECharts for tooltips and zoom
- [ ] Tests: pytest for the API, Vitest for the frontend
- [ ] Docker setup

## License
MIT. See [LICENSE](LICENSE).
