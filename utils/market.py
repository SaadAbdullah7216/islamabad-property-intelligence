"""2019 -> 2026 market adjustment (the dataset is from mid 2019).

Factors come from data/market_adjustment.json, produced by scripts/derive_market_factors.py.
"""
import json
import math
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

MODE_DATA = "Estimated 2026 (data-based)"
MODE_CPI = "2026 via CPI inflation"
MODE_USD = "2026 via dollar rate"
MODE_CUSTOM = "Custom multiplier"
MODE_2019 = "2019 prices (raw model output)"
MODES = [MODE_DATA, MODE_CPI, MODE_USD, MODE_CUSTOM, MODE_2019]


@st.cache_data(show_spinner=False)
def load_market() -> dict:
    with open(ROOT / "data" / "market_adjustment.json", encoding="utf-8") as f:
        return json.load(f)


def factor_for(purpose: str, location: str, mode: str, custom: float = 1.0):
    """Return (low, mid, high) multipliers to apply to a 2019-level price."""
    m = load_market()
    if mode == MODE_2019:
        return 1.0, 1.0, 1.0
    if mode == MODE_CPI:
        return (m["cpi_factor"],) * 3
    if mode == MODE_USD:
        return (m["usd_factor"],) * 3
    if mode == MODE_CUSTOM:
        return (float(custom),) * 3

    g = m[purpose]
    lo, mid, hi = g["low"], g["mid"], g["high"]
    obs = g.get("locations", {}).get(location)
    if obs:                                     # shrink the location factor towards the global one (log space)
        w = obs["pairs"] / (obs["pairs"] + m["shrink_n0"])
        k = math.exp((1 - w) * math.log(mid) + w * math.log(obs["k_observed"]))
        scale = k / mid
        return lo * scale, k, hi * scale
    return lo, mid, hi


def basis_note(purpose: str, location: str, mode: str, lo: float, mid: float, hi: float) -> str:
    if mode == MODE_2019:
        return "Raw model output: prices as they were in mid 2019."
    if mode == MODE_DATA:
        has_loc = location in load_market()[purpose].get("locations", {}) and purpose == "For Sale"
        scope = f"{location}-adjusted" if has_loc else "Islamabad-wide"
        return (f"2019 model output x {mid:.2f} ({scope}). Derived by comparing Zameen Price Index values "
                f"(Jun-Sep 2026) with the same locations and sizes in the 2019 data.")
    if mode == MODE_CPI:
        return f"2019 model output x {mid:.2f}, the cumulative Pakistan CPI inflation FY19 to FY26."
    if mode == MODE_USD:
        return f"2019 model output x {mid:.2f}, the change in the USD/PKR rate (150.22 to 278.23)."
    return f"2019 model output x {mid:.2f} (your custom multiplier)."
