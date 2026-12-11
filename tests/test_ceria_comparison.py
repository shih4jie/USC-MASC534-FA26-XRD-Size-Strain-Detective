from io import BytesIO
import os
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.workflow_helpers import assert_method_results, assert_no_method_results, button, load_trial
from ui.analyze import CERIA_TRIAL
from ui import ceria as ceria_ui
from ui.pattern_chart import pattern_figure
from xrd import ceria
from xrd.io import read_pattern


ROOT = Path(__file__).resolve().parents[1]


def test_ceria_calibration_evidence_and_symmetric_difference():
    evidence = ceria.load_evidence()
    assert (ceria.ASSETS / "bm16.instprm").read_text().count("Diff-type:Debye-Scherrer") == 1
    assert evidence["calibration"]["points"] == 53252
    assert evidence["gsas"]["points"] == 5326
    assert {row["reflection"] for row in evidence["physics"]["reflections"]} == {"111", "200", "220", "311"}
    physics, gsas = evidence["physics"]["size_nm"], evidence["gsas"]["size_nm"]
    assert physics == pytest.approx(30.25, abs=.02)
    assert gsas == pytest.approx(24.63, abs=.02)
    difference, percent = ceria.comparison_difference(physics, gsas)
    assert difference == pytest.approx(physics - gsas)
    assert percent == pytest.approx(20.48, abs=.1)
    assert (difference, percent) == ceria.comparison_difference(gsas, physics)
    with pytest.raises(ValueError, match="positive, finite"):
        ceria.comparison_difference(physics, float("nan"))
    assert not ceria.is_sample(b"massonbr.xy")


@pytest.fixture
def measured_ceria():
    source = Path(os.environ.get("XRD_CERIA_DATA_DIR", ROOT / "tmp" / "ceria_sources"))
    if not (source / ceria.SAMPLE_NAME).is_file():
        pytest.skip("Download the two original IUCr round-robin patterns and set XRD_CERIA_DATA_DIR.")
    return (source / ceria.SAMPLE_NAME).read_bytes()


def test_ceria_preview_uses_measured_scan_and_actual_fitted_centers(measured_ceria):
    pattern = read_pattern(measured_ceria, "degrees", (0, 1))
    physics = ceria.physics_comparison(measured_ceria, ceria.load_evidence()["local_reference_fits"])
    reflections = physics["reflections"]
    axes = pattern_figure(pattern, [row["observed"]["center_deg"] for row in reflections],
                          [f"({row['reflection']})" for row in reflections]).axes[0]
    raw, *markers = axes.lines
    np.testing.assert_array_equal(raw.get_xdata(), pattern.two_theta_deg)
    np.testing.assert_array_equal(raw.get_ydata(), pattern.intensity)
    assert [list(line.get_xdata()) for line in markers] == [
        [reflection["observed"]["center_deg"]] * 2 for reflection in physics["reflections"]
    ]
    assert [label.get_text() for label in axes.texts] == ["(111)", "(200)", "(220)", "(311)"]


def test_measured_ceria_through_app_requires_conditions_and_clears_results(monkeypatch, measured_ceria):
    monkeypatch.delenv("XRD_GSAS_PYTHON", raising=False)
    upload = BytesIO(measured_ceria)
    upload.name = "renamed_measured_scan.xy"  # File names never determine eligibility.
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    button(app, "Analyze").click().run()
    assert not app.exception
    assert app.selectbox(key="bm16_geometry").value == "Unknown / not declared"
    button(app, "Continue to analysis").click().run()
    assert "powder capillary" in app.error[0].value

    app.selectbox(key="bm16_geometry").select(ceria.GEOMETRY)
    app.checkbox(key="bm16_verified").check()
    app.checkbox(key="bm16_calibration").check()
    app.number_input(key="bm16_wavelength").set_value(1.5406)
    button(app, "Continue to analysis").click().run()
    assert "0.39982 Å" in app.error[0].value
    assert not app.metric

    app.number_input(key="bm16_wavelength").set_value(ceria.WAVELENGTH_ANGSTROM)
    button(app, "Continue to analysis").click().run()
    button(app, "Compare Physics and GSAS-II").click().run()
    assert not app.exception
    assert {m.label: m.value for m in app.metric} == {
        "Physics · Scherrer": "30.25 nm", "GSAS-II · Rietveld": "24.63 nm",
    }
    methods = assert_method_results(app, {"Scherrer": "30.25 nm", "GSAS-II (Rietveld)": "24.63 nm"})
    assert any("K = 0.777 · **23.50 nm**" in item.value and "K = 0.900 · **27.23 nm**" in item.value
               for item in methods["Scherrer"].markdown)
    assert any("5.62 nm" in m.value and "20.48%" in m.value for m in app.markdown)
    assert any("Recorded GSAS-II refinement" in c.value for c in app.caption)
    assert any("fixed microstrain at zero as a fitting assumption" in w.value for w in app.warning)
    assert not any("Fit diagnostics and reproducibility" == e.label for e in app.expander)
    app.toggle(key="show_research_tools").set_value(True).run()
    assert not app.exception
    assert any("matched Physics and GSAS-II comparison" in i.value for i in app.tabs[2].info)
    button(app, "Back to conditions").click().run()
    assert not app.metric
    assert_no_method_results(app)
    assert "ceria_result" not in app.session_state
    assert app.selectbox(key="bm16_geometry").value == ceria.GEOMETRY
    assert app.checkbox(key="bm16_verified").value
    button(app, "Back to data").click().run()
    button(app, "Analyze").click().run()
    assert app.checkbox(key="bm16_calibration").value


def test_same_named_but_changed_input_never_receives_saved_result(monkeypatch):
    upload = BytesIO((ROOT / "examples" / "synthetic_40nm_gaussian.csv").read_bytes())
    upload.name = ceria.SAMPLE_NAME
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    button(app, "Analyze").click().run()
    assert not app.exception
    assert "ceria_content" not in app.session_state["workflow_data"]
    assert app.selectbox(key="upload_geometry").value == "Unknown / not declared"
    assert not app.metric


def test_ceria_retains_scherrer_when_live_gsas_refinement_fails(monkeypatch, measured_ceria):
    upload = BytesIO(measured_ceria)
    upload.name = ceria.SAMPLE_NAME
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)

    def fail_refinement(*args, **kwargs):
        raise RuntimeError("The live refinement could not be verified.")

    monkeypatch.setattr(ceria_ui, "_refine", fail_refinement)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    button(app, "Analyze").click().run()
    app.selectbox(key="bm16_geometry").select(ceria.GEOMETRY)
    app.checkbox(key="bm16_verified").check()
    app.checkbox(key="bm16_calibration").check()
    app.number_input(key="bm16_wavelength").set_value(ceria.WAVELENGTH_ANGSTROM)
    button(app, "Continue to analysis").click().run()
    button(app, "Compare Physics and GSAS-II").click().run()

    assert not app.exception
    assert [metric.value for metric in app.metric] == ["30.25 nm"]
    cards = assert_method_results(app, {"Scherrer": "30.25 nm"})
    rietveld_captions = " ".join(item.value for item in cards["GSAS-II (Rietveld)"].caption)
    assert "solver could not complete a verified refinement" in rietveld_captions
    assert "retry the refinement" in rietveld_captions
    assert not any("Absolute difference" in item.value for item in app.markdown)


def test_selecting_ceria_prefills_record_and_runs_after_confirmation(monkeypatch, measured_ceria, tmp_path):
    monkeypatch.delenv("XRD_GSAS_PYTHON", raising=False)
    monkeypatch.setenv("XRD_CERIA_DATA_DIR", str(tmp_path))
    (tmp_path / ceria.SAMPLE_NAME).write_bytes(measured_ceria)

    def offline(*args, **kwargs):
        raise OSError("The publisher is unavailable.")

    monkeypatch.setattr(ceria_ui, "urlopen", offline)
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    load_trial(app, CERIA_TRIAL)
    assert any(item.proto.label == "Download original measured ceria (.xy)" for item in app.get("download_button"))
    assert any("0.39982 Å" in m.value and ceria.GEOMETRY in m.value for m in app.markdown)
    assert button(app, "Confirm and analyze").disabled
    app.checkbox[0].check().run()
    button(app, "Confirm and analyze").click().run()
    assert not app.exception
    assert [m.value for m in app.metric] == ["30.25 nm", "24.63 nm"]
    assert any(m.value == "**Four corrected peaks**" for m in app.markdown)
    assert any(m.value == "**Full-pattern fit**" for m in app.markdown)
    assert any("median of the four Scherrer size estimates" in c.value for c in app.caption)
    methods = assert_method_results(app, {"Scherrer": "30.25 nm", "GSAS-II (Rietveld)": "24.63 nm"})
    assert any("Voigt" in item.value for item in methods["Williamson–Hall"].caption)
    assert any("6.7–28.0° 2θ" in c.value for c in app.caption)
    assert any(r"D=\frac{K\lambda}" in formula.value for formula in app.latex)
    images = app.get("image")
    assert len(images) == 1
    assert "(111), (200), (220), (311)" in images[0].proto.imgs[0].alt
    assert any("Orange lines mark peaks used for the Scherrer size" in c.value for c in app.caption)
    assert any("Recorded GSAS-II refinement for this trial pattern" in c.value for c in app.caption)
    explanation = next(panel for panel in app.expander if panel.label == "How this result was calculated")
    paragraphs = [item.value for item in explanation.get("markdown")]
    assert any("Voigt correction" in paragraph for paragraph in paragraphs)
    assert any("Reflection (111)" in paragraph and "Corrected FWHM" in paragraph for paragraph in paragraphs)
    assert any("at or below its matched reference" in paragraph for paragraph in paragraphs)
    assert not any(b.label == "Compare Physics and GSAS-II" for b in app.button)
    button(app, "Back to conditions").click().run()
    assert not app.metric
    assert not app.get("image")
    assert not button(app, "Confirm and analyze").disabled


def test_ceria_archive_mismatch_offers_manual_upload(monkeypatch, tmp_path):
    monkeypatch.setenv("XRD_CERIA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ceria_ui, "urlopen", lambda *args, **kwargs: BytesIO(b"changed response"))
    app = load_trial(AppTest.from_file(str(ROOT / "app.py")).run(), CERIA_TRIAL)
    assert any("could not be verified" in e.value and "Upload your own pattern" in e.value
               for e in app.error)
    assert "workflow_data" not in app.session_state
    source_link = f"[download the original XY]({ceria.SOURCE + ceria.SAMPLE_NAME})"
    assert any(source_link in item.value for item in app.error)


def test_ceria_replaces_invalid_cache_with_verified_bytes(monkeypatch, measured_ceria, tmp_path):
    monkeypatch.setenv("XRD_CERIA_DATA_DIR", str(tmp_path))
    path = tmp_path / ceria.SAMPLE_NAME
    path.write_bytes(b"invalid cached file")
    def fetch(url, *, timeout, context):
        assert url == ceria.SOURCE + ceria.SAMPLE_NAME
        assert timeout == 8 and context.check_hostname
        assert context.cert_store_stats()["x509_ca"] > 0
        return BytesIO(measured_ceria)

    monkeypatch.setattr(ceria_ui, "urlopen", fetch)

    assert ceria_ui.load_ceria_example() == measured_ceria
    assert path.read_bytes() == measured_ceria
