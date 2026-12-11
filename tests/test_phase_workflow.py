from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from physics.simulation import simulate_peak
from tests.workflow_helpers import button, checkbox


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def ceria_like_upload(monkeypatch):
    angles = np.arange(24, 62.005, .005)
    intensity = np.full_like(angles, 20.)
    # Cu-source ceria anchors with a specified size and nonzero microstrain.
    for center, height in zip((28.55, 33.08, 47.48, 56.34), (1000, 650, 380, 290)):
        intensity += simulate_peak(
            center, size_nm=60, microstrain=.00065, instrument_deg=.07,
            wavelength_nm=.15406, profile="Lorentzian", x=angles, amplitude=height, background=0,
        )["intensity"]
    uploaded = BytesIO()
    np.savetxt(uploaded, np.column_stack((angles, intensity)), delimiter=",", fmt="%.7f")
    uploaded.name = "unknown_scan.csv"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: uploaded)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    button(app, "Load uploaded data").click().run()
    assert not app.exception
    assert not any("Possible phase" in notice.value for notice in app.info)
    app.checkbox(key="upload_wavelength_verified").check()
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan")
    app.checkbox(key="instrument_reviewed").check().run()
    assert any("Possible phase · Cubic CeO₂" in notice.value for notice in app.info)
    assert not checkbox(app, "I verified this phase").value
    return app


def test_confirmed_phase_presets_peaks_and_compares_two_methods(ceria_like_upload):
    app = ceria_like_upload
    next(field for field in app.selectbox if field.label == "Pure peak profile").select("Lorentzian")
    next(field for field in app.selectbox if field.label == "Instrument broadening information").select(
        "Calibrated local reference width"
    ).run()
    next(field for field in app.number_input if field.label.startswith("Instrument FWHM")).set_value(.07)
    next(field for field in app.text_input if field.label.startswith("Reference identifier")).set_value(
        "Known Lorentzian width across this simulated scan"
    )
    checkbox(app, "Calibration uses matching").check()
    checkbox(app, "I verified this phase").check()
    button(app, "Continue to analysis").click().run()
    assert len(app.multiselect[0].value) == 4
    assert "ceria_content" not in app.session_state["workflow_data"]
    assert not app.toggle(key="show_research_tools").value
    checkbox(app, "I checked that each selected peak").check()
    checkbox(app, "The selected peaks support isotropic").check()
    button(app, "Analyze").click().run()
    assert not app.exception
    result = app.session_state["multi_result"]["result"]
    assert result["summary"]["count"] == 4
    assert result["wh"]["result"]["size_nm"] == pytest.approx(60, rel=.02)
    assert result["wh"]["result"]["microstrain"] == pytest.approx(.00065, rel=.02)
    assert {"Coherent-domain size (median)", "Coherent-domain size · Williamson–Hall"} <= {
        metric.label for metric in app.metric
    }
    assert any("two size estimates differ" in caption.value for caption in app.caption)
    assert all("ML" not in tab.label for tab in app.tabs)
    assert "ceria_result" not in app.session_state

    button(app, "Back to conditions").click().run()
    assert "multi_result" not in app.session_state
    app.number_input(key="upload_wavelength").set_value(.39982).run()
    assert not any("Possible phase" in notice.value for notice in app.info)
    assert not app.session_state["workflow_conditions"].get("phase_match_confirmed")


def test_unconfirmed_phase_does_not_assign_multiple_peaks(ceria_like_upload):
    app = ceria_like_upload
    button(app, "Continue to analysis").click().run()
    assert not app.exception
    assert len(app.multiselect[0].value) == 1
    button(app, "Analyze").click().run()
    result = app.session_state["multi_result"]["result"]
    assert result["summary"]["count"] == 0
    assert any("Peak widths only" in warning.value for warning in app.warning)
