from pathlib import Path
import sqlite3
import requests
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "app_analytics.db"
API_BASE_URL = "http://127.0.0.1:8000"

ENDPOINTS = {
    "raw_users": "/users",
    "raw_events": "/events",
    "raw_subscriptions": "/subscriptions",
    "raw_support_tickets": "/support_tickets",
}

PARSE_DATE_COLS = {
    "raw_users": ["install_date"],
    "raw_events": ["event_time"],
    "raw_subscriptions": ["trial_start_date", "conversion_date", "cancel_date"],
    "raw_support_tickets": ["ticket_date"],
}


def fetch_endpoint(endpoint: str) -> pd.DataFrame:
    response = requests.get(f"{API_BASE_URL}{endpoint}", timeout=120)
    response.raise_for_status()
    payload = response.json()
    return pd.DataFrame(payload.get("data", []))


def cast_dates(df: pd.DataFrame, table_name: str) -> pd.DataFrame:
    df = df.copy()
    for col in PARSE_DATE_COLS.get(table_name, []):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def main():
    health = requests.get(f"{API_BASE_URL}/health", timeout=10)
    health.raise_for_status()

    conn = sqlite3.connect(DB_PATH)
    try:
        for table_name, endpoint in ENDPOINTS.items():
            df = cast_dates(fetch_endpoint(endpoint), table_name)
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            print(f"Loaded {table_name}: {len(df)} rows")
    finally:
        conn.close()

    print(f"Raw data loaded into SQLite: {DB_PATH}")


if __name__ == "__main__":
    main()
