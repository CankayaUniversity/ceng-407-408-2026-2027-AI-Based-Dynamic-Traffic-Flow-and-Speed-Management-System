"""Shared paths and helpers. All modules import from here."""
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KOD = os.path.join(KOK, "src")
SUMO_DIZIN = os.path.join(KOK, "sumo")
SENARYO_DIZIN = os.path.join(KOK, "scenarios")
CIKTI_DIZIN = os.path.join(KOK, "outputs")
GRAFIK_DIZIN = os.path.join(KOK, "figures")

# Source map: the network cut out of Eskişehir Road that we used in the earlier demo (not downloaded again).
KAYNAK_AG = os.path.expanduser("~/eskisehir_demo/eskisehir.net.xml")
KAYNAK_ROTALAR = os.path.expanduser("~/eskisehir_demo/demo.rou.xml")

SUMO_TOOLS = os.path.join(os.environ.get("SUMO_HOME", "/app/share/sumo"), "tools")


def sumo_yolu_ekle():
    """For importing sumolib/traci (works in the Python inside Flatpak SUMO)."""
    if SUMO_TOOLS not in sys.path:
        sys.path.append(SUMO_TOOLS)


def json_oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def json_yaz(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def ag_adi(senaryo):
    """Common name of the network files a scenario uses, e.g. 'mainroad_3lane_500m'."""
    a = senaryo["ag"]
    return f"{ {'anayol': 'mainroad'}.get(a['tip'], a['tip'])}_{a['serit']}lane_{a['segment_m']}m"
