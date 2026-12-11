"""Uploaded arrays traverse the actual multi-peak Streamlit workflow."""
from io import BytesIO
from pathlib import Path
import os
import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from physics.scherrer import scherrer_size_nm
from xrd.instrument_io import read_width_calibration

ROOT=Path(os.environ.get("XRD_PROJECT_ROOT",Path(__file__).resolve().parents[1]))


def button(app,label):return next(b for b in app.button if b.label==label)
def select(app,label):return next(s for s in app.selectbox if s.label==label)
def check(app,prefix):return next(c for c in app.checkbox if c.label.startswith(prefix))


def loaded_app(monkeypatch,profile="Gaussian",calibration=False,setup_id=""):
    name=f"multi_peak_{profile.lower()}_synthetic.csv"
    uploaded=BytesIO((ROOT/"examples"/name).read_bytes());uploaded.name=name
    reference=BytesIO(b"two_theta_deg,instrument_fwhm_deg\n20,.07\n100,.07\n");reference.name="instrument_width.csv"
    def picker(label,*args,**kwargs):
        return reference if kwargs.get("key")=="width_calibration_file" else uploaded
    monkeypatch.setattr(st,"file_uploader",picker)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=45).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    button(app,"Analyze").click().run()
    assert not app.exception
    assert app.number_input(key="upload_wavelength").value==pytest.approx(1.5406)
    assert app.selectbox(key="upload_geometry").value=="Unknown / not declared"
    assert not app.checkbox(key="upload_wavelength_verified").value
    app.checkbox(key="upload_wavelength_verified").check()
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan")
    select(app,"Pure peak profile").select(profile)
    select(app,"Instrument broadening information").select("Calibrated width vs angle" if calibration else "Declared simplified constant width")
    app.checkbox(key="instrument_reviewed").check().run()
    if calibration:
        if setup_id:
            next(t for t in app.text_input if t.label=="Calibration setup ID").set_value(setup_id)
        next(t for t in app.text_input if t.label=="Reference identifier / calibration measurement").set_value("Synthetic exact .07 degree instrument fixture; not experimental calibration")
        check(app,"Calibration uses matching").check()
    else:
        next(n for n in app.number_input if n.label.startswith("Instrument FWHM")).set_value(.07)
    button(app,"Continue to analysis").click().run()
    assert not app.exception
    assert app.radio(key="analysis_mode").value=="Automatic multi-peak"
    assert len(app.multiselect[0].value) == 1
    button(app, "Select all candidates").click().run()
    assert len(app.multiselect[0].value) == 6
    check(app,"I checked that each selected peak").check()
    return app


def test_calibration_table_keeps_constant_valid_width_and_rejects_bad_rows():
    r=read_width_calibration(b"two_theta_deg,instrument_fwhm_deg\n20,.07\n100,.07\n")
    assert r=={"angles_deg":[20.,100.],"widths_deg":[.07,.07]}
    for text in ["20,.07\n20,.08", "20,.07\n100,nan", "20,.07\n100,-.01", "20,.07\n100,", "20,.07\ncorrupt,row"]:
        with pytest.raises(ValueError):read_width_calibration(text)


def test_instrument_review_is_required_and_unknown_geometry_stays_unknown(monkeypatch):
    stream=BytesIO((ROOT/"examples/multi_peak_gaussian_synthetic.csv").read_bytes());stream.name="uploaded.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:stream)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=45).run()
    button(app,"Analyze").click().run()
    assert any("Unknown geometry stops analysis" in item.value and "instrument operator" in item.value
               for item in app.info)
    assert any("Unknown instrument width is allowed" in item.value and "preliminary and uncorrected" in item.value
               for item in app.info)
    assert any("Before continuing · Confirm the wavelength" in item.value for item in app.caption)
    app.checkbox(key="upload_wavelength_verified").check().run()
    assert any("Before continuing · Choose the scan geometry" in item.value for item in app.caption)
    button(app,"Continue to analysis").click().run()
    assert any("Declare the measurement geometry" in e.value for e in app.error)
    assert app.session_state["workflow_stage"] == 2
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan").run()
    assert any("Before continuing · Tick the peak shape" in item.value for item in app.caption)
    button(app,"Continue to analysis").click().run()
    assert any("tick the review box" in e.value for e in app.error)
    assert app.session_state["workflow_stage"] == 2
    assert not app.exception

    app.checkbox(key="instrument_reviewed").check().run()
    assert any("Ready to continue" in item.value for item in app.caption)
    button(app, "Continue to analysis").click().run()
    assert app.session_state["workflow_stage"] == 3
    check(app, "I checked that each selected peak").check()
    button(app, "Analyze").click().run()
    assert not app.exception and not app.error
    result = app.session_state["multi_result"]["result"]
    assert result["instrument"]["mode"] == "unknown"
    assert result["summary"]["median_nm"] > 0
    assert result["wh"]["status"] == "withheld"
    assert any("uncorrected apparent sizes" in item.value for item in app.warning)


def test_gaussian_uploaded_peaks_are_corrected_and_settings_invalidate(monkeypatch):
    app=loaded_app(monkeypatch)
    button(app,"Analyze").click().run()
    assert not app.exception
    r=app.session_state["multi_result"]["result"]
    assert r["summary"]["count"]==6
    assert r["summary"]["median_nm"]==pytest.approx(80,rel=.002)
    card = app.tabs[0].get_by_key("method_result_scherrer")
    median_at_empirical_k = np.median([
        scherrer_size_nm(row["center_deg"], row["sample_fwhm_deg"], 0.15406, 0.777)
        for row in r["peaks"]
    ])
    assert any(f"K = 0.777 · **{median_at_empirical_k:.2f} nm**" in item.value for item in card.markdown)
    centers = ", ".join(f"{row['center_deg']:.4f}°" for row in r["peaks"] if row["size_nm"] is not None)
    assert any(centers in node.proto.imgs[0].alt for node in app.get("image"))
    assert all(row["sample_fwhm_deg"]<row["observed_fwhm_deg"] for row in r["peaks"])
    assert r["wh"]["status"]=="withheld"
    assert "Lorentzian" in r["wh"]["reason"]
    assert button(app,"Predict with original LPA-NN").disabled
    next(s for s in app.slider if s.label.startswith("Peak prominence")).set_value(15.).run()
    assert "multi_result" not in app.session_state
    assert not app.metric


def test_lorentzian_uploaded_data_recover_size_and_microstrain(monkeypatch):
    app=loaded_app(monkeypatch,"Lorentzian")
    check(app,"Selected reflections are independent").check()
    button(app,"Analyze").click().run()
    assert not app.exception
    r=app.session_state["multi_result"]["result"]
    assert r["wh"]["status"]=="available"
    assert r["wh"]["result"]["size_nm"]==pytest.approx(80,rel=.003)
    assert r["wh"]["result"]["microstrain"]==pytest.approx(.0004,rel=.003)
    assert any(metric.label == "Microstrain (dimensionless)" for metric in app.metric)
    assert r["summary"]["median_nm"]<70  # Apparent size includes strain; methods differ physically.
    assert len(r["wh"]["result"]["residuals"])==6
    assert any(item.value == "**Peak width to size**" for item in app.markdown)
    assert any("reported size is the median of the accepted peaks" in item.value for item in app.caption)


def test_uploaded_instrument_table_is_used_for_each_peak(monkeypatch):
    app=loaded_app(monkeypatch,"Lorentzian",calibration=True)
    check(app,"Selected reflections are independent").check()
    button(app,"Analyze").click().run()
    assert not app.exception
    r=app.session_state["multi_result"]["result"]
    assert r["instrument"]["mode"]=="table" and r["instrument"]["calibrated"]
    assert r["summary"]["count"]==6
    assert all(row["instrument_fwhm_deg"]==pytest.approx(.07) for row in r["peaks"])
    assert r["wh"]["result"]["size_nm"]==pytest.approx(80,rel=.003)
    button(app,"Compare available methods").click().run()
    assert not app.exception
    _, comparison = app.session_state["comparison_result"]
    assert comparison[0].size_nm == r["summary"]["median_nm"]
    assert comparison[1].size_nm == r["wh"]["result"]["size_nm"]
    assert comparison[2].size_nm is None
    app.radio(key="analysis_mode").set_value("Single reflection (detailed)").run()
    assert button(app, "Analyze").disabled
    assert any("Switch to **Automatic multi-peak**" in item.value for item in app.info)


def test_back_to_conditions_retains_the_uploaded_calibration(monkeypatch):
    app = loaded_app(monkeypatch, "Lorentzian", calibration=True)
    calibration = app.session_state["workflow_conditions"]["calibration_table"]
    # Returning to the step recreates the uploader with an empty selection.
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: None)
    button(app, "Back to conditions").click().run()
    assert app.session_state["workflow_stage"] == 2
    assert app.session_state["workflow_conditions"]["calibration_table"] == calibration
    assert any("previously loaded" in caption.value for caption in app.caption)
    button(app, "Continue to analysis").click().run()
    assert not app.exception
    assert app.session_state["workflow_stage"] == 3


def test_reuses_confirmed_width_table_only_for_a_matching_setup(monkeypatch):
    app = loaded_app(monkeypatch, calibration=True, setup_id="Fixture optics A")
    button(app, "Analyze").click().run()
    original = app.session_state["multi_result"]["result"]
    assert original["instrument"]["calibrated"]
    assert original["summary"]["median_nm"] == pytest.approx(80, rel=.002)
    button(app, "Change data").click().run()

    upload = BytesIO((ROOT / "examples/multi_peak_gaussian_synthetic.csv").read_bytes())
    upload.name = "another_scan.csv"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    button(app, "Analyze").click().run()
    app.checkbox(key="upload_wavelength_verified").check()
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan")
    app.checkbox(key="instrument_reviewed").check()
    app.text_input(key="calibration_setup_id").set_value("Fixture optics A").run()
    assert any("Saved instrument calibration" in item.value for item in app.caption)
    button(app, "Continue to analysis").click().run()
    button(app, "Select all candidates").click().run()
    check(app, "I checked that each selected peak").check()
    button(app, "Analyze").click().run()
    assert not app.exception and not app.error
    matched = app.session_state["multi_result"]["result"]
    assert matched["instrument"]["calibrated"]
    assert matched["summary"]["median_nm"] == pytest.approx(original["summary"]["median_nm"])

    button(app, "Back to conditions").click().run()
    app.number_input(key="upload_wavelength").set_value(1.54).run()
    assert "multi_result" not in app.session_state
    assert any("preliminary and uncorrected" in item.value for item in app.info)
    button(app, "Continue to analysis").click().run()
    check(app, "I checked that each selected peak").check()
    button(app, "Analyze").click().run()
    assert not app.exception and not app.error
    fallback = app.session_state["multi_result"]["result"]
    assert fallback["instrument"]["mode"] == "unknown"
    assert fallback["summary"]["median_nm"] < matched["summary"]["median_nm"]
    assert fallback["category"] == "Preliminary estimate"


def test_manual_calibration_requires_reconfirmation_after_editing_wavelength(monkeypatch):
    app = loaded_app(monkeypatch, calibration=True)
    button(app, "Back to conditions").click().run()
    app.number_input(key="upload_wavelength").set_value(1.54).run()
    assert not check(app, "Calibration uses matching").value
    button(app, "Continue to analysis").click().run()
    assert app.session_state["workflow_stage"] == 2
    assert any("Complete the calibration record" in error.value for error in app.error)


def test_width_only_without_isolation_and_no_forced_calibration(monkeypatch):
    app=loaded_app(monkeypatch)
    check(app,"I checked that each selected peak").uncheck().run()
    assert not button(app, "Analyze").disabled
    assert any("Analyze can fit widths" in item.value for item in app.info)
    button(app,"Analyze").click().run()
    assert not app.exception
    r=app.session_state["multi_result"]["result"]
    assert r["summary"]["count"]==0
    assert all(row["size_nm"] is None for row in r["peaks"])
    assert not app.metric
    assert all("Scherrer shape factor comparison" not in item.value for item in app.markdown)
    assert any("Observed peak widths" in item.value and "2θ FWHM" in item.value for item in app.markdown)
    assert not any(item.value == "**Peak width to size**" for item in app.markdown)
    assert any("Size withheld" in item.value and "isolation was not confirmed" in item.value for item in app.warning)
    assert any("Report the fitted widths" in item.value for item in app.info)
