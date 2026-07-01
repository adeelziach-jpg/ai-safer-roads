"""
05_export_esri_ready.py

WHY THIS FILE EXISTS
---------------------
The Challenge brief states that if our team is shortlisted into the Top 5
(Phase 2), we will need to upload our spatial outputs into ADB's
enterprise GIS Sandbox (ESRI ArcGIS Online) and build dashboards/StoryMaps
using ESRI tools.

GeoJSON is the most universally compatible format for moving spatial data
INTO ArcGIS Online -- it can be directly added as a hosted feature layer
via "Add Item > From File" with no conversion step. This script exports
our scored segments as a clean, well-structured GeoJSON file today, so
that if/when we reach Phase 2, this step is already done.

We also export a Shapefile-compatible package (.csv + instructions) as a
fallback, since some ADB GIS environments may prefer that format.

NOTE ON GEOMETRY
-------------------
Our synthetic data only has a single lat/lon point per segment (a
simplification for Phase 1 demo purposes). The REAL road network data
will include full line geometries (start/end coordinates or polylines)
for each segment. This script is written so that swapping in real
line-geometry data only requires changing the `geometry` block in
`segment_to_geojson_feature()` below -- everything else (properties,
styling hints) stays the same.
"""

import json
import pandas as pd


RISK_COLORS_HEX = {
    "Critical": "#8B0000",
    "High": "#FF8C00",
    "Medium": "#FFD700",
    "Low": "#2E8B57",
}


def segment_to_geojson_feature(row):
    """
    Converts one scored segment into a single GeoJSON Feature.

    CURRENT (Phase 1 demo): Point geometry, since synthetic data only
    has one lat/lon per segment.

    FUTURE (real data): Replace the geometry block below with:
        "geometry": {
            "type": "LineString",
            "coordinates": [[lon_start, lat_start], [lon_end, lat_end]]
        }
    once real road segment polylines are available. No other part of
    this script needs to change.
    """
    return {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [row["lon"], row["lat"]],
        },
        "properties": {
            "segment_id": row["segment_id"],
            "country": row["country"],
            "functional_class": row["functional_class"],
            "urban_rural": row["urban_rural"],
            "posted_speed_limit_kmh": row["posted_speed_limit_kmh"],
            "operating_speed_p85_kmh": row["speed_85th_percentile_kmh"],
            "safe_system_threshold_kmh": row["applicable_safe_threshold_kmh"],
            "safety_score": row["safety_score"],
            "risk_category": row["risk_category"],
            "priority_rank": int(row["priority_rank"]),
            "primary_issue": row["primary_issue"],
            # ESRI symbology hint: ArcGIS Online can read a hex color field
            # directly when configuring "Unique Values" renderers by category.
            "display_color": RISK_COLORS_HEX.get(row["risk_category"], "#808080"),
        },
    }


def export_geojson(scores_path="../outputs/speed_safety_scores.csv",
                    out_path="../outputs/speed_safety_scores.geojson"):
    df = pd.read_csv(scores_path)

    features = [segment_to_geojson_feature(row) for _, row in df.iterrows()]

    geojson = {
        "type": "FeatureCollection",
        "name": "ai_for_safer_roads_speed_safety_scores",
        "crs": {
            "type": "name",
            "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"},
        },
        "features": features,
    }

    with open(out_path, "w") as f:
        json.dump(geojson, f, indent=2)

    print(f"GeoJSON written to {out_path} ({len(features)} features).")
    print("\nTo use in ArcGIS Online / ArcGIS Pro (Phase 2):")
    print("  1. Go to Content > New Item > From your computer")
    print("  2. Upload this .geojson file")
    print("  3. ArcGIS Online will auto-detect it as a hosted feature layer")
    print("  4. Style by 'risk_category' field using a Unique Values renderer,")
    print("     or directly use the 'display_color' field for symbology")


if __name__ == "__main__":
    export_geojson()
