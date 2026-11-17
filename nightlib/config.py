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

EXPLAIN_RANGE = (
    "The range under the big number is a 95% confidence range for the effect of the "
    "conditions you chose, using standard errors that allow for neighboring days being "
    "alike. It is not a prediction for one particular night, which varies a lot more.")

FIELD_GUIDE_NOTE = (
    "These clues are general rules of thumb written from common field-guide knowledge. "
    "Many species break them, so check a field guide or iNaturalist before you decide.")

FIELD_GUIDE = {
    "Sphingidae": "Stout, torpedo-shaped body with long, narrow forewings and small "
                  "hindwings. Strong, fast flight, and many hover at flowers with a long "
                  "tongue. Caterpillars often have a horn at the tail end.",
    "Saturniidae": "Large to huge moths with broad wings, often with eyespots or clear "
                   "windows. Males have broad, feathery antennae. Adults do not feed, so "
                   "they are short-lived.",
    "Erebidae": "A very large and varied family. Tiger moths are often boldly patterned "
                "and hairy, tussock moths are fuzzy, and underwings (Catocala) have "
                "bark-like forewings that hide brightly banded hindwings.",
    "Noctuidae": "Stocky bodies and usually drab forewings marked with a round spot and a "
                 "kidney-shaped spot. At rest the wings are held flat over the body like a "
                 "tent. Many caterpillars are cutworms or armyworms.",
    "Geometridae": "Slender bodies and broad, delicate wings, often held flat against the "
                   "surface at rest. Caterpillars are inchworms that move by looping, "
                   "because they have fewer legs in the middle.",
    "Crambidae": "Small to medium and slender, often with long, narrow wings wrapped "
                 "around the body or folded back in a narrow triangle. Many are lawn and "
                 "grass webworms, and a few have aquatic caterpillars.",
    "Pyralidae": "Small and usually triangular at rest, with palps that can stick out "
                 "forward like a snout. Easy to confuse with grass moths (Crambidae).",
    "Tortricidae": "Small moths whose folded wings form a bell or rectangle shape, because "
                   "the forewings are broad at the tip. Caterpillars often roll or tie "
                   "leaves together.",
    "Notodontidae": "Medium, often plain brown or gray. Many have a small tooth or tuft on "
                    "the rear edge of the forewing, which is the \"prominent\" in the name. "
                    "The wings often wrap around the body at rest.",
    "Lasiocampidae": "Stout, furry, usually tan or brown moths. Adults do not feed. "
                     "Caterpillars of tent and forest tent caterpillar moths spin silk "
                     "mats or tents in trees.",
    "Megalopygidae": "Stout and furry, like flannel. The caterpillars (puss caterpillars) "
                     "are densely hairy with stinging spines hidden underneath, so do not "
                     "touch them.",
    "Limacodidae": "Stocky, hairy adults. The caterpillars look like flattened slugs, and "
                   "many species have stinging spines.",
    "Psychidae": "The caterpillars build and carry silk bags decorated with bits of "
                 "plants. In many species the females are wingless and stay in the bag.",
    "Gelechiidae": "Tiny moths with narrow forewings and fringed hindwings. The palps curve "
                   "up in front of the face. Hard to tell apart without a close look.",
    "Tineidae": "Small, drab moths with rough scales on the head. Caterpillars feed on "
                "fungi, animal fibers, and debris, and clothes moths belong here.",
    "Plutellidae": "Tiny and narrow. The pale edge of the folded forewings forms diamond "
                   "shapes along the back, which gives the diamondback moth its name. "
                   "Caterpillars eat cabbage-family plants.",
    "Attevidae": "Small orange or yellow moths with dark bands and white spots, which look "
                 "like a wasp or beetle. Caterpillars feed on tree of heaven.",
    "Thyrididae": "Small moths with clear, window-like patches in the wings. Some fly in "
                  "the daytime.",
}