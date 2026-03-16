import pandas as pd
import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="Oslo Bysykkel Morning Rebalancing Dashboard",
    layout="wide"
)

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = Path(__file__).resolve().parents[1]

predictions_path = BASE_DIR / "outputs" / "predictions" / "rebalancing_action_table.csv"
impact_path = BASE_DIR / "outputs" / "tables" / "daily_impact_summary.csv"
comparison_path = BASE_DIR / "outputs" / "tables" / "model_comparison.csv"
feature_importance_path = BASE_DIR / "outputs" / "figures" / "feature_importance.png"

# -----------------------------
# Load data
# -----------------------------
action_table = pd.read_csv(predictions_path)
daily_impact = pd.read_csv(impact_path)
model_comparison = pd.read_csv(comparison_path)

action_table["date"] = pd.to_datetime(action_table["date"])
daily_impact["date"] = pd.to_datetime(daily_impact["date"])

# -----------------------------
# Sidebar controls
# -----------------------------
st.sidebar.header("Dashboard Controls")

page = st.sidebar.radio(
    "Go to",
    ["Operational Plan", "Network Overview", "Model Validation"]
)

available_dates = sorted(action_table["date"].dt.date.unique())
selected_date = st.sidebar.selectbox(
    "Select operational day",
    available_dates,
    index=len(available_dates) - 1
)

selected_action = action_table[action_table["date"].dt.date == selected_date].copy()
selected_impact = daily_impact[daily_impact["date"].dt.date == selected_date].copy()

if not selected_impact.empty:
    stations_rebalanced = int(selected_impact["stations_rebalanced"].iloc[0])
    total_bikes_moved = int(selected_impact["total_bikes_moved"].iloc[0])
    estimated_minutes_saved = int(selected_impact["estimated_minutes_saved"].iloc[0])
    estimated_truck_hours_saved = float(selected_impact["estimated_truck_hours_saved"].iloc[0])
else:
    stations_rebalanced = 0
    total_bikes_moved = 0
    estimated_minutes_saved = 0
    estimated_truck_hours_saved = 0.0

priority_cols = [
    "priority_rank",
    "station_name",
    "risk_type",
    "bikes_to_move",
    "recommended_action",
    "deadline"
]

full_cols = [
    "priority_rank",
    "station_id",
    "station_name",
    "predicted_net_flow",
    "risk_type",
    "bikes_to_move",
    "recommended_action",
    "deadline"
]

# -----------------------------
# Page 1: Operational Plan
# -----------------------------
if page == "Operational Plan":
    st.title("Oslo Bysykkel Morning Rebalancing Optimizer")

    st.markdown(
        """
        This view shows the **next-morning rebalancing plan** based on the most recently available historical trip data.
        It answers three practical questions:
        **Which stations need action, how many bikes should be moved, and what is the expected operational impact?**
        """
    )

    st.info(
        f"Forecast date: **{selected_date}**. "
        f"The recommendations below are intended to support redistribution planning before the 06:00–08:00 rush period."
    )

    st.subheader("Next Morning Rebalancing Plan")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Stations requiring action", stations_rebalanced)
    col2.metric("Total bikes to redistribute", total_bikes_moved)
    col3.metric("Estimated time saved (minutes)", estimated_minutes_saved)
    col4.metric("Estimated truck hours saved", f"{estimated_truck_hours_saved:.2f}")

    st.success(
        f"For {selected_date}, {stations_rebalanced} stations require intervention. "
        f"A total of {total_bikes_moved} bikes should be redistributed before 06:00."
    )

    st.subheader("Stations Requiring Immediate Action")
    st.markdown(
        """
        These are the highest-priority stations for the selected day, ranked by predicted imbalance severity.
        """
    )

    st.dataframe(
        selected_action[priority_cols]
        .sort_values("priority_rank")
        .head(10),
        use_container_width=True
    )

    st.subheader("Full Rebalancing Action Table")
    st.markdown(
        """
        The full action table below provides the recommended intervention for each station identified as unbalanced.
        """
    )

    st.dataframe(
        selected_action[full_cols].sort_values("priority_rank"),
        use_container_width=True
    )

    st.subheader("Download Operational Action Plan")
    csv_data = selected_action[full_cols].sort_values("priority_rank").to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download selected day action plan (CSV)",
        data=csv_data,
        file_name=f"rebalancing_action_plan_{selected_date}.csv",
        mime="text/csv"
    )

# -----------------------------
# Page 2: Network Overview
# -----------------------------
elif page == "Network Overview":
    st.title("Network Overview")

    st.markdown(
        """
        This view provides a simple overview of predicted **shortage** and **surplus** conditions across the network
        for the selected operational day.
        """
    )

    st.info(
        "A shortage means the station is expected to lose bikes during the morning rush. "
        "A surplus means the station is expected to gain bikes and may risk reduced docking availability."
    )

    st.subheader(f"Station Risk Breakdown for {selected_date}")

    if not selected_action.empty:
        risk_counts = selected_action["risk_type"].value_counts().reset_index()
        risk_counts.columns = ["risk_type", "count"]
        st.bar_chart(risk_counts.set_index("risk_type"))
    else:
        st.warning("No stations require intervention for the selected day.")

    st.subheader("Action Summary")
    summary_df = selected_action[["station_name", "risk_type", "bikes_to_move", "recommended_action"]].copy()
    st.dataframe(summary_df, use_container_width=True)

# -----------------------------
# Page 3: Model Validation
# -----------------------------
elif page == "Model Validation":
    st.title("Model Validation")

    st.markdown(
        """
        This view is intended for **technical validation** of the forecasting approach.
        It is not part of the operational action plan itself.

        The forecasting model used in the dashboard was compared against simple benchmark models during development:
        - **Mean baseline**: predicts a station's average historical imbalance
        - **Lag-1 baseline**: predicts tomorrow will look like the previous day
        - **Random Forest**: the main forecasting model used for the action recommendations
        """
    )

    st.subheader("Model Performance Comparison")
    st.markdown(
        """
        Lower values for **MAE** and **RMSE** indicate better predictive accuracy.
        These results are included to document that the forecasting model performs better than simple alternatives.
        """
    )

    st.dataframe(model_comparison, use_container_width=True)

    st.subheader("Model Explanation: Feature Importance")
    st.markdown(
        """
        Feature importance shows which variables contributed most to the Random Forest predictions.
        This helps explain how the model uses historical demand patterns to estimate future station imbalance.
        """
    )

    if feature_importance_path.exists():
        st.image(str(feature_importance_path), caption="Random Forest feature importance")
    else:
        st.warning("Feature importance image not found.")