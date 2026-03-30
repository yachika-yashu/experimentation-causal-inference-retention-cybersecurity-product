import os
import uuid
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


# ----------------------------
# Reproducibility
# ----------------------------
random.seed(42)
np.random.seed(42)

# ----------------------------
# Paths
# ----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data", "synthetic")
os.makedirs(DATA_DIR, exist_ok=True)

# ----------------------------
# Config
# ----------------------------
N_USERS = 5000
START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2025, 3, 31)
OBSERVATION_DAYS = 35

COUNTRIES = ["Canada", "United States", "United Kingdom"]
PLATFORMS = ["iOS", "Android", "Windows", "Mac"]
ACQUISITION_CHANNELS = ["Organic", "Paid Search", "Email", "Referral", "Social"]
EXPERIMENT_VARIANTS = ["control", "treatment"]

FEATURE_EVENTS = [
    "vpn_enabled",
    "scam_detector_enabled",
    "identity_monitoring_enabled",
    "safe_browsing_enabled",
    "device_scan_completed"
]

SUPPORT_TYPES = ["Billing", "Technical", "Onboarding", "Feature Question"]
SEVERITIES = ["Low", "Medium", "High"]

# Phased rollout for causal inference
# Android gets feature first, iOS later
ROLLOUT_DATES = {
    "Android": datetime(2025, 2, 10),
    "iOS": datetime(2025, 3, 5)
}


# ----------------------------
# Helpers
# ----------------------------
def random_date(start, end):
    delta = end - start
    return start + timedelta(
        days=random.randint(0, delta.days),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59),
    )


def assign_platform():
    return np.random.choice(PLATFORMS, p=[0.30, 0.35, 0.20, 0.15])


def assign_device_type(platform):
    return "Mobile" if platform in ["iOS", "Android"] else "Desktop"


def add_event(
    event_rows,
    user_id,
    event_time,
    event_name,
    platform,
    experiment_variant,
    session_id=None,
    feature_name=None,
    screen_name=None,
):
    if session_id is None:
        session_id = str(uuid.uuid4())

    event_rows.append(
        {
            "event_id": str(uuid.uuid4()),
            "user_id": user_id,
            "event_time": event_time,
            "session_id": session_id,
            "event_name": event_name,
            "feature_name": feature_name,
            "screen_name": screen_name,
            "platform": platform,
            "experiment_variant": experiment_variant,
        }
    )


def generate_users(n_users):
    rows = []

    for user_id in range(1, n_users + 1):
        install_date = random_date(START_DATE, END_DATE)
        platform = assign_platform()

        rows.append(
            {
                "user_id": user_id,
                "install_date": install_date,
                "country": np.random.choice(COUNTRIES, p=[0.45, 0.40, 0.15]),
                "platform": platform,
                "device_type": assign_device_type(platform),
                "acquisition_channel": np.random.choice(
                    ACQUISITION_CHANNELS, p=[0.35, 0.25, 0.15, 0.15, 0.10]
                ),
                "experiment_variant": np.random.choice(EXPERIMENT_VARIANTS, p=[0.5, 0.5]),
                "initial_plan_type": "Free",
            }
        )

    return pd.DataFrame(rows)


def simulate_user_journey(user):
    event_rows = []
    support_rows = []

    user_id = user["user_id"]
    install_date = pd.to_datetime(user["install_date"])
    platform = user["platform"]
    variant = user["experiment_variant"]
    acquisition_channel = user["acquisition_channel"]

    # Base session
    first_session_id = str(uuid.uuid4())

    # ----------------------------
    # Acquisition / onboarding logic
    # ----------------------------
    signup_prob = 0.88
    onboarding_prob = 0.72 if variant == "control" else 0.80

    # Channel effect
    if acquisition_channel == "Referral":
        signup_prob += 0.03
    elif acquisition_channel == "Paid Search":
        signup_prob -= 0.02

    add_event(
        event_rows,
        user_id,
        install_date,
        "app_install",
        platform,
        variant,
        session_id=first_session_id,
        screen_name="install",
    )

    signed_up = np.random.rand() < signup_prob

    trial_started = 0
    trial_start_date = None
    converted_to_paid = 0
    conversion_date = None
    cancelled = 0
    cancel_date = None
    monthly_revenue = 0.0
    onboarding_completed = 0
    feature_count = 0
    advanced_feature_enabled = 0
    advanced_feature_enable_time = None

    if not signed_up:
        subscription_row = {
            "user_id": user_id,
            "trial_started": 0,
            "trial_start_date": None,
            "converted_to_paid": 0,
            "conversion_date": None,
            "cancelled": 0,
            "cancel_date": None,
            "monthly_revenue": 0.0,
        }
        return event_rows, subscription_row, support_rows

    signup_time = install_date + timedelta(minutes=random.randint(1, 60))
    add_event(
        event_rows,
        user_id,
        signup_time,
        "signup_complete",
        platform,
        variant,
        session_id=first_session_id,
        screen_name="signup",
    )

    onboarding_start_time = signup_time + timedelta(minutes=random.randint(1, 20))
    add_event(
        event_rows,
        user_id,
        onboarding_start_time,
        "onboarding_start",
        platform,
        variant,
        session_id=first_session_id,
        screen_name="onboarding",
    )

    onboarding_completed = int(np.random.rand() < onboarding_prob)

    if onboarding_completed:
        onboarding_complete_time = onboarding_start_time + timedelta(minutes=random.randint(2, 25))
        add_event(
            event_rows,
            user_id,
            onboarding_complete_time,
            "onboarding_complete",
            platform,
            variant,
            session_id=first_session_id,
            screen_name="onboarding",
        )

        # Permissions event
        if np.random.rand() < 0.82:
            add_event(
                event_rows,
                user_id,
                onboarding_complete_time + timedelta(minutes=random.randint(1, 5)),
                "permission_granted",
                platform,
                variant,
                session_id=first_session_id,
                screen_name="permissions",
            )

        # ----------------------------
        # Feature adoption
        # ----------------------------
        for feature_event in FEATURE_EVENTS:
            base_prob = 0.25 if variant == "control" else 0.34

            if platform in ["Windows", "Mac"] and feature_event == "vpn_enabled":
                base_prob += 0.05

            if np.random.rand() < base_prob:
                feature_time = onboarding_complete_time + timedelta(
                    hours=random.randint(1, 72)
                )
                add_event(
                    event_rows,
                    user_id,
                    feature_time,
                    feature_event,
                    platform,
                    variant,
                    session_id=str(uuid.uuid4()),
                    feature_name=feature_event.replace("_enabled", "").replace("_completed", ""),
                    screen_name="feature_setup",
                )
                feature_count += 1

        # ----------------------------
        # Trial / conversion logic
        # ----------------------------
        base_trial_prob = 0.18 if variant == "control" else 0.24
        if feature_count >= 2:
            base_trial_prob += 0.12
        if feature_count >= 4:
            base_trial_prob += 0.05

        trial_started = int(np.random.rand() < min(base_trial_prob, 0.70))

        if trial_started:
            trial_start_date = onboarding_complete_time + timedelta(days=random.randint(0, 7))
            add_event(
                event_rows,
                user_id,
                trial_start_date,
                "premium_trial_started",
                platform,
                variant,
                session_id=str(uuid.uuid4()),
                feature_name="premium",
                screen_name="paywall",
            )

            base_convert_prob = 0.35 if variant == "control" else 0.41
            if feature_count >= 2:
                base_convert_prob += 0.06
            if acquisition_channel == "Referral":
                base_convert_prob += 0.03

            converted_to_paid = int(np.random.rand() < min(base_convert_prob, 0.85))

            if converted_to_paid:
                conversion_date = trial_start_date + timedelta(days=random.randint(5, 14))
                monthly_revenue = float(np.random.choice([9.99, 12.99, 14.99]))
                add_event(
                    event_rows,
                    user_id,
                    conversion_date,
                    "premium_trial_converted",
                    platform,
                    variant,
                    session_id=str(uuid.uuid4()),
                    feature_name="premium",
                    screen_name="subscription",
                )

                cancel_prob = 0.22
                if feature_count >= 3:
                    cancel_prob -= 0.05
                if platform == "Android":
                    cancel_prob += 0.02

                cancelled = int(np.random.rand() < max(cancel_prob, 0.05))

                if cancelled:
                    cancel_date = conversion_date + timedelta(days=random.randint(10, 45))
                    add_event(
                        event_rows,
                        user_id,
                        cancel_date,
                        "subscription_cancelled",
                        platform,
                        variant,
                        session_id=str(uuid.uuid4()),
                        feature_name="premium",
                        screen_name="subscription",
                    )

    # ----------------------------
    # Phased rollout for causal inference
    # ----------------------------
    # New feature available first on Android, later on iOS
    if onboarding_completed and platform in ROLLOUT_DATES:
        rollout_date = ROLLOUT_DATES[platform]

        # User must still be "in observation window" when rollout happens
        if rollout_date <= install_date + timedelta(days=OBSERVATION_DAYS):
            days_until_rollout = max((rollout_date - install_date).days, 0)
            adoption_offset = days_until_rollout + random.randint(0, 5)
            enable_time_candidate = install_date + timedelta(days=adoption_offset, hours=random.randint(8, 20))

            if enable_time_candidate <= install_date + timedelta(days=OBSERVATION_DAYS):
                advanced_prob = 0.18
                if variant == "treatment":
                    advanced_prob += 0.04
                if feature_count >= 2:
                    advanced_prob += 0.05

                if np.random.rand() < min(advanced_prob, 0.55):
                    advanced_feature_enabled = 1
                    advanced_feature_enable_time = enable_time_candidate

                    add_event(
                        event_rows,
                        user_id,
                        advanced_feature_enable_time,
                        "advanced_scam_protection_enabled",
                        platform,
                        variant,
                        session_id=str(uuid.uuid4()),
                        feature_name="advanced_scam_protection",
                        screen_name="feature_setup",
                    )

    # ----------------------------
    # Repeated sessions / retention behavior
    # ----------------------------
    # This makes the dataset look more realistic and enables D7 / D30 analysis
    engagement_score = 0.10
    engagement_score += 0.08 * onboarding_completed
    engagement_score += 0.04 * feature_count
    engagement_score += 0.08 * trial_started
    engagement_score += 0.10 * converted_to_paid
    engagement_score += 0.05 * advanced_feature_enabled

    for day in range(1, OBSERVATION_DAYS + 1):
        daily_prob = engagement_score * np.exp(-day / 28) + 0.015
        daily_prob = min(daily_prob, 0.75)

        if np.random.rand() < daily_prob:
            app_open_time = install_date + timedelta(
                days=day,
                hours=random.randint(7, 22),
                minutes=random.randint(0, 59),
            )
            session_id = str(uuid.uuid4())

            add_event(
                event_rows,
                user_id,
                app_open_time,
                "app_open",
                platform,
                variant,
                session_id=session_id,
                screen_name="home",
            )

            # Repeat feature usage / engagement events
            if feature_count > 0 and np.random.rand() < 0.25:
                add_event(
                    event_rows,
                    user_id,
                    app_open_time + timedelta(minutes=random.randint(1, 10)),
                    "alert_viewed",
                    platform,
                    variant,
                    session_id=session_id,
                    feature_name="security_alert",
                    screen_name="alerts",
                )

            if converted_to_paid and np.random.rand() < 0.08:
                add_event(
                    event_rows,
                    user_id,
                    app_open_time + timedelta(minutes=random.randint(2, 12)),
                    "subscription_page_viewed",
                    platform,
                    variant,
                    session_id=session_id,
                    feature_name="premium",
                    screen_name="subscription",
                )

            if np.random.rand() < 0.06:
                add_event(
                    event_rows,
                    user_id,
                    app_open_time + timedelta(minutes=random.randint(1, 8)),
                    "device_scan_completed",
                    platform,
                    variant,
                    session_id=session_id,
                    feature_name="device_scan",
                    screen_name="scan",
                )

    # ----------------------------
    # Support tickets
    # ----------------------------
    support_prob = 0.03
    if onboarding_completed and feature_count == 0:
        support_prob += 0.03
    if trial_started and not converted_to_paid:
        support_prob += 0.02
    if cancelled:
        support_prob += 0.04

    if np.random.rand() < support_prob:
        ticket_date = install_date + timedelta(days=random.randint(1, 25))
        support_rows.append(
            {
                "ticket_id": str(uuid.uuid4()),
                "user_id": user_id,
                "ticket_date": ticket_date,
                "ticket_type": np.random.choice(SUPPORT_TYPES),
                "severity": np.random.choice(SEVERITIES, p=[0.50, 0.35, 0.15]),
            }
        )

    subscription_row = {
        "user_id": user_id,
        "trial_started": int(trial_started),
        "trial_start_date": trial_start_date,
        "converted_to_paid": int(converted_to_paid),
        "conversion_date": conversion_date,
        "cancelled": int(cancelled),
        "cancel_date": cancel_date,
        "monthly_revenue": monthly_revenue,
    }

    return event_rows, subscription_row, support_rows


def inject_controlled_telemetry_issues(events_df):
    """
    Intentionally inject a very small number of realistic telemetry issues
    so the project can demonstrate data quality checks.
    """
    events_df = events_df.copy()

    # 1) Duplicate a tiny fraction of events
    dup_n = max(1, int(len(events_df) * 0.003))
    dup_rows = events_df.sample(dup_n, random_state=42).copy()
    dup_rows["event_id"] = [str(uuid.uuid4()) for _ in range(len(dup_rows))]
    events_df = pd.concat([events_df, dup_rows], ignore_index=True)

    # 2) Missing screen_name in a tiny fraction
    null_n = max(1, int(len(events_df) * 0.004))
    null_idx = events_df.sample(null_n, random_state=7).index
    events_df.loc[null_idx, "screen_name"] = None

    # 3) Inconsistent feature_name in a tiny fraction of feature events
    feature_mask = events_df["feature_name"].notna()
    feature_events = events_df[feature_mask]
    bad_n = max(1, int(len(feature_events) * 0.003))
    if len(feature_events) > 0:
        bad_idx = feature_events.sample(bad_n, random_state=9).index
        events_df.loc[bad_idx, "feature_name"] = "unknown_feature"

    return events_df


def add_retention_flags(users_df, events_df):
    users_df = users_df.copy()
    events_df = events_df.copy()

    install_map = users_df.set_index("user_id")["install_date"].to_dict()

    app_opens = events_df[events_df["event_name"] == "app_open"].copy()
    app_opens["install_date"] = app_opens["user_id"].map(install_map)
    app_opens["days_since_install"] = (
        pd.to_datetime(app_opens["event_time"]) - pd.to_datetime(app_opens["install_date"])
    ).dt.days

    d7 = (
        app_opens[(app_opens["days_since_install"] >= 1) & (app_opens["days_since_install"] <= 7)]
        .groupby("user_id")
        .size()
        .gt(0)
        .astype(int)
        .rename("d7_retained")
    )

    d30 = (
        app_opens[(app_opens["days_since_install"] >= 1) & (app_opens["days_since_install"] <= 30)]
        .groupby("user_id")
        .size()
        .gt(0)
        .astype(int)
        .rename("d30_retained")
    )

    users_df = users_df.merge(d7, on="user_id", how="left")
    users_df = users_df.merge(d30, on="user_id", how="left")
    users_df["d7_retained"] = users_df["d7_retained"].fillna(0).astype(int)
    users_df["d30_retained"] = users_df["d30_retained"].fillna(0).astype(int)

    return users_df


def main():
    users_df = generate_users(N_USERS)

    all_events = []
    all_subscriptions = []
    all_support = []

    for _, user in users_df.iterrows():
        event_rows, subscription_row, support_rows = simulate_user_journey(user)
        all_events.extend(event_rows)
        all_subscriptions.append(subscription_row)
        all_support.extend(support_rows)

    events_df = pd.DataFrame(all_events).sort_values(["user_id", "event_time"]).reset_index(drop=True)
    subscriptions_df = pd.DataFrame(all_subscriptions)
    support_df = pd.DataFrame(all_support)

    # Inject controlled telemetry quality issues
    events_df = inject_controlled_telemetry_issues(events_df)

    # Add retention labels to users table
    users_df = add_retention_flags(users_df, events_df)

    # Save files
    users_df.to_csv(os.path.join(DATA_DIR, "users.csv"), index=False)
    events_df.to_csv(os.path.join(DATA_DIR, "events.csv"), index=False)
    subscriptions_df.to_csv(os.path.join(DATA_DIR, "subscriptions.csv"), index=False)
    support_df.to_csv(os.path.join(DATA_DIR, "support_tickets.csv"), index=False)

    print("Upgraded synthetic telemetry datasets created successfully.")
    print(f"Users: {len(users_df)}")
    print(f"Events: {len(events_df)}")
    print(f"Subscriptions: {len(subscriptions_df)}")
    print(f"Support tickets: {len(support_df)}")


if __name__ == "__main__":
    main()