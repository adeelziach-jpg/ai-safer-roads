"""
03_evaluate_model.py

WHY THIS FILE MATTERS FOR THE CHALLENGE
-----------------------------------------
The Challenge brief explicitly states: "The participants will need to
develop a robust way of evaluating their methodology and come up with
their own assumptions." This file is that evaluation.

HOW WE VALIDATE A SCORE THAT HAS NO "REAL" GROUND TRUTH
----------------------------------------------------------
In the real world, there is no pre-existing label that says "this segment's
speed limit is definitely wrong" -- that is precisely the unknown the model
is trying to uncover. So how do we know if the model works?

Our synthetic data generator (01_generate_synthetic_data.py) secretly
tagged each segment with the TRUE scenario used to generate it:
    - "aligned"         -> posted limit matches real-world conditions
    - "limit_too_low"   -> posted limit is artificially low, ignored by drivers
    - "limit_too_high"  -> posted limit allows dangerous speeds given exposure

This hidden label (_scenario_truth) is NEVER given to the scoring model.
The model only ever sees posted limits, operating speeds, road geometry,
and context layers -- exactly what the real ADB dataset will provide.

We then check: did segments we deliberately generated as "misaligned"
(too low or too high) actually receive higher safety_scores than segments
we generated as "aligned"? If yes, the model is successfully detecting
the pattern it's designed to detect.

IMPORTANT CAVEAT (stated plainly, for transparency)
------------------------------------------------------
This validation only proves the model behaves sensibly on data we
constructed ourselves. It does NOT prove the model will perform this well
on real ADB data, which will have noise, missing values, and complexities
our synthetic generator does not capture. Once real data is available,
the recommended validation step is a field-comparison: cross-check the
top 20 highest-priority segments against engineers' local knowledge of
known problem locations, and refine the weighting if there is a strong
mismatch. We deliberately picked rule-based weights specifically because
they are EASY TO ADJUST once expert feedback is received in Phase 2's
methodology review -- a change in the brief's published weighting can be
made by editing 4 numbers in 02_speed_safety_score.py, not retraining
a black-box model.
"""

import pandas as pd
import sys


def evaluate(scores_path="../outputs/speed_safety_scores.csv"):
    df = pd.read_csv(scores_path)

    if "_scenario_truth" not in df.columns:
        print("No ground-truth column found -- skipping synthetic validation "
              "(expected once real ADB data replaces synthetic data).")
        return

    print("=" * 70)
    print("MODEL VALIDATION AGAINST SYNTHETIC GROUND TRUTH")
    print("=" * 70)

    summary = df.groupby("_scenario_truth")["safety_score"].agg(
        ["mean", "median", "std", "count"]
    ).round(2)
    print("\nAverage Safety Score by true underlying scenario:")
    print(summary)

    aligned_mean = df[df["_scenario_truth"] == "aligned"]["safety_score"].mean()
    misaligned_mean = df[df["_scenario_truth"] != "aligned"]["safety_score"].mean()

    print(f"\nMean score, ALIGNED segments:     {aligned_mean:.1f}")
    print(f"Mean score, MISALIGNED segments:  {misaligned_mean:.1f}")
    separation = misaligned_mean - aligned_mean
    print(f"Separation (higher = better model discrimination): {separation:.1f} points")

    # Check: what fraction of the top 100 highest-priority segments are
    # actually misaligned (vs. aligned)? In a good model, this should be
    # much higher than the dataset's base misaligned rate (~45%).
    top_100 = df.nsmallest(100, "priority_rank") if "priority_rank" in df.columns \
        else df.nlargest(100, "safety_score")
    top_100_misaligned_rate = (top_100["_scenario_truth"] != "aligned").mean()
    base_misaligned_rate = (df["_scenario_truth"] != "aligned").mean()

    print(f"\nBase rate of misaligned segments in full dataset: {base_misaligned_rate:.1%}")
    print(f"Misaligned rate within TOP 100 highest-priority segments: {top_100_misaligned_rate:.1%}")

    if top_100_misaligned_rate > base_misaligned_rate:
        lift = top_100_misaligned_rate / base_misaligned_rate
        print(f"\n✓ Model successfully concentrates misaligned segments in its "
              f"top-priority list ({lift:.1f}x enrichment vs. random selection).")
    else:
        print("\n✗ WARNING: model is not concentrating misaligned segments in "
              "its top-priority output -- review weighting.")

    # Breakdown by risk category
    print("\nRisk category vs. true scenario (cross-tab):")
    crosstab = pd.crosstab(df["risk_category"], df["_scenario_truth"])
    print(crosstab)

    print("\n" + "=" * 70)
    print("LIMITATION NOTE: this validates internal model logic only.")
    print("Field validation against real expert/engineer judgment is the")
    print("required next step once real ADB pilot-country data is received.")
    print("=" * 70)


if __name__ == "__main__":
    evaluate()
