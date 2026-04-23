from pathlib import Path
import sqlite3
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "app_analytics.db"


def main():
    conn = sqlite3.connect(DB_PATH)
    mart = pd.read_sql_query("SELECT * FROM user_mart", conn)

    feature_cols = [
        "country",
        "platform",
        "device_type",
        "acquisition_channel",
        "experiment_variant",
        "signup_completed",
        "onboarding_started",
        "onboarding_completed",
        "core_features_enabled_3d",
        "core_features_enabled_7d",
        "app_open_sessions_7d",
        "app_open_days_7d",
        "d7_retained",
        "activated_user_3d",
        "highly_activated_user_7d",
    ]
    target_col = "churned_30d_proxy"

    model_df = mart[feature_cols + [target_col]].copy()
    X = model_df[feature_cols]
    y = model_df[target_col]

    categorical_features = [
        "country",
        "platform",
        "device_type",
        "acquisition_channel",
        "experiment_variant",
    ]
    numeric_features = [c for c in feature_cols if c not in categorical_features]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric_features),
            (
                "cat",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="ignore")),
                ]),
                categorical_features,
            ),
        ]
    )

    logreg = Pipeline([
        ("preprocessor", preprocessor),
        ("model", LogisticRegression(max_iter=2000, random_state=42)),
    ])
    rf = Pipeline([
        ("preprocessor", preprocessor),
        (
            "model",
            RandomForestClassifier(
                n_estimators=300, max_depth=8, min_samples_leaf=10, random_state=42
            ),
        ),
    ])

    logreg.fit(X_train, y_train)
    rf.fit(X_train, y_train)

    logreg_auc = roc_auc_score(y_test, logreg.predict_proba(X_test)[:, 1])
    rf_auc = roc_auc_score(y_test, rf.predict_proba(X_test)[:, 1])

    best_name = "Logistic Regression" if logreg_auc >= rf_auc else "Random Forest"
    best_pipeline = logreg if best_name == "Logistic Regression" else rf

    scored = mart.copy()
    scored["churn_probability_7d_model"] = best_pipeline.predict_proba(X)[:, 1]
    scored["risk_segment_7d_model"] = pd.cut(
        scored["churn_probability_7d_model"],
        bins=[-0.01, 0.33, 0.66, 1.0],
        labels=["Low", "Medium", "High"],
    ).astype(str)

    scored.to_sql("user_mart_scored_7d_model", conn, if_exists="replace", index=False)

    model_perf = pd.DataFrame(
        {
            "model": ["Logistic Regression", "Random Forest", "Best Model"],
            "roc_auc": [round(logreg_auc, 4), round(rf_auc, 4), round(max(logreg_auc, rf_auc), 4)],
            "notes": ["7-day feature model", "7-day feature model", best_name],
        }
    )
    model_perf.to_sql("report_model_performance", conn, if_exists="replace", index=False)

    conn.close()

    print(f"Churn scoring complete. Best model: {best_name}")
    print(f"Logistic Regression ROC AUC: {logreg_auc:.4f}")
    print(f"Random Forest ROC AUC: {rf_auc:.4f}")


if __name__ == "__main__":
    main()
