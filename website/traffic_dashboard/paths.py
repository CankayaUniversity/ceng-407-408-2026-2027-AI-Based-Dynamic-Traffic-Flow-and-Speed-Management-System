"""Filesystem locations. Everything is resolved relative to this module, never to the working directory."""
import os
from pathlib import Path

DASHBOARD_DIR = Path(__file__).resolve().parent
REPO_ROOT = DASHBOARD_DIR.parent

# The original Category 1 network is kept for backwards compatibility.
SIM_ROOT = Path(os.environ.get("ESKISEHIR_SIM_ROOT", REPO_ROOT / "sumo-eskisehir-road")).resolve()
OUTPUTS_DIR = SIM_ROOT / "SUMO_outputs_full" / "outputs"
NETWORK_DIR = SIM_ROOT / "sumo" / "network"
SCENARIOS_DIR = SIM_ROOT / "scenarios"
ASSETS_DIR = DASHBOARD_DIR / "assets"
V2_NETWORK_DIR = REPO_ROOT.parent / "simulation" / "sumo-eskisehir-road" / "sumo" / "network"
CATEGORIES = {1: "Main road", 2: "Accidents", 3: "Junctions", 4: "Ramps & weaving", 5: "Changing demand"}


ARCHIVE_NAME = "SUMO_tum_ciktilar_hafta1-4"
DATA_DIR = REPO_ROOT / "outputs"
EXPECTED_RUNS = {1: 94, 2: 210, 3: 205, 4: 238, 5: 236}
OPTIONAL_CATEGORIES = {5}            # not part of the archive on Google Drive (21 Dec 2026)


def count_problem(counts: dict) -> str:
    """'' if every category is complete; an optional category may be absent, but not incomplete."""
    bad = [f"Category {w}: {counts.get(w, 0)} of {n} runs" for w, n in EXPECTED_RUNS.items()
           if counts.get(w, 0) != n and not (w in OPTIONAL_CATEGORIES and not counts.get(w))]
    return " · ".join(bad)


def find_archive(base: Path) -> Path | None:
    """Folder with the haftaN/outputs directories, also inside the common ZIP extraction layouts. The one with the most categories wins."""
    if not base.is_dir():
        return None
    candidates = [base, base / ARCHIVE_NAME]
    for folder in sorted(base.glob(ARCHIVE_NAME + "*"), reverse=True):
        if folder.is_dir():
            candidates.extend((folder, folder / ARCHIVE_NAME))
    count = {c: sum((c / f"hafta{w}" / "outputs").is_dir() for w in CATEGORIES) for c in dict.fromkeys(candidates)}
    best = max(count, key=count.get)              # the first one on a tie
    return best if count[best] else None


def _archive_root() -> Path | None:
    configured = os.environ.get("ESKISEHIR_ARCHIVE_ROOT") or os.environ.get("ESKISEHIR_WEEKS_ROOT")
    if configured:
        base = Path(configured).expanduser().resolve()
        return find_archive(base) or base
    if os.environ.get("ESKISEHIR_SIM_ROOT"):
        return None
    # Prefer this checkout. Older installations kept the ZIP beside the project.
    return find_archive(DATA_DIR) or find_archive(REPO_ROOT.parent) or find_archive(REPO_ROOT.parent.parent)


ARCHIVE_ROOT = _archive_root()
OUTPUT_ROOTS = ({w: ARCHIVE_ROOT / f"hafta{w}" / "outputs" for w in CATEGORIES
                 if w == 1 or (ARCHIVE_ROOT / f"hafta{w}" / "outputs").is_dir()}
                if ARCHIVE_ROOT else {1: OUTPUTS_DIR})

# One run per Category 3-4 scenario, simulated again with a vehicle position every second (Simulation Replay only).
PLAYBACK_DIR = OUTPUT_ROOTS[1].parents[1] / "playback_1s"


def category_of(key: str) -> int:
    prefix = key.split("/")[0]
    if prefix.startswith("sweep"):
        return int(prefix[5:] or 1)
    return int(prefix.split(".")[0])


def network_files(network_settings: dict | None) -> tuple[Path, Path]:
    if network_settings and "net_file" in network_settings:
        net = V2_NETWORK_DIR / Path(network_settings["net_file"]).name
        stem = net.name.removesuffix(".net.xml")
        seg = net.with_name(stem + (".json" if stem.startswith("corridor") else ".segments.json"))
        if not (net.is_file() and seg.is_file()):
            raise FileNotFoundError(f"Missing SUMO network or segment table for {stem} in {V2_NETWORK_DIR}")
        return net, seg
    if network_settings:
        kind = {"anayol": "mainroad"}.get(network_settings.get("tip"), network_settings.get("tip"))
        name = f"{kind}_{network_settings.get('serit')}lane_{network_settings.get('segment_m')}m"
        net, seg = NETWORK_DIR / f"{name}.net.xml", NETWORK_DIR / f"{name}.segments.json"
        if net.exists() and seg.exists():
            return net, seg
    nets = sorted(NETWORK_DIR.glob("*.net.xml"))
    if len(nets) != 1:
        raise FileNotFoundError(f"Cannot identify the SUMO network in {NETWORK_DIR}")
    net = nets[0]
    return net, net.with_name(net.name.replace(".net.xml", ".segments.json"))
