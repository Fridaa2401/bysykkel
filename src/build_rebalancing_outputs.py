from pathlib import Path

import numpy as np
import pandas as pd


PREDICTIONS_DIR = Path("outputs/predictions")
RAW_DATA_DIR = Path("data/raw")

ACTION_COLUMNS = [
    "date",
    "priority_rank",
    "station_id",
    "station_name",
    "predicted_net_flow",
    "risk_type",
    "bikes_to_move",
    "recommended_action",
    "deadline",
]

STATUS_COLUMNS = [
    "date",
    "station_name",
    "station_id",
    "predicted_net_flow",
    "risk_type",
    "bikes_to_move",
    "station_latitude",
    "station_longitude",
    "deadline",
]

MOVEMENT_COLUMNS = [
    "date",
    "from_station_id",
    "from_station_name",
    "to_station_id",
    "to_station_name",
    "bikes_to_move",
    "move_rank",
]


def classify_risk(prediction):
    if prediction >= 2:
        return "shortage"
    if prediction <= -2:
        return "surplus"
    return "balanced"


def load_predictions():
    tomorrow_path = PREDICTIONS_DIR / "rf_predictions_tomorrow.csv"
    historical_path = PREDICTIONS_DIR / "rf_predictions.csv"

    if tomorrow_path.exists():
        predictions = pd.read_csv(tomorrow_path)
        print("Using tomorrow predictions:", tomorrow_path)
    else:
        predictions = pd.read_csv(historical_path)
        print("Using historical test predictions:", historical_path)

    predictions["date"] = pd.to_datetime(predictions["date"])
    return predictions


def load_station_coordinates():
    status_path = PREDICTIONS_DIR / "station_status_table.csv"
    if status_path.exists():
        status = pd.read_csv(status_path)
        if {"station_id", "station_latitude", "station_longitude"}.issubset(status.columns):
            return (
                status[["station_id", "station_latitude", "station_longitude"]]
                .dropna()
                .drop_duplicates("station_id")
            )

    raw_files = sorted(RAW_DATA_DIR.glob("*.csv"), reverse=True)
    coordinate_rows = []

    for raw_file in raw_files[:12]:
        raw = pd.read_csv(raw_file, usecols=[
            "start_station_id",
            "start_station_latitude",
            "start_station_longitude",
            "end_station_id",
            "end_station_latitude",
            "end_station_longitude",
        ])

        starts = raw[[
            "start_station_id",
            "start_station_latitude",
            "start_station_longitude",
        ]].rename(columns={
            "start_station_id": "station_id",
            "start_station_latitude": "station_latitude",
            "start_station_longitude": "station_longitude",
        })

        ends = raw[[
            "end_station_id",
            "end_station_latitude",
            "end_station_longitude",
        ]].rename(columns={
            "end_station_id": "station_id",
            "end_station_latitude": "station_latitude",
            "end_station_longitude": "station_longitude",
        })

        coordinate_rows.append(starts)
        coordinate_rows.append(ends)

    if not coordinate_rows:
        return pd.DataFrame(columns=["station_id", "station_latitude", "station_longitude"])

    coordinates = (
        pd.concat(coordinate_rows, ignore_index=True)
        .dropna()
        .drop_duplicates("station_id")
    )

    return coordinates


def build_station_status(predictions, coordinates):
    status = predictions.copy()
    status["predicted_net_flow"] = status["pred_rf"].round(2)
    status["risk_type"] = status["pred_rf"].apply(classify_risk)
    status["bikes_to_move"] = np.where(
        status["risk_type"] == "balanced",
        0,
        status["pred_rf"].round().abs().astype(int),
    )
    status["deadline"] = "Before 06:00"

    status = status.merge(coordinates, on="station_id", how="left")
    return status[STATUS_COLUMNS].sort_values(["date", "station_name"])


def build_action_table(station_status):
    actions = station_status[station_status["risk_type"] != "balanced"].copy()

    if actions.empty:
        return pd.DataFrame(columns=ACTION_COLUMNS)

    actions["recommended_action"] = np.where(
        actions["risk_type"] == "shortage",
        "Add bikes",
        "Remove bikes",
    )
    actions["priority_score"] = actions["predicted_net_flow"].abs()
    actions = actions.sort_values(
        ["date", "priority_score"],
        ascending=[True, False],
    ).reset_index(drop=True)
    actions["priority_rank"] = actions.groupby("date")["priority_score"].rank(
        method="first",
        ascending=False,
    ).astype(int)

    return actions[ACTION_COLUMNS]


def build_movement_plan(action_table):
    movement_rows = []

    for date, date_actions in action_table.groupby("date"):
        shortages = (
            date_actions[date_actions["risk_type"] == "shortage"]
            .sort_values("bikes_to_move", ascending=False)
            .reset_index(drop=True)
        )
        surpluses = (
            date_actions[date_actions["risk_type"] == "surplus"]
            .sort_values("bikes_to_move", ascending=False)
            .reset_index(drop=True)
        )

        i = 0
        j = 0

        while i < len(shortages) and j < len(surpluses):
            shortage_bikes = int(shortages.loc[i, "bikes_to_move"])
            surplus_bikes = int(surpluses.loc[j, "bikes_to_move"])
            bikes_moved = min(shortage_bikes, surplus_bikes)

            movement_rows.append(
                {
                    "date": date,
                    "from_station_id": surpluses.loc[j, "station_id"],
                    "from_station_name": surpluses.loc[j, "station_name"],
                    "to_station_id": shortages.loc[i, "station_id"],
                    "to_station_name": shortages.loc[i, "station_name"],
                    "bikes_to_move": bikes_moved,
                }
            )

            shortages.loc[i, "bikes_to_move"] -= bikes_moved
            surpluses.loc[j, "bikes_to_move"] -= bikes_moved

            if shortages.loc[i, "bikes_to_move"] == 0:
                i += 1
            if surpluses.loc[j, "bikes_to_move"] == 0:
                j += 1

    movement_plan = pd.DataFrame(movement_rows)

    if movement_plan.empty:
        return pd.DataFrame(columns=MOVEMENT_COLUMNS)

    movement_plan["move_rank"] = (
        movement_plan.groupby("date").cumcount() + 1
    )

    return movement_plan[MOVEMENT_COLUMNS]


def main():
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

    predictions = load_predictions()
    coordinates = load_station_coordinates()

    station_status = build_station_status(predictions, coordinates)
    action_table = build_action_table(station_status)
    movement_plan = build_movement_plan(action_table)

    station_status.to_csv(PREDICTIONS_DIR / "station_status_table.csv", index=False)
    action_table.to_csv(PREDICTIONS_DIR / "rebalancing_action_table.csv", index=False)
    movement_plan.to_csv(PREDICTIONS_DIR / "movement_plan.csv", index=False)

    print("Saved:", PREDICTIONS_DIR / "station_status_table.csv")
    print("Saved:", PREDICTIONS_DIR / "rebalancing_action_table.csv")
    print("Saved:", PREDICTIONS_DIR / "movement_plan.csv")


if __name__ == "__main__":
    main()
