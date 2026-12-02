"""failure-drill: validate monitoring controls by deliberately breaking a working system.

A control is worth keeping only if it catches the failure it is meant to catch, quickly, without crying wolf.
failure-drill runs a written protocol: it generates (or loads) a stream of daily batches from a manufacturing
decision system, introduces a known failure at a recorded time, runs the control being tested on every batch, and
measures the detection rate, the time to detection, and the false alarms in clean runs. Acceptance thresholds are
part of the protocol file, and the protocol's hash is written into the report, so the thresholds are fixed before
the results are seen. Misses are listed in the report, not dropped.
"""
from .inject import INJECTORS
from .protocol import load_protocol, run_protocol
from .synth import plant_stream

__version__ = "0.1.0"
__all__ = ["INJECTORS", "load_protocol", "run_protocol", "plant_stream", "__version__"]
