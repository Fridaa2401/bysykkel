# Forecasting and Optimising Bike Redistribution in Oslo Bysykkel

## Executive Summary

This project develops a data-driven decision-support prototype for Oslo Bysykkel. The purpose is to predict next-morning station imbalances and translate those predictions into practical rebalancing recommendations. The solution uses historical trip data, engineered station-flow features, historical weather observations from MET Norway, and daily weather forecasts to support more proactive redistribution planning.

The business problem is operationally relevant. Oslo Bysykkel confirmed through email correspondence that redistribution is challenging because demand is geographically uneven. There is strong demand toward the city centre, while uphill areas are more difficult to keep supplied. Drivers start with a plan, but the work is still largely reactive because demand varies with weather, weekday, traffic, roadwork, and local usage patterns. Oslo Bysykkel also stated that an algorithmic route suggestion system is used as a starting point, but driver experience and ongoing judgement still play a major role.

The project adds value by converting raw trip data into a daily operational plan. The final prototype identifies stations at risk of shortage or surplus, estimates how many bikes should be moved, suggests movements between surplus and shortage stations, and presents the recommendations through a Streamlit dashboard. The model evaluation shows that the Random Forest model outperforms both baseline models. The Random Forest achieved a Mean Absolute Error (MAE) of 0.89, compared with 1.22 for the lag-1 baseline and 2.80 for the mean baseline. This means the model reduced average prediction error to less than one bike per station in the test period.

The solution should be understood as a decision-support prototype, not a full replacement for Oslo Bysykkel's operational systems. Its main value lies in improving planning visibility, supporting earlier prioritisation, and demonstrating how historical demand and weather data can be operationalised in a rebalancing workflow.

Bike-sharing systems play an important role in sustainable urban transportation by providing a flexible and low-emission option for short-distance travel. However, their effectiveness depends on reliable bike availability across stations. If users cannot find a bike when starting a trip, or cannot return a bike at their destination, the service becomes less reliable and less attractive as part of the urban mobility system.

## Business Problem

Bike-sharing systems depend on station availability. Users expect to find a bike when they want to start a trip and an available dock or return opportunity when they finish. In practice, stations become imbalanced because travel demand is not evenly distributed across the city.

Oslo Bysykkel described several operational challenges:

- There is high demand for bikes toward the city centre.
- Uphill areas are harder to keep supplied.
- Stations may become empty shortly after being refilled, and full shortly after being emptied.
- Redistribution by vehicle takes time, especially between full central stations and empty stations higher up in the city.
- Traffic and roadwork affect operational efficiency.
- Weather, weekday, and seasonal demand patterns influence usage.
- Electric bikes have changed usage patterns by making uphill cycling more attractive.

This creates a planning challenge. If Oslo Bysykkel wants high availability everywhere at all times, it would require significantly more vehicles and staff, increasing costs for the company and potentially for users. Therefore, the operational challenge is not simply to move more bikes, but to prioritise movements better.

These imbalances create both user-facing and operational issues:

- Users may be unable to start trips at empty stations.
- Users may experience reduced reliability if stations are repeatedly unavailable.
- Operations teams may need to respond reactively after imbalances have already occurred.
- Reactive redistribution can increase labour, vehicle, and logistics effort.
- Lower reliability can reduce user satisfaction and weaken the role of bike-sharing as a sustainable transport alternative.

The economic impact is difficult to quantify without internal revenue, cost, and failed-trip data. However, the direction of impact is clear. Missed trips can reduce usage and revenue potential, while inefficient redistribution can increase operational costs. This project therefore focuses on a measurable decision-support value: identifying likely imbalances earlier so that operations can prioritise interventions more systematically.

The business question for this project is:

> How can historical trip data and weather data be used to support more proactive station-level rebalancing decisions for Oslo Bysykkel?

The project addresses this by building a prototype that predicts morning net flow per station and converts the output into recommended rebalancing actions.

The goal is to support a shift from reactive to more proactive decision-making. Instead of only responding once stations are already empty or full, the prototype estimates where shortages and surpluses are likely to occur and produces an action plan before the morning rush period.

## Methodology and Data Basis

The project follows a data pipeline from raw trip data to operational recommendations.

The system architecture can be summarised as:

```text
Data -> Processing -> Analysis -> Decision Support -> Visualisation
```

In practical terms, this means:

1. Raw trip and weather data are collected.
2. Data is cleaned, aggregated, and structured.
3. Station-level demand indicators are generated.
4. A forecasting model estimates morning net bike flow.
5. Stations at risk of shortage or surplus are identified.
6. Redistribution recommendations are produced.
7. Results are displayed in an interactive dashboard.

The main data source is monthly Oslo Bysykkel trip data. Each trip record includes start time, end time, duration, start station, end station, and station coordinates. The raw data covers monthly trip files from April 2019 onward.

The trip data was aggregated into station-level morning flow. The target variable is:

```text
net_flow = trips_out - trips_in
```

A positive net flow means more bikes leave a station than arrive during the morning period. This can indicate a potential shortage. A negative net flow means more bikes arrive than leave, which can indicate a potential surplus.

The model dataset includes calendar, lag, rolling, trip-count, and weather features:

- station ID
- day of week
- month
- weekend indicator
- lagged net flow from previous days
- rolling mean net flow
- lagged trips out and trips in
- rolling trip counts
- mean morning temperature
- morning precipitation
- mean morning wind speed
- mean morning cloud cover
- mean morning humidity
- rainy morning indicator
- cold morning indicator

Weather was added because Oslo Bysykkel specifically highlighted weather as a factor affecting demand and redistribution needs. Historical weather observations were downloaded from MET Norway's Frost API using Oslo Blindern station data. Daily forecast weather was downloaded from MET Norway's Locationforecast API for Oslo city centre coordinates:

```text
latitude: 59.9139
longitude: 10.7522
```

The weather data is summarised for the morning period between 06:00 and 09:00 Oslo time. This aligns the external weather features with the project's operational focus on morning redistribution.

Three modelling approaches were evaluated:

| Model | Description |
|---|---|
| Mean baseline | Predicts using average historical net flow |
| Lag-1 baseline | Predicts using the previous day's net flow |
| Random Forest | Uses calendar, lag, rolling, trip-count, and weather features |

The Random Forest model was selected because it can capture non-linear patterns and interactions between station history, calendar effects, and weather conditions without requiring strong assumptions about the relationship between variables.

The analytical model estimates three operationally relevant outputs:

- expected net bike flow per station
- expected shortage or surplus risk
- recommended number of bikes to add or remove

## Analysis & Insights

The model comparison shows that the Random Forest performs best.

| Model | MAE | RMSE |
|---|---:|---:|
| Mean baseline | 2.80 | 4.05 |
| Lag-1 baseline | 1.22 | 1.86 |
| Random Forest | 0.89 | 1.22 |

The lag-1 baseline already performs relatively well, which indicates that yesterday's station flow is a strong predictor of tomorrow's station flow. However, the Random Forest improves on this by combining yesterday's flow with rolling patterns, calendar variables, station identity, trip-count features, and weather data.

Compared with the mean baseline, the Random Forest reduces MAE by approximately 68 percent. Compared with the lag-1 baseline, it reduces MAE by approximately 27 percent. This indicates that the model captures additional predictive patterns beyond simple historical averages and yesterday's behaviour.

The practical interpretation of MAE is especially important. An MAE of 0.89 means that the model is, on average, less than one bike away from the actual station-level morning net flow during the test period. This is a strong result for a station-level forecasting prototype.

The dashboard successfully generated next-day recommendations for 15 April 2026. It produced:

- a list of stations requiring action
- a risk type for each station: shortage or surplus
- estimated number of bikes to move
- suggested direction of action: add bikes or remove bikes
- a movement plan pairing surplus stations with shortage stations
- a network map showing station status
- a downloadable operational action plan

The highest-priority stations in the generated action table were located in central Oslo, including stations such as Olav Vs gate, Akersgata, Rådhusbrygge 4, and Møllergata. This is consistent with Oslo Bysykkel's feedback that central areas experience strong demand and redistribution pressure. This does not prove operational correctness, but it suggests that the recommendations are interpretable and aligned with known usage dynamics.

## Strategic Implications

The prototype demonstrates how Oslo Bysykkel could use data to support more proactive operations. Today, drivers begin with a plan, but redistribution is still largely reactive. The proposed solution creates an early indication of where imbalances are likely to occur before the morning rush period.

The strategic value lies in decision support:

- Faster identification of high-risk stations
- More systematic prioritisation of redistribution needs
- Better morning preparation for operational teams
- Reduced reliance on purely reactive judgement
- A stronger basis for combining algorithmic suggestions with driver experience

If implemented further, the expected impact would be:

- improved service reliability through earlier identification of risk stations
- increased number of successful trips if fewer users encounter unavailable stations
- reduced need for emergency redistribution by preparing actions earlier
- better resource efficiency through clearer prioritisation
- improved customer satisfaction through more predictable station availability

Even modest improvements in availability could have operational value, but this project does not claim a specific financial saving because internal cost, revenue, and failed-trip data were not available.

The project does not replace existing route optimisation tools. Instead, it complements them. Oslo Bysykkel already uses a system that suggests routes based on an algorithm, but final decisions are strongly influenced by experience and real-time assessment. This prototype can strengthen the planning layer by forecasting which stations are likely to become problematic before they do.

The most realistic implementation would be a hybrid workflow:

1. Forecast station-level shortage and surplus risk.
2. Generate a prioritised action table.
3. Use the output as input to route planning.
4. Allow drivers and operations managers to adjust recommendations based on real-time context.

This approach respects the complexity of physical operations while still using data to improve planning quality.

## Broader Sustainability

Bike-sharing contributes to urban sustainability by supporting low-emission mobility, reducing reliance on private cars, and improving first- and last-mile transport connections. However, redistribution operations also create costs and emissions when vehicles are used to move bikes between stations.

This project supports sustainability in two ways.

First, improved availability can make bike-sharing more reliable. If users are more confident that bikes will be available where and when they need them, city bikes become a more attractive substitute for short car trips or other less sustainable transport choices.

Second, better prioritisation can reduce unnecessary redistribution. By focusing operational attention on stations most likely to become imbalanced, the system can support more targeted interventions. This may help reduce avoidable vehicle kilometres, although this project does not directly measure truck routes, fuel use, or emissions.

The project also supports social sustainability. Better bike availability can improve access to affordable urban transport. However, there is a risk that optimisation could over-prioritise high-demand central areas at the expense of lower-demand neighbourhoods. A mature system should therefore balance efficiency with service equity.

Using the Sustainability Awareness Framework, the effects can also be described across three levels:

| Effect level | Project effect |
|---|---|
| First-order effect | Improved operational visibility and station availability planning |
| Second-order effect | More reliable bike-sharing can encourage greater use of sustainable transport |
| Third-order effect | Better data-driven mobility planning can support long-term sustainable urban transport systems |

## Limitation and Next Steps

The project has several limitations.

The first limitation is that the model uses trip data, not real-time station availability. Trip data shows completed movements but does not directly show whether users failed to find a bike or failed to return one. Real-time station capacity and availability would improve the model.

The second limitation is that the project does not use actual redistribution logs. Without operational records showing where drivers moved bikes, it is not possible to validate whether the recommended movement plan reduces workload or improves efficiency.

The third limitation is that the movement plan is a simple pairing of surplus and shortage stations. It does not solve a full vehicle-routing problem with truck capacity, travel time, traffic, depot location, driver shifts, or road restrictions.

The fourth limitation is that weather is represented at city level rather than station level. Oslo can have local variation, especially due to elevation and neighbourhood differences. However, city-level weather is a reasonable first step for a bachelor-level prototype.

The fifth limitation is that the project does not include events, holidays, school calendars, public transport disruptions, or real-time demand signals. These could be important predictors of unusual demand.

Recommended next steps:

1. Add real-time station availability and station capacity data.
2. Validate predictions against actual empty/full station events.
3. Add real redistribution logs to measure operational usefulness.
4. Expand the movement plan into a route optimisation model.
5. Include public holidays, major events, and school calendars.
6. Test whether electric bike adoption changes uphill/downhill demand patterns.
7. Evaluate service equity across neighbourhoods.

## Figures

Suggested figures to include in the final submitted document:

| Figure | Description | Source file |
|---|---|---|
| Figure 1 | Project pipeline from raw data to dashboard | Create from project workflow |
| Figure 2 | Model comparison table | `outputs/tables/model_comparison.csv` |
| Figure 3 | Random Forest feature importance | `outputs/figures/feature_importance.png` |
| Figure 4 | Operational Plan dashboard screenshot | Streamlit dashboard |
| Figure 5 | Network Overview map screenshot | Streamlit dashboard |
| Figure 6 | Example rebalancing action table | `outputs/predictions/rebalancing_action_table.csv` |

## Technical Solution

The technical solution is organised as a reproducible data pipeline.

Main scripts:

- `src/download_bysykkel_data.py`
- `src/download_weather_data.py`
- `src/build_rebalancing_outputs.py`
- `src/run_pipeline.py`

Main notebooks:

- `notebooks/data_understanding.ipynb`
- `notebooks/feature_engineering.ipynb`
- `notebooks/baseline_models.ipynb`
- `notebooks/prediction_model.ipynb`
- `notebooks/business_evaluation.ipynb`

Main dashboard:

- `app/streamlit_app.py`

The pipeline performs the following steps:

1. Download monthly Oslo Bysykkel trip data.
2. Download Oslo weather forecast and historical observations.
3. Aggregate trips into morning station-level flow.
4. Engineer lag, rolling, calendar, and weather features.
5. Train and evaluate baseline models and a Random Forest model.
6. Generate tomorrow's station-level predictions.
7. Convert predictions into station status, action table, and movement plan.
8. Display outputs in a Streamlit dashboard.

The weather integration has two parts. Historical weather observations are used for training, while daily forecast weather is used for tomorrow's prediction. The forecast file is refreshed each time the pipeline runs, which allows the next-day prediction to reflect updated weather expectations.

The Streamlit dashboard contains three views:

- Operational Plan: action table and movement plan
- Network Overview: map and station status table
- Model Validation: model comparison and feature importance

The full pipeline can be run with:

```bash
python src/run_pipeline.py
```

The dashboard can be run with:

```bash
streamlit run app/streamlit_app.py
```

## Appendix

### Appendix A

#### Sustainability Awareness Framework Evaluation

The Sustainability Awareness Framework can be used to evaluate the wider effects of the solution.

**Individual dimension**  
The solution can improve user experience by increasing the likelihood that bikes are available at the right stations. This can make city biking more reliable for individual users.

**Social dimension**  
Improved redistribution can support access to shared mobility. However, optimisation must be monitored to avoid over-serving already busy central areas while under-serving peripheral or lower-demand areas.

**Environmental dimension**  
Better rebalancing can support cycling as a low-emission transport option. If redistribution becomes more targeted, it may also reduce unnecessary vehicle-based rebalancing. The current prototype does not measure emissions directly.

**Economic dimension**  
The prototype can support more efficient planning by helping operations teams prioritise stations. Better prioritisation may reduce wasted operational effort, although actual cost savings would need to be validated using operational data.

**Technical dimension**  
The solution is reproducible and modular. However, it depends on external APIs and data quality. A production version would need robust monitoring, API error handling, and model retraining procedures.

### Solution

The solution is a decision-support prototype for station-level morning rebalancing. It predicts station imbalance, classifies stations as shortage, surplus, or balanced, and generates an operational action table.

Core outputs:

- `outputs/predictions/rf_predictions_tomorrow.csv`
- `outputs/predictions/station_status_table.csv`
- `outputs/predictions/rebalancing_action_table.csv`
- `outputs/predictions/movement_plan.csv`

The solution is designed to support human decision-making. It should be used as an input to operational planning, not as an automatic command system.

### Declaration of AI Use

AI assistance was used during the project to support coding, debugging, report drafting, and structuring of analysis. AI was used to help:

- inspect and explain project files
- identify clutter and improve project structure
- integrate MET Norway weather data into the pipeline
- draft README and report text
- formulate limitations and value propositions

All project decisions, interpretation of Oslo Bysykkel's response, validation of outputs, and final responsibility for the submitted work remain with the student group. AI-generated suggestions were reviewed and adapted before inclusion.

### Appendix B

#### Analysis Source Library

| Source | Use in project |
|---|---|
| Oslo Bysykkel trip data via Urban Sharing data endpoint | Main raw data source for trip history |
| Oslo Bysykkel email response from Oskar | Business context and operational problem validation |
| MET Norway Frost API | Historical weather observations for model training |
| MET Norway Locationforecast API | Daily Oslo weather forecast for next-day prediction |
| Streamlit documentation | Dashboard framework |
| scikit-learn documentation | Random Forest modelling and evaluation |
| pandas documentation | Data processing and feature engineering |

#### DBA Report Source Library

| Source | Relevance |
|---|---|
| Oslo Bysykkel email response | Confirms operational challenges, reactive redistribution, and role of driver judgement |
| Oslo Bysykkel trip data | Provides empirical basis for station-flow modelling |
| MET Norway Frost API | Supports historical weather feature creation |
| MET Norway Locationforecast API | Supports daily forecast updating |
| Model outputs from this project | Supports performance discussion and operational recommendations |

#### Technical Report Source Library

| Source | URL |
|---|---|
| MET Locationforecast API documentation | https://api.met.no/weatherapi/locationforecast/2.0/documentation |
| MET Locationforecast data model | https://docs.api.met.no/doc/locationforecast/datamodel.html |
| MET Frost API | https://frost.met.no/ |
| MET Weather API overview | https://api.met.no/ |
| scikit-learn RandomForestRegressor | https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html |
| pandas documentation | https://pandas.pydata.org/docs/ |
| Streamlit documentation | https://docs.streamlit.io/ |

#### Video Source Library

Suggested sources and visuals for the video:

- Dashboard screen recording from Streamlit
- Operational Plan screenshot
- Network Overview map screenshot
- Model comparison table
- Feature importance figure
- Short quote/paraphrase from Oslo Bysykkel email about reactive redistribution and weather-sensitive demand
- MET Norway weather-data explanation
- Simple pipeline diagram showing data, model, and dashboard
