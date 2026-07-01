"""
04_build_interactive_map.py

WHAT THIS FILE DOES
---------------------
Takes the scored road segments (outputs/speed_safety_scores.csv) and turns
them into an interactive, clickable map -- the kind a transport ministry
official could open in a web browser with no technical training and
immediately understand.

WHY FOLIUM
------------
Folium produces a standalone HTML file (no server, no installation needed
by the end viewer -- just double-click and it opens in any browser). This
satisfies the Challenge's encouragement to provide "a working URL" or
interactive output, and it does not require ESRI licensing, which makes
it usable in Phase 1 before finalists get GIS Sandbox access in Phase 2.

COLOR LOGIC
------------
Each segment is colored by its risk_category:
    Critical -> dark red
    High     -> orange
    Medium   -> yellow
    Low      -> green
This deliberately mirrors a traffic-light-style visual language that
needs no explanation for a policy audience.

OUTPUT
-------
outputs/speed_safety_map.html -- open this file directly in any browser.
"""

import pandas as pd
import folium
from folium.plugins import MarkerCluster


RISK_COLORS = {
    "Critical": "#8B0000",  # dark red
    "High": "#FF8C00",      # orange
    "Medium": "#FFD700",    # yellow/gold
    "Low": "#2E8B57",       # sea green
}


def build_map(scores_path="../outputs/speed_safety_scores.csv",
              out_path="../outputs/speed_safety_map.html"):

    df = pd.read_csv(scores_path)

    # Center the map on the average location of all segments
    center_lat = df["lat"].mean()
    center_lon = df["lon"].mean()

    m = folium.Map(location=[center_lat, center_lon], zoom_start=5, tiles="cartodbpositron")

    # Layer per risk category, so a viewer can toggle them on/off
    layers = {cat: folium.FeatureGroup(name=f"{cat} priority") for cat in RISK_COLORS}

    for _, row in df.iterrows():
        color = RISK_COLORS.get(row["risk_category"], "#808080")

        popup_html = f"""
        <div style="font-family: Arial, sans-serif; font-size: 13px; width: 260px;">
            <b>Segment:</b> {row['segment_id']}<br>
            <b>Country:</b> {row['country']}<br>
            <b>Road type:</b> {row['functional_class']} ({row['urban_rural']})<br>
            <hr style="margin:4px 0;">
            <b>Speed Safety Score:</b> {row['safety_score']:.1f} / 100<br>
            <b>Risk Category:</b> <span style="color:{color}; font-weight:bold;">{row['risk_category']}</span><br>
            <hr style="margin:4px 0;">
            <b>Posted limit:</b> {row['posted_speed_limit_kmh']:.0f} km/h<br>
            <b>Real-world 85th pct speed:</b> {row['speed_85th_percentile_kmh']:.0f} km/h<br>
            <b>Safe System threshold here:</b> {row['applicable_safe_threshold_kmh']:.0f} km/h<br>
            <hr style="margin:4px 0;">
            <b>Why this matters:</b><br>
            <i>{row['primary_issue']}</i>
        </div>
        """

        marker = folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=4 + (row["safety_score"] / 100) * 6,  # bigger = higher priority
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            weight=1,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{row['segment_id']} — {row['risk_category']} ({row['safety_score']:.0f}/100)",
        )
        marker.add_to(layers[row["risk_category"]])

    for layer in layers.values():
        layer.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    # Legend (Folium has no built-in legend, so we inject simple HTML/CSS)
    legend_html = """
    <div style="position: fixed; bottom: 30px; left: 30px; z-index: 9999;
                background-color: white; padding: 12px 16px; border-radius: 6px;
                box-shadow: 0 0 8px rgba(0,0,0,0.3); font-family: Arial, sans-serif; font-size: 13px;">
        <b>Speed Safety Score — Priority for Review</b><br>
        <span style="color:#8B0000;">●</span> Critical (70-100)<br>
        <span style="color:#FF8C00;">●</span> High (50-69)<br>
        <span style="color:#FFD700;">●</span> Medium (30-49)<br>
        <span style="color:#2E8B57;">●</span> Low (0-29)<br>
        <hr style="margin:6px 0;">
        <span style="font-size:11px; color:#555;">Larger dots = higher priority for review.<br>
        Click any point for details.</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # Title banner
    title_html = """
    <div style="position: fixed; top: 10px; left: 50px; z-index: 9999;
                background-color: white; padding: 8px 18px; border-radius: 6px;
                box-shadow: 0 0 8px rgba(0,0,0,0.3); font-family: Arial, sans-serif;">
        <b style="font-size:16px;">AI for Safer Roads — Speed Safety Score Map</b><br>
        <span style="font-size:12px; color:#555;">Synthetic demo data — pending real ADB dataset access</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    m.save(out_path)
    print(f"Interactive map saved to {out_path}")
    print("Open this file directly in any web browser to explore it.")


if __name__ == "__main__":
    build_map()
