# Islamabad Property Price Prediction

Machine learning project that estimates **property sale prices** and **monthly rents** in Islamabad from
Zameen.com listings, with an interactive map and an analytics dashboard, delivered as a Streamlit app.

## Features

- **Price Predictor:** choose Sale, Rent or Both, then enter property type, location, area (Marla or Kanal),
  bedrooms and bathrooms. Shows the estimate, a likely range, similar listings and (for Both) the gross rental yield.
- **Interactive Map (Folium):** Sale / Rent / Both and property-type filters. Location-level price bubbles
  (median or mean, larger bubble = higher price, sale and rent scaled separately) or individual listings with
  hover tooltips and click popups.
- **Analytics Dashboard (Plotly):** price distributions, property types, top locations, area vs price,
  and model performance (comparison table, actual vs predicted, error distribution).

## Results

Separate models for sale and rent, trained on `log(price)`. The final model is chosen by cross-validated RMSLE,
not by the test set. Metrics below are on a held-out 20% test set.

| Task | Selected model | Rows | Test R2 | Test MAE | Typical error (MdAPE) | Typical error on unseen locations |
|---|---|---|---|---|---|---|
| Sale | HistGradientBoosting | 12,206 | 0.864 | PKR 5,464,745 | 11.6% | 29.0% |
| Rent | HistGradientBoosting | 14,550 | 0.725 | PKR 26,926 | 14.3% | 25.0% |

"Unseen locations" means whole sectors are held out during validation (GroupKFold by location). It is a much
stricter test than a random split, and shows the model relies heavily on knowing the location.

## Data cleaning

| Step | Rows |
|---|---|
| Islamabad rows | 37,426 |
| After removing missing/invalid | 37,421 |
| After coordinate validation | 37,405 |
| After duplicate removal | 27,185 |
| After outlier removal (final) | 26,756 |

Key decisions: Kanal converted to Marla (1 Kanal = 20 Marla), exact duplicate listings removed (they otherwise leak
between train and test), IQR outlier removal on log price and log area within purpose and property type.
Coordinates come from each listing and are validated against an Islamabad bounding box.

## Project structure

```
Islamabad_Property_Price_Prediction/
  app.py                       Home page
  pages/
    1_Price_Predictor.py
    2_Interactive_Map.py
    3_Analytics_Dashboard.py
  utils/
    data_loader.py             Cached loading, PKR formatting
    prediction.py              Model input, prediction, input checks
    market.py                  2019 to 2026 price basis
  scripts/
    derive_market_factors.py   Rebuilds market_adjustment.json
    map_helpers.py             Folium bubble and marker layers
  data/
    islamabad_clean.csv        Cleaned listings used by the map and dashboard
    zameen_index_snapshot_2026.csv   Zameen Price Index values used for the 2026 adjustment
    market_adjustment.json     Derived 2019 to 2026 factors
    test_predictions.csv       Held-out predictions for the evaluation charts
  models/
    sale_model.joblib
    rent_model.joblib
    model_metadata.json        Features, locations, metrics, library versions
  notebooks/
    Islamabad_Property_Price_Prediction.ipynb   Full pipeline (Colab)
  requirements.txt
```

## Run locally (Windows PowerShell)

Use Python 3.12 or 3.13.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` first.
Using `python -m pip` avoids the "pip is not recognized" error.

## Retrain the models (Colab)

1. Upload `zameen-updated.csv` to `/content/` in Colab and open `notebooks/Islamabad_Property_Price_Prediction.ipynb`.
2. Run all cells. The last cells create `islamabad_app/` and download it as a zip.
3. Copy the new `models/` and `data/` folders into this project.
4. The notebook prints the scikit-learn version it used. Set the same version in `requirements.txt`
   (currently `scikit-learn==1.9.1`). The app shows a warning if the versions differ.

Models in this repo were trained with Python 3.12.3, scikit-learn 1.9.1, numpy 2.5.4, pandas 3.0.6.

## Deploy (Streamlit Community Cloud)

Push the project to GitHub (the `.venv` folder is already in `.gitignore`), create a new app on
share.streamlit.io, select `app.py` as the main file, and choose Python 3.12 or 3.13 in the advanced settings.

## 2019 to 2026 market adjustment

The training data is from mid 2019 (71% of listings are from Jun-Jul 2019), so the model output is a 2019 price.
The Price Predictor has a **Price basis** control that scales the estimate to 2026:

```
price_2026 = model_output_2019 x k
```

| | k (mid) | Spread across locations and sizes |
|---|---|---|
| Sale | 2.4 | 2.0 to 2.8 |
| Rent | 2.9 | 2.6 to 3.5 |

How the factors were derived (`scripts/derive_market_factors.py`):

1. Take Zameen Price Index averages (Jun-Sep 2026) for the same location and the same size bucket
   (5, 7, 10, 15 Marla, 1 and 2 Kanal) from `data/zameen_index_snapshot_2026.csv`.
2. Divide by the 2019 average for that bucket in this dataset. The median of 23 location-size pairs is 2.40 for sale.
3. For rent, 1 Kanal houses give about 3.0 and flats by location give about 2.8, so k is about 2.9.
4. Per-location sale factors are shrunk towards the global factor in log space:
   `k_loc = k_global^(1-w) * k_observed^w`, with `w = pairs / (pairs + 3)`. Locations without size-level data use the global factor.

Cross-checks: the 2019 dataset matches Zameen's own H1 2019 market report (Bahria Town 10 Marla house: 2.64 crore here
vs 2.67 crore in the report). Cumulative Pakistan CPI inflation FY19 to FY26 is about 2.41x, close to the sale factor,
while the USD/PKR change (150.22 to 278.23, 1.85x) underestimates it. Leave-one-location-out validation of
`model x factor` against Zameen 2026 values: median error about 20% (raw 2019 output: about 60%, dollar rate: about 27%, CPI: about 17%).

To refresh the factors, add new Zameen Index values to the snapshot CSV and rerun the script.

## Limitations

- Listings are **asking prices** from Zameen.com, not transaction prices, and the raw data is from 2019.
- The 2026 factors come from average asking prices in the Zameen Price Index, which are noisy. Only 8 locations have size-level data and the factors are derived from houses (also applied to flats).
- Location is the strongest signal. For sectors with few listings, estimates are less reliable (the app warns).
- The map and predictor use each location's median coordinates, not the exact street.
- Estimates are not a valuation or financial advice.

Data source: Zameen.com listings dataset (`zameen-updated.csv`).

## Visual redesign (Streamlit)

`utils/theme.py` adds the editorial theme (paper canvas, forest green for sale and actions, copper for rent, serif headlines,
tabular numerals), used by every page through `apply_theme()` and `masthead()`. `.streamlit/config.toml` sets the matching base theme.
The Price Predictor accepts `?location=F-10` in the URL to prefill the location. Models, features and the market-adjustment method are unchanged.
