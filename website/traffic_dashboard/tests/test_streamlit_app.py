"""Headless Streamlit AppTest verification covering section navigation, state preservation, and disabled Forecast."""

from __future__ import annotations

from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_renders_all_sections_and_preserves_state() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception

    # Default section is Overview
    assert at.session_state["active_section"] == "overview"
    assert at.session_state["selected_run_key"] == "1.7/uncontrolled_s4"
    assert at.session_state["selected_time_s"] == 2280.0
    assert at.session_state["map_theme"] == "Light"

    # Forecast navigation item must be visibly rendered and disabled
    forecast_btn = at.sidebar.button(key="nav_forecast_disabled")
    assert forecast_btn.label == "Forecast — Temporarily unavailable"
    assert forecast_btn.disabled is True

    # Change map theme to Dark and switch across sections -> selections must persist
    at.sidebar.radio(key="map_theme").set_value("Dark").run()
    assert not at.exception
    assert at.session_state["map_theme"] == "Dark"

    for sec_id in ("heatmap", "time_analysis", "roads_junctions", "comparison", "replay", "overview"):
        at.sidebar.button(key=f"nav_{sec_id}").click().run()
        assert not at.exception, f"Exception on section {sec_id}: {at.exception}"
        assert at.session_state["active_section"] == sec_id
        assert at.session_state["map_theme"] == "Dark"
        assert at.session_state["selected_run_key"] == "1.7/uncontrolled_s4"
        assert at.session_state["selected_time_s"] == 2280.0
