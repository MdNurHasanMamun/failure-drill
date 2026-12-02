"""Failure injectors. Each takes (batch, previous_batch, rng, **params) and returns a new, broken batch.

The four failure types are the ones the control library is designed to catch:
stale feed, unapproved KPI change, input drift, and a degraded model.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _keep_attrs(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    new.attrs = dict(old.attrs)
    return new


def stale_feed(batch: pd.DataFrame, prev: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """The feed stops refreshing: today's load is yesterday's data, timestamps included."""
    return _keep_attrs(prev.copy(), batch)


def kpi_change(batch: pd.DataFrame, prev: pd.DataFrame, rng: np.random.Generator, plant: str = "plant_b",
               column: str = "scrap_units", factor: float = 1.4) -> pd.DataFrame:
    """One plant starts counting rework as scrap without an approved definition change."""
    out = batch.copy()
    m = out["plant"] == plant
    out.loc[m, column] = np.round(out.loc[m, column] * factor).astype(out[column].dtype)
    return _keep_attrs(out, batch)


def input_drift(batch: pd.DataFrame, prev: pd.DataFrame, rng: np.random.Generator, column: str = "vibration_rms",
                shift_sd: float = 1.0, plant: str | None = None) -> pd.DataFrame:
    """A machine is rebuilt or a sensor is recalibrated: the input moves by ``shift_sd`` standard deviations."""
    out = batch.copy()
    m = out["plant"] == plant if plant else slice(None)
    out.loc[m, column] = out.loc[m, column] + shift_sd * batch[column].std()
    return _keep_attrs(out, batch)


def model_degradation(batch: pd.DataFrame, prev: pd.DataFrame, rng: np.random.Generator,
                      prediction: str = "predicted_wear", target: str = "actual_wear", bias: float = 0.15,
                      noise_sd: float = 0.15) -> pd.DataFrame:
    """The process changes so the model's estimates drift away from outcomes (bias plus extra error)."""
    out = batch.copy()
    out[target] = out[target] + bias + rng.normal(0, noise_sd, len(out))
    return _keep_attrs(out, batch)


INJECTORS = {"stale_feed": stale_feed, "kpi_change": kpi_change, "input_drift": input_drift,
             "model_degradation": model_degradation}
