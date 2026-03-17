import pandas as pd
import streamlit as st
import pydeck as pdk
from pathlib import Path

st.set_page_config(
    page_title="Oslo Bysykkel Morning Rebalancing Dashboard",
    layout="wide"
)

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = Path(__file__).resolve().parents[1]

status_path = BASE_DIR / "outputs" / "predictions" / "station_status_table.csv"
movement_path = BASE_DIR / "outputs" / "predictions" / "movement_plan.csv"
predictions_path = BASE_DIR / "outputs" / "predictions" / "rebalancing_action_table.csv"
impact_path = BASE_DIR / "outputs" / "tables" / "daily_impact_summary.csv"
comparison_path = BASE_DIR / "outputs" / "tables" / "model_comparison.csv"
feature_importance_path = BASE_DIR / "outputs" / "figures" / "feature_importance.png"

# -----------------------------
# Load data
# -----------------------------
station_status = pd.read_csv(status_path)
action_table = pd.read_csv(predictions_path)
movement_plan = pd.read_csv(movement_path)
daily_impact = pd.read_csv(impact_path)
model_comparison = pd.read_csv(comparison_path)

for df in [station_status, action_table, movement_plan, daily_impact]:
    df["date"] = pd.to_datetime(df["date"])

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

selected_status = station_status[station_status["date"].dt.date == selected_date].copy()
selected_action = action_table[action_table["date"].dt.date == selected_date].copy()
selected_moves = movement_plan[movement_plan["date"].dt.date == selected_date].copy()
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
    st.title("Oslo Bysykkel Next-Morning Rebalancing Dashboard")

    st.markdown(
        """
         This view shows the **automatic rebalancing plan** for the selected operational day.
         The goal is to support morning redistribution planning by showing:
         - which stations are expected to become unbalanced
         - how many bicycles need to be moved
         - where bicycles should be moved from and to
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


    st.subheader("Automatic Rebalancing Plan")
    st.markdown(
        """
        The table below shows the suggested bicycle movements between stations.
        """
    )

    if not selected_moves.empty:
        st.dataframe(
            selected_moves[[
                "move_rank",
                "from_station_name",
                "to_station_name",
                "bikes_to_move"
            ]],
            use_container_width=True
        )
    else:
        st.warning("No movement plan available for the selected date.")

    st.subheader("Stations Requiring Immediate Action")
    st.dataframe(
        selected_action[[
            "priority_rank",
            "station_name",
            "risk_type",
            "bikes_to_move",
            "recommended_action",
            "deadline"
        ]].sort_values("priority_rank").head(10),
        use_container_width=True
    )

    st.subheader("Download Operational Files")

    movement_csv = selected_moves.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download movement plan (CSV)",
        data=movement_csv,
        file_name=f"movement_plan_{selected_date}.csv",
        mime="text/csv"
    )


# -----------------------------
# Page 2: Network Overview
# -----------------------------
elif page == "Network Overview":
    st.title("Network Overview")

    st.markdown(
        """
        This view shows the predicted status of all stations in the network for the selected morning.
        - **Red** = expected shortage / risk of empty station  
        - **Blue** = expected surplus / risk of full station  
        - **Green** = expected balanced station
        """
    )

    map_df = selected_status.dropna(subset=["station_latitude", "station_longitude"]).copy()

    color_map = {
        "shortage": [255, 99, 71],   # red
        "surplus": [65, 105, 225],   # blue
        "balanced": [60, 179, 113]   # green
    }

    if not map_df.empty:
        map_df["color"] = map_df["risk_type"].map(color_map)
        map_df["radius"] = map_df["bikes_to_move"].replace(0, 1) * 70

        layer = pdk.Layer(
            "ScatterplotLayer",
            data=map_df,
            get_position='[station_longitude, station_latitude]',
            get_fill_color="color",
            get_radius="radius",
            pickable=True,
            opacity=0.75,
            stroked=True,
            filled=True
        )

        view_state = pdk.ViewState(
            latitude=59.9139,
            longitude=10.7522,
            zoom=11,
            pitch=0
        )

        tooltip = {
            "html": """
                <b>Station:</b> {station_name}<br/>
                <b>Status:</b> {risk_type}<br/>
                <b>Predicted net flow:</b> {predicted_net_flow}<br/>
                <b>Bikes to move:</b> {bikes_to_move}
            """,
            "style": {"backgroundColor": "white", "color": "black"}
        }

        st.pydeck_chart(
            pdk.Deck(
                layers=[layer],
                initial_view_state=view_state,
                tooltip=tooltip
            )
        )

    st.subheader("Station Status Table")
    st.dataframe(
        selected_status[[
            "station_name",
            "predicted_net_flow",
            "risk_type",
            "bikes_to_move"
        ]].sort_values("station_name"),
        use_container_width=True
    )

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