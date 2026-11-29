"""Price Predictor page."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from utils.theme import apply_theme, masthead
from utils.data_loader import (PURPOSE_LABEL, ensure_files_exist, environment_warning,
                               format_pkr, format_pkr_full, load_data, load_metadata)
from utils.market import MODE_2019, MODE_CUSTOM, MODES, basis_note, factor_for
from utils.prediction import KANAL_TO_MARLA, input_warnings, predict_price, similar_listings

st.set_page_config(page_title="Price Predictor", page_icon="🧮", layout="wide")
ensure_files_exist()
apply_theme()
masthead("Price Predictor")
st.title("Price Predictor")

warn = environment_warning()
if warn:
    st.warning(warn)

meta = load_metadata()
df = load_data()

choice = st.radio("What do you want to estimate?", ["Sale price", "Monthly rent", "Both"], horizontal=True)
purposes = {"Sale price": ["For Sale"], "Monthly rent": ["For Rent"], "Both": ["For Sale", "For Rent"]}[choice]

basis = st.selectbox("Price basis", MODES, index=0,
                     help="The training data is from mid 2019. The data-based option scales the model output "
                          "using Zameen Price Index values from 2026 for the same locations and sizes.")
custom_k = 2.4
if basis == MODE_CUSTOM:
    custom_k = st.number_input("Custom multiplier (2019 to 2026)", min_value=0.5, max_value=6.0, value=2.4, step=0.05)


def options(key: str, min_count: int) -> list:
    """Categories that have enough listings in every selected purpose."""
    common = None
    for p in purposes:
        counts = meta["purposes"][p][key]
        keep = {k for k, v in counts.items() if v >= min_count}
        common = keep if common is None else common & keep
    total = {k: sum(meta["purposes"][p][key].get(k, 0) for p in purposes) for k in common}
    return sorted(common, key=lambda k: -total[k])


types = options("property_type_counts", 10)
locations = sorted(options("location_counts", 3))

with st.form("predict_form"):
    c1, c2 = st.columns(2)
    property_type = c1.selectbox("Property type", types, index=types.index("House") if "House" in types else 0)
    location = c2.selectbox("Location / sector", locations,
                            index=locations.index(_qp) if (_qp := st.query_params.get("location", "F-10")) in locations else 0)
    c3, c4, c5, c6 = st.columns([2, 1, 1, 1])
    area_value = c3.number_input("Area", min_value=0.1, max_value=2000.0, value=10.0, step=0.5)
    unit = c4.selectbox("Unit", ["Marla", "Kanal"])
    bedrooms = c5.number_input("Bedrooms", min_value=0, max_value=20, value=4, step=1)
    baths = c6.number_input("Bathrooms", min_value=0, max_value=20, value=3, step=1)
    submitted = st.form_submit_button("Estimate")

if submitted:
    area_marla = area_value * (KANAL_TO_MARLA if unit == "Kanal" else 1)
    if unit == "Kanal":
        st.caption(f"{area_value:g} Kanal = {area_marla:g} Marla")

    for p in purposes:
        for w in input_warnings(p, property_type, location, area_marla, bedrooms, baths):
            st.warning(w)

    results = {p: predict_price(p, property_type, location, area_marla, bedrooms, baths) for p in purposes}
    adj = {p: factor_for(p, location, basis, custom_k) for p in purposes}
    year = "" if basis == MODE_2019 else " (2026)"
    cols = st.columns(len(purposes))
    for col, p in zip(cols, purposes):
        r = results[p]
        lo_k, mid_k, hi_k = adj[p]
        est = r["estimate"] * mid_k
        label = ("Estimated sale price" if p == "For Sale" else "Estimated monthly rent") + year
        with col:
            st.metric(label, format_pkr(est))
            st.caption(f"{format_pkr_full(est)}")
            st.write(f"**Likely range:** {format_pkr(r['low'] * mid_k)} to {format_pkr(r['high'] * mid_k)}")
            st.caption("Range covers the middle 80% of the model's past errors on unseen test listings.")
            if basis != MODE_2019:
                st.caption(basis_note(p, location, basis, lo_k, mid_k, hi_k))
                if hi_k - lo_k > 0.01:
                    st.caption(f"If the market moved by x{lo_k:.2f} to x{hi_k:.2f} instead: "
                               f"{format_pkr(r['estimate'] * lo_k)} to {format_pkr(r['estimate'] * hi_k)}.")
            else:
                st.caption(basis_note(p, location, basis, lo_k, mid_k, hi_k))
            if p == "For Sale":
                st.write(f"**Per Marla:** {format_pkr(r['per_marla'] * mid_k)}")

            sim = similar_listings(df, p, property_type, location, area_marla)
            if len(sim) >= 3:
                st.write(f"**Similar listings in {location}:** {len(sim)} found (area within 30%), "
                         f"median {format_pkr(sim['price'].median() * mid_k)}{year}")
            else:
                st.caption(f"Fewer than 3 similar {PURPOSE_LABEL[p].lower()} listings found in {location} "
                           f"for this property type and area.")

    if len(purposes) == 2:
        sale_p = results["For Sale"]["estimate"] * adj["For Sale"][1]
        rent_p = results["For Rent"]["estimate"] * adj["For Rent"][1]
        st.metric("Estimated gross rental yield (annual rent / sale price)", f"{rent_p * 12 / sale_p * 100:.1f}%")

    st.info("This is a statistical estimate from historical asking prices, not a valuation. "
            "Actual prices depend on condition, floor, exact street, negotiation and the market at the time.")
else:
    st.caption("Fill in the details and press Estimate. Coordinates are taken automatically from the chosen location.")
