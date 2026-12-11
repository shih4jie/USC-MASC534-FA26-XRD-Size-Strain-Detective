"""Comparison regression without bypassing the production upload model gate."""
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from ml.inference import PredictionResult
from tests.workflow_helpers import load_example
from xrd import comparison
from xrd.analysis import analyze_window
from xrd.batch_analysis import analyze_peaks
from xrd.comparison import Reflection, compare_methods, pairwise_differences
from xrd.io import read_pattern

CENTERS = (30., 55., 85.)
WAVELENGTH = .15406
INSTRUMENT = .07
SIZE = 55.
STRAIN = .0015


def upload_bytes():
    x = np.arange(26., 89., .004)
    y = np.full_like(x, 25.)
    for center in CENTERS:
        theta = np.deg2rad(center / 2)
        sample = np.rad2deg(.9 * WAVELENGTH / (SIZE * np.cos(theta)) + 4 * STRAIN * np.tan(theta))
        y += 1000 / (1 + (2 * (x - center) / (sample + INSTRUMENT)) ** 2)
    return ("2theta,intensity\n" + "\n".join(f"{a:.4f},{b:.10g}" for a, b in zip(x, y))).encode()


@pytest.fixture
def measurement():
    pattern = read_pattern(upload_bytes(), source="Synthetic controlled comparison")
    metadata = {"wavelength_nm": WAVELENGTH, "geometry": "Powder θ–2θ scan",
                "instrument": "Synthetic calibration fixture", "scherrer_profile": "Lorentzian",
                "angular_range_deg": pattern.two_theta_deg[[0, -1]].tolist(),
                "scherrer_calibrated": True, "scherrer_instrument_fwhm_deg": INSTRUMENT}
    windows = tuple(Reflection(c, c - 1.4, c + 1.4, INSTRUMENT) for c in CENTERS)
    return pattern, metadata, windows


def scherrer(pattern, metadata, instrument=INSTRUMENT):
    # Intentionally attribute the synthetic peak's strain width to finite size
    # to exercise disagreement between the conditional physical estimates.
    return analyze_window(pattern, 28.6, 31.4, metadata["wavelength_nm"], profile="Lorentzian",
                          instrument_deg=instrument, size_dominated=True,
                          isolated_confirmed=True, instrument_calibrated=True)


def compare(measurement, windows=None, reference="Known synthetic widths", instrument=INSTRUMENT):
    pattern, metadata, defaults = measurement
    return compare_methods(pattern, metadata, lambda: scherrer(pattern, metadata, instrument),
                           defaults if windows is None else windows, True, reference)


def test_both_physics_methods_and_actual_ml_gate(measurement):
    sch, wh, ml = compare(measurement)
    assert sch.status == wh.status == "Estimate available"
    assert wh.size_nm == pytest.approx(SIZE, rel=.002)
    assert wh.diagnostics["regression"]["microstrain"] == pytest.approx(STRAIN, rel=.002)
    assert len(wh.peak_fits) == 3
    assert sch.size_nm < wh.size_nm
    assert ml.size_nm is None and ml.status == "Unavailable"
    assert any(check["name"] == "wavelength" and check["status"] == "fail"
               for check in ml.diagnostics["compatibility_checks"])
    pair, = pairwise_differences([sch, wh, ml])
    assert pair["Mean denominator (nm)"] == pytest.approx((sch.size_nm + wh.size_nm) / 2)
    assert pair["Relative difference (%)"] == pytest.approx(200 * (wh.size_nm - sch.size_nm) / (wh.size_nm + sch.size_nm))
    assert pair["Relative difference (%)"] > comparison.DISAGREEMENT_THRESHOLD


def test_all_three_available_via_inference_contract(measurement, monkeypatch):
    pattern, metadata, _ = measurement

    def verified_test_double(received_pattern, received_metadata):
        assert received_pattern is pattern
        assert received_metadata is metadata
        return PredictionResult(predicted_crystallite_size=54., units="nm", eligible_for_prediction=True,
                                input_compatibility_status="Supported under stated assumptions",
                                applicable_model_limitations=[])

    monkeypatch.setattr(comparison, "predict_crystallite_size", verified_test_double)
    results = compare(measurement)
    assert [r.status for r in results] == ["Estimate available"] * 3
    assert all(r.units == "nm" for r in results)
    assert results[-1].size_nm == 54.
    assert len(pairwise_differences(results)) == 3


def test_only_scherrer_and_missing_reference(measurement):
    results = compare(measurement, windows=measurement[2][:2])
    assert [r.status for r in results] == ["Estimate available", "Unavailable", "Unavailable"]
    assert "at least three" in results[1].warnings[-1]
    assert pairwise_differences(results) == []
    result = compare(measurement, reference="")[1]
    assert result.size_nm is None
    assert "calibration reference" in result.warnings[-1]


def test_invalid_corrections_and_backend_failure_are_isolated(measurement, monkeypatch):
    invalid = (*measurement[2][:2], Reflection(85., 83.6, 86.4, 2.))
    sch, wh, ml = compare(measurement, windows=invalid)
    assert sch.size_nm is not None and wh.size_nm is None and ml.size_nm is None
    assert wh.status == "Failed"
    assert any("must exceed instrumental FWHM" in warning for warning in wh.warnings)
    assert len(wh.peak_fits) == 3

    def failed_ml(*args):
        raise RuntimeError("Unavailable runtime")

    monkeypatch.setattr(comparison, "predict_crystallite_size", failed_ml)
    sch, wh, ml = compare(measurement, instrument=2.)
    assert sch.status == ml.status == "Failed"
    assert wh.size_nm == pytest.approx(SIZE, rel=.002)


def test_automatic_outputs_preserve_calibration_and_regression(measurement):
    pattern, metadata, _ = measurement
    instrument = {"mode": "table", "profile": "Lorentzian", "calibrated": True,
                  "reference": "Known synthetic widths", "angles_deg": [26., 89.],
                  "widths_deg": [INSTRUMENT, INSTRUMENT]}
    batch = analyze_peaks(pattern, CENTERS, WAVELENGTH, profile="Lorentzian",
                          instrument=instrument, same_phase_confirmed=True,
                          isolated_confirmed=True, window_half_width=1.4)
    sch, wh, ml = compare_methods(pattern, metadata, None, batch=batch)
    assert sch.size_nm == batch["summary"]["median_nm"]
    assert len(sch.peak_fits) == 3
    assert wh.size_nm == pytest.approx(SIZE, rel=.002)
    assert wh.diagnostics["regression"] is batch["wh"]["result"]
    assert ml.size_nm is None


def test_comparison_identifies_its_source_before_conditions_are_confirmed():
    app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    compare_tab = app.tabs[2]
    assert any("None loaded" in item.value for item in compare_tab.markdown)
    assert any("Load a pattern" in item.value for item in compare_tab.info)
    assert not compare_tab.button

    load_example(app)
    compare_tab = app.tabs[2]
    assert any("Built-in simulated example" in item.value for item in compare_tab.markdown)
    assert any("Synthetic 40 nm teaching example" in item.value for item in compare_tab.text)
    assert any("Finish confirming" in item.value for item in compare_tab.info)
    assert not compare_tab.button


def test_upload_comparison_table_plots_and_invalidation(monkeypatch):
    upload = BytesIO(upload_bytes())
    upload.name = "synthetic_Cu_comparison.csv"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45).run()
    app.toggle(key="show_research_tools").set_value(True).run()

    def widget(items, prefix):
        return next(item for item in items if item.label.startswith(prefix))

    widget(app.button, "Analyze").click().run()
    compare_tab = app.tabs[2]
    assert any("Uploaded file" in item.value for item in compare_tab.markdown)
    assert [item.value for item in compare_tab.text] == [upload.name]
    guide = " ".join(item.value for item in compare_tab.markdown)
    assert all(method in guide for method in ("**Scherrer**", "**Williamson–Hall**", "**GSAS-II (Rietveld)**"))
    assert "crystal structure (CIF)" in guide and "matching instrument profile" in guide
    assert "Experimental predictions unavailable" in guide and "independent size measurements" in guide
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan")
    app.number_input(key="upload_wavelength").set_value(1.5406)
    app.checkbox(key="upload_wavelength_verified").check()
    app.checkbox(key="instrument_reviewed").check()
    widget(app.selectbox, "Pure peak profile").select("Lorentzian")
    app.text_input(key="measurement_instrument").set_value("Synthetic test instrument")
    widget(app.checkbox, "Assume size").check()
    widget(app.button, "Continue to analysis").click().run()
    assert not app.exception
    app.radio(key="analysis_mode").set_value("Single reflection (detailed)").run()
    candidates = list(app.session_state["workflow_data"]["candidates"])
    widget(app.selectbox, "Reflection to analyze").set_value(int(np.argmin(np.abs(np.asarray(candidates) - CENTERS[0])))).run()
    widget(app.checkbox, "Selected window").check()
    widget(app.multiselect, "Williamson–Hall reflections").set_value(sorted(candidates)).run()
    widget(app.text_input, "Williamson–Hall calibration reference").set_value("Known simulated reference")
    widget(app.checkbox, "I verified one phase").check()
    for field in app.number_input:
        if field.label.startswith("Instrument FWHM at"):
            field.set_value(INSTRUMENT)
    widget(app.button, "Compare available methods").click().run()
    assert not app.exception
    table = next(df.value for df in app.dataframe if "Crystallite Size (nm)" in df.value.columns)
    assert table.Method.tolist() == ["Scherrer", "Williamson–Hall", "GSAS-II (Rietveld)", "LPA-NN"]
    assert table["Crystallite Size (nm)"].notna().tolist() == [True, True, False, False]
    rietveld, = table.loc[table.Method == "GSAS-II (Rietveld)"].itertuples(index=False)
    assert rietveld.Status == "Unavailable"
    assert "verified refinement setup" in rietveld.Limitations
    assert table.loc[table.Method == "LPA-NN", "Status"].item() == "Unavailable"
    assert any("Large disagreement" in warning.value for warning in app.warning)
    assert any("effective microstrain" in m.value for m in app.markdown)
    assert len(app.tabs[2].get("image")) >= 6  # Bars, regression, two fit/residual pairs.
    widget(app.number_input, "Instrument FWHM at").set_value(.08).run()
    assert "comparison_result" not in app.session_state
    assert any("Comparison cleared" in info.value for info in app.info)
