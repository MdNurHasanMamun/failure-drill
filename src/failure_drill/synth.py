"""Synthetic stream of daily batches from a small manufacturer's maintenance and production systems.

All values are simulated. The stream stands in for a host plant's data until a pilot site is available, and it lets
anyone reproduce a validation run exactly from a seed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PLANTS = ("plant_a", "plant_b")
MACHINES = ("CNC-01", "CNC-02", "PRS-01")


def plant_stream(n_batches: int = 30, seed: int = 0, start: str = "2026-01-05", hours: int = 24,
                 scrap_rate: float = 0.03) -> list[pd.DataFrame]:
    """Return ``n_batches`` daily data frames (one row per plant, machine, and hour).

    Columns: timestamp, plant, machine_id, vibration_rms, temperature_c, load_pct, units_produced, scrap_units,
    predicted_wear, actual_wear. Each batch carries ``attrs['as_of']``: the time the batch is evaluated (one hour after
    its last record), which freshness checks use as "now".
    """
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp(start, tz="UTC")
    machine_bias = {m: rng.normal(0, 0.2) for m in MACHINES}
    batches = []
    for b in range(n_batches):
        rows = []
        day = t0 + pd.Timedelta(days=b)
        for plant in PLANTS:
            for m in MACHINES:
                ts = day + pd.to_timedelta(np.arange(hours), unit="h")
                vib = rng.normal(3.0 + machine_bias[m], 0.35, hours)
                temp = rng.normal(64, 3.0, hours)
                load = rng.uniform(40, 95, hours)
                units = rng.poisson(50, hours)
                scrap = rng.binomial(units, scrap_rate)
                pred = 0.8 * vib + 0.05 * (temp - 60) + 0.01 * load
                actual = pred + rng.normal(0, 0.15, hours)
                rows.append(pd.DataFrame({"timestamp": ts, "plant": plant, "machine_id": m,
                                          "vibration_rms": vib, "temperature_c": temp, "load_pct": load,
                                          "units_produced": units, "scrap_units": scrap,
                                          "predicted_wear": pred, "actual_wear": actual}))
        df = pd.concat(rows, ignore_index=True)
        df.attrs["as_of"] = day + pd.Timedelta(hours=hours + 1)
        df.attrs["batch"] = b
        batches.append(df)
    return batches
