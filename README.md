# AI for Safer Roads — Speed Safety Score

**A submission to the ADB / World Bank / ITU AI for Good "AI for Safer Roads Innovation Challenge"**

> *"This is not about measuring whether drivers are speeding. It is about
> determining whether the current speed limit itself is appropriate for
> the road."* — Challenge brief

---

## What this project does, in one paragraph

For every road segment, this project calculates a **Speed Safety Score
(0–100)** that answers one question: *is the posted speed limit on this
road actually appropriate, given how the road is built, how people really
drive on it, and who is exposed to that traffic?* The score is fully
transparent (no "black box" machine learning), comes with a plain-English
explanation for every road segment, and is displayed on an interactive map
that a transport ministry official can open and use with no technical
training.

---

## ⚠️ Important: this repository currently uses SYNTHETIC data

The real datasets for this Challenge (GPS probe data, road network data,
Mapillary imagery) are only released to registered participants after
signing ADB's Fair Data Use Agreement. **We do not yet have access to the
real data**, so every result in this repository is generated from a
realistic synthetic dataset that mimics the real dataset's structure
exactly (see `src/01_generate_synthetic_data.py`).

**Nothing else in this pipeline needs to change once real data arrives** —
you only need to replace the three CSV files in `/data` with the real
ones (same column names, same structure), and re-run steps 2 through 5.

---

## Quick start (for anyone, technical or not)

If you just want to **see the result**, open this file in any web browser:

```
outputs/speed_safety_map.html
```

No installation needed. Click any colored dot on the map to see why that
road segment was flagged.

If you want to **run the full pipeline yourself**:

```bash
cd src
pip install pandas numpy folium

python3 01_generate_synthetic_data.py   # creates the demo dataset
python3 02_speed_safety_score.py        # calculates the Speed Safety Score
python3 03_evaluate_model.py            # validates the model's accuracy
python3 04_build_interactive_map.py     # builds the interactive map
python3 05_export_esri_ready.py         # exports ESRI/ArcGIS-ready files (Phase 2)
```

Each script is run in order, and each one explains in its own comments,
in plain language, exactly what it is doing and why.

---

## Repository structure

```
ai-safer-roads/
├── README.md                          <- you are here
├── docs/
│   └── METHODOLOGY.md                 <- plain-language explanation of the score,
│                                          written for a non-technical policy reader
├── data/
│   ├── road_segments.csv              <- road network data (synthetic for now)
│   ├── gps_probe_summary.csv          <- aggregated speed data (synthetic for now)
│   └── context_layers.csv             <- schools/markets/population (synthetic for now)
├── src/
│   ├── 01_generate_synthetic_data.py  <- creates the demo dataset
│   ├── 02_speed_safety_score.py       <- THE CORE MODEL: calculates the score
│   ├── 03_evaluate_model.py           <- validates the model's accuracy
│   ├── 04_build_interactive_map.py    <- builds the clickable map (Folium/HTML)
│   └── 05_export_esri_ready.py        <- exports GeoJSON for ArcGIS Online (Phase 2)
└── outputs/
    ├── speed_safety_scores.csv        <- final scored table, one row per segment
    ├── speed_safety_map.html          <- ★ open this in a browser to explore the map
    └── speed_safety_scores.geojson    <- ready to upload into ArcGIS Online
```

---

## How the Speed Safety Score works (short version)

The score combines four factors, each grounded in established road safety
research (the "Safe System" approach used by WHO, iRAP, and ADB):

| Factor | Weight | Plain-language meaning |
|---|---|---|
| **Speed Alignment Gap** | 40% | Does the posted limit match both real-world driving speeds *and* the survivable crash threshold for the people exposed on that road? |
| **Vulnerable Road User Exposure** | 30% | How many pedestrians, cyclists, and motorbike riders are likely present (based on population density, school/market proximity, traffic mix)? |
| **Road Design Mismatch** | 20% | Does the road's official classification (highway, local road, etc.) match how it is actually built and used? |
| **Traffic Mix Risk** | 10% | How much do vehicle speeds vary on this stretch of road? (High variance = fast and slow traffic mixing dangerously.) |

For the full explanation, including the exact formulas, the road-safety
research basis, and worked examples, see **`docs/METHODOLOGY.md`**.

---

## Why a rule-based score, not a machine learning model?

The Challenge's evaluation criteria require the score to be **"transparent,
reproducible, and interpretable by a non-technical audience such as a
transport ministry official."** A machine learning model (e.g. a trained
classifier) would be harder for a non-technical reviewer to trust or
audit, and harder to adjust based on local expert knowledge.

Our rule-based weighted index can be fully understood by reading four
short functions, and — importantly — **the weights can be adjusted in
minutes** based on feedback from ADB's technical experts during Phase 2,
without retraining any model. We see this as a feature, not a limitation:
it makes the tool something a ministry can actually own, inspect, and
adapt over time, rather than a black box that requires our team's ongoing
involvement.

---

## Validation approach

Since there is no pre-existing "correct answer" for whether a speed limit
is right or wrong, we validate the model by checking that it correctly
identifies segments we deliberately constructed (in the synthetic data)
to be misaligned, versus segments we deliberately constructed to be well
aligned. Full results and an honest discussion of the model's current
limitations are in `docs/METHODOLOGY.md` and printed by
`03_evaluate_model.py`.

**Once real ADB data is available**, the recommended next validation step
is a field comparison: cross-check the top 20–30 highest-priority
segments against local road safety engineers' existing knowledge of known
problem locations, and adjust weights if there's a strong mismatch.

---

## Scalability across countries

This pipeline is designed to be country-agnostic:
- All inputs are generic field names (no country-specific data formats)
- The Safe System survivable speed thresholds (30/50/70 km/h) are
  internationally recognized constants, not locally calibrated values
- The four scoring weights can be locally tuned by a country team without
  needing to touch the underlying logic
- The pipeline runs on any standard laptop in well under a minute for
  800 road segments, and scales linearly — a full national network
  (tens of thousands of segments) would still run in minutes, not hours

---

## Team / Submission Info

*(Fill in before submitting: team name, member names, countries of
residence, contact email, and GitHub repository URL.)*

## License / Data Use Note

This repository's code is original work submitted under the Challenge
Rules (intellectual property retained by the participating team; ADB
granted non-commercial fair use as per the Challenge Rules). The
synthetic data generator produces entirely fabricated data for
demonstration purposes and contains no real personal, vehicle, or
location data.
