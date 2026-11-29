"""Section 6: Scenario Comparison — multi-run, seed-aligned, and chaos-sweep comparisons + CSV export."""

from __future__ import annotations

from typing import Callable

import pandas as pd
import streamlit as st

from charts import (
    build_chaos_sweep_chart,
    build_multi_seed_bar_chart,
    build_run_overlay_timeseries,
)
from data_loader import RunDescriptor
from metrics import aggregate_scenario_summary, build_all_runs_table, compute_network_timeseries


COMPARISON_BAR_METRICS = [
    "Mean speed (km/h)",
    "Mean travel time (s)",
    "Time loss (s/veh)",
    "Insertion delay (s)",
    "Throughput (veh/h)",
    "Congestion events",
    "Backward waves",
    "Collisions",
    "Emergency braking",
    "TTC < 1.5 s / 100 veh",
]


def render_comparison(
    runs: list[RunDescriptor],
    load_edge_df_fn: Callable[[str], pd.DataFrame],
) -> None:
    st.subheader("Scenario Comparison")

    if len(runs) == 0:
        st.warning("No recorded runs were found under `sumo-eskisehir-road/`.")
        return
    if len(runs) == 1:
        st.info("One recorded run is available; scenario comparison requires at least two.")
        return

    all_df = build_all_runs_table(runs)
    controllers_present = sorted({r.controller for r in runs})
    has_vsl_pairs = len(controllers_present) > 1 and "uncontrolled" in controllers_present

    if has_vsl_pairs:
        st.caption(
            f"Found **{len(runs)} recorded runs** across controllers `{', '.join(controllers_present)}`. "
            "Paired baseline (`uncontrolled`) and variable-speed-limit runs are matched by scenario and random seed."
        )
    else:
        st.caption(
            f"Comparing **{len(runs)} recorded runs** across **{all_df['Scenario'].nunique()} scenarios** "
            "(Core Category 1 `1.1–1.7` × 10 seeds + Driver Chaos Sweep × 2 seeds). "
            "All currently recorded runs use fixed speed limits (`uncontrolled`, 82 km/h); "
            "no variable-speed-limit (VSL) controlled runs are present in `sumo-eskisehir-road/` yet."
        )

    tab_runs, tab_core, tab_sweep = st.tabs(
        [
            "Run-by-Run & Seed-Aligned",
            "Multi-Seed Summary (1.1–1.7)",
            "Driver Chaos Sweep (0.0–1.0)",
        ]
    )

    # ------------------------------------------------------------------
    # Tab 1: Direct Run-by-Run Comparison (with seed filter & pairing!)
    # ------------------------------------------------------------------
    with tab_runs:
        f1, f2 = st.columns([1.0, 2.5])
        available_seeds = sorted(all_df["Seed"].dropna().astype(int).unique().tolist())
        seed_filter = f1.selectbox(
            "Filter by seed (preserves seed pairing)",
            options=["All seeds"] + [f"Seed {s}" for s in available_seeds],
            index=1 if 1 in available_seeds else 0,
            key="cmp_seed_filter",
        )

        if seed_filter == "All seeds":
            filtered_runs = runs
        else:
            seed_num = int(seed_filter.replace("Seed ", ""))
            filtered_runs = [r for r in runs if r.seed == seed_num]

        run_by_key = {r.run_key: r for r in filtered_runs}
        run_keys = list(run_by_key.keys())

        # Pick smart default runs (e.g., 1.1, 1.4, 1.6, 1.7 at the chosen seed)
        preferred_defaults = [
            k
            for k in run_keys
            if run_by_key[k].scenario_code in ("1.1", "1.4", "1.6", "1.7")
        ]
        default_sel = preferred_defaults[:4] if len(preferred_defaults) >= 2 else run_keys[: min(4, len(run_keys))]

        selected_keys = f2.multiselect(
            "Select 2 or more recorded runs to compare",
            options=run_keys,
            default=default_sel,
            format_func=lambda k: f"{run_by_key[k].scenario_code} (seed {run_by_key[k].seed}, {run_by_key[k].controller}) — {run_by_key[k].scenario_title.split('—', 1)[-1].strip()}",
            key=f"cmp_runs_sel_{seed_filter}",
        )

        if len(selected_keys) < 2:
            st.info("Select at least two runs above to compare KPIs and overlay time series.")
        else:
            cmp_df = all_df[all_df["run_key"].isin(selected_keys)].drop(columns=["run_key"]).copy()
            st.dataframe(cmp_df, width="stretch", hide_index=True)

            # Time-series overlay of selected runs (cap at 6 curves for visual readability)
            overlay_keys = selected_keys[:6]
            if len(selected_keys) > 6:
                st.caption("Overlay chart shows the first 6 selected runs for readability; the table and CSV include all selected runs.")

            ov_metric = st.selectbox(
                "Overlay time-series metric",
                options=[
                    ("mean_speed_kmh", "Mean network speed (km/h)"),
                    ("active_vehicles", "Active vehicles (count)"),
                    ("mean_occupancy_pct", "Mean occupancy (%)"),
                    ("total_time_loss_s", "Total time loss per 10 s (s)"),
                ],
                format_func=lambda x: x[1],
                key="cmp_overlay_metric",
            )
            series_map: dict[str, pd.DataFrame] = {}
            for k in overlay_keys:
                r = run_by_key[k]
                edf = load_edge_df_fn(str(r.run_dir))
                if not edf.empty:
                    lbl = f"{r.scenario_code} · s{r.seed} ({r.controller})"
                    series_map[lbl] = compute_network_timeseries(edf)

            if series_map:
                fig_ov = build_run_overlay_timeseries(series_map, y_col=ov_metric[0], y_label=ov_metric[1])
                st.plotly_chart(fig_ov, width="stretch")

            st.download_button(
                label="Download displayed run comparison (CSV)",
                data=cmp_df.to_csv(index=False).encode("utf-8"),
                file_name="eskisehir_run_comparison.csv",
                mime="text/csv",
                key="cmp_runs_csv_dl",
            )

    # ------------------------------------------------------------------
    # Tab 2: Multi-Seed Scenario Summary (1.1–1.7, Mean ± Std across seeds)
    # ------------------------------------------------------------------
    with tab_core:
        core_runs = all_df[all_df["Group"] == "Core Scenarios (1.1–1.7)"]
        if core_runs.empty:
            st.info("No Category 1 (1.1–1.7) runs found.")
        else:
            agg_core = aggregate_scenario_summary(core_runs)
            chosen_bar = st.selectbox(
                "Metric to chart (Mean ± 1 SD across seeds)",
                options=COMPARISON_BAR_METRICS,
                index=0,
                key="cmp_core_metric",
            )
            st.plotly_chart(build_multi_seed_bar_chart(agg_core, chosen_bar), width="stretch")

            display_cols = [
                "Scenario",
                "Scenario name",
                "Seeds",
                "Demand (veh/h/dir)",
                "Chaos ratio",
                "Event",
                "Mean speed (km/h) (mean)",
                "Mean speed (km/h) (std)",
                "Time loss (s/veh) (mean)",
                "Insertion delay (s) (mean)",
                "Congestion events (mean)",
                "Backward waves (mean)",
                "Collisions (mean)",
                "Collisions (max)",
                "Emergency braking (mean)",
                "TTC < 1.5 s / 100 veh (mean)",
            ]
            core_table = agg_core[[c for c in display_cols if c in agg_core.columns]]
            st.dataframe(core_table, width="stretch", hide_index=True)

            st.download_button(
                label="Download 1.1–1.7 multi-seed summary (CSV)",
                data=core_table.to_csv(index=False).encode("utf-8"),
                file_name="eskisehir_scenarios_1_1_to_1_7_summary.csv",
                mime="text/csv",
                key="cmp_core_csv_dl",
            )

    # ------------------------------------------------------------------
    # Tab 3: Driver Chaos Sweep (0.0 -> 1.0 × Medium-High / High demand)
    # ------------------------------------------------------------------
    with tab_sweep:
        sweep_runs = all_df[all_df["Group"] == "Driver Chaos Sweep (0.0–1.0)"]
        if sweep_runs.empty:
            st.info("No driver chaos-sweep runs were found.")
        else:
            agg_sweep = aggregate_scenario_summary(sweep_runs)
            st.caption(
                "All chaos-sweep runs use the same road and mid-corridor sudden-braking trigger as scenario 1.7, "
                "varying aggressive-driver share (`chaos ratio`: 0.0 → 1.0) across two demand levels (2 seeds per point)."
            )
            c_left, c_right = st.columns(2)
            with c_left:
                m_left = st.selectbox(
                    "Flow / wave metric",
                    options=[
                        "Backward waves",
                        "Congestion events",
                        "Mean speed (km/h)",
                        "Time loss (s/veh)",
                        "Insertion delay (s)",
                    ],
                    index=0,
                    key="cmp_sweep_left",
                )
                st.plotly_chart(build_chaos_sweep_chart(agg_sweep, m_left), width="stretch")

            with c_right:
                m_right = st.selectbox(
                    "Safety / conflict metric",
                    options=[
                        "Emergency braking",
                        "TTC < 1.5 s / 100 veh",
                        "Collisions",
                    ],
                    index=0,
                    key="cmp_sweep_right",
                )
                st.plotly_chart(build_chaos_sweep_chart(agg_sweep, m_right), width="stretch")

            sweep_cols = [
                "Scenario",
                "Demand (veh/h/dir)",
                "Chaos ratio",
                "Seeds",
                "Mean speed (km/h) (mean)",
                "Time loss (s/veh) (mean)",
                "Insertion delay (s) (mean)",
                "Congestion events (mean)",
                "Backward waves (mean)",
                "Collisions (mean)",
                "Emergency braking (mean)",
                "TTC < 1.5 s / 100 veh (mean)",
            ]
            sweep_table = agg_sweep[[c for c in sweep_cols if c in agg_sweep.columns]]
            st.dataframe(sweep_table, width="stretch", hide_index=True)

            st.download_button(
                label="Download chaos-sweep comparison (CSV)",
                data=sweep_table.to_csv(index=False).encode("utf-8"),
                file_name="eskisehir_chaos_sweep_comparison.csv",
                mime="text/csv",
                key="cmp_sweep_csv_dl",
            )
