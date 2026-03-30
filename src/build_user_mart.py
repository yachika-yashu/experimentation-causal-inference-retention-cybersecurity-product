from pathlib import Path
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "synthetic"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

CORE_FEATURE_EVENTS = [
    "vpn_enabled",
    "scam_detector_enabled",
    "identity_monitoring_enabled",
    "safe_browsing_enabled",
    "device_scan_completed",
]

# This function loads all 4 csv
def load_data():
    users = pd.read_csv(RAW_DIR / "users.csv", parse_dates=["install_date"])
    events = pd.read_csv(RAW_DIR / "events.csv", parse_dates=["event_time"])
    subscriptions = pd.read_csv(
        RAW_DIR / "subscriptions.csv",
        parse_dates=["trial_start_date", "conversion_date", "cancel_date"],
    )
    support = pd.read_csv(RAW_DIR / "support_tickets.csv", parse_dates=["ticket_date"])
    #standardizes all column names to lowercase
    users.columns = [c.lower() for c in users.columns]
    events.columns = [c.lower() for c in events.columns]
    subscriptions.columns = [c.lower() for c in subscriptions.columns]
    support.columns = [c.lower() for c in support.columns]

    return users, events, subscriptions, support

# extracting first milestone timestamps from raw telemetry.
def first_event_time(events, event_name, output_col):
    out = (
        events.loc[events["event_name"] == event_name, ["user_id", "event_time"]]
        .groupby("user_id")["event_time"]
        .min()
        .reset_index(name=output_col)
    )
    return out

#binary flag per user for whether they ever had one of the listed events
def event_flag(events, event_names, output_col):
    out = (
        events.loc[events["event_name"].isin(event_names), ["user_id"]]
        .drop_duplicates()
        .copy()
    )
    out[output_col] = 1
    return out

#counts how many distinct feature events a user triggered within a certain number of days after install
def distinct_event_count_within_window(events, event_names, max_days, output_col):
    tmp = events.loc[
        events["event_name"].isin(event_names) & events["days_since_install"].between(0, max_days),
        ["user_id", "event_name"],
    ].drop_duplicates()

    out = (
        tmp.groupby("user_id")["event_name"]
        .nunique()
        .reset_index(name=output_col)
    )
    return out

#this calculates number of unique sessions/days with app open
def app_open_metrics(events, max_days):
    tmp = events.loc[
        (events["event_name"] == "app_open") & events["days_since_install"].between(0, max_days)
    ].copy()

    if tmp.empty:
        return pd.DataFrame(
            columns=[
                "user_id",
                f"app_open_sessions_{max_days}d",
                f"app_open_days_{max_days}d",
            ]
        )

    tmp["install_day_number"] = np.floor(tmp["days_since_install"]).astype(int)

    out = (
        tmp.groupby("user_id", as_index=False)
        .agg(
            **{
                f"app_open_sessions_{max_days}d": ("session_id", "nunique"),
                f"app_open_days_{max_days}d": ("install_day_number", "nunique"),
            }
        )
    )
    return out

#counts how many times a user triggered certain events within a time window
def event_count_within_window(events, event_names, max_days, output_col):
    tmp = events.loc[
        events["event_name"].isin(event_names) & events["days_since_install"].between(0, max_days)
    ]

    if tmp.empty:
        return pd.DataFrame(columns=["user_id", output_col])

    out = (
        tmp.groupby("user_id")
        .size()
        .reset_index(name=output_col)
    )
    return out


def build_user_mart():
    #
    users, events, subscriptions, support = load_data()

    events = events.merge(users[["user_id", "install_date"]], on="user_id", how="left")
    events["days_since_install"] = (
        (events["event_time"] - events["install_date"]).dt.total_seconds() / 86400
    )

    mart = users.copy()

    # First key timestamps
    first_signup = first_event_time(events, "signup_complete", "first_signup_time")
    first_onboarding_start = first_event_time(events, "onboarding_start", "first_onboarding_start_time")
    first_onboarding_complete = first_event_time(events, "onboarding_complete", "first_onboarding_complete_time")
    first_trial_start = first_event_time(events, "premium_trial_started", "first_trial_start_time")
    first_paid_conversion = first_event_time(events, "premium_trial_converted", "first_paid_conversion_time")
    first_cancel = first_event_time(events, "subscription_cancelled", "first_cancel_time")
    first_advanced_feature = first_event_time(
        events, "advanced_scam_protection_enabled", "first_advanced_scam_protection_time"
    )

    # Event flags
    signup_flag = event_flag(events, ["signup_complete"], "signup_completed")
    onboarding_start_flag = event_flag(events, ["onboarding_start"], "onboarding_started")
    onboarding_complete_flag = event_flag(events, ["onboarding_complete"], "onboarding_completed")
    advanced_feature_flag = event_flag(
        events, ["advanced_scam_protection_enabled"], "advanced_scam_protection_enabled"
    )

    # Feature adoption
    features_3d = distinct_event_count_within_window(
        events, CORE_FEATURE_EVENTS, 3, "core_features_enabled_3d"
    )
    features_7d = distinct_event_count_within_window(
        events, CORE_FEATURE_EVENTS, 7, "core_features_enabled_7d"
    )
    features_total = (
        events.loc[events["event_name"].isin(CORE_FEATURE_EVENTS), ["user_id", "event_name"]]
        .drop_duplicates()
        .groupby("user_id")["event_name"]
        .nunique()
        .reset_index(name="core_features_enabled_total")
    )

    # Sessions / retention behavior
    app_open_7d = app_open_metrics(events, 7)
    app_open_30d = app_open_metrics(events, 30)

    # Other engagement
    alerts_30d = event_count_within_window(events, ["alert_viewed"], 30, "alerts_viewed_30d")
    subscription_views_30d = event_count_within_window(
        events, ["subscription_page_viewed"], 30, "subscription_page_views_30d"
    )

    # Support summary
    if support.empty:
        support_summary = pd.DataFrame(
            columns=["user_id", "support_ticket_count", "high_severity_ticket_count"]
        )
    else:
        support_summary = (
            support.groupby("user_id", as_index=False)
            .agg(
                support_ticket_count=("ticket_id", "count"),
                high_severity_ticket_count=("severity", lambda s: (s == "High").sum()),
            )
        )

    # Merge everything
    merge_frames = [
        first_signup,
        first_onboarding_start,
        first_onboarding_complete,
        first_trial_start,
        first_paid_conversion,
        first_cancel,
        first_advanced_feature,
        signup_flag,
        onboarding_start_flag,
        onboarding_complete_flag,
        advanced_feature_flag,
        features_3d,
        features_7d,
        features_total,
        app_open_7d,
        app_open_30d,
        alerts_30d,
        subscription_views_30d,
        subscriptions,
        support_summary,
    ]

    for df in merge_frames:
        mart = mart.merge(df, on="user_id", how="left")

    # Fill nulls for numeric / binary fields
    fill_zero_cols = [
        "signup_completed",
        "onboarding_started",
        "onboarding_completed",
        "advanced_scam_protection_enabled",
        "core_features_enabled_3d",
        "core_features_enabled_7d",
        "core_features_enabled_total",
        "app_open_sessions_7d",
        "app_open_days_7d",
        "app_open_sessions_30d",
        "app_open_days_30d",
        "alerts_viewed_30d",
        "subscription_page_views_30d",
        "trial_started",
        "converted_to_paid",
        "cancelled",
        "monthly_revenue",
        "support_ticket_count",
        "high_severity_ticket_count",
    ]

    for col in fill_zero_cols:
        if col in mart.columns:
            mart[col] = mart[col].fillna(0)

    int_like_cols = [
        "signup_completed",
        "onboarding_started",
        "onboarding_completed",
        "advanced_scam_protection_enabled",
        "core_features_enabled_3d",
        "core_features_enabled_7d",
        "core_features_enabled_total",
        "app_open_sessions_7d",
        "app_open_days_7d",
        "app_open_sessions_30d",
        "app_open_days_30d",
        "alerts_viewed_30d",
        "subscription_page_views_30d",
        "trial_started",
        "converted_to_paid",
        "cancelled",
        "support_ticket_count",
        "high_severity_ticket_count",
    ]

    for col in int_like_cols:
        if col in mart.columns:
            mart[col] = mart[col].astype(int)

    # Derived product metrics
    mart["activated_user_3d"] = (mart["core_features_enabled_3d"] >= 1).astype(int)
    mart["highly_activated_user_7d"] = (mart["core_features_enabled_7d"] >= 2).astype(int)
    mart["protected_retained_user_30d"] = (
        (mart["core_features_enabled_7d"] >= 1) & (mart["d30_retained"] == 1)
    ).astype(int)

    # Churn label for portfolio use
    mart["churned_30d_proxy"] = (
        (mart["d30_retained"] == 0) | (mart["cancelled"] == 1)
    ).astype(int)

    # Activation segment
    mart["activation_segment"] = np.select(
        [
            mart["core_features_enabled_7d"] == 0,
            mart["core_features_enabled_7d"] == 1,
            mart["core_features_enabled_7d"] >= 2,
        ],
        [
            "0 features",
            "1 feature",
            "2+ features",
        ],
        default="unknown",
    )

    # Save
    output_path = PROCESSED_DIR / "user_mart.csv"
    mart.to_csv(output_path, index=False)

    print("User mart created successfully.")
    print(f"Rows: {len(mart)}")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    build_user_mart()