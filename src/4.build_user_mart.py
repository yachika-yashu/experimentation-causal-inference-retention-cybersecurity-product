from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "app_analytics.db"

CORE_FEATURE_EVENTS = [
    "vpn_enabled",
    "scam_detector_enabled",
    "identity_monitoring_enabled",
    "safe_browsing_enabled",
    "device_scan_completed",
]


def load_data():
    conn = sqlite3.connect(DB_PATH)
    users = pd.read_sql_query("SELECT * FROM raw_users", conn, parse_dates=["install_date"])
    events = pd.read_sql_query("SELECT * FROM raw_events", conn, parse_dates=["event_time"])
    subscriptions = pd.read_sql_query(
        "SELECT * FROM raw_subscriptions",
        conn,
        parse_dates=["trial_start_date", "conversion_date", "cancel_date"],
    )
    support = pd.read_sql_query("SELECT * FROM raw_support_tickets", conn, parse_dates=["ticket_date"])
    conn.close()

    users.columns = [c.lower() for c in users.columns]
    events.columns = [c.lower() for c in events.columns]
    subscriptions.columns = [c.lower() for c in subscriptions.columns]
    support.columns = [c.lower() for c in support.columns]
    return users, events, subscriptions, support


def first_event_time(events, event_name, output_col):
    return (
        events.loc[events["event_name"] == event_name, ["user_id", "event_time"]]
        .groupby("user_id")["event_time"]
        .min()
        .reset_index(name=output_col)
    )


def event_flag(events, event_names, output_col):
    out = (
        events.loc[events["event_name"].isin(event_names), ["user_id"]]
        .drop_duplicates()
        .copy()
    )
    out[output_col] = 1
    return out


def distinct_event_count_within_window(events, event_names, max_days, output_col):
    tmp = events.loc[
        events["event_name"].isin(event_names) & events["days_since_install"].between(0, max_days),
        ["user_id", "event_name"],
    ].drop_duplicates()
    return tmp.groupby("user_id")["event_name"].nunique().reset_index(name=output_col)


def app_open_metrics(events, max_days):
    tmp = events.loc[
        (events["event_name"] == "app_open") & events["days_since_install"].between(0, max_days)
    ].copy()

    if tmp.empty:
        return pd.DataFrame(
            columns=["user_id", f"app_open_sessions_{max_days}d", f"app_open_days_{max_days}d"]
        )

    tmp["install_day_number"] = np.floor(tmp["days_since_install"]).astype(int)
    return (
        tmp.groupby("user_id", as_index=False)
        .agg(
            **{
                f"app_open_sessions_{max_days}d": ("session_id", "nunique"),
                f"app_open_days_{max_days}d": ("install_day_number", "nunique"),
            }
        )
    )


def event_count_within_window(events, event_names, max_days, output_col):
    tmp = events.loc[
        events["event_name"].isin(event_names) & events["days_since_install"].between(0, max_days)
    ]
    if tmp.empty:
        return pd.DataFrame(columns=["user_id", output_col])
    return tmp.groupby("user_id").size().reset_index(name=output_col)


def add_retention_flags(users, events):
    users = users.copy()
    app_opens = events.loc[events["event_name"] == "app_open"].copy()

    if app_opens.empty:
        users["d7_retained"] = 0
        users["d30_retained"] = 0
        return users

    app_opens["days_since_install"] = (
        (app_opens["event_time"] - app_opens["install_date"]).dt.total_seconds() / 86400
    )

    d7_users = app_opens.loc[app_opens["days_since_install"].between(1, 7), "user_id"].drop_duplicates()
    d30_users = app_opens.loc[app_opens["days_since_install"].between(1, 30), "user_id"].drop_duplicates()

    users["d7_retained"] = users["user_id"].isin(d7_users).astype(int)
    users["d30_retained"] = users["user_id"].isin(d30_users).astype(int)
    return users


def save_user_mart(mart: pd.DataFrame):
    conn = sqlite3.connect(DB_PATH)
    mart.to_sql("user_mart", conn, if_exists="replace", index=False)
    conn.close()


def build_user_mart():
    users, events, subscriptions, support = load_data()

    events = events.merge(users[["user_id", "install_date"]], on="user_id", how="left")
    events["days_since_install"] = (
        (events["event_time"] - events["install_date"]).dt.total_seconds() / 86400
    )

    if "d7_retained" not in users.columns or "d30_retained" not in users.columns:
        users = add_retention_flags(users, events)

    mart = users.copy()

    merge_frames = [
        first_event_time(events, "signup_complete", "first_signup_time"),
        first_event_time(events, "onboarding_start", "first_onboarding_start_time"),
        first_event_time(events, "onboarding_complete", "first_onboarding_complete_time"),
        first_event_time(events, "premium_trial_started", "first_trial_start_time"),
        first_event_time(events, "premium_trial_converted", "first_paid_conversion_time"),
        first_event_time(events, "subscription_cancelled", "first_cancel_time"),
        first_event_time(events, "advanced_scam_protection_enabled", "first_advanced_scam_protection_time"),
        event_flag(events, ["signup_complete"], "signup_completed"),
        event_flag(events, ["onboarding_start"], "onboarding_started"),
        event_flag(events, ["onboarding_complete"], "onboarding_completed"),
        event_flag(events, ["advanced_scam_protection_enabled"], "advanced_scam_protection_enabled"),
        distinct_event_count_within_window(events, CORE_FEATURE_EVENTS, 3, "core_features_enabled_3d"),
        distinct_event_count_within_window(events, CORE_FEATURE_EVENTS, 7, "core_features_enabled_7d"),
        (
            events.loc[events["event_name"].isin(CORE_FEATURE_EVENTS), ["user_id", "event_name"]]
            .drop_duplicates()
            .groupby("user_id")["event_name"]
            .nunique()
            .reset_index(name="core_features_enabled_total")
        ),
        app_open_metrics(events, 7),
        app_open_metrics(events, 30),
        event_count_within_window(events, ["alert_viewed"], 30, "alerts_viewed_30d"),
        event_count_within_window(events, ["subscription_page_viewed"], 30, "subscription_page_views_30d"),
        subscriptions,
    ]

    if support.empty:
        support_summary = pd.DataFrame(columns=["user_id", "support_ticket_count", "high_severity_ticket_count"])
    else:
        support_summary = (
            support.groupby("user_id", as_index=False)
            .agg(
                support_ticket_count=("ticket_id", "count"),
                high_severity_ticket_count=("severity", lambda s: (s == "High").sum()),
            )
        )
    merge_frames.append(support_summary)

    for df in merge_frames:
        mart = mart.merge(df, on="user_id", how="left")

    fill_zero_cols = [
        "signup_completed", "onboarding_started", "onboarding_completed",
        "advanced_scam_protection_enabled", "core_features_enabled_3d", "core_features_enabled_7d",
        "core_features_enabled_total", "app_open_sessions_7d", "app_open_days_7d",
        "app_open_sessions_30d", "app_open_days_30d", "alerts_viewed_30d",
        "subscription_page_views_30d", "trial_started", "converted_to_paid", "cancelled",
        "monthly_revenue", "support_ticket_count", "high_severity_ticket_count",
    ]
    for col in fill_zero_cols:
        if col in mart.columns:
            mart[col] = mart[col].fillna(0)

    int_like_cols = [
        "signup_completed", "onboarding_started", "onboarding_completed",
        "advanced_scam_protection_enabled", "core_features_enabled_3d", "core_features_enabled_7d",
        "core_features_enabled_total", "app_open_sessions_7d", "app_open_days_7d",
        "app_open_sessions_30d", "app_open_days_30d", "alerts_viewed_30d",
        "subscription_page_views_30d", "trial_started", "converted_to_paid", "cancelled",
        "support_ticket_count", "high_severity_ticket_count", "d7_retained", "d30_retained",
    ]
    for col in int_like_cols:
        if col in mart.columns:
            mart[col] = mart[col].astype(int)

    mart["activated_user_3d"] = (mart["core_features_enabled_3d"] >= 1).astype(int)
    mart["highly_activated_user_7d"] = (mart["core_features_enabled_7d"] >= 2).astype(int)
    mart["protected_retained_user_30d"] = (
        (mart["core_features_enabled_7d"] >= 1) & (mart["d30_retained"] == 1)
    ).astype(int)
    mart["churned_30d_proxy"] = ((mart["d30_retained"] == 0) | (mart["cancelled"] == 1)).astype(int)
    mart["activation_segment"] = np.select(
        [
            mart["core_features_enabled_7d"] == 0,
            mart["core_features_enabled_7d"] == 1,
            mart["core_features_enabled_7d"] >= 2,
        ],
        ["0 features", "1 feature", "2+ features"],
        default="unknown",
    )

    save_user_mart(mart)
    print("user_mart created successfully in SQLite")
    print(f"Rows: {len(mart)}")


if __name__ == "__main__":
    build_user_mart()
