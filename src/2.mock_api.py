from pathlib import Path
from fastapi import FastAPI, HTTPException
import pandas as pd
import numpy as np


app = FastAPI(title="Mock Telemetry API", version="1.0")

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "synthetic"


def _clean_records(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    datetime_cols = df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns
    for col in datetime_cols:
        df[col] = df[col].astype(str)
    df = df.replace({np.nan: None})
    return df.to_dict(orient="records")


def _read_csv(filename: str, parse_dates: list[str] | None = None) -> pd.DataFrame:
    file_path = DATA_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"{filename} not found in {DATA_DIR}")
    return pd.read_csv(file_path, parse_dates=parse_dates)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/users")
def get_users(limit: int | None = None):
    df = _read_csv("users.csv", parse_dates=["install_date"])
    if limit is not None:
        df = df.head(limit)
    return {"count": len(df), "data": _clean_records(df)}


@app.get("/events")
def get_events(limit: int | None = None):
    df = _read_csv("events.csv", parse_dates=["event_time"])
    if limit is not None:
        df = df.head(limit)
    return {"count": len(df), "data": _clean_records(df)}


@app.get("/subscriptions")
def get_subscriptions(limit: int | None = None):
    df = _read_csv(
        "subscriptions.csv",
        parse_dates=["trial_start_date", "conversion_date", "cancel_date"],
    )
    if limit is not None:
        df = df.head(limit)
    return {"count": len(df), "data": _clean_records(df)}


@app.get("/support_tickets")
def get_support_tickets(limit: int | None = None):
    df = _read_csv("support_tickets.csv", parse_dates=["ticket_date"])
    if limit is not None:
        df = df.head(limit)
    return {"count": len(df), "data": _clean_records(df)}
