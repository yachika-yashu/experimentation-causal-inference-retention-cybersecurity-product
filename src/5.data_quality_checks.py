from pathlib import Path
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "app_analytics.db"


def main():
    conn = sqlite3.connect(DB_PATH)
    users = pd.read_sql_query("SELECT * FROM raw_users", conn, parse_dates=["install_date"])
    events = pd.read_sql_query("SELECT * FROM raw_events", conn, parse_dates=["event_time"])
    mart = pd.read_sql_query(
        "SELECT * FROM user_mart",
        conn,
        parse_dates=[
            "install_date",
            "first_signup_time",
            "first_onboarding_start_time",
            "first_onboarding_complete_time",
            "first_trial_start_time",
            "first_paid_conversion_time",
            "first_cancel_time",
            "first_advanced_scam_protection_time",
            "trial_start_date",
            "conversion_date",
            "cancel_date",
        ],
    )

    events.columns = [c.lower() for c in events.columns]
    mart.columns = [c.lower() for c in mart.columns]

    dup_mask = events.drop(columns=["event_id"], errors="ignore").duplicated()
    missing_screen_name = events["screen_name"].isna().sum()
    unknown_feature = (events["feature_name"] == "unknown_feature").sum()

    variant_per_user = (
        events.groupby("user_id")["experiment_variant"].nunique().rename("variant_count").reset_index()
    )
    multi_variant_users = (variant_per_user["variant_count"] > 1).sum()

    signup_after_onboarding = (
        (mart["first_signup_time"].notna())
        & (mart["first_onboarding_complete_time"].notna())
        & (mart["first_onboarding_complete_time"] < mart["first_signup_time"])
    ).sum()

    conversion_before_trial = (
        (mart["first_trial_start_time"].notna())
        & (mart["first_paid_conversion_time"].notna())
        & (mart["first_paid_conversion_time"] < mart["first_trial_start_time"])
    ).sum()

    cancel_before_conversion = (
        (mart["first_cancel_time"].notna())
        & (mart["first_paid_conversion_time"].notna())
        & (mart["first_cancel_time"] < mart["first_paid_conversion_time"])
    ).sum()

    qc = pd.DataFrame(
        {
            "check": [
                "total_users",
                "total_event_rows",
                "duplicate_event_rows_excluding_event_id",
                "duplicate_event_rate_pct",
                "missing_screen_name_rows",
                "missing_screen_name_rate_pct",
                "unknown_feature_name_rows",
                "unknown_feature_name_rate_pct",
                "users_with_multiple_experiment_variants",
                "signup_after_onboarding_count",
                "conversion_before_trial_count",
                "cancel_before_conversion_count",
            ],
            "value": [
                len(users),
                len(events),
                int(dup_mask.sum()),
                round(100 * dup_mask.mean(), 2),
                int(missing_screen_name),
                round(100 * events["screen_name"].isna().mean(), 2),
                int(unknown_feature),
                round(100 * (events["feature_name"] == "unknown_feature").mean(), 2),
                int(multi_variant_users),
                int(signup_after_onboarding),
                int(conversion_before_trial),
                int(cancel_before_conversion),
            ],
        }
    )

    qc.to_sql("report_data_quality", conn, if_exists="replace", index=False)
    conn.close()

    print("Data quality report written to SQLite table: report_data_quality")
    print(qc)


if __name__ == "__main__":
    main()
