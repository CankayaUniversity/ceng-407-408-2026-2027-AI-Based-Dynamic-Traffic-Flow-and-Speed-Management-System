"""Validate the recorded SUMO categories from the website directory without starting SUMO."""
from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "traffic_dashboard"))
import data_loading as dl
import vehicle_player
from paths import count_problem, network_files


@lru_cache(None)
def segment_ids(net: Path, table: Path) -> set[str]:
    segments = dl.load_segments(str(table))
    edges = segments.edges.explode()
    assert edges.is_unique and set(edges) <= set(dl.load_network(str(net)).edges.id), net
    return set(segments.segment_id)


def check_replay(key: str, period: int) -> None:
    directory = vehicle_player.ANIMATIONS_DIRS[0] / vehicle_player.animation_id(key)
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    assert meta["dt"] == period and meta["vehicleIds"], key
    assert (directory / "network.json").is_file(), key
    assert sum(c["frames"] for c in meta["chunks"]) == meta["frames"] > 0, key
    assert all((directory / c["file"]).stat().st_size > 0 for c in meta["chunks"]), key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replays", action="store_true", help="Also check all locally converted replay files")
    args = parser.parse_args()
    runs = dl.discover_runs()
    assert runs.run_key.is_unique
    counts = runs.groupby("category").size().to_dict()
    assert not count_problem(counts), count_problem(counts)
    five = counts.get(5, 0)
    assert runs.position_s.value_counts().to_dict() == {1: 27 + five, 10: 443, 0: 277}
    assert runs.group.nunique() == (145 if five else 113)
    summaries = dl.load_all_summaries().set_index("run_key")
    rows = 0
    for r in runs.itertuples():
        cfg = dl.run_config(r.run_key)
        assert cfg.seed == r.seed and cfg.measure_s > 0, r.run_key
        assert pd.notna(summaries.at[r.run_key, "sikisiklik_olayi"]), r.run_key
        ids = segment_ids(*network_files(cfg.network_settings))
        d = pd.read_csv(dl.run_dir(r.run_key) / "segment_metrics.csv",
                        usecols=["sim_time_s", "segment_id", "mean_speed_kmh"])
        assert set(d.segment_id) == ids and d.mean_speed_kmh.notna().any(), r.run_key
        assert len(d) == len(ids) * d.sim_time_s.nunique(), r.run_key
        assert not d.duplicated(["sim_time_s", "segment_id"]).any(), r.run_key
        rows += len(d)
        if args.replays and r.position_s:
            check_replay(r.run_key, r.position_s)
    print(f"Validated {len(runs)} runs, {runs.group.nunique()} scenarios and {rows:,} segment measurements.")
    if args.replays:
        print(f"Validated {runs.has_trajectories.sum()} local replay inventories.")


if __name__ == "__main__":
    main()
