from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "moths" / "moths_with_weather.csv"
SPECIES_CSV = ROOT / "moths" / "species_monthly_full.csv"
FAMILY_CSV = ROOT / "moths" / "species_families.csv"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
COOL = [10, 11, 12, 1, 2, 3, 4]
SHIFT_PER_C = 0.15  # assumption: months of seasonal shift per degree C, cool months only
SYNODIC = 29.530588853
INAT = "https://api.inaturalist.org/v1"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
WHEN = ["Tonight", "Tomorrow", "This weekend", "Pick a date"]

# Friendly names for moth families
FAMILY_NAMES = {
    "Sphingidae": "Hawk moths",
    "Saturniidae": "Giant silk moths",
    "Erebidae": "Tiger, tussock and underwing moths",
    "Noctuidae": "Owlet moths",
    "Geometridae": "Geometers (inchworm moths)",
    "Crambidae": "Grass moths",
    "Pyralidae": "Snout moths",
    "Tortricidae": "Leafroller moths",
    "Notodontidae": "Prominents",
    "Lasiocampidae": "Tent caterpillar moths",
    "Megalopygidae": "Flannel moths",
    "Limacodidae": "Slug moths",
    "Psychidae": "Bagworm moths",
    "Gelechiidae": "Twirler moths",
    "Tineidae": "Fungus and clothes moths",
    "Plutellidae": "Diamondback moths",
    "Attevidae": "Ailanthus webworm moths",
    "Thyrididae": "Window-winged moths",
}

# Photo licenses we are willing to show (always with credit). Edit this list to be stricter.
LICENSES = {
    "cc0": ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "cc-by": ("CC BY", "https://creativecommons.org/licenses/by/4.0/"),
    "cc-by-sa": ("CC BY-SA", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "cc-by-nc": ("CC BY-NC", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "cc-by-nc-sa": ("CC BY-NC-SA", "https://creativecommons.org/licenses/by-nc-sa/4.0/"),
    "cc-by-nd": ("CC BY-ND", "https://creativecommons.org/licenses/by-nd/4.0/"),
    "cc-by-nc-nd": ("CC BY-NC-ND", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
}

EXPLAIN_MODEL = (
    "The forecast number comes from a regression model trained on iNaturalist moth "
    "sightings in the Dallas-Fort Worth area from 2020 to 2025, matched with daily "
    "weather from Open-Meteo. It predicts each day's share of all iNaturalist "
    "observations that were moths, after removing City Nature Challenge and "
    "National Moth Week days. Temperature is the daily average, not the high. "
    "The seven-night outlook feeds the real forecast and moon phase for each night "
    "through the same model.")

EXPLAIN_CARDS = (
    "The species cards rank the 80 most-photographed moths by how often each was "
    "photographed in the chosen month. In the cool months, a warm spell shifts the "
    "ranking toward the following month's moths and a cold snap shifts it back. "
    "The size of that shift (about 4 to 5 days per °C) is an assumption, not a "
    "fitted value. Photos in the details pop-up come from iNaturalist and are shown "
    "only when they carry an open license, with the photographer's credit. The "
    "drifting lights and moon glow are decoration: more and brighter lights mean a "
    "better forecast, some drift behind the panels and some in front, they move away "
    "from your cursor, and a few gather around a card when you hover it. Sightings "
    "reflect observer behavior as well as moth activity, so treat everything here as "
    "a statistical estimate, not a guarantee.")