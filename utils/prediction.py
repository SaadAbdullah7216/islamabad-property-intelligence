"""Prediction helpers: build model input, predict, validate."""
import pandas as pd

from .data_loader import load_metadata, load_models

KANAL_TO_MARLA = 20


def build_input(property_type, location, area_marla, bedrooms, baths) -> pd.DataFrame:
    lat, lon = load_metadata()["location_coords"][location]
    return pd.DataFrame([{
        "property_type_clean": property_type,
        "location_clean": location,
        "area_marla": float(area_marla),
        "bedrooms": int(bedrooms),
        "baths": int(baths),
        "latitude": lat,
        "longitude": lon,
    }])


def predict_price(purpose, property_type, location, area_marla, bedrooms, baths) -> dict:
    meta = load_metadata()["purposes"][purpose]
    x = build_input(property_type, location, area_marla, bedrooms, baths)
    estimate = float(load_models()[purpose].predict(x)[0])
    q = meta["error_ratio_quantiles"]          # actual / predicted on the held-out test set
    return {
        "estimate": estimate,
        "low": estimate * q["q10"],
        "high": estimate * q["q90"],
        "per_marla": estimate / area_marla,
    }


def similar_listings(df, purpose, property_type, location, area_marla, tolerance=0.3):
    d = df[(df["purpose"] == purpose) & (df["property_type_clean"] == property_type)
           & (df["location_clean"] == location)]
    return d[d["area_marla"].between(area_marla * (1 - tolerance), area_marla * (1 + tolerance))]


def input_warnings(purpose, property_type, location, area_marla, bedrooms, baths) -> list:
    meta = load_metadata()["purposes"][purpose]
    out = []
    if area_marla < meta["area_p01"] or area_marla > meta["area_p99"]:
        out.append(f"Area is outside the range most training data covers "
                   f"({meta['area_p01']:.1f} to {meta['area_p99']:.0f} Marla). The estimate may be unreliable.")
    n_loc = meta["location_counts"].get(location, 0)
    if n_loc < 10:
        out.append(f"Only {n_loc} {purpose.lower()} listings exist for {location}. Treat this estimate with extra caution.")
    n_type = meta["property_type_counts"].get(property_type, 0)
    if n_type < 30:
        out.append(f"Only {n_type} {property_type} listings were used for training, so the estimate is less reliable.")
    if bedrooms >= 6 and area_marla < 5:
        out.append("That many bedrooms for such a small area looks unusual. Please double check the inputs.")
    if baths > bedrooms + 3:
        out.append("Number of bathrooms is much higher than bedrooms. Please double check the inputs.")
    return out
