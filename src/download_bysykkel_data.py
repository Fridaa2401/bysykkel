import requests
from pathlib import Path
from datetime import datetime

# Save all raw data here
data_path = Path("data/raw")
data_path.mkdir(parents=True, exist_ok=True)

# Base URL for Oslo Bysykkel trip data
base_url = "https://data.urbansharing.com/oslobysykkel.no/trips/v1"

# Current year and month
today = datetime.today()
current_year = today.year
current_month = today.month

# Loop through all months from April 2019 to current month
for year in range(2019, current_year + 1):
    for month in range(1, 13):
        # Skip months before April 2019
        if year == 2019 and month < 4:
            continue

        # Skip future months
        if year == current_year and month > current_month:
            continue

        file_name = f"{year}_{month:02d}.csv"
        url = f"{base_url}/{year}/{month:02d}.csv"
        save_path = data_path / file_name

        # Skip old files if they already exist
        # BUT always refresh the current month
        if save_path.exists() and not (year == current_year and month == current_month):
            continue

        try:
            response = requests.get(url, timeout=30)

            if response.status_code == 200:
                save_path.write_bytes(response.content)
                print(f"Saved {file_name}")
            else:
                print(f"Not available: {file_name}")

        except Exception as e:
            print(f"Failed {file_name}: {e}")