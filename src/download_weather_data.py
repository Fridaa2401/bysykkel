import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests


OSLO_LAT = 59.9139
OSLO_LON = 10.7522
OSLO_TZ = ZoneInfo("Europe/Oslo")
WEATHER_DIR = Path("data/weather")

FORECAST_URL = (
    "https://api.met.no/weatherapi/locationforecast/2.0/compact"
    f"?lat={OSLO_LAT}&lon={OSLO_LON}"
)

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "oslo-bysykkel-student-project/1.0 fridaa2401@outlook.com",
}

WEATHER_FEATURE_COLUMNS = [
    "temperature_mean_morning",
    "precipitation_sum_morning",
    "wind_speed_mean_morning",
    "cloud_cover_mean_morning",
    "humidity_mean_morning",
    "is_rainy_morning",
    "is_cold_morning",
]


def _summarise_morning_weather(weather_hourly):
    if weather_hourly.empty:
        return pd.DataFrame(columns=["date"] + WEATHER_FEATURE_COLUMNS)

    morning = weather_hourly[
        (weather_hourly["hour"] >= 6) & (weather_hourly["hour"] <= 9)
    ].copy()

    daily = (
        morning.groupby("date")
        .agg(
            temperature_mean_morning=("temperature", "mean"),
            precipitation_sum_morning=("precipitation", "sum"),
            wind_speed_mean_morning=("wind_speed", "mean"),
            cloud_cover_mean_morning=("cloud_cover", "mean"),
            humidity_mean_morning=("humidity", "mean"),
        )
        .reset_index()
    )

    daily["is_rainy_morning"] = (
        daily["precipitation_sum_morning"].fillna(0) > 0
    ).astype(int)
    daily["is_cold_morning"] = (
        daily["temperature_mean_morning"].fillna(99) < 5
    ).astype(int)

    return daily


def download_forecast():
    response = requests.get(FORECAST_URL, headers=HEADERS, timeout=30)
    response.raise_for_status()

    forecast = response.json()
    rows = []

    for item in forecast["properties"]["timeseries"]:
        time_utc = pd.to_datetime(item["time"], utc=True)
        time_oslo = time_utc.tz_convert("Europe/Oslo")

        instant = item["data"]["instant"]["details"]
        next_1h = item["data"].get("next_1_hours", {})
        next_1h_details = next_1h.get("details", {})
        next_1h_summary = next_1h.get("summary", {})

        rows.append(
            {
                "datetime": time_oslo,
                "date": time_oslo.date(),
                "hour": time_oslo.hour,
                "temperature": instant.get("air_temperature"),
                "wind_speed": instant.get("wind_speed"),
                "cloud_cover": instant.get("cloud_area_fraction"),
                "humidity": instant.get("relative_humidity"),
                "precipitation": next_1h_details.get("precipitation_amount", 0),
                "symbol_code": next_1h_summary.get("symbol_code"),
            }
        )

    weather_hourly = pd.DataFrame(rows)
    tomorrow = datetime.now(OSLO_TZ).date() + timedelta(days=1)
    forecast_daily = _summarise_morning_weather(weather_hourly)
    forecast_daily = forecast_daily[forecast_daily["date"] == tomorrow].copy()

    WEATHER_DIR.mkdir(parents=True, exist_ok=True)
    weather_hourly.to_csv(WEATHER_DIR / "oslo_weather_forecast_hourly.csv", index=False)
    forecast_daily.to_csv(WEATHER_DIR / "oslo_weather_forecast_daily.csv", index=False)

    print("Saved:", WEATHER_DIR / "oslo_weather_forecast_hourly.csv")
    print("Saved:", WEATHER_DIR / "oslo_weather_forecast_daily.csv")
    if not forecast_daily.empty:
        print(forecast_daily.to_string(index=False))


def download_historical_observations():
    client_id = os.getenv("FROST_CLIENT_ID")
    if not client_id:
        print("Skipping historical weather: FROST_CLIENT_ID is not set.")
        return

    client_secret = os.getenv("FROST_CLIENT_SECRET", "")
    frost_password = client_secret if os.getenv("FROST_USE_SECRET") == "1" else ""
    source_id = os.getenv("FROST_SOURCE_ID", "SN18700")
    start_date = os.getenv("WEATHER_START_DATE", "2019-04-01")
    url = "https://frost.met.no/observations/v0.jsonld"
    end_date = datetime.now(OSLO_TZ).date()
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    chunk_days = int(os.getenv("WEATHER_CHUNK_DAYS", "7"))

    elements = ",".join(
        [
            "air_temperature",
            "wind_speed",
            "cloud_area_fraction",
            "relative_humidity",
            "sum(precipitation_amount PT1H)",
        ]
    )

    observations = []

    chunk_start = start_ts
    while chunk_start < end_ts:
        chunk_end = min(chunk_start + pd.Timedelta(days=chunk_days), end_ts)

        params = {
            "sources": source_id,
            "referencetime": f"{chunk_start.date().isoformat()}/{chunk_end.date().isoformat()}",
            "elements": elements,
            "levels": "default",
            "timeoffsets": "default",
            "qualities": "0,1,2,3,4",
        }

        response = requests.get(
            url,
            params=params,
            auth=(client_id, frost_password),
            timeout=60,
        )

        if response.status_code in {401, 403} and frost_password:
            response = requests.get(
                url,
                params=params,
                auth=(client_id, ""),
                timeout=60,
            )

        if response.status_code == 404:
            print(f"No historical weather returned for {params['referencetime']}")
            continue

        if response.status_code != 200:
            print(f"Frost request failed for {params['referencetime']}")
            print(response.text[:1000])

        response.raise_for_status()
        observations.extend(response.json()["data"])
        print(f"Downloaded historical weather for {params['referencetime']}")
        time.sleep(0.2)
        chunk_start = chunk_end
    rows = []

    for item in observations:
        time_utc = pd.to_datetime(item["referenceTime"], utc=True)
        time_oslo = time_utc.tz_convert("Europe/Oslo")

        row = {
            "datetime": time_oslo,
            "date": time_oslo.date(),
            "hour": time_oslo.hour,
            "temperature": None,
            "wind_speed": None,
            "cloud_cover": None,
            "humidity": None,
            "precipitation": 0,
        }

        for observation in item["observations"]:
            element_id = observation["elementId"]
            value = observation.get("value")

            if element_id == "air_temperature":
                row["temperature"] = value
            elif element_id == "wind_speed":
                row["wind_speed"] = value
            elif element_id == "cloud_area_fraction":
                row["cloud_cover"] = value
            elif element_id == "relative_humidity":
                row["humidity"] = value
            elif element_id == "sum(precipitation_amount PT1H)":
                row["precipitation"] = value

        rows.append(row)

    weather_hourly = pd.DataFrame(rows)
    weather_daily = _summarise_morning_weather(weather_hourly)

    WEATHER_DIR.mkdir(parents=True, exist_ok=True)
    weather_hourly.to_csv(WEATHER_DIR / "oslo_weather_history_hourly.csv", index=False)
    weather_daily.to_csv(WEATHER_DIR / "oslo_weather_history_daily.csv", index=False)

    print("Saved:", WEATHER_DIR / "oslo_weather_history_hourly.csv")
    print("Saved:", WEATHER_DIR / "oslo_weather_history_daily.csv")


if __name__ == "__main__":
    download_forecast()
    download_historical_observations()
