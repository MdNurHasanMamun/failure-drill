# failure-drill

**Validate monitoring controls by deliberately breaking a working system, and publish the misses.**

A control that has never been seen to catch a failure is an assumption, not a control. `failure-drill` runs a written
validation protocol: it streams daily batches from a manufacturing decision system (synthetic by default), introduces
a known failure at a recorded batch, runs the control under test on every batch, and measures

* the **detection rate** (share of trials in which the failure was caught),
* the **time to detection** (batches from introduction to first alert), and
* the **false-alarm rate** in a paired clean run on the same data.

Acceptance thresholds are written in the protocol file before the run, and the file's SHA-256 is recorded in the
report, so thresholds cannot be quietly adjusted to fit the results. Every miss is listed in the report.

It is one of four open tools for keeping AI-enabled business-intelligence and predictive-analytics systems reliable
in the production, maintenance, and supply-chain decisions of small and medium-sized manufacturers:

| Tool | Control family |
|---|---|
| [kpi-guard](https://github.com/MdNurHasanMamun/kpi-guard) | KPI definitions and change control |
| [feed-check](https://github.com/MdNurHasanMamun/feed-check) | Data freshness and completeness |
| [drift-sentinel](https://github.com/MdNurHasanMamun/drift-sentinel) | Data and model drift; model performance |
| **failure-drill** | Validation of the controls by deliberate failure |

## Install

```bash
pip install git+https://github.com/MdNurHasanMamun/failure-drill.git
# to test the toolkit's own controls, also install the other three tools
```

## Quick start

```bash
failure-drill run examples/protocol_builtin.yaml -o drill_report     # reference detectors only
failure-drill run examples/protocol_toolkit.yaml -o drill_report     # kpi-guard, feed-check, drift-sentinel
```

Output: `report.md` (summary table, misses, acceptance criteria) and `report.json` (every trial).

## Failure types

| Failure | What is injected | Typical real cause |
|---|---|---|
| `stale_feed` | the day's load is replaced by the previous day's, timestamps included | an export job stops; a file share is not refreshed |
| `kpi_change` | one plant's scrap count is multiplied (rework counted as scrap) | a counting rule changes at one site without approval |
| `input_drift` | a sensor input shifts by *k* standard deviations at one plant | a machine is rebuilt; a sensor is recalibrated or replaced |
| `model_degradation` | outcomes move away from the model's estimates (bias plus noise) | the process changes so the model's learned relationship no longer holds |

## Protocol file

```yaml
name: toolkit-controls-v0.1
seed: 20261201
trials: 20
batches: 30
warmup: 10                    # batches used as the baseline
inject_window: [13, 22]       # failure introduced at a random batch in this range
tests:
  - id: INPUT-DRIFT
    control: drift-sentinel DRIFT-01 (PSI on inputs)
    failure: input_drift
    failure_params: {column: vibration_rms, shift_sd: 1.0, plant: plant_b}
    detector: drift_sentinel.drill:detect_drift          # any function: (batch, baseline, state, **params) -> bool
    detector_params: {features: [vibration_rms, temperature_c, load_pct], psi_fail: 0.25, group_by: plant}
    acceptance: {min_detection_rate: 0.9, max_false_alarm_rate: 0.02, max_median_batches_to_detect: 1}
```

Any detector with the signature `detector(batch, baseline, state, **params) -> bool` can be tested, so the harness
also works for controls written outside this toolkit.

## Example result (development run, synthetic data)

`examples/report_toolkit/report.md` is a development run of `protocol_toolkit.yaml` (20 trials per test, 30 daily
batches per trial). It is included to show the report format and is not a field validation:

| Test | Failure | Detection rate | False alarms per clean batch | Verdict |
|---|---|---|---|---|
| FEED-STALE | stale_feed | 100% | 0.000 | accepted |
| KPI-CHANGE | kpi_change (40% counting change) | 80% | 0.013 | **rejected** (target 90%) |
| INPUT-DRIFT | input_drift (1 SD at one plant) | 100% | 0.010 | accepted |
| MODEL-DEGRADE | model_degradation | 100% | 0.000 | accepted |

The rejected test stays in the report with its four misses: a single-day robust z-test at *z* = 4 is not sensitive
enough for a 40% change in a daily scrap ratio. Earlier development runs also exposed a freshness limit set too loose
for a daily feed and PSI false alarms on small batches; both fixes are described in the feed-check and
drift-sentinel READMEs.

## Status and limitations

Version 0.1.0, an early release. The default data stream is synthetic, built to be reproducible from a seed; the
next step is running the same protocols on publicly available manufacturing and maintenance datasets and then on a
host plant's data, with each protocol fixed before testing. Detection rates on synthetic data are not evidence of
performance in a plant.

## License

MIT. See [LICENSE](LICENSE). Citation details are in [CITATION.cff](CITATION.cff).
