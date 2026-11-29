"""Analytics Dashboard page."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.theme import apply_theme, masthead
from utils.data_loader import (PURPOSE_LABEL, PURPOSES, ensure_files_exist, format_pkr,
                               load_data, load_metadata, load_test_predictions)

st.set_page_config(page_title="Analytics Dashboard", page_icon="📊", layout="wide")
ensure_files_exist()
apply_theme()
masthead("Analytics Dashboard")
st.title("Analytics Dashboard")

df, meta, tp = load_data(), load_metadata(), load_test_predictions()

with st.sidebar:
    st.header("Filters")
    purpose = st.radio("Dataset", PURPOSES, format_func=lambda p: "Sale prices" if p == "For Sale" else "Monthly rents")
    all_types = sorted(df.loc[df["purpose"] == purpose, "property_type_clean"].unique())
    sel_types = st.multiselect("Property types", all_types, default=all_types)

color = "#1F4D3A" if purpose == "For Sale" else "#B26B2E"
unit_label = "Sale price (PKR)" if purpose == "For Sale" else "Monthly rent (PKR)"
d = df[(df["purpose"] == purpose) & (df["property_type_clean"].isin(sel_types))]
if d.empty:
    st.info("Select at least one property type.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Listings", f"{len(d):,}")
k2.metric("Median price", format_pkr(d["price"].median()))
k3.metric("Mean price", format_pkr(d["price"].mean()))
k4.metric("Locations", f"{d['location_clean'].nunique():,}")
k5.metric("Median area", f"{d['area_marla'].median():.1f} Marla")

tab1, tab2, tab3, tab4 = st.tabs(["Price distribution", "Locations", "Area vs price", "Model performance"])

with tab1:
    log_x = st.toggle("Log scale", value=True, key="log_hist")
    fig = px.histogram(d, x="price", nbins=60, log_x=log_x, color_discrete_sequence=[color],
                       labels={"price": unit_label})
    fig.update_layout(title=f"{PURPOSE_LABEL[purpose]} price distribution", yaxis_title="Listings")
    st.plotly_chart(fig)
    left, right = st.columns(2)
    with left:
        cnt = d["property_type_clean"].value_counts().reset_index()
        cnt.columns = ["Property type", "Listings"]
        st.plotly_chart(px.bar(cnt, x="Listings", y="Property type", orientation="h",
                               color_discrete_sequence=[color], title="Listings by property type"))
    with right:
        fig = px.box(d, x="property_type_clean", y="price", log_y=True, color_discrete_sequence=[color],
                     labels={"property_type_clean": "Property type", "price": unit_label},
                     title="Price by property type (log scale)")
        st.plotly_chart(fig)

with tab2:
    c1, c2 = st.columns(2)
    min_n = c1.slider("Minimum listings per location", 5, 100, 20)
    top_n = c2.slider("Number of locations", 5, 30, 15)
    loc = (d.groupby("location_clean").agg(median_price=("price", "median"), listings=("price", "count"),
                                           median_area=("area_marla", "median"),
                                           median_ppm=("price_per_marla", "median")).reset_index())
    loc = loc[loc["listings"] >= min_n]
    if loc.empty:
        st.info("No location has that many listings. Lower the minimum.")
    else:
        top = loc.nlargest(top_n, "median_price").sort_values("median_price")
        fig = px.bar(top, x="median_price", y="location_clean", orientation="h", color_discrete_sequence=[color],
                     hover_data={"listings": True, "median_area": ":.1f"},
                     labels={"median_price": f"Median {unit_label}", "location_clean": ""},
                     title=f"Top {len(top)} locations by median price")
        st.plotly_chart(fig)
        with st.expander("All locations in this view"):
            show = loc.sort_values("median_price", ascending=False).copy()
            show["median_price"] = show["median_price"].map(format_pkr)
            show["median_ppm"] = show["median_ppm"].map(format_pkr)
            show.columns = ["Location", "Median price", "Listings", "Median area (Marla)", "Median price per Marla"]
            st.dataframe(show, hide_index=True)

with tab3:
    s = d.sample(min(3000, len(d)), random_state=42)
    fig = px.scatter(s, x="area_marla", y="price", color="property_type_clean", log_x=True, log_y=True,
                     opacity=0.55, hover_data=["location_clean", "bedrooms", "baths"],
                     labels={"area_marla": "Area (Marla)", "price": unit_label, "property_type_clean": "Type"},
                     title="Area vs price (log-log, random sample of up to 3,000 listings)")
    st.plotly_chart(fig)
    g = d.groupby("bedrooms")["price"].agg(["median", "count"]).reset_index()
    g = g[g["count"] >= 20]
    st.plotly_chart(px.bar(g, x="bedrooms", y="median", color_discrete_sequence=[color],
                           labels={"bedrooms": "Bedrooms", "median": f"Median {unit_label}"},
                           title="Median price by number of bedrooms (groups with 20+ listings)"))

with tab4:
    info = meta["purposes"][purpose]
    m, u = info["test_metrics"], info["unseen_location_cv"]
    st.subheader(f"{PURPOSE_LABEL[purpose]} model: {info['selected_model']}")
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Test R2", f"{m['R2']:.3f}")
    a2.metric("Test MAE", format_pkr(m["MAE"]))
    a3.metric("Typical error (MdAPE)", f"{m['MdAPE_%']:.1f}%")
    a4.metric("Typical error, unseen locations", f"{u['MdAPE_%']:.1f}%")
    st.caption("Unseen-location error comes from a stricter validation where entire locations are held out. "
               "It shows how the model behaves in a sector it has not seen.")

    comp = pd.DataFrame(info["model_comparison"])
    comp = comp[["Model", "CV RMSLE", "MAE", "RMSE", "R2", "MdAPE_%"]].copy()
    comp["MAE"] = comp["MAE"].map(lambda v: f"{v:,.0f}")
    comp["RMSE"] = comp["RMSE"].map(lambda v: f"{v:,.0f}")
    comp["R2"] = comp["R2"].round(3)
    comp["MdAPE_%"] = comp["MdAPE_%"].round(1)
    comp["CV RMSLE"] = comp["CV RMSLE"].round(4)
    comp = comp.rename(columns={"MdAPE_%": "MdAPE %"})
    st.dataframe(comp, hide_index=True)
    st.caption("The final model is the tuned model with the lowest cross-validated RMSLE (chosen without using the test set).")

    t = tp[tp["purpose"] == purpose]
    t = t.sample(min(2500, len(t)), random_state=42)
    lim = [float(min(t["actual"].min(), t["predicted"].min())), float(max(t["actual"].max(), t["predicted"].max()))]
    fig = px.scatter(t, x="actual", y="predicted", log_x=True, log_y=True, opacity=0.45,
                     hover_data=["location_clean", "property_type_clean"],
                     labels={"actual": f"Actual {unit_label}", "predicted": f"Predicted {unit_label}"},
                     title="Actual vs predicted (test set)")
    fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", name="Perfect prediction",
                             line=dict(color="red", dash="dash")))
    st.plotly_chart(fig)
    err = (t["predicted"] - t["actual"]) / t["actual"] * 100
    fig = px.histogram(err, nbins=80, range_x=[-100, 150], color_discrete_sequence=[color],
                       labels={"value": "Prediction error (%)"}, title="Percentage error distribution (test set)")
    fig.update_layout(showlegend=False, yaxis_title="Listings")
    st.plotly_chart(fig)
