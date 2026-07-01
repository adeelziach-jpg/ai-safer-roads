"""
01_generate_synthetic_data.py

WHY THIS FILE EXISTS
---------------------
The real datasets for this Challenge (GPS probe data, road network data,
Mapillary street imagery tags) are only released to registered participants
after signing ADB's Fair Data Use Agreement / NDA. This script creates a
SYNTHETIC stand-in dataset that has the exact same column structure as the
real one, so that:

  1. The model and scoring logic can be built and tested today.
  2. Once the real dataset arrives, you only need to point the pipeline at
     the new CSV files -- no code changes required, because column names
     match what the Challenge brief describes.

This script is intentionally over-commented because it is meant to be
readable by a non-technical reviewer, not just a programmer.

OUTPUT
------
Writes three CSV files into ../data/:
  - road_segments.csv     (one row per road segment -- the core unit of analysis)
  - gps_probe_summary.csv (speed statistics per segment, already aggregated/anonymized
                            the way the real ADB data is described to arrive)
  - context_layers.csv    (population density, schools/markets proximity, etc.)

In the real Challenge data, GPS probe data arrives PRE-aggregated for privacy
reasons (no individual trip is identifiable). We replicate that here: we
simulate many vehicle trips internally, then only ever save the aggregated
per-segment statistics, never individual trip rows.
"""

import numpy as np
import pandas as pd

# Fixed seed = same synthetic data every time you run this, so results
# are reproducible for graders re-running your GitHub repo.
RNG = np.random.default_rng(42)

N_SEGMENTS = 800  # number of road segments across the two pretend pilot countries

# Road functional classes, as referenced in the Challenge brief
FUNCTIONAL_CLASSES = ["arterial", "collector", "local", "national_highway"]
URBAN_RURAL = ["urban", "peri_urban", "rural"]

# A rough, realistic mapping of "design speed" expectations by class+context.
# This is NOT the safety score itself -- it's just used to generate
# plausible synthetic posted limits and operating speeds.
DESIGN_SPEED_KMH = {
    ("national_highway", "rural"): 90,
    ("national_highway", "peri_urban"): 70,
    ("national_highway", "urban"): 60,
    ("arterial", "urban"): 50,
    ("arterial", "peri_urban"): 60,
    ("arterial", "rural"): 80,
    ("collector", "urban"): 40,
    ("collector", "peri_urban"): 50,
    ("collector", "rural"): 60,
    ("local", "urban"): 30,
    ("local", "peri_urban"): 40,
    ("local", "rural"): 50,
}


def make_road_segments(n=N_SEGMENTS):
    """
    Creates the base table: one row per road segment.

    Columns mirror what the Challenge brief calls "Road Network Data":
      functional class, urban/rural classification, intersection density,
      segment length. We add lat/lon so we can draw a map later.
    """
    rows = []
    # Two pretend pilot countries, each with a bounding box of lat/lon
    # so the synthetic roads land in plausible locations on a world map.
    countries = {
        "PilotCountry_A": {"lat": (10.0, 16.0), "lon": (100.0, 106.0)},  # SE Asia-like
        "PilotCountry_B": {"lat": (20.0, 28.0), "lon": (78.0, 88.0)},    # South Asia-like
    }

    for i in range(n):
        country = RNG.choice(list(countries.keys()))
        box = countries[country]

        functional_class = RNG.choice(FUNCTIONAL_CLASSES, p=[0.25, 0.30, 0.30, 0.15])
        urban_rural = RNG.choice(URBAN_RURAL, p=[0.45, 0.30, 0.25])

        segment_length_km = round(float(RNG.uniform(0.3, 8.0)), 2)
        intersection_density = round(
            float(RNG.uniform(0, 15) / max(segment_length_km, 0.3)), 2
        )  # intersections per km

        lat = round(float(RNG.uniform(*box["lat"])), 5)
        lon = round(float(RNG.uniform(*box["lon"])), 5)

        rows.append(
            {
                "segment_id": f"SEG_{i:05d}",
                "country": country,
                "functional_class": functional_class,
                "urban_rural": urban_rural,
                "segment_length_km": segment_length_km,
                "intersection_density_per_km": intersection_density,
                "lat": lat,
                "lon": lon,
            }
        )

    return pd.DataFrame(rows)


def make_gps_probe_summary(segments_df):
    """
    Creates aggregated GPS probe statistics per segment, mirroring the
    Challenge's described fields: operating speeds, 85th percentile speed,
    speed distribution width, posted limit, traffic intensity.

    KEY DESIGN CHOICE: we deliberately inject MISALIGNMENT between posted
    limits and real-world operating speeds for a meaningful share of
    segments. This is the whole point of the Challenge -- if every posted
    limit perfectly matched real behavior, there would be nothing to detect.
    Roughly:
      - 55% of segments: posted limit is reasonably aligned
      - 25% of segments: posted limit is too LOW for how the road is built
                         and how people actually drive (a road that "feels"
                         safe to drive fast on, but has artificially low
                         signage, often ignored by drivers)
      - 20% of segments: posted limit is too HIGH for the real risk profile
                         (this is the dangerous case for vulnerable road
                         users -- a high limit on a road with pedestrians,
                         markets, schools nearby)
    """
    rows = []
    for _, seg in segments_df.iterrows():
        key = (seg["functional_class"], seg["urban_rural"])
        base_design_speed = DESIGN_SPEED_KMH.get(key, 50)

        scenario = RNG.choice(
            ["aligned", "limit_too_low", "limit_too_high"], p=[0.55, 0.25, 0.20]
        )

        if scenario == "aligned":
            posted_limit = base_design_speed + RNG.choice([-10, -5, 0, 5])
            operating_speed_mean = posted_limit + RNG.normal(2, 4)
        elif scenario == "limit_too_low":
            # Posted limit set well below what the road geometry invites,
            # so real traffic drives much faster than signed.
            posted_limit = max(20, base_design_speed - RNG.uniform(15, 30))
            operating_speed_mean = base_design_speed + RNG.normal(0, 5)
        else:  # limit_too_high
            # Posted limit allows fast travel on a road that, in reality,
            # has risk factors (pedestrians, intersections) that warrant
            # a much lower limit. Traffic still drives near the high limit.
            posted_limit = base_design_speed + RNG.uniform(5, 20)
            operating_speed_mean = posted_limit + RNG.normal(0, 6)

        posted_limit = round(float(max(20, min(120, posted_limit))), 0)
        operating_speed_mean = round(float(max(10, operating_speed_mean)), 1)

        # 85th percentile speed is always somewhat above the mean -- this
        # is a standard traffic engineering concept (the speed at or below
        # which 85% of free-flowing traffic travels).
        speed_85th_pct = round(operating_speed_mean + abs(RNG.normal(6, 2)), 1)

        # Standard deviation of speeds = how mixed the traffic flow is
        # (high variance is itself a risk factor -- fast and slow vehicles
        # mixing is dangerous for vulnerable road users).
        speed_std_dev = round(float(abs(RNG.normal(8, 3))), 1)

        # Traffic intensity: rough proxy for annual average daily traffic,
        # scaled by functional class (highways carry more).
        base_traffic = {"national_highway": 18000, "arterial": 9000,
                         "collector": 4000, "local": 1200}[seg["functional_class"]]
        traffic_intensity_aadt = int(max(50, RNG.normal(base_traffic, base_traffic * 0.3)))

        rows.append(
            {
                "segment_id": seg["segment_id"],
                "posted_speed_limit_kmh": posted_limit,
                "operating_speed_mean_kmh": operating_speed_mean,
                "speed_85th_percentile_kmh": speed_85th_pct,
                "speed_std_dev_kmh": speed_std_dev,
                "traffic_intensity_aadt": traffic_intensity_aadt,
                "_scenario_truth": scenario,  # hidden ground-truth label, used ONLY
                                               # for validating our own model below;
                                               # the real dataset will NOT have this
                                               # column, and our model never reads it.
            }
        )

    return pd.DataFrame(rows)


def make_context_layers(segments_df):
    """
    Creates the 'optional contextual layers' mentioned in the Challenge brief:
    population density, land use, proximity to schools/markets, and powered
    two-wheeler (PTW) indicators. These matter because a road's *appropriate*
    speed limit depends not just on its geometry but on who is exposed to it.
    """
    rows = []
    for _, seg in segments_df.iterrows():
        if seg["urban_rural"] == "urban":
            pop_density = RNG.uniform(3000, 15000)
            school_dist_m = RNG.uniform(20, 400)
            market_dist_m = RNG.uniform(20, 500)
            ptw_share = RNG.uniform(0.25, 0.6)  # share of traffic that is motorbikes/scooters
        elif seg["urban_rural"] == "peri_urban":
            pop_density = RNG.uniform(800, 4000)
            school_dist_m = RNG.uniform(100, 1200)
            market_dist_m = RNG.uniform(100, 1500)
            ptw_share = RNG.uniform(0.2, 0.5)
        else:  # rural
            pop_density = RNG.uniform(20, 600)
            school_dist_m = RNG.uniform(500, 5000)
            market_dist_m = RNG.uniform(500, 6000)
            ptw_share = RNG.uniform(0.1, 0.35)

        rows.append(
            {
                "segment_id": seg["segment_id"],
                "population_density_per_km2": round(float(pop_density), 1),
                "nearest_school_distance_m": round(float(school_dist_m), 1),
                "nearest_market_distance_m": round(float(market_dist_m), 1),
                "powered_two_wheeler_share": round(float(ptw_share), 3),
            }
        )

    return pd.DataFrame(rows)


if __name__ == "__main__":
    segments = make_road_segments()
    probe = make_gps_probe_summary(segments)
    context = make_context_layers(segments)

    segments.to_csv("../data/road_segments.csv", index=False)
    probe.to_csv("../data/gps_probe_summary.csv", index=False)
    context.to_csv("../data/context_layers.csv", index=False)

    print(f"Generated {len(segments)} synthetic road segments.")
    print("Files written to ../data/:")
    print("  - road_segments.csv")
    print("  - gps_probe_summary.csv")
    print("  - context_layers.csv")
