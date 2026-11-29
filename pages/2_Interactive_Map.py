"""Interactive Map page."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from streamlit_folium import st_folium

from utils.theme import apply_theme, masthead
from utils.data_loader import ensure_files_exist, format_pkr, load_data
from utils.map_helpers import (add_legend, add_location_bubbles, add_property_markers,
                               aggregate_locations, base_map)

st.set_page_config(page_title="Interactive Map", page_icon="🗺️", layout="wide")
ensure_files_exist()
apply_theme()
masthead("Interactive Map")
st.title("Interactive Map")

df = load_data()

with st.sidebar:
    st.header("Map filters")
    view = st.radio("View", ["Location bubbles", "Individual properties"])
    purpose_choice = st.radio("Purpose", ["For Sale", "For Rent", "Both"])
    types = sorted(df["property_type_clean"].unique())
    ptype = st.selectbox("Property type", ["All"] + types)

    if view == "Location bubbles":
        stat = st.radio("Price statistic", ["Median", "Mean"], horizontal=True)
        min_listings = st.slider("Minimum listings per location", 1, 50, 5)
    else:
        max_markers = st.slider("Max markers per purpose", 300, 3000, 1000, step=100)
        cluster = st.checkbox("Cluster nearby markers", value=True,
                              help="Recommended. Without clustering, many markers make the map slow.")

data = df.copy()
if purpose_choice != "Both":
    data = data[data["purpose"] == purpose_choice]
if ptype != "All":
    data = data[data["property_type_clean"] == ptype]

if data.empty:
    st.info("No listings match these filters.")
    st.stop()

purposes_shown = sorted(data["purpose"].unique(), reverse=True)   # For Sale, For Rent
m = base_map()

if view == "Location bubbles":
    agg = aggregate_locations(data, stat, min_listings)
    if agg.empty:
        st.info("No location has enough listings. Lower the minimum listings filter.")
        st.stop()
    add_location_bubbles(m, agg, stat, ptype)
    add_legend(m, purposes_shown, f"Bubble size = {stat.lower()} price of the location. "
                                  "Sale and rent are sized separately.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Locations shown", f"{agg['location_clean'].nunique():,}")
    c2.metric("Listings covered", f"{int(agg['listings'].sum()):,}")
    c3.metric("Property type", ptype)
    st.caption(f"Each bubble is one location. Larger bubble = higher {stat.lower()} price, calculated after "
               "applying the filters. Sale prices and monthly rents are never mixed in one scale. "
               "Hover for a summary, click for details.")
else:
    shown = add_property_markers(m, data, max_markers, cluster)
    add_legend(m, purposes_shown, "Marker size = listing price. Blue = sale, green = rent.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Listings matching filters", f"{len(data):,}")
    c2.metric("Markers drawn", f"{shown:,}")
    c3.metric("Property type", ptype)
    if shown < len(data):
        st.caption("A random sample is drawn to keep the map fast. Increase the marker limit in the sidebar if needed.")

st_folium(m, height=650, use_container_width=True, returned_objects=[],
          key=f"map_{view}_{purpose_choice}_{ptype}")

if view == "Location bubbles":
    with st.expander("Location table"):
        show = agg.sort_values("price_stat", ascending=False).copy()
        show["price_stat"] = show["price_stat"].map(format_pkr)
        show["median_ppm"] = show["median_ppm"].map(format_pkr)
        show = show[["purpose", "location_clean", "price_stat", "listings", "median_area", "median_ppm"]]
        show.columns = ["Purpose", "Location", f"{stat} price", "Listings", "Median area (Marla)", "Median price per Marla"]
        st.dataframe(show, hide_index=True)
