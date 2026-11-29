"""Folium helpers for the interactive map."""
import html

import folium
import numpy as np
import pandas as pd
from folium.plugins import MarkerCluster

from .data_loader import format_pkr

ISLAMABAD_CENTER = [33.6844, 73.0479]
COLORS = {"For Sale": "#1F4D3A", "For Rent": "#B26B2E"}
ESRI_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"


def base_map() -> folium.Map:
    m = folium.Map(location=ISLAMABAD_CENTER, zoom_start=11, tiles=None, control_scale=True)
    folium.TileLayer(tiles=ESRI_TILES, attr="Tiles (c) Esri", name="Esri Street Map", control=False).add_to(m)
    return m


def aggregate_locations(df, stat, min_listings):
    """One row per (purpose, location). Sale and rent are always aggregated separately."""
    agg = (df.groupby(["purpose", "location_clean"])
             .agg(latitude=("latitude", "median"), longitude=("longitude", "median"),
                  price_stat=("price", "median" if stat == "Median" else "mean"),
                  listings=("price", "count"), median_area=("area_marla", "median"),
                  median_ppm=("price_per_marla", "median"))
             .reset_index())
    return agg[agg["listings"] >= min_listings].copy()


def _scaled_radius(values, r_min=6, r_max=32):
    """Log scale so that big and small prices are both visible."""
    logv = np.log(values.clip(lower=1))
    if logv.max() == logv.min():
        return pd.Series(np.full(len(values), (r_min + r_max) / 2), index=values.index)
    t = (logv - logv.min()) / (logv.max() - logv.min())
    return r_min + (r_max - r_min) * t


def add_location_bubbles(m, agg, stat, ptype_label):
    for purpose in agg["purpose"].unique():
        sub = agg[agg["purpose"] == purpose].copy()
        sub["radius"] = _scaled_radius(sub["price_stat"])
        group = folium.FeatureGroup(name=purpose)
        unit = "monthly rent" if purpose == "For Rent" else "price"
        for r in sub.itertuples():
            loc = html.escape(str(r.location_clean))
            tip = f"<b>{loc}</b><br>{purpose}<br>{stat} {unit}: {format_pkr(r.price_stat)}<br>Listings: {r.listings}"
            pop = (f"<b>{loc}</b> ({purpose})<br>{stat} {unit}: {format_pkr(r.price_stat)}<br>"
                   f"Listings: {r.listings}<br>Median area: {r.median_area:.1f} Marla<br>"
                   f"Median price per Marla: {format_pkr(r.median_ppm)}<br>Type filter: {html.escape(ptype_label)}")
            folium.CircleMarker(
                location=[r.latitude, r.longitude], radius=float(r.radius),
                color=COLORS[purpose], weight=1.5, fill=True, fill_color=COLORS[purpose], fill_opacity=0.5,
                tooltip=folium.Tooltip(tip), popup=folium.Popup(pop, max_width=280),
            ).add_to(group)
        group.add_to(m)


def add_property_markers(m, df, max_markers, cluster):
    """Individual listings. Sampled per purpose so the browser stays fast."""
    shown = 0
    for purpose in df["purpose"].unique():
        sub = df[df["purpose"] == purpose]
        if len(sub) > max_markers:
            sub = sub.sample(max_markers, random_state=42)
        sub = sub.assign(radius=_scaled_radius(sub["price"], 4, 11))
        group = folium.FeatureGroup(name=purpose)
        target = MarkerCluster(name=f"{purpose} cluster").add_to(group) if cluster else group
        unit = "Monthly rent" if purpose == "For Rent" else "Price"
        for r in sub.itertuples():
            loc = html.escape(str(r.location_clean))
            ptype = html.escape(str(r.property_type_clean))
            tip = f"{purpose}<br>{unit}: {format_pkr(r.price)}<br>{ptype}"
            pop = (f"<b>{unit}: {format_pkr(r.price)}</b><br>Type: {ptype}<br>Location: {loc}<br>"
                   f"Area: {r.area_marla:.1f} Marla<br>Bedrooms: {int(r.bedrooms)}<br>Bathrooms: {int(r.baths)}")
            folium.CircleMarker(
                location=[r.latitude, r.longitude], radius=float(r.radius),
                color=COLORS[purpose], weight=1, fill=True, fill_color=COLORS[purpose], fill_opacity=0.6,
                tooltip=folium.Tooltip(tip), popup=folium.Popup(pop, max_width=260),
            ).add_to(target)
        group.add_to(m)
        shown += len(sub)
    return shown


def add_legend(m, purposes, note):
    rows = "".join(
        f'<div><span style="display:inline-block;width:12px;height:12px;border-radius:50%;'
        f'background:{COLORS[p]};margin-right:6px;"></span>{p}</div>' for p in purposes)
    html_legend = (
        '<div style="position:fixed;bottom:24px;left:24px;z-index:9999;background:white;'
        'padding:10px 12px;border:1px solid #bbb;border-radius:6px;font-size:12px;color:#222;max-width:230px;">'
        f"{rows}<div style='margin-top:6px;color:#555;'>{html.escape(note)}</div></div>")
    m.get_root().html.add_child(folium.Element(html_legend))
