"""Simple reference detectors, so failure-drill can run without the other toolkit packages.

Signature: ``detector(batch, baseline, state, **params) -> bool`` (True = alert). The toolkit's own detectors
(kpi_guard.drill, feed_check.drill, drift_sentinel.drill) follow the same signature and are the ones under test.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def max_age(batch, baseline, state, timestamp_column="timestamp", max_age_hours=30.0) -> bool:
    latest = pd.to_datetime(batch[timestamp_column], utc=True).max()
    return (batch.attrs["as_of"] - latest).total_seconds() / 3600 > max_age_hours


def mean_shift(batch, baseline, state, column="vibration_rms", z=6.0, group_by=None) -> bool:
    """Alert when the batch mean of ``column`` (per group, if ``group_by`` is set) moves ``z`` standard errors."""
    groups = [(None, batch, baseline)] if group_by is None else [
        (k, g, baseline[baseline[group_by] == k]) for k, g in batch.groupby(group_by)]
    for _, cur, ref in groups:
        mu, sd = ref[column].mean(), ref[column].std()
        if abs(cur[column].mean() - mu) / (sd / np.sqrt(len(cur))) > z:
            return True
    return False


def ratio_shift(batch, baseline, state, numerator="scrap_units", denominator="units_produced", group_by="plant",
                z=4.0) -> bool:
    if "ref" not in state:
        daily = baseline.groupby([group_by, baseline["timestamp"].dt.date])[[numerator, denominator]].sum()
        r = (daily[numerator] / daily[denominator]).groupby(level=0)
        state["ref"] = {k: (g.mean(), g.std()) for k, g in r}
    g = batch.groupby(group_by)[[numerator, denominator]].sum()
    for site, row in g.iterrows():
        mu, sd = state["ref"][site]
        if abs(row[numerator] / row[denominator] - mu) / max(sd, 1e-9) > z:
            return True
    return False


def error_increase(batch, baseline, state, prediction="predicted_wear", target="actual_wear", pct=50.0) -> bool:
    base = np.mean(np.abs(baseline[target] - baseline[prediction]))
    now = np.mean(np.abs(batch[target] - batch[prediction]))
    return (now - base) / base * 100 >= pct
