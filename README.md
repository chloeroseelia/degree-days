# What makes a good moth night in North Texas?

An independent data science project exploring how weather affects moth sightings in the Dallas-Fort Worth area, using citizen-science data.

**TL;DR:** In North Texas, warm spells boost moth sightings in the cool months (about +6% per °C above normal), but in summer temperature makes no difference.

**[Try the live moth night forecast](https://moth-night.streamlit.app/)**

![Temperature effect by season](moths/temp_effect_by_season.png)
*Each dot is one day. Cool-season sightings rise with warmth; warm-season sightings don't.*

## Data
- **Moth observations:** iNaturalist research-grade records of moths (Lepidoptera excluding butterflies), DFW bounding box, 2020-2025
- **Weather:** Open-Meteo historical daily weather for central DFW
- **Outcome measure:** moth share = moths / all iNaturalist observations that day, to partly cancel out how many people were out observing

## Methods
1. Pulled daily counts through the iNaturalist API and joined them to daily weather
2. Flagged City Nature Challenge and National Moth Week windows and excluded them
3. Compared each day to its own month's average to remove seasonality
4. Explored with Spearman correlations and scatter plots
5. Investigated the biggest surge days to check for observer effects
6. Fit a log-scale regression with year and month controls

## Findings

| Factor | Effect on moth share | Confidence |
|---|---|---|
| Warmth, Oct-Apr | about +6% per °C | Strong |
| Warmth, May-Sep | about -1% per °C | Negligible |
| Rainy day (1 mm or more) | about -8% | Moderate |
| Full vs. new moon | about -5% | Borderline |
| Weekend (Fri/Sat) | no effect | None |

- Cloud cover has a small negative effect (a fully overcast day is roughly 4% lower than a clear one)
- Many extreme days were crowd events with dozens of observers, not weather
- Moth share rose over the years (about 40% higher in 2025 than 2020), most likely reflecting more observers rather than more moths

## What surprised me
- My "best moth nights" were mostly human events. The top days lined up with the City Nature Challenge and National Moth Week, not weather.
- I guessed weekends would matter, since most outlier days were Fridays and Saturdays. The regression showed no overall weekend effect. The surges were specific events, not a general pattern.
- Raw correlations looked weak until I removed event days and compared each day to its own month. Then a clear temperature signal appeared.
- The surge days involved many different observers, not one prolific uploader, so my first guess about the cause was wrong.

## Limitations
- Citizen-science data reflects observer behavior as much as moth activity
- Daily weather is matched to observations that may be made at night or the next morning
- Consecutive days are correlated, so p-values are optimistic
- Moon illumination is approximated, and event windows are approximate
- Association, not proof of cause

## How to run
1. `py -3.13 -m venv .venv` and activate it
2. `pip install -r requirements.txt`
3. In the `moths` folder, run in order: `daily_counts.py`, `weather.py`, `analysis.py`, `model.py`

## Project structure
- `moths/daily_counts.py`: pulls daily moth counts from iNaturalist
- `moths/weather.py`: pulls Open-Meteo weather and merges it
- `moths/analysis.py`: event flags, seasonal adjustment, correlations, plots
- `moths/outliers.py`: investigates surge days
- `moths/model.py`: log-scale regression

## Roadmap
- [x] Daily moth counts and weather pipeline
- [x] Event and observer bias checks
- [x] Regression model
- [x] Streamlit forecast dashboard
- [ ] Distinct-observer outcome measure
- [ ] Overnight weather instead of daily averages

## Credits
Observation data from [iNaturalist](https://www.inaturalist.org) (research-grade records, contributed by many community observers). Weather data from [Open-Meteo](https://open-meteo.com).