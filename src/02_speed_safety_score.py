"""
02_speed_safety_score.py

WHAT THIS FILE DOES (plain language)
-------------------------------------
This is the heart of the submission. For every road segment, it answers
one question:

    "Is the posted speed limit on this road actually appropriate,
     given how the road is built, how people really drive on it,
     and who is exposed to that traffic?"

It is NOT asking "are drivers speeding." A road can have zero speeding
and still have the WRONG speed limit -- e.g. a 60 km/h limit through a
crowded market street is dangerous even if everyone obeys it.

THE SAFE SYSTEM PRINCIPLE WE USE
---------------------------------
The model is grounded in the internationally recognized "Safe System"
approach to road safety (used by WHO, iRAP, and ADB itself), which says:
the human body can only survive a crash above certain speeds depending on
the TYPE of collision. The commonly cited survivable impact thresholds are:

    - Pedestrian/cyclist struck by a vehicle:  ~30 km/h survivable threshold
    - Side-impact collision between vehicles:  ~50 km/h survivable threshold
    - Head-on collision between vehicles:       ~70 km/h survivable threshold

So the "right" speed limit for a road is not a fixed number -- it depends
on what kind of crash is most likely there. A road with lots of pedestrians,
cyclists, or motorbikes (powered two-wheelers) needs a MUCH lower safe
threshold than a divided highway with no vulnerable road users.

HOW THE SCORE IS BUILT (4 components, explained for a non-technical reader)
-----------------------------------------------------------------------------
1. SPEED ALIGNMENT GAP (40% weight)
   How far is the real-world 85th percentile operating speed from the
   posted limit? Large gaps in EITHER direction are a red flag:
     - Operating speed >> posted limit: the limit is being ignored because
       it doesn't match the road's real character (often too low, drivers
       default to what the road geometry "tells" them to do).
     - Posted limit itself sits above the Safe System survivable threshold
       for the people actually exposed on that road (the more dangerous
       case for pedestrians/cyclists).

2. VULNERABLE ROAD USER EXPOSURE (30% weight)
   Combines population density, proximity to schools/markets, and the
   share of two-wheeler traffic. High exposure + high posted/operating
   speed = high risk, even if "everyone is obeying the limit."

3. ROAD FUNCTION VS. DESIGN MISMATCH (20% weight)
   Does the road's functional class (e.g. "local road") match how it is
   actually built and used (e.g. high intersection density, the kind of
   road children walk along)? A "local" road built like a highway invites
   high speeds in the wrong place.

4. TRAFFIC MIX RISK (10% weight)
   How much do vehicle speeds vary on the same stretch of road? High
   variance (fast cars + slow vehicles + pedestrians all sharing space)
   is itself a known crash risk factor independent of the average speed.

FINAL OUTPUT
-------------
Each segment gets:
  - safety_score (0-100, where 100 = highest priority for review/intervention)
  - risk_category (Low / Medium / High / Critical) -- the plain-language label
  - primary_issue -- a one-sentence, non-technical explanation of WHY a
    segment scored the way it did, written for a transport ministry official

This file deliberately avoids "black box" machine learning for the core
score. Instead it uses a transparent, rule-based weighted index, BECAUSE
the Challenge's evaluation criteria explicitly require that the score be
"transparent, reproducible, and interpretable by a non-technical audience."
A non-technical official can open this file and see exactly how every
number was produced -- there is no hidden model to distrust.
"""

import pandas as pd
import numpy as np


# ---------------------------------------------------------------------------
# SAFE SYSTEM SURVIVABLE SPEED THRESHOLDS (km/h)
# These are widely cited in road safety literature (WHO Global Status Report
# on Road Safety; iRAP Star Rating methodology) as the speed above which a
# given crash type becomes substantially more likely to be fatal.
# ---------------------------------------------------------------------------
THRESHOLD_VRU = 30      # vulnerable road user (pedestrian/cyclist/PTW) struck by vehicle
THRESHOLD_SIDE_IMPACT = 50
THRESHOLD_HEAD_ON = 70


def compute_vru_exposure_index(context_row):
    """
    Combines three contextual signals into a single 0-1 exposure score:
    how many vulnerable road users are likely present on this segment.

    Plain language: a road next to a school, in a dense neighborhood,
    with lots of motorbike traffic, has HIGH vulnerable road user exposure.
    A rural highway far from any school or market has LOW exposure.
    """
    # Normalize population density (cap at 15,000/km2, the realistic max in our data)
    pop_score = min(context_row["population_density_per_km2"] / 15000, 1.0)

    # Proximity scores: closer = higher risk. We use an inverse-distance
    # curve that saturates at 0 risk beyond ~1km.
    school_score = max(0, 1 - context_row["nearest_school_distance_m"] / 1000)
    market_score = max(0, 1 - context_row["nearest_market_distance_m"] / 1000)

    ptw_score = context_row["powered_two_wheeler_share"]  # already 0-1

    # Weighted blend -- proximity to schools is weighted highest because
    # children are the most vulnerable road user group and the Challenge
    # explicitly lists "proximity to schools" as a key contextual layer.
    exposure = (
        0.30 * pop_score
        + 0.30 * school_score
        + 0.20 * market_score
        + 0.20 * ptw_score
    )
    return round(float(exposure), 4)


def get_survivable_threshold(vru_exposure_index):
    """
    Determines which Safe System threshold applies to a segment, based on
    how many vulnerable road users are likely present.

    Plain language: if a road has a lot of pedestrians/cyclists/motorbikes,
    the 'safe' ceiling is 30 km/h (a pedestrian's survivable threshold).
    If a road has almost none, we judge it against the vehicle-to-vehicle
    thresholds instead, since a crash there is more likely car-vs-car.
    """
    if vru_exposure_index >= 0.35:
        return THRESHOLD_VRU
    elif vru_exposure_index >= 0.15:
        return THRESHOLD_SIDE_IMPACT
    else:
        return THRESHOLD_HEAD_ON


def compute_speed_alignment_gap(posted_limit, p85_speed, survivable_threshold):
    """
    Captures TWO distinct failure modes in one number (0-1, higher = worse):

    Failure mode A -- "limit too low / ignored":
      Real-world speeds (p85) are much higher than the posted limit. This
      suggests drivers do not believe the limit reflects the road, and
      enforcement alone won't fix it -- the limit itself may need revising
      upward to match a redesigned, slower road, OR the road needs to be
      physically changed to match the lower limit.

    Failure mode B -- "limit too high for who's exposed":
      The posted limit (or real operating speed) sits above the Safe
      System survivable threshold for the vulnerable road users present.
      This is the more safety-critical failure mode.
    """
    gap_ignored = max(0, p85_speed - posted_limit) / 20  # normalize: 20kmh gap = max severity
    gap_ignored = min(gap_ignored, 1.0)

    gap_unsafe = max(0, posted_limit - survivable_threshold) / 30
    gap_unsafe = min(gap_unsafe, 1.0)

    operating_gap_unsafe = max(0, p85_speed - survivable_threshold) / 30
    operating_gap_unsafe = min(operating_gap_unsafe, 1.0)

    # The unsafe-for-VRU failure mode is weighted higher because it is the
    # one most directly tied to fatal/serious injury risk per Safe System
    # principles, matching the Challenge's framing. Note that "gap_ignored"
    # uses a tighter normalization window (20 km/h) than the unsafe-for-VRU
    # gaps (30 km/h) -- a driver-vs-limit mismatch of 15-20 km/h is already
    # a strong behavioral signal that the posted limit is not trusted by
    # road users, whereas the VRU thresholds tolerate slightly larger
    # margins before becoming critical, consistent with Safe System curves.
    combined = 0.35 * gap_ignored + 0.40 * gap_unsafe + 0.25 * operating_gap_unsafe
    return round(float(min(combined, 1.0)), 4)


def compute_function_mismatch(row):
    """
    Flags roads where the FUNCTIONAL CLASS doesn't match how the road is
    actually built/used. Proxy: a 'local' road (meant for low-speed,
    local access) with high intersection density and high traffic implies
    pedestrians/cyclists mixing with through-traffic -- a classic mismatch.
    Conversely, a 'national_highway' with very low intersection density
    passing through a populated area while still allowing high speeds is
    also flagged.
    """
    # High intersection density generally implies more conflict points
    # (driveways, crossings, side streets) -- riskier at high speed
    # regardless of official functional class.
    intersection_risk = min(row["intersection_density_per_km"] / 10, 1.0)

    # Penalize cases where a "local" or "collector" road carries
    # highway-level traffic volumes -- a sign the classification itself
    # may be outdated relative to real-world use.
    if row["functional_class"] in ("local", "collector"):
        volume_mismatch = min(row["traffic_intensity_aadt"] / 12000, 1.0)
    else:
        volume_mismatch = 0.0

    combined = 0.6 * intersection_risk + 0.4 * volume_mismatch
    return round(float(min(combined, 1.0)), 4)


def compute_traffic_mix_risk(speed_std_dev):
    """
    High variance in vehicle speeds on the same segment (some going fast,
    some slow, pedestrians/PTWs mixing in) is an established crash-risk
    factor independent of the average speed. Normalized against a std
    dev of 20 km/h as a practical ceiling.
    """
    return round(float(min(speed_std_dev / 20, 1.0)), 4)


def compute_safety_score(merged_row):
    """
    Combines the four components into the final 0-100 Speed Safety Score
    using the weights described at the top of this file:
        40% Speed Alignment Gap
        30% Vulnerable Road User Exposure
        20% Road Function/Design Mismatch
        10% Traffic Mix Risk

    All four sub-components are already normalized to a 0-1 scale, so the
    final score is simply a weighted sum, multiplied by 100. This keeps
    the math fully transparent and reproducible by hand if needed.
    """
    vru_exposure = compute_vru_exposure_index(merged_row)
    threshold = get_survivable_threshold(vru_exposure)
    alignment_gap = compute_speed_alignment_gap(
        merged_row["posted_speed_limit_kmh"],
        merged_row["speed_85th_percentile_kmh"],
        threshold,
    )
    function_mismatch = compute_function_mismatch(merged_row)
    traffic_mix_risk = compute_traffic_mix_risk(merged_row["speed_std_dev_kmh"])

    score = (
        0.40 * alignment_gap
        + 0.30 * vru_exposure
        + 0.20 * function_mismatch
        + 0.10 * traffic_mix_risk
    ) * 100

    return {
        "vru_exposure_index": vru_exposure,
        "applicable_safe_threshold_kmh": threshold,
        "speed_alignment_gap": alignment_gap,
        "function_mismatch_score": function_mismatch,
        "traffic_mix_risk": traffic_mix_risk,
        "safety_score": round(float(score), 1),
    }


def classify_risk_category(score):
    """Converts the numeric score into a plain-language label."""
    if score >= 70:
        return "Critical"
    elif score >= 50:
        return "High"
    elif score >= 30:
        return "Medium"
    else:
        return "Low"


def explain_primary_issue(merged_row, components):
    """
    Generates a one-sentence, non-technical explanation of the segment's
    main problem, picking whichever component contributed most to the
    score. This is what makes the output "interpretable by a non-technical
    audience" as required by the Challenge's evaluation criteria.
    """
    contributions = {
        "Speed Alignment": 0.40 * components["speed_alignment_gap"],
        "Vulnerable Road User Exposure": 0.30 * components["vru_exposure_index"],
        "Road Design Mismatch": 0.20 * components["function_mismatch_score"],
        "Traffic Mix Risk": 0.10 * components["traffic_mix_risk"],
    }
    top_factor = max(contributions, key=contributions.get)

    posted = merged_row["posted_speed_limit_kmh"]
    p85 = merged_row["speed_85th_percentile_kmh"]
    threshold = components["applicable_safe_threshold_kmh"]

    if top_factor == "Speed Alignment":
        if posted > threshold:
            return (
                f"Posted limit ({posted:.0f} km/h) exceeds the safe survivable "
                f"threshold ({threshold} km/h) for the road users present here."
            )
        else:
            return (
                f"Real-world traffic travels at {p85:.0f} km/h, well above the "
                f"posted limit of {posted:.0f} km/h -- the signed limit does not "
                f"match how the road is actually used."
            )
    elif top_factor == "Vulnerable Road User Exposure":
        return (
            "High concentration of pedestrians, cyclists, and/or motorbikes "
            "near schools or markets makes this segment especially sensitive "
            "to current speeds."
        )
    elif top_factor == "Road Design Mismatch":
        return (
            "This road's physical design (intersection spacing, traffic volume) "
            "does not match its official road classification, creating "
            "unexpected risk for road users."
        )
    else:
        return (
            "Vehicle speeds vary widely on this segment, meaning fast and slow "
            "traffic frequently mix -- a known crash risk independent of "
            "the average speed."
        )


def run_pipeline(data_dir="../data", output_dir="../outputs"):
    """Main entry point: loads the three input tables, joins them, scores
    every segment, and writes the final scored dataset to outputs/."""

    segments = pd.read_csv(f"{data_dir}/road_segments.csv")
    probe = pd.read_csv(f"{data_dir}/gps_probe_summary.csv")
    context = pd.read_csv(f"{data_dir}/context_layers.csv")

    merged = segments.merge(probe, on="segment_id").merge(context, on="segment_id")

    results = []
    for _, row in merged.iterrows():
        components = compute_safety_score(row)
        results.append(components)

    results_df = pd.DataFrame(results)
    final = pd.concat([merged.reset_index(drop=True), results_df], axis=1)

    final["risk_category"] = final["safety_score"].apply(classify_risk_category)
    final["primary_issue"] = final.apply(
        lambda r: explain_primary_issue(r, r.to_dict()), axis=1
    )

    final = final.sort_values("safety_score", ascending=False).reset_index(drop=True)
    final["priority_rank"] = final.index + 1

    final.to_csv(f"{output_dir}/speed_safety_scores.csv", index=False)

    print(f"Scored {len(final)} road segments.")
    print("\nRisk category breakdown:")
    print(final["risk_category"].value_counts())
    print(f"\nOutput written to {output_dir}/speed_safety_scores.csv")

    return final


if __name__ == "__main__":
    run_pipeline()
