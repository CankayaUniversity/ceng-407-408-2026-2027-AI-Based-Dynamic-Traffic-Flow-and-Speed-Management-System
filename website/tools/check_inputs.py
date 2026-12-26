"""Quick preflight check used by the Windows launchers. Uses only the standard library."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "traffic_dashboard"))
from paths import EXPECTED_RUNS, OPTIONAL_WEEKS, OUTPUT_ROOTS, WEEKLY_ROOT


def main() -> int:
    print("Source:", WEEKLY_ROOT or OUTPUT_ROOTS[1])
    complete, total = True, 0
    for week, expected in EXPECTED_RUNS.items():
        root = OUTPUT_ROOTS.get(week)
        if root is None and week in OPTIONAL_WEEKS:
            print(f"Week {week}: not installed (optional)")
            continue
        runs = [m.parent for m in root.rglob("manifest.json") if "_s" in m.parent.name] if root else []
        missing = sum(not all((d / file).is_file() for file in ("segment_metrics.csv", "run_summary.json"))
                      for d in runs)
        print(f"Week {week}: {len(runs)} of {expected} runs, {missing} incomplete")
        total += len(runs)
        if missing or len(runs) != expected:
            complete = False
    if not complete:
        print("Check website/outputs/README.md for the Drive download and folder layout.")
        return 2
    print(f"All {total} run folders found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
