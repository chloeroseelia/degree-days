import pandas as pd

pd.set_option("display.width", 200)

df = pd.read_csv("moths_with_weather.csv", parse_dates=["date"]).set_index("date")

# Flag approximate event windows (City Nature Challenge and National Moth Week)
md = df.index.month * 100 + df.index.day
df["event"] = ((md >= 422) & (md <= 505)) | ((md >= 717) & (md <= 731))
print("Event days flagged:", df["event"].sum(), "of", len(df))

weather_cols = ["temperature_2m_mean", "temperature_2m_min", "precipitation_sum",
                "wind_speed_10m_max", "relative_humidity_2m_mean", "cloud_cover_mean"]

# Compare each day to its own month's average, which removes "it's July" from the picture
df["month"] = df.index.month
for c in weather_cols:
    df[c + "_anom"] = df[c] - df.groupby("month")[c].transform("mean")
df["share_anom"] = df["moth_share"] - df.groupby("month")["moth_share"].transform("mean")

clean = df[~df["event"]]
cols = [c + "_anom" for c in weather_cols]

print("\nSpearman correlation with moth share, event days removed, seasonal effect removed:")
print(clean[cols + ["share_anom"]].corr(method="spearman")["share_anom"].drop("share_anom"))

import numpy as np

# Moon illumination (approximate): 0 = new moon, 1 = full moon
ref_new_moon = pd.Timestamp("2000-01-06 18:14")
days = (df.index - ref_new_moon).total_seconds() / 86400
phase = (days % 29.530588853) / 29.530588853
df["moon"] = (1 - np.cos(2 * np.pi * phase)) / 2

clean = df[~df["event"]]
print("\nMoon illumination vs moth share anomaly (Spearman):")
print(round(clean["moon"].corr(clean["share_anom"], method="spearman"), 3))

print("\nTemperature anomaly vs moth share anomaly, by month (Spearman):")
for m in range(1, 13):
    g = clean[clean["month"] == m]
    print(m, round(g["temperature_2m_mean_anom"].corr(g["share_anom"], method="spearman"), 3))

    import matplotlib.pyplot as plt

cool = clean[clean["month"].isin([10, 11, 12, 1, 2, 3, 4])]
warm = clean[clean["month"].isin([5, 6, 7, 8, 9])]

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
for ax, data, title in zip(axes, [cool, warm], ["Cool season (Oct-Apr)", "Warm season (May-Sep)"]):
    x = data["temperature_2m_mean_anom"]
    y = data["share_anom"]
    ax.scatter(x, y, alpha=0.3, s=12)
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.linspace(x.min(), x.max(), 50)
    ax.plot(xs, slope * xs + intercept, color="red")
    ax.set_title(title)
    ax.set_xlabel("Temperature vs. normal for the month (°C)")
axes[0].set_ylabel("Moth share vs. normal for the month")
plt.tight_layout()
plt.savefig("temp_effect_by_season.png")
plt.show()

print("\nBiggest moth-share anomalies outside flagged events:")
print(clean.sort_values("share_anom", ascending=False)[["moths", "all_obs", "moth_share", "temperature_2m_mean"]].head(15))