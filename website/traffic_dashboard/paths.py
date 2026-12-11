"""Filesystem locations. Everything is resolved relative to this module, never to the working directory."""
import os
from pathlib import Path

DASHBOARD_DIR = Path(__file__).resolve().parent
REPO_ROOT = DASHBOARD_DIR.parent

# The simulation folder is the only data source. It is read, never written.
SIM_ROOT = Path(os.environ.get("ESKISEHIR_SIM_ROOT", REPO_ROOT / "sumo-eskisehir-road")).resolve()
OUTPUTS_DIR = SIM_ROOT / "SUMO_outputs_full" / "outputs"
NETWORK_DIR = SIM_ROOT / "sumo" / "network"
SCENARIOS_DIR = SIM_ROOT / "scenarios"
ASSETS_DIR = DASHBOARD_DIR / "assets"


def network_files(network_settings: dict | None) -> tuple[Path, Path]:
    """Net and segment table for a manifest's `ag` block (same naming rule as src/common.py: ag_adi)."""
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
