"""Rebuild every result in the README, in order. Usage: python -m src.run_all

Needs the raw files listed in DATA.md in data/raw/. Stops at the first failing step.
"""
from __future__ import annotations

import subprocess
import sys
import time

STEPS = [
    ("M1: perfect foresight and benchmark", "src.backtest.run_m1"),
    ("Feature table and leakage check", "src.features.build"),
    ("M2: forecasts and accuracy", "src.forecast.run_m2"),
    ("M2: error analysis", "src.forecast.error_analysis"),
    ("M3: battery revenue for every forecast", "src.backtest.run_m3"),
    ("M3: breakdown, bootstrap and chart", "src.backtest.m3_analysis"),
    ("Robustness tests", "src.scenarios.robustness"),
    ("Market scenarios", "src.scenarios.market"),
]


def main():
    start = time.time()
    for i, (name, module) in enumerate(STEPS, 1):
        print(f"\n[{i}/{len(STEPS)}] {name}  (python -m {module})", flush=True)
        t0 = time.time()
        result = subprocess.run([sys.executable, "-m", module])
        if result.returncode != 0:
            print(f"\nFailed at step {i}: {name}. Fix it, then re-run.")
            sys.exit(result.returncode)
        print(f"  done in {time.time() - t0:.0f} s")
    print(f"\nAll {len(STEPS)} steps finished in {(time.time() - start) / 60:.1f} minutes.")


if __name__ == "__main__":
    main()