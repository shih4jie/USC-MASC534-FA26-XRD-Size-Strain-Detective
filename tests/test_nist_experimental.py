"""Real measured-data regression; nominal component name is never size truth."""
import hashlib
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from ml.inference import predict_crystallite_size
from tests.workflow_helpers import button, checkbox, detailed_mode
from ui.measurement import measurement_metadata
from validation.nist_experimental import EXAMPLE, MANIFEST, WINDOW, WAVELENGTH_NM, GEOMETRY, measured_block
from xrd.analysis import analyze_window
from xrd.io import read_pattern

ROOT = Path(__file__).resolve().parents[1]


def test_real_data_provenance_and_units():
    info = json.loads(MANIFEST.read_text())
    content = EXAMPLE.read_bytes()
    assert hashlib.sha256(content).hexdigest() == info["csv_sha256"]
    pattern = read_pattern(content)
    assert len(pattern.intensity) == info["point_count"] == 45504
    assert pattern.two_theta_deg[[0, -1]] == pytest.approx([1.999, 47.4879])
    assert pattern.intensity[[0, -1]] == pytest.approx([196.03, 76.58])
    assert info["data_kind"] == "experimental"
    assert info["wavelength_angstrom"] / 10 == pytest.approx(WAVELENGTH_NM)
    assert info["ground_truth_for_scherrer_nm"] is None
    assert not info["user_measurement"]


def test_extract_cannot_select_calculated_intensities():
    # A calculated block with otherwise plausible data must never be accepted
    # as measured data. The strict extractor also rejects a truncated loop.
    with pytest.raises(ValueError, match="measured CIF block"):
        measured_block("data_data_pd_proc_str_wppm_11bmb_5866_calc\n")
    with pytest.raises(ValueError, match="point count"):
        measured_block("data_data_pd_proc_str_wppm_11bmb_5866_corrected_angles_meas\nloop_\n")


def test_real_width_does_not_establish_a_calibrated_size():
    pattern = read_pattern(EXAMPLE.read_bytes())
    result = analyze_window(pattern, *WINDOW, WAVELENGTH_NM, profile="Lorentzian",
        isolated_confirmed=True, size_dominated=False)
    assert result["fit"].usable
    assert result["fit"].center_deg == pytest.approx(9.1203183, abs=1e-5)
    assert result["fit"].fwhm_deg == pytest.approx(.0560323, rel=1e-4)
    assert result["size_nm"] is None
    assert not result["instrument_corrected"]
    assert result["category"] == "Insufficient information"
    conditional = analyze_window(pattern, *WINDOW, WAVELENGTH_NM, profile="Lorentzian",
        isolated_confirmed=True, size_dominated=True)
    assert conditional["size_nm"] == pytest.approx(38.2387, rel=1e-4)
    assert conditional["category"] == "Preliminary estimate"
    assert any("uncorrected" in note for note in conditional["warnings"])
    metadata = measurement_metadata(material="ZnO", wavelength_value=.414190,
        wavelength_unit="angstrom", geometry=GEOMETRY, wavelength_verified=True)
    assert predict_crystallite_size(pattern, metadata).predicted_crystallite_size is None


def test_real_upload_explicit_conditions_and_size_withheld(monkeypatch):
    # Only substitute the picker. Real CSV parsing, state transitions, metadata,
    # fitter, display and ML gate run unchanged, as in the existing UI tests.
    upload = BytesIO(EXAMPLE.read_bytes()); upload.name = EXAMPLE.name
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    button(app, "Load uploaded data").click().run()
    assert not app.exception
    assert app.selectbox(key="upload_geometry").value == "Unknown / not declared"
    assert app.number_input(key="upload_wavelength").value == pytest.approx(1.5406)
    assert not app.checkbox(key="upload_wavelength_verified").value
    app.text_input(key="sample_material").set_value("Experimental NIST ZnO run5866 bottle22")
    app.number_input(key="upload_wavelength").set_value(.414190)
    app.selectbox(key="upload_geometry").select(GEOMETRY)
    app.checkbox(key="upload_wavelength_verified").check()
    app.checkbox(key="instrument_reviewed").check()
    next(s for s in app.selectbox if s.label=="Pure peak profile").select("Lorentzian")
    app.run()
    assert not checkbox(app, "Assume size").value
    button(app, "Continue to analysis").click().run()
    detailed_mode(app)
    candidates = app.session_state["workflow_data"]["candidates"]
    index = int(np.argmin(np.abs(candidates - 9.12)))
    next(s for s in app.selectbox if s.label=="Reflection to analyze").set_value(index).run()
    checkbox(app, "Enter exact fit bounds").check().run()
    next(n for n in app.number_input if n.label=="Lower fit bound (2theta degrees)").set_value(WINDOW[0])
    next(n for n in app.number_input if n.label=="Upper fit bound (2theta degrees)").set_value(WINDOW[1]).run()
    assert button(app, "Analyze").disabled
    assert any("Shaded fit window" in item.proto.imgs[0].alt for item in app.get("image"))
    checkbox(app, "Selected window").check().run()
    assert not button(app, "Analyze").disabled
    next(n for n in app.number_input if n.label=="Upper fit bound (2theta degrees)").set_value(WINDOW[1] + .01).run()
    assert not checkbox(app, "Selected window").value and button(app, "Analyze").disabled
    next(n for n in app.number_input if n.label=="Upper fit bound (2theta degrees)").set_value(WINDOW[1]).run()
    checkbox(app, "Selected window").check().run()
    button(app, "Analyze").click().run()
    assert not app.exception
    assert not app.metric
    result = app.session_state["workflow_result"]["result"]
    assert result["size_nm"] is None
    assert result["fit"].fwhm_deg == pytest.approx(.05603, abs=.00007)
    assert any("No peaks contributed to a size estimate" in item.proto.imgs[0].alt for item in app.get("image"))
    assert any("Peak fit; size withheld" in m.value for m in app.markdown)
    assert any("Observed peak width" in m.value and "2θ FWHM" in m.value for m in app.markdown)
    assert any("Size withheld" in w.value and "size assumption is unchecked" in w.value for w in app.warning)
    assert any("Report the width" in message.value and "Confirm conditions" in message.value for message in app.info)
    assert not any("has not been confirmed as an isolated" in e.value for e in app.error)
    assert button(app, "Predict with original LPA-NN").disabled
