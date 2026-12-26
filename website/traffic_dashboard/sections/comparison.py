"""6. Scenario Comparison — run_summary.json of recorded runs side by side, paired by seed."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data_loading as dl
import labels
import metrics as mt
import ui_common as ui

DEFAULT_METRICS = ["ort_seyahat_suresi_s", "ort_hiz_kmh", "throughput_arac_saat", "sikisiklik_olayi", "dalga_sayisi"]
PALETTE = ["#0072b2", "#cc3311", "#009e73", "#e69f00", "#56b4e9", "#cc79a7", "#d55e00", "#000000"]


def render() -> None:
    ctx = ui.context()
    ui.header("Scenario Comparison", ctx)
    summary = dl.load_all_summaries()

    if len(summary) < 2:
        st.info("One recorded run is available; scenario comparison requires at least two.", icon=":material/info:")
        return

    groups = summary.drop_duplicates("scenario")[["scenario", "scenario_title"]]
    titles = dict(zip(groups["scenario"], groups["scenario_title"]))
    current = ctx.run_key.rsplit("/", 1)[0]
    st.session_state.setdefault("cmp_scenarios", dl.related_groups(current, list(titles)))
    c1, c2 = st.columns([3, 2])
    with c1:
        chosen = st.multiselect("Scenarios", list(titles), key="cmp_scenarios", persist_state="session",
                                format_func=dl.scenario_label, max_selections=8)
    with c2:
        sub = summary[summary["scenario"].isin(chosen)]
        fields = [k for k in labels.SUMMARY_FIELDS if k in sub and sub[k].notna().any()]
        defaults = ["mean_delay_s", "mean_speed_east_kmh", "ramp_max_queue_m", *DEFAULT_METRICS]
        metrics = st.multiselect("Metrics", fields, default=[m for m in defaults if m in fields],
                                 key="cmp_metrics", persist_state="session",
                                 format_func=lambda k: f"{labels.SUMMARY_FIELDS[k][0]} ({labels.SUMMARY_FIELDS[k][1]})")
    if len(chosen) < 2:
        st.info("Select at least two scenarios to compare.", icon=":material/info:")
        return
    if not metrics:
        st.info("Select at least one metric.", icon=":material/info:")
        return

    seeds = mt.seed_pairing(summary, chosen)
    paired = st.toggle("Same run numbers only", value=True, key="cmp_paired", persist_state="session",
                       help="Use the same random seed across scenarios. Traffic demand and geometry can still differ.")
    sub = summary[summary["scenario"].isin(chosen)]
    if paired:
        sub = sub[sub["seed"].isin(seeds)]
    if sub.empty:
        st.warning("The selected scenarios share no run number. Turn off 'Same run numbers only' to compare all runs.")
        return
    if sub["category"].nunique() > 1:
        st.caption("Road layouts, measurement windows and reported metrics vary by category. Missing results stay blank.")
    st.caption(f"Run numbers used: {', '.join(map(str, sorted(sub['seed'].unique())))}"
               + (" (shared by every selected scenario)." if paired else " (all recorded runs; not paired).")
               + " Values are entire-run summaries from each run's run_summary.json "
               "(trip metrics over trips departing in the measurement window).")

    st.subheader("Scenario parameters", anchor=False)
    params = sub.drop_duplicates("scenario").set_index("scenario").loc[chosen].reset_index()
    st.dataframe(params[["scenario", "scenario_title", "demand", "drivers", "chaos_ratio", "events", "control",
                         "warmup_s", "measurement_s"]].rename(columns={
        "scenario": "Scenario", "scenario_title": "Name", "demand": "Demand (veh/h per direction)",
        "drivers": "Drivers", "chaos_ratio": "Chaos ratio (share)", "events": "Scripted events",
        "control": "Speed control", "warmup_s": "Warm-up (s)", "measurement_s": "Measurement (s)"}),
        hide_index=True)

    st.subheader("Mean across runs (min–max range)", anchor=False)
    cols = st.columns(min(3, len(metrics)))
    for i, m in enumerate(metrics):
        name, unit, better = labels.SUMMARY_FIELDS[m]
        fig = go.Figure()
        for j, s in enumerate(chosen):
            v = sub.loc[sub["scenario"] == s, ["seed", m]].dropna()
            if v.empty:
                continue
            mean = float(v[m].mean())
            fig.add_trace(go.Bar(x=[s], y=[mean], name=s, marker_color=PALETTE[j % len(PALETTE)],
                                 error_y=dict(type="data", symmetric=False, array=[float(v[m].max()) - mean],
                                              arrayminus=[mean - float(v[m].min())]),
                                 hovertemplate=f"{s}: mean %{{y:,.2f}} {unit} (n = {len(v)} runs)<extra></extra>"))
            fig.add_trace(go.Scatter(x=[s] * len(v), y=v[m], mode="markers", showlegend=False,
                                     marker=dict(color="#0f172a", size=5), customdata=v["seed"],
                                     hovertemplate=f"{s} · run %{{customdata}}: %{{y:,.2f}} {unit}<extra></extra>"))
        ui.style_fig(fig, height=300, y_title=unit, x_title="Scenario")
        # Scenario names such as "1.3" must stay labels, not positions on a numeric axis.
        fig.update_xaxes(type="category", categoryorder="array", categoryarray=list(chosen))
        fig.update_layout(showlegend=False, hovermode="closest", margin_t=8)
        with cols[i % len(cols)]:
            st.markdown(f"**{name}**" + (f" · {better} is better" if better else ""))
            st.plotly_chart(fig, key=f"cmp_chart_{m}")

    st.subheader("All runs", anchor=False)
    table = sub[["run_key", "scenario", "seed"] + metrics].sort_values(["scenario", "seed"])
    renamed = table.rename(columns={"run_key": "Run", "scenario": "Scenario", "seed": "Seed",
                                    **{m: f"{labels.SUMMARY_FIELDS[m][0]} ({labels.SUMMARY_FIELDS[m][1]})" for m in metrics}})
    st.dataframe(renamed, hide_index=True,
                 column_config={c: st.column_config.NumberColumn(format="%.3f") for c in renamed.columns[3:]})

    if paired and len(seeds) and len(chosen) >= 2:
        base = st.selectbox("Paired differences relative to", chosen, key="cmp_base",
                            format_func=dl.scenario_label)
        diffs = []
        b = sub[sub["scenario"] == base].set_index("seed")
        for s in chosen:
            if s == base:
                continue
            o = sub[sub["scenario"] == s].set_index("seed")
            for m in metrics:
                d = (o[m] - b[m]).dropna()
                if d.empty:
                    continue
                diffs.append({"Scenario": s, "Metric": f"{labels.SUMMARY_FIELDS[m][0]} ({labels.SUMMARY_FIELDS[m][1]})",
                              f"Mean difference vs {base}": float(d.mean()),
                              "Min": float(d.min()), "Max": float(d.max()), "Runs (n)": len(d)})
        if diffs:
            st.dataframe(pd.DataFrame(diffs), hide_index=True,
                         column_config={c: st.column_config.NumberColumn(format="%.3f")
                                        for c in (f"Mean difference vs {base}", "Min", "Max")})
            st.caption("Difference = scenario − baseline, computed run by run (same run number), in the metric's unit.")

    export = sub.merge(params[["scenario"]], on="scenario")[
        ["run_key", "scenario", "scenario_title", "seed", "demand", "drivers", "chaos_ratio", "events", "control"] + metrics]
    export = export.rename(columns={m: f"{m} [{labels.SUMMARY_FIELDS[m][1]}]" for m in metrics})
    st.download_button("Download comparison CSV", ui.to_csv(export), file_name="scenario_comparison.csv",
                       mime="text/csv", icon=":material/download:", key="cmp_csv")
    if np.isnan(sub[metrics].to_numpy(dtype=float)).any():
        st.caption("Empty cells: the metric is missing from that run's run_summary.json.")
