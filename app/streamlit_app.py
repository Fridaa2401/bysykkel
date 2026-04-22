import pandas as pd
import streamlit as st
import pydeck as pdk
from pathlib import Path
import numpy as np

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
comparison_path = BASE_DIR / "outputs" / "tables" / "model_comparison.csv"
feature_importance_path = BASE_DIR / "outputs" / "figures" / "feature_importance.png"
weather_forecast_path = BASE_DIR / "data" / "weather" / "oslo_weather_forecast_daily.csv"

# -----------------------------
# Load data
# -----------------------------
station_status = pd.read_csv(status_path)
action_table = pd.read_csv(predictions_path)
movement_plan = pd.read_csv(movement_path)
model_comparison = pd.read_csv(comparison_path)
weather_forecast = pd.DataFrame()

if weather_forecast_path.exists():
    weather_forecast = pd.read_csv(weather_forecast_path)

for df in [station_status, action_table, movement_plan]:
    df["date"] = pd.to_datetime(df["date"])

if not weather_forecast.empty:
    weather_forecast["date"] = pd.to_datetime(weather_forecast["date"]).dt.date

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
selected_weather = weather_forecast[weather_forecast["date"] == selected_date].copy()

stations_rebalanced = len(selected_action)
total_bikes_moved = int(selected_action["bikes_to_move"].sum()) if not selected_action.empty else 0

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

    col1, col2 = st.columns(2)
    col1.metric("Stations requiring action", stations_rebalanced)
    col2.metric("Total bikes to redistribute", total_bikes_moved)

    st.subheader("Morning Weather Forecast")

    if not selected_weather.empty:
        weather = selected_weather.iloc[0]

        weather_cols = st.columns(5)
        weather_cols[0].metric(
            "Temperature",
            f"{weather['temperature_mean_morning']:.1f} °C"
        )
        weather_cols[1].metric(
            "Precipitation",
            f"{weather['precipitation_sum_morning']:.1f} mm"
        )
        weather_cols[2].metric(
            "Wind speed",
            f"{weather['wind_speed_mean_morning']:.1f} m/s"
        )
        weather_cols[3].metric(
            "Cloud cover",
            f"{weather['cloud_cover_mean_morning']:.0f}%"
        )
        weather_cols[4].metric(
            "Humidity",
            f"{weather['humidity_mean_morning']:.0f}%"
        )

        rain_status = "Rain expected" if weather["is_rainy_morning"] else "No rain expected"
        cold_status = "Cold morning" if weather["is_cold_morning"] else "Not a cold morning"
        st.caption(
            f"{rain_status}. {cold_status}. "
            "Weather summary covers the 06:00-09:00 morning period and is used as model input."
        )
    else:
        st.info(
            "No weather forecast is available for the selected date. "
            "Run `python src/download_weather_data.py` to refresh the weather data."
        )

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
        "shortage": [220, 53, 69, 220],   # red
        "surplus": [13, 110, 253, 220],   # blue
        "balanced": [40, 167, 69, 120]   # green
    }

    if not map_df.empty:
        map_df["risk_type"] = map_df["risk_type"].fillna("balanced")
        map_df["bikes_to_move"] = map_df["bikes_to_move"].fillna(0)
        map_df["predicted_net_flow"] = map_df["predicted_net_flow"].fillna(0)

        map_df["color"] = map_df["risk_type"].map(color_map).fillna(
            pd.Series([[120, 120, 120, 160]] * len(map_df), index=map_df.index)
        )

        map_df["radius"] = np.where(
            map_df["risk_type"] == "balanced",
            60,
            80 + np.sqrt(map_df["bikes_to_move"].clip(lower=0)) * 120
        )

        center_lat = map_df["station_latitude"].mean()
        center_lon = map_df["station_longitude"].mean()

        layer = pdk.Layer(
            "ScatterplotLayer",
            data=map_df,
            get_position='[station_longitude, station_latitude]',
            get_fill_color="color",
            get_line_color=[255, 255, 255, 180],
            get_radius="radius",
            radius_units="meters",
            radius_min_pixels=4,
            radius_max_pixels=25,
            pickable=True,
            opacity=0.8,
            stroked=True,
            filled=True,
            line_width_min_pixels=1,
        )

        view_state = pdk.ViewState(
            latitude=center_lat,
            longitude=center_lon,
            zoom=12,
            pitch=0
        )

        tooltip = {
            "html": """
                <div style="font-size: 13px;">
                    <b>Station:</b> {station_name}<br/>
                    <b>Status:</b> {risk_type}<br/>
                    <b>Predicted net flow:</b> {predicted_net_flow}<br/>
                    <b>Bikes to move:</b> {bikes_to_move}
                </div>
            """,
            "style": {
                "backgroundColor": "rgba(255, 255, 255, 0.95)",
                "color": "#111",
                "border": "1px solid #ddd",
                "borderRadius": "8px",
                "padding": "8px",
                },
        }

        st.caption("Bubble size reflects how many bikes may need to be moved.")

        st.pydeck_chart(
            pdk.Deck(
                layers=[layer],
                initial_view_state=view_state,
                tooltip=tooltip
            ),
            use_container_width=True,
            height=600,
        )
    else:
        st.warning("No station coordinates available for the selected date.")

    st.subheader("Station Status Table")
    st.dataframe(
        selected_status[[
            "station_name",
            "predicted_net_flow",
            "risk_type",
            "bikes_to_move"]
        ].sort_values(["risk_type", "bikes_to_move", "station_name"], ascending=[True, False, True]),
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
