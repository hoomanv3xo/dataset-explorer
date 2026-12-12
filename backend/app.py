import json
import re
import sqlite3
import time
import uuid

import numpy as np
import pandas as pd
from flask import Flask, abort, jsonify, request
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB uploads

# In-memory store: dataset id -> DataFrame. Cleared when the server restarts.
DATASETS = {}


def kind(series):
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    return "categorical"


def get_df(ds_id):
    df = DATASETS.get(ds_id)
    if df is None:
        abort(404)
    return df


META = {}  # dataset id -> {"name": display name, "table": SQL table name}
MAX_RESULT_ROWS = 100_000


def unique_columns(cols):
    seen, out = {}, []
    for c in map(str, cols):
        seen[c] = seen.get(c, 0) + 1
        out.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    return out


def table_name(name):
    base = re.sub(r"\.csv$", "", name, flags=re.I)
    base = re.sub(r"\W+", "_", base).strip("_").lower() or "data"
    if base[0].isdigit():
        base = "t_" + base
    taken = {m["table"] for m in META.values()}
    table, n = base, 2
    while table in taken:
        table, n = f"{base}_{n}", n + 1
    return table


def add_dataset(name, df):
    df.columns = unique_columns(df.columns)
    ds_id = uuid.uuid4().hex[:8]
    META[ds_id] = {"name": name, "table": table_name(name)}
    DATASETS[ds_id] = df
    return ds_id


def describe(ds_id):
    df = DATASETS[ds_id]
    columns = [
        {
            "name": c,
            "kind": kind(df[c]),
            "dtype": str(df[c].dtype),
            "missing": int(df[c].isna().sum()),
            "unique": int(df[c].nunique()),
        }
        for c in df.columns
    ]
    return {
        "id": ds_id,
        **META[ds_id],
        "rows": len(df),
        "columns": columns,
        "missing_cells": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
    }


def register(name, df):
    return jsonify(describe(add_dataset(name, df)))


@app.post("/api/upload")
def upload():
    file = request.files.get("file")
    if not file or not file.filename.lower().endswith(".csv"):
        return jsonify(error="Please upload a .csv file."), 400
    try:
        df = pd.read_csv(file)
    except Exception as e:
        return jsonify(error=f"Could not read that CSV: {e}"), 400
    if df.empty:
        return jsonify(error="That CSV has no rows."), 400
    return register(file.filename, df)


@app.get("/api/sample")
def sample():
    rng = np.random.default_rng(42)
    n = 300
    df = pd.DataFrame(
        {
            "region": rng.choice(["North", "South", "East", "West"], n),
            "product": rng.choice(["Widget", "Gadget", "Gizmo"], n),
            "units": rng.integers(1, 40, n),
            "unit_price": rng.normal(25, 6, n).round(2),
            "discount": rng.choice([0, 0.05, 0.1, 0.2], n),
            "satisfaction": rng.integers(1, 6, n).astype(float),
        }
    )
    df["revenue"] = (df.units * df.unit_price * (1 - df.discount)).round(2)
    df.loc[rng.choice(n, 15, replace=False), "satisfaction"] = np.nan
    return register("sample_sales.csv", df)


@app.get("/api/sample/regions")
def sample_regions():
    df = pd.DataFrame(
        {
            "region": ["North", "South", "East", "West"],
            "manager": ["Avery", "Blake", "Casey", "Devon"],
            "quarterly_target": [18000, 15000, 22000, 16000],
        }
    )
    return register("sample_regions.csv", df)


@app.get("/api/datasets")
def list_datasets():
    return jsonify([describe(i) for i in DATASETS])


@app.delete("/api/datasets/<ds_id>")
def delete_dataset(ds_id):
    get_df(ds_id)
    DATASETS.pop(ds_id)
    META.pop(ds_id)
    return jsonify(ok=True)


@app.post("/api/query")
def run_query():
    body = request.get_json(silent=True) or {}
    sql = (body.get("sql") or "").strip().rstrip(";").strip()
    name = (body.get("name") or "").strip() or "query_result"
    if not sql.lower().startswith(("select", "with")):
        return jsonify(error="Only SELECT queries are allowed (they may start with WITH)."), 400

    conn = sqlite3.connect(":memory:")
    try:
        # Load only the datasets the query mentions, each as a table
        for ds_id, df in DATASETS.items():
            table = META[ds_id]["table"]
            if re.search(rf"\b{re.escape(table)}\b", sql, re.I):
                df.to_sql(table, conn, index=False)
        conn.execute("PRAGMA query_only = ON")
        deadline = time.monotonic() + 10
        conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 100_000)
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description]
        data = cur.fetchmany(MAX_RESULT_ROWS + 1)
    except Exception as e:
        msg = "The query took longer than 10 seconds and was stopped." if str(e) == "interrupted" else f"SQL error: {e}"
        return jsonify(error=msg), 400
    finally:
        conn.close()

    if not data:
        return jsonify(error="The query ran but returned no rows."), 400
    truncated = len(data) > MAX_RESULT_ROWS
    df = pd.DataFrame(data[:MAX_RESULT_ROWS], columns=unique_columns(cols))
    return jsonify(**describe(add_dataset(name, df)), truncated=truncated)


@app.get("/api/datasets/<ds_id>/rows")
def rows(ds_id):
    df = get_df(ds_id)
    page = max(int(request.args.get("page", 1)), 1)
    size = min(max(int(request.args.get("size", 15)), 1), 100)
    sort = request.args.get("sort")
    if sort in df.columns:
        df = df.sort_values(
            sort, ascending=request.args.get("order") != "desc", na_position="last"
        )
    start = (page - 1) * size
    chunk = df.iloc[start : start + size]
    # to_json turns NaN into null and numpy types into plain JSON values
    return jsonify(total=len(df), rows=json.loads(chunk.to_json(orient="records")))


@app.get("/api/datasets/<ds_id>/column/<path:name>")
def column(ds_id, name):
    df = get_df(ds_id)
    if name not in df.columns:
        abort(404)
    s = df[name].dropna()
    col_kind = kind(df[name])
    out = {"name": name, "kind": col_kind}
    if col_kind == "numeric" and len(s):
        counts, edges = np.histogram(s, bins=min(12, max(int(s.nunique()), 1)))
        out["stats"] = {
            key: (None if pd.isna(v) else float(v)) for key, v in s.describe().items()
        }
        out["bins"] = [
            {"label": f"{edges[i]:.4g} to {edges[i + 1]:.4g}", "count": int(c)}
            for i, c in enumerate(counts)
        ]
    else:
        top = s.astype(str).value_counts().head(10)
        out["bins"] = [{"label": label, "count": int(c)} for label, c in top.items()]
    return jsonify(out)


@app.get("/api/datasets/<ds_id>/correlation")
def correlation(ds_id):
    numeric = get_df(ds_id).select_dtypes("number")
    if numeric.shape[1] < 2:
        return jsonify(columns=[], matrix=[])
    corr = numeric.corr().round(2)
    return jsonify(
        columns=list(corr.columns), matrix=json.loads(corr.to_json(orient="values"))
    )


AGGS = {"mean", "median", "sum", "min", "max", "count"}


@app.get("/api/datasets/<ds_id>/scatter")
def scatter(ds_id):
    df = get_df(ds_id)
    x, y, color = request.args.get("x"), request.args.get("y"), request.args.get("color")
    for c in (x, y):
        if c not in df.columns or kind(df[c]) != "numeric":
            return jsonify(error="Pick two numeric columns."), 400
    use_color = color in df.columns and color not in (x, y)
    cols = list(dict.fromkeys([x, y] + ([color] if use_color else [])))
    sub = df[cols].dropna()
    if sub.empty:
        return jsonify(error="No rows have values in every selected column."), 400
    r = sub[x].corr(sub[y])
    total = len(sub)
    if total > 800:  # keep the plot fast and readable
        sub = sub.sample(800, random_state=0)
    groups = [None] * len(sub)
    if use_color:
        s = sub[color].astype(str)
        top = s.value_counts().head(6).index
        groups = s.where(s.isin(top), "Other").tolist()
    points = [
        {"x": float(a), "y": float(b), "g": g}
        for a, b, g in zip(sub[x], sub[y], groups)
    ]
    return jsonify(
        points=points, total=total, shown=len(sub),
        r=None if pd.isna(r) else round(float(r), 3),
    )


@app.get("/api/datasets/<ds_id>/aggregate")
def aggregate(ds_id):
    df = get_df(ds_id)
    group = request.args.get("group")
    metric = request.args.get("metric")
    agg = request.args.get("agg", "mean")
    if group not in df.columns:
        return jsonify(error="Pick a column to group by."), 400
    if agg not in AGGS:
        return jsonify(error="Unknown aggregation."), 400
    grouped = df.groupby(group, dropna=False)
    if agg == "count":
        res = grouped.size()
    else:
        if metric not in df.columns or kind(df[metric]) != "numeric":
            return jsonify(error="Pick a numeric column to aggregate."), 400
        res = grouped[metric].agg(agg)
    res = res.sort_values(ascending=False)
    rows = [
        {"label": str(k), "value": None if pd.isna(v) else round(float(v), 4)}
        for k, v in res.head(20).items()
    ]
    return jsonify(rows=rows, truncated=len(res) > 20)


@app.post("/api/datasets/<ds_id>/model")
def train_model(ds_id):
    df = get_df(ds_id)
    target = (request.get_json(silent=True) or {}).get("target")
    if target not in df.columns:
        return jsonify(error="Pick a target column."), 400
    data = df.dropna(subset=[target])
    if len(data) < 30:
        return jsonify(error="Need at least 30 rows with a value in the target column."), 400
    if len(data) > 5000:
        data = data.sample(5000, random_state=0)

    y = data[target]
    if y.nunique() < 2:
        return jsonify(error="The target column has only one distinct value."), 400
    # Text/boolean targets, or whole numbers with few values, are classification
    clf = kind(y) != "numeric" or (y.nunique() <= 10 and bool((y % 1 == 0).all()))
    if clf and y.nunique() > 20:
        return jsonify(error="Too many distinct classes. Pick a numeric target or one with fewer categories."), 400

    X = data.drop(columns=[target])
    # Skip constant columns and ID-like text columns (nearly all values unique)
    features = [
        c for c in X.columns
        if X[c].nunique() > 1
        and not (kind(X[c]) != "numeric" and X[c].nunique() > 0.5 * len(X))
    ]
    if not features:
        return jsonify(error="No usable feature columns were left after dropping constant and ID-like columns."), 400
    X = X[features].copy()
    num = [c for c in features if kind(X[c]) == "numeric"]
    cat = [c for c in features if c not in num]
    if cat:
        X[cat] = X[cat].astype(str)

    pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), num),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
    ])
    est = (
        RandomForestClassifier(n_estimators=100, random_state=0, n_jobs=-1)
        if clf
        else RandomForestRegressor(n_estimators=100, random_state=0, n_jobs=-1)
    )
    pipe = Pipeline([("pre", pre), ("model", est)])

    strat = y if clf and y.value_counts().min() >= 2 else None
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=0, stratify=strat
    )
    try:
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        cv = cross_val_score(pipe, X, y, cv=3, scoring="accuracy" if clf else "r2")
    except Exception as e:
        return jsonify(error=f"Training failed: {e}"), 400

    if clf:
        acc = float(accuracy_score(y_te, pred))
        base = float((y_te == y_tr.mode()[0]).mean())
        metrics = [
            ("Accuracy", acc),
            ("F1 (macro)", float(f1_score(y_te, pred, average="macro"))),
            ("Baseline accuracy", base),
        ]
        verdict = (
            f"Beats always guessing the most common class by {100 * (acc - base):.1f} points."
            if acc > base + 0.01
            else "Does not clearly beat always guessing the most common class, so the other columns may not explain this target."
        )
        cv_label = "Cross-validated accuracy"
    else:
        r2 = float(r2_score(y_te, pred))
        metrics = [
            ("R²", r2),
            ("MAE", float(np.abs(y_te - pred).mean())),
            ("RMSE", float(np.sqrt(((y_te - pred) ** 2).mean()))),
            ("Baseline MAE", float(np.abs(y_te - y_tr.mean()).mean())),
        ]
        verdict = (
            f"Explains about {max(r2, 0) * 100:.0f}% of the variation in {target} on rows it did not train on."
            if r2 > 0.05
            else "Barely beats predicting the average, so the other columns may not explain this target."
        )
        cv_label = "Cross-validated R²"

    # Fold one-hot columns back into their original column
    raw = pipe.named_steps["model"].feature_importances_
    importances, i = {}, 0
    for c in num:
        importances[c] = raw[i]
        i += 1
    if cat:
        for c, cats in zip(cat, pipe.named_steps["pre"].named_transformers_["cat"].categories_):
            importances[c] = raw[i : i + len(cats)].sum()
            i += len(cats)
    top = sorted(importances.items(), key=lambda kv: kv[1], reverse=True)[:10]

    return jsonify(
        target=target,
        task="classification" if clf else "regression",
        rows=len(data),
        features=len(features),
        metrics=[{"label": l, "value": round(v, 3)} for l, v in metrics],
        cv={"label": cv_label, "mean": round(float(cv.mean()), 3), "std": round(float(cv.std()), 3)},
        verdict=verdict,
        importances=[{"label": k, "value": round(float(v), 3)} for k, v in top],
    )


@app.errorhandler(404)
def not_found(_):
    return jsonify(error="Not found. The dataset may have expired if the server restarted."), 404


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="That file is over the 10 MB limit."), 413


if __name__ == "__main__":
    app.run(debug=True, port=5000)
