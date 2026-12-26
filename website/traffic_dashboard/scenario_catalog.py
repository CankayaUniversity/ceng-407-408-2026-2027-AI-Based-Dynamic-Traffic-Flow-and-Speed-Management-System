"""Scenario catalogue for the Overview page: filter every recorded scenario, read what each one is, and see what
differs between the selected ones (inputs and results).

Everything comes from the run folders: the scenario definition stored in each run's manifest.json (merged with
defaults.json by the simulator) and the run_summary.json results, averaged over the recorded seeds.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

import data_loading as dl
import labels
from paths import CATEGORIES, category_of

# English versions of each scenario's test_amaci (purpose) from sumo-eskisehir-road/scenarios/*.json.
PURPOSE = {
    "1.1": "Checks that traffic flow forms correctly and gives the basic speed profile of the road.",
    "1.2": "Shows how driver behaviour (fast, aggressive, frequent lane changes) changes speed variance.",
    "1.3": "Reference case: travel time and capacity of an ordinary day.",
    "1.4": "Same demand as 1.3 with a mixed driver population, to compare against homogeneous calm drivers.",
    "1.5": "Flow behaviour as density approaches the critical level of the road.",
    "1.6": "Risk created by speed differences and lane changing in heavy traffic.",
    "1.7": "Phantom congestion: how sudden braking creates backward-moving waves and how they die out.",
    "sweep": "Chaos sweep: effect of the chaos ratio (share of aggressive drivers) on the same traffic, "
             "with sudden braking in the middle of the road.",
}

RESULT_FIELDS = ["ort_hiz_kmh", "ort_seyahat_suresi_s", "ort_zaman_kaybi_s", "throughput_arac_saat",
                 "sikisiklik_olayi", "dalga_sayisi", "en_uzun_kuyruk_km", "ttc_olayi_100_arac",
                 "serit_degistirme_100_arac_km", "acil_fren", "mean_delay_s", "mean_speed_east_kmh",
                 "mean_speed_west_kmh", "ramp_max_queue_m", "acc_max_queue_km", "served_share", "needless_limit_segmin",
                 "limit_reversals"]


def _event_text(e: dict) -> str:
    kind = labels.EVENT_TYPE.get(e.get("tip"), e.get("tip", "event"))
    if e.get("tip") != "ani_fren":
        return kind
    seg = e.get("segmentler", ["?", "?"])
    gap = e.get("aralik_s", ["?", "?"])
    dirs = ", ".join(labels.DIRECTION_SHORT.get(d, d).lower() for d in e.get("yonler", []))
    who = "one vehicle in every lane" if e.get("tum_seritler") else "one vehicle"
    return (f"{kind}: at a random point in road segments {seg[0]}–{seg[1]}, {who} brakes to "
            f"{e.get('hedef_hiz_kmh', '?')} km/h within {e.get('fren_suresi_s', '?')} s, stays slow for "
            f"{e.get('yavas_kalma_s', '?')} s, then recovers. Repeats every {gap[0]}–{gap[1]} s ({dirs}).")


def _drivers(senaryo: dict) -> str:
    d = senaryo.get("suruculer")
    mix = senaryo.get("surucu_karisimlari", {}).get(d) if isinstance(d, str) else d
    if isinstance(mix, dict):
        text = labels.driver_text(mix)
        return f"{labels.DRIVER.get(d, d)} ({text})" if isinstance(d, str) and len(mix) > 1 else text
    return labels.driver_text(d) if d else "–"


def demand_change(scenario: dict) -> str:
    """Category 5: how the demand changes during the run, from the recorded demand_curve ([[second, factor], ...])."""
    curve = scenario.get("demand_curve")
    if not curve:
        return "constant"
    parts = []
    for d in ("east", "west"):
        level = scenario["demand"][d]
        q = scenario["demand_levels_veh_h"].get(level, level)
        pts = curve[d]
        text = " → ".join(f"{q * k:,.0f} ({t / 60:.0f} min)" if len(pts) > 1 else f"{q * k:,.0f}" for t, k in pts)
        parts.append((labels.DIRECTION_SHORT[d], text))
    both = parts[0][1] == parts[1][1]
    out = ("Both directions " + parts[0][1] if both else " · ".join(f"{d} {t}" for d, t in parts)) + " veh/h"
    pulse = curve.get("pulse")
    if pulse:
        out += f"; platoons: {pulse['on_s']} of every {pulse['cycle_s']} s at {pulse['on']:g} times the mean"
    return out


def _demand_level(c: dl.RunConfig) -> str:
    lv = {c.demand.get(k) for k in ("dogu", "bati")} - {None}
    return " / ".join(str(labels.DEMAND.get(x, x)) for x in sorted(lv, key=str)) or "–"


@st.cache_data(show_spinner=False)
def catalogue() -> pd.DataFrame:
    """One row per scenario folder (e.g. '1.7', 'sweep/c020_high') with its inputs, in display form."""
    runs = dl.discover_runs()
    rows = []
    for group, g in runs.groupby("group", sort=False):
        first = g.iloc[0]["run_key"]
        c = dl.run_config(first)
        manifest = dl.load_manifest(first)
        s = manifest.get("senaryo", {})
        mix = ", ".join(f"{labels.VEHICLE_CLASS.get(k, k)} {v * 100:.0f}%" for k, v in c.vehicle_mix.items()
                        if not str(k).startswith("_"))
        rows.append({
            "scenario": group,
            "title": dl.group_title(group),
            "category": f"Category {category_of(group)} · {CATEGORIES[category_of(group)]}",
            "purpose": PURPOSE.get(group, PURPOSE["sweep"] if group.startswith("sweep/") else s.get("test_amaci", "")),
            "demand_level": _demand_level(c),
            "Demand": labels.demand_text(c.demand, c.demand_levels, c.demand_curve),
            "Demand over time": demand_change(manifest.get("scenario", {})),
            "Drivers": _drivers(s),
            "Chaos ratio (aggressive share)": "–" if c.chaos_ratio is None else f"{c.chaos_ratio:.2f}",
            "Scripted events": " · ".join(_event_text(e) for e in c.events) or "none",
            "Speed control": labels.CONTROL.get(c.control, c.control or "–"),
            "Vehicle mix": mix or "–",
            "Car-following model": c.car_following or "–",
            "Sublane model (lane splitting, gradual lane change)": "on" if c.sublane else "off",
            "Distracted drivers (phone use)": "on" if s.get("dikkatsizlik", {}).get("acik") else "off",
            "Road": c.network_settings.get("net_file", "Main road · 3 lanes per direction").removesuffix(".net.xml"),
            "Timing": f"warm-up {c.warmup_s:,.0f} s · measurement {c.measure_s:,.0f} s · drain up to {c.drain_s:,.0f} s",
            "Recorded runs": ", ".join(str(x) for x in sorted(g["seed"].tolist())),
            "Runs with vehicle positions": int(g["has_trajectories"].sum()),
            "has_events": bool(c.events),
            "first_run": next((k for k, t in zip(g["run_key"], g["has_trajectories"]) if t), first),
        })
    return pd.DataFrame(rows)


PARAM_ROWS = ["category", "Demand", "Demand over time", "Drivers", "Chaos ratio (aggressive share)", "Scripted events", "Speed control",
              "Vehicle mix", "Car-following model", "Sublane model (lane splitting, gradual lane change)",
              "Distracted drivers (phone use)", "Road", "Timing", "Recorded runs", "Runs with vehicle positions"]


def _inputs_html(df: pd.DataFrame) -> str:
    """Parameters as rows, scenarios as columns; long texts wrap, and rows that differ are tinted."""
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = []
    for idx, row in df.iterrows():
        differs = row.astype(str).nunique() > 1
        cells = "".join(f"<td>{html.escape(str(v))}</td>" for v in row)
        body.append(f'<tr class="{"diff" if differs else ""}"><th scope="row">{html.escape(str(idx))}</th>{cells}</tr>')
    return f"""<style>
.cat-in {{ width:100%; table-layout:fixed; border-collapse:collapse; font-size:0.85rem; line-height:1.35; }}
.cat-in th, .cat-in td {{ border-bottom:1px solid #e2e8f0; padding:6px 10px; text-align:left; vertical-align:top; }}
.cat-in thead th {{ font-weight:700; background:#f8fafc; }}
.cat-in tbody th {{ font-weight:600; color:#475569; width:15rem; }}
.cat-in tr.diff td, .cat-in tr.diff th {{ background:#fef3c7; }}
</style><table class="cat-in"><thead><tr><th></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>"""


def _result_styles(df: pd.DataFrame, better: dict) -> pd.DataFrame:
    """Green / red against the first selected scenario, following each metric's 'better' direction."""
    styles = pd.DataFrame("", index=df.index, columns=df.columns)
    base = df.columns[0]
    for idx, row in df.iterrows():
        b = better.get(idx)
        if b is None or pd.isna(row[base]):
            continue
        for col in df.columns[1:]:
            v = row[col]
            if pd.isna(v) or abs(v - row[base]) < 1e-9:
                continue
            good = (v > row[base]) == (b == "higher")
            styles.loc[idx, col] = "color: #047857; font-weight: 600" if good else "color: #be123c; font-weight: 600"
    return styles


def render(current_group: str) -> None:
    ss = st.session_state
    cat = catalogue()
    st.subheader("Scenarios — descriptions and differences", anchor=False)
    st.caption(f"{len(cat)} recorded scenarios. Filter them, pick the ones to look at, and compare what each one "
               "simulates and how the results differ. Results are means over each scenario's recorded runs.")

    f1, f2, f3, f4 = st.columns([2, 2, 1.4, 2])
    with f1:
        cats = st.multiselect("Category", sorted(cat["category"].unique()), key="cat_f_category",
                              placeholder="All categories")
    with f2:
        demands = st.multiselect("Demand level", sorted(cat["demand_level"].unique()), key="cat_f_demand",
                                 placeholder="All demand levels")
    with f3:
        events = st.selectbox("Scripted events", ["Any", "With events", "Without events"], key="cat_f_events")
    with f4:
        text = st.text_input("Search", key="cat_f_text", placeholder="e.g. aggressive, 1.7, chaos 0.4")

    view = cat
    if cats:
        view = view[view["category"].isin(cats)]
    if demands:
        view = view[view["demand_level"].isin(demands)]
    if events != "Any":
        view = view[view["has_events"] == (events == "With events")]
    if text.strip():
        hay = (view["scenario"] + " " + view["title"] + " " + view["purpose"] + " " + view["Drivers"]).str.lower()
        for word in text.lower().split():
            view = view[hay.str.contains(word, regex=False)]
            hay = hay[view.index]

    options = view["scenario"].tolist()
    titles = dict(zip(cat["scenario"], cat["title"]))
    if "cat_selected" not in ss:
        ss.cat_selected = dl.related_groups(current_group, list(titles))
    ss.cat_selected = list(dict.fromkeys(ss.cat_selected))
    # A selection hidden by the filters stays selected; the widget only offers what the filters allow.
    kept = [s for s in ss.cat_selected if s not in options]
    widget_options = options + kept
    # Set the value here, not with default=: after a change of run the browser would keep showing the old choice.
    if "cat_pick" not in ss:
        ss.cat_pick = [s for s in ss.cat_selected if s in widget_options]
    chosen = st.multiselect(f"Scenarios to compare ({len(options)} match the filters)", widget_options, key="cat_pick",
                            format_func=dl.scenario_label, max_selections=6)
    chosen = list(dict.fromkeys(chosen))
    ss.cat_selected = chosen
    if not chosen:
        st.info("Pick at least one scenario to see its description.", icon=":material/info:")
        return

    sel = cat.set_index("scenario").loc[chosen]

    # descriptions
    cols = st.columns(min(3, len(chosen)))
    for i, (code, r) in enumerate(sel.iterrows()):
        with cols[i % len(cols)].container(border=True):
            st.markdown(f"**{r['title']}**")
            st.caption(f"{r['category']} · scenario code {code}")
            st.markdown(r["purpose"])
            st.markdown(
                f"- **Demand:** {r['Demand']}\n"
                + (f"- **Over time:** {r['Demand over time']}\n" if r["Demand over time"] != "constant" else "") +
                f"- **Drivers:** {r['Drivers']}\n"
                f"- **Events:** {r['Scripted events']}\n"
                f"- **Vehicles:** {r['Vehicle mix']}\n"
                f"- **Model:** {r['Car-following model']} car-following · sublane {r['Sublane model (lane splitting, gradual lane change)']}"
                f" · distracted drivers {r['Distracted drivers (phone use)']}\n"
                f"- **Runs:** {r['Recorded runs']} ({r['Runs with vehicle positions']} with vehicle animation)")
            if st.button("Open in Overview", key=f"cat_open_{code}", icon=":material/open_in_new:",
                         help="Selects a run of this scenario in the sidebar (one with vehicle positions if any)."):
                ss._pending_run = r["first_run"]
                st.rerun()

    if len(chosen) < 2:
        st.caption("Pick a second scenario to see the differences.")
        return

    # inputs side by side
    st.markdown("**Inputs side by side** — rows that differ between the selected scenarios are highlighted.")
    only_diff = st.toggle("Show only the rows that differ", key="cat_only_diff", value=False)
    params = sel[PARAM_ROWS].T.astype(str)
    params.index = ["Category" if i == "category" else i for i in params.index]
    if only_diff:
        params = params[params.nunique(axis=1) > 1]
    if params.empty:
        st.caption("The selected scenarios have the same inputs.")
    else:
        st.html(_inputs_html(params))

    # results side by side
    summary = dl.load_all_summaries()
    subset = summary[summary["scenario"].isin(chosen)]
    fields = [f for f in RESULT_FIELDS if f in summary.columns and subset[f].notna().any()]
    means = summary[summary["scenario"].isin(chosen)].groupby("scenario")[fields].mean().reindex(chosen)
    n = summary[summary["scenario"].isin(chosen)].groupby("scenario").size().reindex(chosen)
    table = means.T
    names = {f: f"{labels.SUMMARY_FIELDS[f][0]} ({labels.SUMMARY_FIELDS[f][1]})" for f in fields}
    table.index = [names[f] for f in fields]
    better = {names[f]: labels.SUMMARY_FIELDS[f][2] for f in fields}
    styled = table.style.apply(lambda d: _result_styles(d, better), axis=None).format("{:,.2f}", na_rep="–")
    st.markdown(f"**Results side by side** — mean over runs (n = {', '.join(f'{s}: {int(v)}' for s, v in n.items())}). "
                f"Green / red: better / worse than **{chosen[0]}**, the first scenario picked.")
    st.dataframe(styled, width="stretch", height=36 * (len(table) + 1) + 4)
