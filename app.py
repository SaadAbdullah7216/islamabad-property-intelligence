"""Islamabad Property Price Prediction: home page.

Run with:  python -m streamlit run app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import streamlit as st

from utils.theme import apply_theme, masthead
from utils.data_loader import (PURPOSE_LABEL, ensure_files_exist, environment_warning,
                               load_data, load_metadata)

st.set_page_config(page_title="Islamabad Property Price Prediction", page_icon="🏠", layout="wide")
ensure_files_exist()
apply_theme()

meta = load_metadata()
df = load_data()

masthead("Market overview")
meta = load_metadata()
df = load_data()
sale, rent = meta["purposes"]["For Sale"], meta["purposes"]["For Rent"]
funnel = meta["cleaning_funnel"]
warn = environment_warning()
if warn:
    st.warning(warn)

left, right = st.columns([3, 2], gap="large")
with left:
    st.markdown('<div class="kicker">Asking-price research, 2019 data</div>', unsafe_allow_html=True)
    st.title("Know the market before you make your move.")
    st.markdown('<p class="lede">Separate machine-learning models estimate sale prices and monthly rents in Islamabad '
                'from Zameen.com listings. Estimates can be scaled to a 2026 basis using Zameen Price Index values. '
                'They are statistical estimates from historical asking prices, not valuations or live market prices.</p>',
                unsafe_allow_html=True)
    st.page_link("pages/1_Price_Predictor.py", label="Estimate a price  \u2192")
    st.page_link("pages/2_Interactive_Map.py", label="Explore the map  \u2192")
    st.page_link("pages/3_Analytics_Dashboard.py", label="Read the analytics  \u2192")
with right:
    rows = [
        ("Cleaned listings", f"{funnel['After outlier removal (final)']:,}", "all purposes"),
        ("Sale model training rows", f"{sale['n_rows']:,}", "fit on all rows"),
        ("Rent model training rows", f"{rent['n_rows']:,}", "fit on all rows"),
        ("Locations in cleaned data", f"{df['location_clean'].nunique():,}", ""),
        ("Sale test R\u00b2", f"{sale['test_metrics']['R2']:.3f}", "20% held-out test set"),
        ("Rent test R\u00b2", f"{rent['test_metrics']['R2']:.3f}", "20% held-out test set"),
        ("Sale typical error", f"{sale['test_metrics']['MdAPE_%']:.1f}%", "median abs. % error, test set"),
        ("Rent typical error", f"{rent['test_metrics']['MdAPE_%']:.1f}%", "median abs. % error, test set"),
        ("Sale error, unseen locations", f"{sale['unseen_location_cv']['MdAPE_%']:.1f}%", "whole sectors held out"),
        ("Rent error, unseen locations", f"{rent['unseen_location_cv']['MdAPE_%']:.1f}%", "whole sectors held out"),
    ]
    html = "".join(f'<tr><td>{a}<br><span class="n">{c}</span></td><td class="v">{b}</td></tr>' for a, b, c in rows)
    st.markdown('<div class="kicker">Market snapshot</div><table class="snap">' + html + "</table>", unsafe_allow_html=True)
    st.caption("R\u00b2 measures how much price variation the model explains. It is not the share of estimates that are correct.")
st.divider()
st.info("Estimates are based on historical asking prices and are not a valuation or financial advice.")
