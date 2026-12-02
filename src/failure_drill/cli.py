"""Command line: failure-drill run protocol.yaml [-o out_dir]."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .protocol import load_protocol, run_protocol, to_markdown


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="failure-drill", description="Validate monitoring controls by deliberate failure.")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run a validation protocol")
    r.add_argument("protocol"); r.add_argument("-o", "--out", default="drill_report")
    a = p.parse_args(argv)
    proto = load_protocol(a.protocol)
    report = run_protocol(proto, progress=lambda s: print("running", s, flush=True))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    (out / "report.md").write_text(to_markdown(report), encoding="utf-8")
    for t in report["tests"]:
        print(f"{t['id']:<10} {t['failure']:<18} detection {t['detection_rate']:.0%}  "
              f"false alarms/batch {t['false_alarm_rate_per_batch']:.3f}  -> {t['verdict']}")
    print(f"report written to {out / 'report.md'}")
    return 0 if all(t["verdict"] == "accepted" for t in report["tests"]) else 1


if __name__ == "__main__":
    sys.exit(main())
