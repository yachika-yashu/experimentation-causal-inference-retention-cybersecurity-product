from pathlib import Path
import sqlite3
import pandas as pd
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "app_analytics.db"


def build_funnel(df):
    stage_defs = [
        ("installed_users", pd.Series(True, index=df.index)),
        ("signup_completed", df["signup_completed"] == 1),
        ("onboarding_started", df["onboarding_started"] == 1),
        ("onboarding_completed", df["onboarding_completed"] == 1),
        ("activated_user_3d", df["activated_user_3d"] == 1),
        ("trial_started", df["trial_started"] == 1),
        ("converted_to_paid", df["converted_to_paid"] == 1),
    ]
    rows = []
    prev_count = len(df)
    for stage_name, mask in stage_defs:
        count = int(mask.sum())
        rows.append(
            {
                "stage": stage_name,
                "users": count,
                "stage_to_stage_conversion_pct": round(100 * count / prev_count, 2) if prev_count else np.nan,
                "overall_conversion_pct": round(100 * count / len(df), 2) if len(df) else np.nan,
            }
        )
        prev_count = count
    return pd.DataFrame(rows)


def main():
    conn = sqlite3.connect(DB_PATH)
    mart = pd.read_sql_query("SELECT * FROM user_mart", conn, parse_dates=["install_date"])

    mart["has_support_ticket"] = (mart["support_ticket_count"] > 0).astype(int)

    kpi_summary = pd.DataFrame(
        {
            "metric": [
                "Users",
                "Onboarding Completion %",
                "Activated User 3D %",
                "D7 Retention %",
                "D30 Retention %",
                "Trial Start %",
                "Paid Conversion %",
                "Churn 30D Proxy %",
            ],
            "value": [
                len(mart),
                round(100 * mart["onboarding_completed"].mean(), 2),
                round(100 * mart["activated_user_3d"].mean(), 2),
                round(100 * mart["d7_retained"].mean(), 2),
                round(100 * mart["d30_retained"].mean(), 2),
                round(100 * mart["trial_started"].mean(), 2),
                round(100 * mart["converted_to_paid"].mean(), 2),
                round(100 * mart["churned_30d_proxy"].mean(), 2),
            ],
        }
    )

    funnel_summary = build_funnel(mart)

    ab_summary = (
        mart.groupby("experiment_variant", as_index=False)
        .agg(
            users=("user_id", "count"),
            onboarding_completed=("onboarding_completed", "mean"),
            activated_user_3d=("activated_user_3d", "mean"),
            d7_retained=("d7_retained", "mean"),
            d30_retained=("d30_retained", "mean"),
            trial_started=("trial_started", "mean"),
            converted_to_paid=("converted_to_paid", "mean"),
            cancelled=("cancelled", "mean"),
            has_support_ticket=("has_support_ticket", "mean"),
        )
    )
    rate_cols = [c for c in ab_summary.columns if c not in ["experiment_variant", "users"]]
    ab_summary[rate_cols] = (ab_summary[rate_cols] * 100).round(2)

    android_rollout = pd.Timestamp("2025-02-10")
    ios_rollout = pd.Timestamp("2025-03-05")
    did_df = mart[(mart["platform"].isin(["Android", "iOS"])) & (mart["install_date"] < ios_rollout)].copy()
    did_df["treated"] = (did_df["platform"] == "Android").astype(int)
    did_df["post"] = (did_df["install_date"] >= android_rollout).astype(int)

    def manual_did(df, outcome):
        table = df.groupby(["platform", "post"])[outcome].mean().unstack()
        table.columns = ["before", "after"]
        table["change"] = table["after"] - table["before"]
        did_est = table.loc["Android", "change"] - table.loc["iOS", "change"]
        return {
            "outcome": outcome,
            "android_before_pct": round(table.loc["Android", "before"] * 100, 2),
            "android_after_pct": round(table.loc["Android", "after"] * 100, 2),
            "ios_before_pct": round(table.loc["iOS", "before"] * 100, 2),
            "ios_after_pct": round(table.loc["iOS", "after"] * 100, 2),
            "did_estimate_pct_points": round(did_est * 100, 2),
        }

    did_summary = pd.DataFrame(
        [
            manual_did(did_df, "advanced_scam_protection_enabled"),
            manual_did(did_df, "d30_retained"),
            manual_did(did_df, "trial_started"),
            manual_did(did_df, "converted_to_paid"),
        ]
    )

    scored_exists = pd.read_sql_query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='user_mart_scored_7d_model'",
        conn,
    )
    if not scored_exists.empty:
        scored = pd.read_sql_query("SELECT * FROM user_mart_scored_7d_model", conn)
        risk_summary = (
            scored.groupby("risk_segment_7d_model", as_index=False)
            .agg(
                users=("user_id", "count"),
                avg_churn_probability_pct=("churn_probability_7d_model", lambda s: round(100 * s.mean(), 2)),
                actual_churn_rate_pct=("churned_30d_proxy", lambda s: round(100 * s.mean(), 2)),
                avg_core_features_7d=("core_features_enabled_7d", "mean"),
                avg_app_open_days_7d=("app_open_days_7d", "mean"),
            )
        )
    else:
        risk_summary = pd.DataFrame()

    kpi_summary.to_sql("report_kpi_summary", conn, if_exists="replace", index=False)
    funnel_summary.to_sql("report_funnel_summary", conn, if_exists="replace", index=False)
    ab_summary.to_sql("report_ab_summary", conn, if_exists="replace", index=False)
    did_summary.to_sql("report_did_summary", conn, if_exists="replace", index=False)
    risk_summary.to_sql("report_risk_summary", conn, if_exists="replace", index=False)
    conn.close()

    print("Reporting tables created in SQLite")


if __name__ == "__main__":
    main()
