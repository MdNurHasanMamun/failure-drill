"""Run a validation protocol and score each control."""
from __future__ import annotations

import hashlib
import importlib
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd
import yaml

from .inject import INJECTORS
from .synth import plant_stream


def load_protocol(path: str | Path) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    proto = yaml.safe_load(text)
    proto["_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    proto["_path"] = str(path)
    return proto


def resolve(spec: str) -> Callable:
    """Turn 'package.module:function' into the function."""
    mod, _, fn = spec.partition(":")
    return getattr(importlib.import_module(mod), fn)


def _run_stream(batches, warmup, detector, params, inject=None, inject_at=None, inj_params=None, rng=None):
    """Return the list of batch indices (after warm-up) at which the detector alerted."""
    baseline = pd.concat(batches[:warmup], ignore_index=True)
    state: dict = {}
    alerts = []
    prev = batches[warmup - 1]
    for i in range(warmup, len(batches)):
        b = batches[i]
        if inject is not None and i >= inject_at:
            b = inject(b, prev, rng, **(inj_params or {}))
        if detector(b, baseline, state, **(params or {})):
            alerts.append(i)
        prev = b
    return alerts


def run_protocol(proto: dict[str, Any], progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Execute every test in the protocol. Returns a JSON-serialisable report."""
    say = progress or (lambda s: None)
    seed0 = int(proto.get("seed", 0))
    n_trials = int(proto.get("trials", 20))
    n_batches = int(proto.get("batches", 30))
    warmup = int(proto.get("warmup", 10))
    lo, hi = proto.get("inject_window", [warmup + 3, n_batches - 8])
    report = {"protocol": proto.get("name", "unnamed"), "protocol_sha256": proto.get("_sha256"),
              "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "settings": {"seed": seed0, "trials": n_trials, "batches": n_batches, "warmup": warmup,
                           "inject_window": [lo, hi]},
              "tests": []}
    for test in proto["tests"]:
        det = resolve(test["detector"])
        inj = INJECTORS[test["failure"]]
        acc = test.get("acceptance", {})
        say(f"{test['id']}: {test['failure']} vs {test['detector']}")
        trials, false_alarm_batches, clean_batches = [], 0, 0
        for t in range(n_trials):
            seed = seed0 + 1000 * t
            rng = np.random.default_rng(seed + 7)
            at = int(rng.integers(lo, hi + 1))
            batches = plant_stream(n_batches, seed=seed)
            alerts = _run_stream(batches, warmup, det, test.get("detector_params"), inj, at,
                                 test.get("failure_params"), rng)
            early = [a for a in alerts if a < at]
            hits = [a for a in alerts if a >= at]
            trials.append({"trial": t, "seed": seed, "inject_at": at, "first_alert": hits[0] if hits else None,
                           "batches_to_detect": (hits[0] - at) if hits else None, "alerts_before_injection": len(early)})
            # clean run with the same seed: every alert is a false alarm
            clean = _run_stream(plant_stream(n_batches, seed=seed), warmup, det, test.get("detector_params"))
            false_alarm_batches += len(clean)
            clean_batches += n_batches - warmup
        detected = [x for x in trials if x["first_alert"] is not None]
        ttd = [x["batches_to_detect"] for x in detected]
        rate = len(detected) / n_trials
        far = false_alarm_batches / clean_batches if clean_batches else 0.0
        med = statistics.median(ttd) if ttd else None
        checks = {
            "detection_rate": (rate >= acc["min_detection_rate"]) if "min_detection_rate" in acc else None,
            "false_alarm_rate": (far <= acc["max_false_alarm_rate"]) if "max_false_alarm_rate" in acc else None,
            "median_batches_to_detect": (med is not None and med <= acc["max_median_batches_to_detect"])
            if "max_median_batches_to_detect" in acc else None,
        }
        verdict = "accepted" if all(v in (True, None) for v in checks.values()) else "rejected"
        report["tests"].append({
            "id": test["id"], "control": test.get("control", ""), "failure": test["failure"],
            "detector": test["detector"], "acceptance": acc, "verdict": verdict, "criteria_met": checks,
            "detection_rate": rate, "median_batches_to_detect": med, "max_batches_to_detect": max(ttd) if ttd else None,
            "false_alarm_rate_per_batch": far,
            "misses": [x for x in trials if x["first_alert"] is None], "trials": trials,
        })
    return report


def to_markdown(report: dict[str, Any]) -> str:
    s = report["settings"]
    lines = [f"# Validation report: {report['protocol']}", "",
             f"Run at {report['run_at']} UTC. Protocol SHA-256 `{report['protocol_sha256']}` "
             "(the acceptance thresholds below were fixed in this file before the run).", "",
             f"Settings: {s['trials']} trials per test, {s['batches']} daily batches per trial, {s['warmup']} warm-up "
             f"batches, failure introduced at a random batch in {s['inject_window']}, seed {s['seed']}. "
             "Each trial is paired with a clean run on the same data to count false alarms.", "",
             "| Test | Control | Failure | Detection rate | Median / max batches to detect | False alarms per clean batch | Verdict |",
             "|---|---|---|---|---|---|---|"]
    for t in report["tests"]:
        med = "-" if t["median_batches_to_detect"] is None else f"{t['median_batches_to_detect']:g} / {t['max_batches_to_detect']}"
        lines.append(f"| {t['id']} | {t['control']} | {t['failure']} | {t['detection_rate']:.0%} | {med} | "
                     f"{t['false_alarm_rate_per_batch']:.3f} | **{t['verdict']}** |")
    lines += ["", "## Misses", ""]
    any_miss = False
    for t in report["tests"]:
        for m in t["misses"]:
            any_miss = True
            lines.append(f"- {t['id']}: trial {m['trial']} (seed {m['seed']}), failure introduced at batch "
                         f"{m['inject_at']}, never detected.")
    if not any_miss:
        lines.append("None in this run.")
    lines += ["", "## Acceptance criteria", ""]
    for t in report["tests"]:
        lines.append(f"- {t['id']}: {t['acceptance'] or 'none set'} -> {t['criteria_met']}")
    return "\n".join(lines) + "\n"
