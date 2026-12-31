"""Compare classification only. No storage, HA commands or actuators."""
from pathlib import Path
from statistics import median
from timeit import repeat
import os
import runpy

from argus_shadow import compare_v1


def reference(age, window, seen):
    if age < 0 or age > window:
        return "new"
    return "duplicate" if seen else "append"


def check():
    os.environ["ARGUS_SHADOW_COMPARE"] = "1"
    root = Path(__file__).resolve().parents[1]
    incidents = runpy.run_path(str(root / "tests/test_stage4_incidents.py"))["incidents"]
    engine = incidents.IncidentEngine()
    for n in range(10000):
        timestamp = f"2026-12-30T00:{n//600:02}:{(n//10)%60:02}.{n%10}Z"
        engine.process_sensor_event(incidents.IncidentEvent(str(n % 3), timestamp))
    assert engine.shadow_checks == 9999 and engine.shadow_errors == 0
    print("9999 comparisons, 0 differences")
    for fn in (reference, compare_v1):
        times = repeat(lambda: fn(45_000_000, 60_000_000, False), number=100000, repeat=7)
        print(fn.__name__, round(median(times) * 10000, 1), "ns/call")


if __name__ == "__main__":
    check()
