from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import matplotlib.pyplot as plt


st.set_page_config(
    page_title="Cybersecurity Product Analytics",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "app_analytics.db"


@st.cache_data
def load_table(table_name: str, parse_dates: list[str] | None = None) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn, parse_dates=parse_dates)
    finally:
        conn.close()
    return df


def metric_value(kpi_df: pd.DataFrame, metric_name: str):
    row = kpi_df.loc[kpi_df["metric"] == metric_name, "value"]
    return row.iloc[0] if not row.empty else None


def show_kpi_cards(kpi_df: pd.DataFrame):
    c1, c2, c3, c4 = st.columns(4)
    c5, c6, c7, c8 = st.columns(4)

    c1.metric("Users", f"{int(metric_value(kpi_df, 'Users')):,}")
    c2.metric("Onboarding Completion %", f"{metric_value(kpi_df, 'Onboarding Completion %'):.2f}%")
    c3.metric("Activated User 3D %", f"{metric_value(kpi_df, 'Activated User 3D %'):.2f}%")
    c4.metric("D7 Retention %", f"{metric_value(kpi_df, 'D7 Retention %'):.2f}%")

    c5.metric("D30 Retention %", f"{metric_value(kpi_df, 'D30 Retention %'):.2f}%")
    c6.metric("Trial Start %", f"{metric_value(kpi_df, 'Trial Start %'):.2f}%")
    c7.metric("Paid Conversion %", f"{metric_value(kpi_df, 'Paid Conversion %'):.2f}%")
    c8.metric("Churn 30D Proxy %", f"{metric_value(kpi_df, 'Churn 30D Proxy %'):.2f}%")


def render_funnel(funnel_df: pd.DataFrame):
    stage_map = {
        "installed_users": "Installed",
        "signup_completed": "Signup Completed",
        "onboarding_started": "Onboarding Started",
        "onboarding_completed": "Onboarding Completed",
        "activated_user_3d": "Activated in 3 Days",
        "trial_started": "Trial Started",
        "converted_to_paid": "Converted to Paid",
    }

    fig = go.Figure(go.Funnel(
        y=funnel_df["stage"].map(stage_map),
        x=funnel_df["users"],
        textinfo="value+percent initial+percent previous",
    ))
    fig.update_layout(title="Overall Product Funnel", height=450)
    st.plotly_chart(fig, use_container_width=True)


def render_ab_chart(ab_df: pd.DataFrame):
    ab_df = ab_df.copy()
    metric_cols = [
        "onboarding_completed",
        "activated_user_3d",
        "d7_retained",
        "d30_retained",
        "trial_started",
        "converted_to_paid",
    ]

    plot_df = ab_df.melt(
        id_vars=["experiment_variant"],
        value_vars=metric_cols,
        var_name="metric",
        value_name="rate_pct",
    )

    metric_name_map = {
        "onboarding_completed": "Onboarding Completed",
        "activated_user_3d": "Activated User 3D",
        "d7_retained": "D7 Retained",
        "d30_retained": "D30 Retained",
        "trial_started": "Trial Started",
        "converted_to_paid": "Converted to Paid",
    }
    plot_df["metric"] = plot_df["metric"].map(metric_name_map)

    fig = go.Figure()
    for variant in plot_df["experiment_variant"].unique():
        temp = plot_df[plot_df["experiment_variant"] == variant]
        fig.add_trace(
            go.Bar(
                x=temp["metric"],
                y=temp["rate_pct"],
                name=variant,
            )
        )

    fig.update_layout(
        barmode="group",
        title="A/B Test Summary",
        yaxis_title="Rate (%)",
        xaxis_title="Metric",
        height=450,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_did_chart(did_df: pd.DataFrame):
    if did_df.empty:
        st.info("No DiD summary available.")
        return

    fig = go.Figure(
        go.Bar(
            x=did_df["outcome"],
            y=did_df["did_estimate_pct_points"],
            text=did_df["did_estimate_pct_points"],
        )
    )
    fig.update_layout(
        title="Difference-in-Differences Estimates",
        xaxis_title="Outcome",
        yaxis_title="DiD Estimate (percentage points)",
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_risk_chart(risk_df: pd.DataFrame):
    if risk_df.empty:
        st.info("Run the churn notebook export or add scored data to SQLite first.")
        return

    segment_col = risk_df.columns[0]

    fig = go.Figure(
        go.Bar(
            x=risk_df[segment_col],
            y=risk_df["actual_churn_rate_pct"],
            text=risk_df["actual_churn_rate_pct"],
        )
    )
    fig.update_layout(
        title="Actual Churn Rate by Risk Segment",
        xaxis_title="Risk Segment",
        yaxis_title="Actual Churn Rate (%)",
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_activation_chart(user_mart: pd.DataFrame):
    activation_summary = (
        user_mart.groupby("activation_segment", as_index=False)
        .agg(
            users=("user_id", "count"),
            d30_retention_pct=("d30_retained", lambda s: round(100 * s.mean(), 2)),
            paid_conversion_pct=("converted_to_paid", lambda s: round(100 * s.mean(), 2)),
            churn_pct=("churned_30d_proxy", lambda s: round(100 * s.mean(), 2)),
        )
    )

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=activation_summary["activation_segment"],
        y=activation_summary["d30_retention_pct"],
        name="D30 Retention %",
    ))
    fig.add_trace(go.Bar(
        x=activation_summary["activation_segment"],
        y=activation_summary["paid_conversion_pct"],
        name="Paid Conversion %",
    ))

    fig.update_layout(
        barmode="group",
        title="Activation Segment Performance",
        xaxis_title="Activation Segment",
        yaxis_title="Rate (%)",
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_data_quality(qc_df: pd.DataFrame):
    st.dataframe(qc_df, use_container_width=True, hide_index=True)


def main():
    st.title("Cybersecurity Product Analytics App")

    kpi_df = load_table("report_kpi_summary")
    funnel_df = load_table("report_funnel_summary")
    ab_df = load_table("report_ab_summary")
    did_df = load_table("report_did_summary")
    risk_df = load_table("report_risk_summary")
    qc_df = load_table("report_data_quality")
    user_mart = load_table("user_mart", parse_dates=["install_date"])

    page = st.sidebar.radio(
        "Navigation",
        [
            "Executive Overview",
            "Funnel & Retention",
            "A/B Test",
            "Causal Inference",
            "Churn Risk",
            "Data Quality",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.write(f"Database: `{DB_PATH.name}`")

    if page == "Executive Overview":
        st.subheader("Executive Overview")
        show_kpi_cards(kpi_df)

        c1, c2 = st.columns(2)
        with c1:
            render_funnel(funnel_df)
        with c2:
            render_activation_chart(user_mart)

        st.markdown("### KPI Summary")
        st.dataframe(kpi_df, use_container_width=True, hide_index=True)

    elif page == "Funnel & Retention":
        st.subheader("Funnel & Retention")
        render_funnel(funnel_df)
        st.markdown("### Funnel Summary")
        st.dataframe(funnel_df, use_container_width=True, hide_index=True)

        st.markdown("### Activation Segment Performance")
        render_activation_chart(user_mart)

    elif page == "A/B Test":
        st.subheader("A/B Test — Guided Onboarding")
        render_ab_chart(ab_df)
        st.markdown("### Experiment Summary")
        st.dataframe(ab_df, use_container_width=True, hide_index=True)

    elif page == "Causal Inference":
        st.subheader("Causal Inference — Phased Rollout")
        render_did_chart(did_df)
        st.markdown("### DiD Summary")
        st.dataframe(did_df, use_container_width=True, hide_index=True)

    elif page == "Churn Risk":
        st.subheader("Churn Risk")
        render_risk_chart(risk_df)
        st.markdown("### Risk Summary")
        st.dataframe(risk_df, use_container_width=True, hide_index=True)

        if "risk_segment_7d_model" in user_mart.columns and "churn_probability_7d_model" in user_mart.columns:
            high_risk = user_mart.loc[
                user_mart["risk_segment_7d_model"] == "High",
                [
                    "user_id",
                    "churn_probability_7d_model",
                    "risk_segment_7d_model",
                    "core_features_enabled_7d",
                    "app_open_days_7d",
                    "d7_retained",
                    "activated_user_3d",
                    "highly_activated_user_7d",
                ],
            ].sort_values("churn_probability_7d_model", ascending=False).head(20)

            st.markdown("### Top High-Risk Users")
            st.dataframe(high_risk, use_container_width=True, hide_index=True)
        else:
            st.info("High-risk scoring columns not found in user_mart. Add scored outputs to SQLite if needed.")

    elif page == "Data Quality":
        st.subheader("Data Quality")
        render_data_quality(qc_df)


if __name__ == "__main__":
    main()