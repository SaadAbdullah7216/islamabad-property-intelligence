"""Data, metadata and model loading (all cached)."""
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"

PURPOSES = ["For Sale", "For Rent"]
PURPOSE_LABEL = {"For Sale": "Sale", "For Rent": "Rent"}

REQUIRED_FILES = [
    DATA_DIR / "islamabad_clean.csv",
    DATA_DIR / "test_predictions.csv",
    MODEL_DIR / "model_metadata.json",
    MODEL_DIR / "sale_model.joblib",
    MODEL_DIR / "rent_model.joblib",
]


def format_pkr(value: float) -> str:
    """Pakistani style: crore / lakh for big numbers."""
    v = float(value)
    if v >= 1e7:
        return f"PKR {v / 1e7:,.2f} crore"
    if v >= 1e5:
        return f"PKR {v / 1e5:,.1f} lakh"
    return f"PKR {v:,.0f}"


def format_pkr_full(value: float) -> str:
    return f"PKR {float(value):,.0f}"


def ensure_files_exist() -> None:
    """Stop the page with a clear message when artifacts are missing."""
    missing = [p.relative_to(ROOT).as_posix() for p in REQUIRED_FILES if not p.exists()]
    if missing:
        st.error("Required project files are missing:\n\n" + "\n".join(f"- `{m}`" for m in missing))
        st.info("Run the Colab notebook, download the artifacts zip, and copy `models/` and `data/` into this project.")
        st.stop()


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "islamabad_clean.csv")


@st.cache_data(show_spinner=False)
def load_test_predictions() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "test_predictions.csv")


@st.cache_data(show_spinner=False)
def load_metadata() -> dict:
    with open(MODEL_DIR / "model_metadata.json", encoding="utf-8") as f:
        return json.load(f)


@st.cache_resource(show_spinner="Loading models...")
def load_models() -> dict:
    meta = load_metadata()
    models = {}
    for purpose, info in meta["purposes"].items():
        models[purpose] = joblib.load(MODEL_DIR / info["model_file"])
    return models


def environment_warning():
    """Warn if the installed scikit-learn differs from the one that trained the models."""
    import sklearn

    trained = load_metadata()["versions"]["scikit_learn"]
    if sklearn.__version__ != trained:
        return (
            f"Models were trained with scikit-learn {trained} but {sklearn.__version__} is installed. "
            f"Run `python -m pip install scikit-learn=={trained}` or retrain the models."
        )
    return None
