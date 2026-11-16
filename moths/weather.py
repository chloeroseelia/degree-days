import requests
import pandas as pd

# Center of Dallas-Fort Worth
params = {
    "latitude": 32.8,
    "longitude": -97.0,
    "start_date": "2020-01-01",
    "end_date": "2025-12-31",
    "daily": ",".join([
        "temperature_2m_mean",
        "temperature_2m_min",
        "precipitation_sum",
        "wind_speed_10m_max",
        "relative_humidity_2m_mean",
        "cloud_cover_mean",
    ]),
    "timezone": "America/Chicago",
}
r = requests.get("https://archive-api.open-meteo.com/v1/archive", params=params, timeout=60)
r.raise_for_status()

weather = pd.DataFrame(r.json()["daily"])
weather["date"] = pd.to_datetime(weather["time"])
weather = weather.drop(columns="time").set_index("date")

moths = pd.read_csv("moth_daily_dfw.csv", parse_dates=["date"]).set_index("date")

# Reindex to every calendar day so days with zero observations count as zeros
full = pd.date_range("2020-01-01", "2025-12-31")
moths = moths.reindex(full, fill_value=0)

df = moths.join(weather)
df.to_csv("moths_with_weather.csv", index_label="date")

print(df.head())
print("\nCorrelation with moth count:")
print(df.corr()["moths"].sort_values(ascending=False))
