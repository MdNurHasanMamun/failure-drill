# Validation report: toolkit-controls-v0.1

Run at 2026-12-02T18:26:10+00:00 UTC. Protocol SHA-256 `bedbe9802025dd3cd28e5ab4a728d2906655e794e8a8785df3e7812e07847488` (the acceptance thresholds below were fixed in this file before the run).

Settings: 20 trials per test, 30 daily batches per trial, 10 warm-up batches, failure introduced at a random batch in [13, 22], seed 20261201. Each trial is paired with a clean run on the same data to count false alarms.

| Test | Control | Failure | Detection rate | Median / max batches to detect | False alarms per clean batch | Verdict |
|---|---|---|---|---|---|---|
| FEED-STALE | feed-check FEED-01/FEED-06 (freshness and stuck values) | stale_feed | 100% | 0 / 0 | 0.000 | **accepted** |
| KPI-CHANGE | kpi-guard KPI-06 (site KPI shift) | kpi_change | 80% | 0 / 3 | 0.013 | **rejected** |
| INPUT-DRIFT | drift-sentinel DRIFT-01 (PSI on inputs) | input_drift | 100% | 0 / 1 | 0.010 | **accepted** |
| MODEL-DEGRADE | drift-sentinel PERF-01 (error vs baseline) | model_degradation | 100% | 0 / 0 | 0.000 | **accepted** |

## Misses

- KPI-CHANGE: trial 8 (seed 20269201), failure introduced at batch 21, never detected.
- KPI-CHANGE: trial 13 (seed 20274201), failure introduced at batch 22, never detected.
- KPI-CHANGE: trial 14 (seed 20275201), failure introduced at batch 21, never detected.
- KPI-CHANGE: trial 18 (seed 20279201), failure introduced at batch 21, never detected.

## Acceptance criteria

- FEED-STALE: {'min_detection_rate': 0.95, 'max_false_alarm_rate': 0.01, 'max_median_batches_to_detect': 0} -> {'detection_rate': True, 'false_alarm_rate': True, 'median_batches_to_detect': True}
- KPI-CHANGE: {'min_detection_rate': 0.9, 'max_false_alarm_rate': 0.02, 'max_median_batches_to_detect': 1} -> {'detection_rate': False, 'false_alarm_rate': True, 'median_batches_to_detect': True}
- INPUT-DRIFT: {'min_detection_rate': 0.9, 'max_false_alarm_rate': 0.02, 'max_median_batches_to_detect': 1} -> {'detection_rate': True, 'false_alarm_rate': True, 'median_batches_to_detect': True}
- MODEL-DEGRADE: {'min_detection_rate': 0.9, 'max_false_alarm_rate': 0.02, 'max_median_batches_to_detect': 1} -> {'detection_rate': True, 'false_alarm_rate': True, 'median_batches_to_detect': True}
