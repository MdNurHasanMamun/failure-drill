import unittest
from pathlib import Path

import numpy as np

from failure_drill import INJECTORS, load_protocol, plant_stream, run_protocol
from failure_drill.protocol import to_markdown

EX = Path(__file__).resolve().parents[1] / "examples"


class SynthAndInjectTests(unittest.TestCase):
    def test_stream_is_reproducible(self):
        a, b = plant_stream(3, seed=5), plant_stream(3, seed=5)
        self.assertTrue(a[2].equals(b[2]))
        self.assertIn("as_of", a[0].attrs)

    def test_injectors_change_the_data(self):
        s = plant_stream(3, seed=1)
        rng = np.random.default_rng(0)
        self.assertTrue(INJECTORS["stale_feed"](s[2], s[1], rng)["timestamp"].equals(s[1]["timestamp"]))
        k = INJECTORS["kpi_change"](s[2], s[1], rng)
        self.assertGreater(k[k.plant == "plant_b"].scrap_units.sum(), s[2][s[2].plant == "plant_b"].scrap_units.sum())
        d = INJECTORS["input_drift"](s[2], s[1], rng, shift_sd=1.0)
        self.assertGreater(d.vibration_rms.mean(), s[2].vibration_rms.mean())
        self.assertEqual(INJECTORS["kpi_change"](s[2], s[1], rng).attrs["as_of"], s[2].attrs["as_of"])


class ProtocolTests(unittest.TestCase):
    def test_reference_protocol_runs_and_reports(self):
        proto = load_protocol(EX / "protocol_builtin.yaml")
        proto["trials"] = 4  # keep the unit test fast; the published run uses the file's setting
        rep = run_protocol(proto)
        self.assertEqual(len(rep["tests"]), 4)
        self.assertEqual(len(rep["protocol_sha256"]), 64)
        stale = [t for t in rep["tests"] if t["failure"] == "stale_feed"][0]
        self.assertEqual(stale["detection_rate"], 1.0)
        self.assertEqual(stale["false_alarm_rate_per_batch"], 0.0)
        md = to_markdown(rep)
        self.assertIn("| REF-KPI |", md)
        self.assertIn("## Misses", md)


if __name__ == "__main__":
    unittest.main()
