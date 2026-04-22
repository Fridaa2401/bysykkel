# Technical Report: End-to-End BI Solution for Oslo Bysykkel Rebalancing

## 1. Introduction and Scope

This technical report documents the end-to-end business intelligence solution developed for forecasting and supporting bike redistribution in Oslo Bysykkel. The purpose of the solution is to transform raw operational trip data and weather data into actionable next-morning rebalancing recommendations.

The solution is a prototype decision-support system. It does not replace Oslo Bysykkel's existing operational systems or driver judgement. Instead, it demonstrates how data can support more proactive planning by identifying stations that are likely to experience shortages or surpluses before the morning rush period.

The system covers the following parts of the BI value chain:

```text
Data acquisition -> Data storage -> Data processing -> Analytics -> Decision support -> Visualisation
```

The scope includes data collection, feature engineering, model training, model evaluation, prediction generation, rebalancing output generation, and dashboard visualisation. Full route optimisation, real-time station availability integration, vehicle capacity constraints, and production deployment are outside the scope of this prototype.

## 2. Data Acquisition and Storage

The solution uses two main data sources: Oslo Bysykkel trip data and MET Norway weather data.

Oslo Bysykkel trip data is downloaded through `src/download_bysykkel_data.py`. The script retrieves monthly trip files and stores them in `data/raw/`. Each trip record includes start time, end time, duration, start station, end station, and station coordinates. This provides the historical basis for understanding station-level usage patterns.

Weather data is downloaded through `src/download_weather_data.py`. Weather was included because Oslo Bysykkel confirmed that demand and redistribution needs vary with weather, weekday, and local usage conditions. The weather script retrieves two types of weather data:

| Weather data | Source | Use |
|---|---|---|
| Historical observations | MET Frost API, Oslo Blindern station `SN18700` | Model training |
| Daily forecast | MET Locationforecast API, Oslo city centre coordinates | Tomorrow prediction |

The weather forecast uses:

```text
latitude: 59.9139
longitude: 10.7522
```

Weather is summarised for the morning period from 06:00 to 09:00 Oslo time. The generated weather features include mean temperature, precipitation, wind speed, cloud cover, humidity, rainy-morning indicator, and cold-morning indicator.

The project uses file-based storage, which is suitable for a transparent and reproducible prototype. The most important folders are:

| Folder | Purpose |
|---|---|
| `data/raw/` | Raw monthly trip data |
| `data/processed/` | Processed station-flow and model datasets |
| `data/weather/` | Historical and forecast weather files |
| `outputs/predictions/` | Prediction and rebalancing outputs |
| `outputs/tables/` | Model evaluation outputs |
| `outputs/figures/` | Feature importance and visual outputs |

For a production system, this file-based structure should be replaced or supplemented with a database, cloud storage, or data warehouse.

## 3. Data Processing and Feature Engineering

The data processing layer transforms raw trip records into a station-level modelling dataset. The central target variable is morning net flow:

```text
net_flow = trips_out - trips_in
```

A positive net flow means that more bikes leave a station than arrive, which may indicate shortage risk. A negative net flow means that more bikes arrive than leave, which may indicate surplus risk.

The processing pipeline includes:

1. Reading raw monthly trip files.
2. Converting and sorting timestamps.
3. Aggregating morning trips by station and date.
4. Calculating trips out, trips in, and net flow.
5. Creating calendar features such as weekday, month, and weekend indicator.
6. Creating lag features such as `lag_1`, `lag_2`, `lag_3`, and `lag_7`.
7. Creating rolling features such as 3-day and 7-day rolling mean net flow.
8. Creating lagged and rolling trip-count features.
9. Merging historical weather features by date.
10. Saving the final model dataset.

The final model dataset is stored as:

```text
data/processed/model_data_morning_netflow.csv
```

The dataset contains station identifiers, calendar variables, historical demand indicators, weather variables, and the target variable `net_flow`.

Data quality is handled through timestamp conversion, missing-value inspection, station/date sorting, and removal of rows that cannot be used because lag features are unavailable. Weather values are merged by date. If historical weather is unavailable, the feature engineering notebook continues without weather features, which makes the pipeline more robust during development.

## 4. Analytics and Modelling

The analytics layer predicts station-level morning net flow. Three models were evaluated:

| Model | Description |
|---|---|
| Mean baseline | Predicts average historical net flow |
| Lag-1 baseline | Uses the previous day's net flow |
| Random Forest | Uses station, calendar, lag, rolling, trip-count, and weather features |

The baseline models are important because they show whether the machine learning model adds value beyond simple historical methods. The Random Forest model was selected as the main model because it performs well on structured tabular data, captures non-linear relationships, handles feature interactions, and provides feature importance values.

The Random Forest was implemented using `RandomForestRegressor` from scikit-learn. The model configuration is:

```text
n_estimators = 200
max_depth = 10
random_state = 42
n_jobs = -1
```

The model was validated using the latest 30 days as the test period. Performance was evaluated using Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE).

| Model | MAE | RMSE |
|---|---:|---:|
| Mean baseline | 2.80 | 4.05 |
| Lag-1 baseline | 1.22 | 1.86 |
| Random Forest | 0.89 | 1.22 |

The Random Forest achieved the strongest performance, with an MAE of 0.89. This means that the average prediction error is less than one bike per station in the test period. Compared with the lag-1 baseline, the Random Forest reduced MAE by approximately 27 percent. Compared with the mean baseline, it reduced MAE by approximately 68 percent.

After validation, the model is retrained on all available historical data and used to predict station-level net flow for calendar tomorrow. Tomorrow's prediction uses the latest MET weather forecast, while historical weather is used during model training.

## 5. Decision-Support Output and Dashboard

The prediction model produces station-level net-flow forecasts. These forecasts are converted into operational recommendations by `src/build_rebalancing_outputs.py`.

The recommendation logic classifies stations as:

| Risk type | Rule | Operational meaning |
|---|---|---|
| Shortage | Predicted net flow >= 2 | Add bikes |
| Surplus | Predicted net flow <= -2 | Remove bikes |
| Balanced | Between -2 and 2 | No immediate action |

The output builder generates three dashboard-ready files:

| File | Purpose |
|---|---|
| `station_status_table.csv` | Status for all stations, including risk type and map coordinates |
| `rebalancing_action_table.csv` | Prioritised list of stations requiring action |
| `movement_plan.csv` | Suggested movements from surplus stations to shortage stations |

The movement plan is a simple pairing method. It matches surplus stations with shortage stations based on the number of bikes to move. It is not a full route optimisation model because it does not include truck capacity, travel time, depot location, driver shifts, or road restrictions.

The visualisation layer is implemented in Streamlit through `app/streamlit_app.py`. The dashboard has three views:

| Dashboard view | Purpose |
|---|---|
| Operational Plan | Shows recommended station actions and movement plan |
| Network Overview | Shows station risk status on a map |
| Model Validation | Shows model comparison and feature importance |

The dashboard includes key operational indicators:

- stations requiring action
- total bikes to redistribute
- risk type per station
- recommended number of bikes to move
- downloadable movement plan

Earlier versions of the dashboard included assumed truck-time savings. This metric was removed because it was not supported by real operational data. The current dashboard therefore focuses on measurable model outputs and operational recommendations.

## 6. Operationalisation, Security, and Maintenance

The solution is operationalised as a batch pipeline through:

```text
src/run_pipeline.py
```

The pipeline performs the following steps:

1. Download the latest Oslo Bysykkel trip data.
2. Download Oslo weather forecast and historical observations.
3. Execute feature engineering.
4. Train and evaluate the prediction model.
5. Generate tomorrow predictions.
6. Build dashboard-ready rebalancing outputs.

The project also includes:

```text
run_daily_pipeline.sh
```

This can be scheduled with cron or another scheduler to refresh predictions daily. A suitable operational schedule would be early in the morning before redistribution planning begins.

Security and privacy risks are limited because the project uses public trip data and does not process personal user identities. However, API credentials must be handled carefully. The MET Frost client ID should be stored as an environment variable and should not be committed to Git.

For production use, the system would need:

- monitoring of API download success
- logging of pipeline failures
- validation of missing or stale data
- regular model retraining
- dashboard access control
- monitoring of model performance over time
- integration with real-time station availability

Scalability is acceptable for a prototype, but the raw data folder is large. A production version should use incremental loading, database storage, and separate training/inference workflows.

## 7. Conclusion

The technical solution demonstrates a complete end-to-end BI value chain for Oslo Bysykkel redistribution support. It collects trip and weather data, transforms the data into station-level features, trains and evaluates predictive models, generates next-day recommendations, and presents the results in an interactive dashboard.

The Random Forest model outperformed both baseline models, achieving an MAE of 0.89 and RMSE of 1.22. This indicates that the solution can forecast station-level morning net flow with useful accuracy for a prototype.

The weather integration strengthens the realism of the solution because Oslo Bysykkel confirmed that weather affects demand and redistribution needs. Historical weather observations are used for training, while daily weather forecasts are used for tomorrow's predictions.

The solution is technically feasible and operationally relevant, but it should be understood as decision support rather than a full operational optimisation system. The most important next steps are to integrate real-time station availability, validate recommendations against actual empty/full station events, and extend the movement plan into a true route optimisation model.
