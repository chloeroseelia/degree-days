import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

df = pd.read_csv("moths_with_weather.csv", parse_dates=["date"]).set_index("date")

# Event windows (City Nature Challenge, National Moth Week)
md = df.index.month * 100 + df.index.day
df["event"] = ((md >= 422) & (md <= 505)) | ((md >= 717) & (md <= 731))

df["month"] = df.index.month
df["year"] = df.index.year
df["cool"] = df["month"].isin([10, 11, 12, 1, 2, 3, 4]).astype(int)
df["weekend"] = df.index.day_of_week.isin([4, 5]).astype(int)
df["rainy"] = (df["precipitation_sum"] >= 1).astype(int)     # 1 mm or more

# Weather compared with normal for the month
for c in ["temperature_2m_mean", "cloud_cover_mean"]:
    df[c + "_anom"] = df[c] - df.groupby("month")[c].transform("mean")

# Moon illumination
ref = pd.Timestamp("2000-01-06 18:14")
phase = (((df.index - ref).total_seconds() / 86400) % 29.530588853) / 29.530588853
df["moon"] = (1 - np.cos(2 * np.pi * phase)) / 2

# Log scale so extreme days don't dominate
df["log_share"] = np.log(df["moth_share"] + 0.01)

clean = df[~df["event"]]

model = smf.ols(
      "log_share ~ temperature_2m_mean_anom + temperature_2m_mean_anom:cool + rainy"
    " + cloud_cover_mean_anom + moon + weekend + C(year) + C(month)",
    data=clean,
).fit(cov_type="HC3")

print(model.summary().tables[1])
print("R-squared:", round(model.rsquared, 3))