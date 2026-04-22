# Oslo Bysykkel Rebalancing Decision Support

This project is a data-driven prototype for predicting next-morning station imbalances in Oslo Bysykkel and turning those predictions into practical rebalancing recommendations.

The goal is not to replace Oslo Bysykkel's existing operational systems or driver judgement. The goal is to demonstrate how historical trip data can support more proactive planning by identifying which stations are likely to become short of bikes or have a surplus before the morning rush period.

## Project Value

Oslo Bysykkel confirmed that redistribution is operationally challenging because demand is uneven across the city. There is high demand for bikes toward the city centre, while uphill areas are harder to keep supplied. Drivers start with a plan, but redistribution is still largely reactive in practice because needs change with weather, weekday, traffic, roadwork, and local demand patterns.

This project adds value by converting historical trip data into:

- station-level predictions of morning net flow
- shortage and surplus risk labels
- prioritized rebalancing actions
- suggested bike movements between surplus and shortage stations
- a dashboard for exploring the operational plan

## Repository Structure

```text
.
├── app/
│   └── streamlit_app.py                 # Dashboard for the operational plan
├── data/
│   ├── raw/                             # Monthly Oslo Bysykkel trip data
│   ├── processed/                       # Cleaned and feature-engineered datasets
│   └── weather/                         # Oslo weather forecast and observations
├── notebooks/
│   ├── data_understanding.ipynb         # Initial exploration of trip data
│   ├── feature_engineering.ipynb        # Morning flow and modelling features
│   ├── baseline_models.ipynb            # Baseline model evaluation
│   ├── prediction_model.ipynb           # Random Forest prediction model
│   └── business_evaluation.ipynb        # Rebalancing action and movement outputs
├── outputs/
│   ├── figures/                         # Model visualisations
│   ├── predictions/                     # Prediction and action outputs
│   └── tables/                          # Model comparison outputs
├── src/
│   ├── download_bysykkel_data.py        # Downloads monthly trip data
│   ├── download_weather_data.py         # Downloads Oslo weather data from MET
│   ├── build_rebalancing_outputs.py     # Builds dashboard-ready action outputs
│   └── run_pipeline.py                  # Runs the full notebook pipeline
├── requirements.txt
├── runtime.txt
└── run_daily_pipeline.sh
```

## Data

The raw data consists of monthly Oslo Bysykkel trip files from April 2019 onward. Each trip includes start time, end time, duration, start station, end station, and station coordinates.

The processed datasets aggregate trips into morning station-level flows. The key target is:

```text
net_flow = trips_out - trips_in
```

Positive net flow means more bikes leave a station than arrive. Negative net flow means more bikes arrive than leave.

## Weather Data

The project uses MET Norway weather data for Oslo city centre:

```text
latitude: 59.9139
longitude: 10.7522
```

Daily forecast weather is downloaded from the MET Locationforecast API and saved to:

- `data/weather/oslo_weather_forecast_hourly.csv`
- `data/weather/oslo_weather_forecast_daily.csv`

The daily forecast file summarizes tomorrow morning weather between 06:00 and 09:00 Oslo time. The generated features are:

- `temperature_mean_morning`
- `precipitation_sum_morning`
- `wind_speed_mean_morning`
- `cloud_cover_mean_morning`
- `humidity_mean_morning`
- `is_rainy_morning`
- `is_cold_morning`

Historical weather can also be downloaded from MET Frost if a Frost client ID is available. Set it as an environment variable before running the pipeline:

```bash
export FROST_CLIENT_ID="your_client_id_here"
```

By default, the script uses the Oslo Blindern weather station source `SN18700`. A different source can be selected with:

```bash
export FROST_SOURCE_ID="your_source_id_here"
```

If historical weather is available, the feature engineering notebook merges it into the model training data. If it is not available, the project still runs without weather features and prints a message explaining that historical weather was skipped.

## Modelling Approach

The project builds station-level features such as:

- day of week
- month
- weekend indicator
- lagged net flow
- rolling mean net flow
- lagged and rolling trip counts

Baseline models are compared against a Random Forest model. The Random Forest predictions are then used to classify stations as:

- `shortage`: likely to need more bikes
- `surplus`: likely to have too many bikes
- `balanced`: no immediate action suggested

When historical weather has been downloaded, the Random Forest also trains on the morning weather features listed above. Tomorrow's prediction then uses the latest MET forecast for the same weather columns.

## Key Outputs

The most important generated files are:

- `outputs/predictions/rf_predictions.csv`  
  Random Forest station-level net-flow predictions.

- `outputs/predictions/rf_predictions_tomorrow.csv`  
  Calendar-tomorrow station-level net-flow predictions.

- `outputs/predictions/station_status_table.csv`  
  Predicted station status, including risk type, bikes to move, and coordinates for mapping.

- `outputs/predictions/rebalancing_action_table.csv`  
  Prioritized list of stations requiring intervention.

- `outputs/predictions/movement_plan.csv`  
  Suggested movements from surplus stations to shortage stations.

- `outputs/tables/model_comparison.csv`  
  Model performance comparison.

- `outputs/figures/feature_importance.png`  
  Random Forest feature importance plot.

## Dashboard

The Streamlit dashboard presents the operational outputs in three views:

- `Operational Plan`: prioritized actions and suggested bike movements
- `Network Overview`: station risk map and station status table
- `Model Validation`: model comparison and feature importance

Run the dashboard with:

```bash
streamlit run app/streamlit_app.py
```

## Pipeline

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the full pipeline:

```bash
python src/run_pipeline.py
```

This downloads the latest available trip data and executes the notebooks in order.

The pipeline also downloads the latest Oslo weather forecast every time it runs and rebuilds the dashboard-ready rebalancing outputs from the tomorrow prediction file.

## Notes

The `data/raw` folder is large because it contains monthly trip data. For sharing or submitting the project, it may be better to include a sample of the raw data and rely on `src/download_bysykkel_data.py` to reproduce the full dataset.

The dashboard no longer presents assumed truck-time savings. The current value proposition is framed around decision support, proactive planning, and clearer prioritization of stations requiring rebalancing.
