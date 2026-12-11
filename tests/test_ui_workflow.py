from io import BytesIO
from pathlib import Path
import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from tests.workflow_helpers import (
    assert_method_results, assert_no_method_results, button, checkbox, confirm_example,
    detailed_mode, load_example, load_trial,
)

ROOT=Path(__file__).resolve().parents[1]


def app():
    return AppTest.from_file(str(ROOT/"app.py"),default_timeout=40).run()


def test_initial_form_has_at_most_eight_controls_and_one_primary(monkeypatch):
    a=app()
    kinds=["button","file_uploader","selectbox","checkbox","number_input","text_input","text_area","radio","slider"]
    main=a.tabs[0]
    count=sum(len(main.get(kind)) for kind in kinds)
    assert count<=8
    assert sum(b.proto.type=="primary" for b in main.get("button"))==1
    assert [b.label for b in main.button] == ["Analyze"]
    assert not a.metric and not a.exception
    assert_no_method_results(a)
    source = a.selectbox(key="workflow_source")
    assert source.label == "Data source"
    assert source.options[0] == "Upload your own pattern"
    assert "Synthetic Gaussian single peak · 40 nm" in source.options
    nodes = list(main)
    assert nodes.index(source) < nodes.index(main.button[0])
    assert nodes.index(main.get("file_uploader")[0]) < nodes.index(main.button[0])
    assert not any("One grain can contain several coherent domains" in item.value for item in main.caption)
    assert not main.expander
    upload = BytesIO((ROOT / "examples/synthetic_40nm_gaussian.csv").read_bytes())
    upload.name = "test_scan.csv"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    a.run()
    loaded_count = sum(len(a.tabs[0].get(kind)) for kind in kinds)
    checkbox(a,"Choose columns explicitly").check().run()
    expanded_count=sum(len(a.tabs[0].get(kind)) for kind in kinds)
    assert expanded_count == loaded_count + 2 and expanded_count <= 8 and not a.exception


def test_example_loads_only_after_analyze_and_reports_its_limits():
    a = app()
    a.selectbox(key="workflow_source").select("Synthetic Gaussian single peak · 40 nm").run()
    assert a.session_state["workflow_stage"] == 1
    assert "workflow_data" not in a.session_state
    assert [item.label for item in a.tabs[0].button] == ["Analyze"]
    assert not a.tabs[0].get("file_uploader")
    assert_no_method_results(a)
    button(a, "Analyze").click().run()
    assert a.session_state["workflow_stage"] == 2
    assert not a.checkbox(key="demo_wavelength_verified").value
    assert "Synthetic 40 nm" in a.session_state["workflow_data"]["name"]
    button(a, "Confirm and analyze sample").click().run()
    assert not a.exception and not a.error
    assert a.metric[0].value == "40.05 nm"
    methods = assert_method_results(a, {"Scherrer": "40.05 nm"})
    assert any("K = 0.777 · **34.58 nm**" in item.value and "K = 0.900 · **40.05 nm**" in item.value
               for item in methods["Scherrer"].markdown)
    assert any(item.value == "Preliminary estimate" for item in a.subheader)
    assert any("instrument width is an assumed constant" in item.value for item in a.warning)
    assert any(item.value == "**Peak width to size**" for item in a.markdown)
    assert any("Observed" in item.value and "Instrument 0.10000°" in item.value
               and "Corrected" in item.value for item in a.caption)
    assert any(r"=40.05\ \mathrm{nm}" in item.value for item in a.latex)
    explanation = next(panel for panel in a.expander if panel.label == "How this result was calculated")
    paragraphs = [item.value for item in explanation.get("markdown")]
    assert any("Bragg’s law" in paragraph for paragraph in paragraphs)
    assert any(r"\sqrt" in formula.value for formula in explanation.get("latex"))
    assert any("Instrument FWHM = 0.10000°" in paragraph and "Scherrer size = 40.05 nm" in paragraph
               for paragraph in paragraphs)
    assert any("at or below the instrument width" in paragraph for paragraph in paragraphs)


def test_missing_file_has_reason_and_next_action():
    a=app()
    button(a,"Analyze").click().run()
    assert not a.exception
    assert any("No file selected" in e.value and "Next:" in e.value for e in a.error)


def test_malformed_file_has_actionable_recovery(monkeypatch):
    upload=BytesIO(b"angle,intensity\n40,\n41,10\n")
    upload.name="bad.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:upload)
    a=app()
    button(a,"Analyze").click().run()
    assert not a.exception and not a.metric
    assert any("could not be read" in e.value and "Next:" in e.value for e in a.error)


def test_upload_reads_declared_radian_angles_and_selected_columns(monkeypatch):
    angles = np.linspace(38, 42, 81)
    intensities = 10 + 100 * np.exp(-((angles - 40) / .2) ** 2)
    rows = [f"{i},{np.deg2rad(angle)},{intensity}" for i, (angle, intensity) in enumerate(zip(angles, intensities))]
    upload = BytesIO("\n".join(rows).encode())
    upload.name = "three_columns_in_radians.csv"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    a = app()
    next(field for field in a.selectbox if field.label == "Angle unit in your file (2θ)").select("radians")
    checkbox(a, "Choose columns explicitly").check().run()
    next(field for field in a.number_input if field.label.startswith("Intensity column")).set_value(2)
    next(field for field in a.number_input if field.label.startswith("Angle column")).set_value(1)
    button(a, "Analyze").click().run()
    assert not a.exception and not a.error
    pattern = a.session_state["workflow_data"]["pattern"]
    np.testing.assert_allclose(pattern.two_theta_deg, angles)
    np.testing.assert_allclose(pattern.intensity, intensities)


def test_unconfirmed_wavelength_has_actionable_message():
    a=load_example(app())
    button(a,"Continue to analysis").click().run()
    assert not a.exception
    assert any("Confirm the wavelength" in e.value and "Next:" in e.value for e in a.error)


def test_instrument_correction_failure_is_explained():
    a=load_example(app())
    a.checkbox(key="demo_wavelength_verified").check()
    checkbox(a,"Assume size").check()
    a.checkbox(key="instrument_reviewed").check()
    next(s for s in a.selectbox if s.label=="Instrument broadening information").select("Declared simplified constant width")
    a.run()
    next(n for n in a.number_input if n.label.startswith("Instrument FWHM")).set_value(1.)
    button(a,"Continue to analysis").click().run()
    checkbox(a,"Selected window").check()
    button(a,"Analyze").click().run()
    assert not a.exception and not a.metric
    assert any("Instrument correction is not valid" in e.value and "Next:" in e.value for e in a.error)
    cards = assert_method_results(a, {})
    assert any("instrument reference width" in item.value for item in cards["Scherrer"].caption)


def test_bad_peak_fit_has_next_steps(monkeypatch):
    from physics.simulation import peak_profile
    x=np.linspace(38,42,2001)
    y=20+peak_profile(x,39.7,.25,1000)+peak_profile(x,40.3,.25,800)
    stream=BytesIO(("2theta,intensity\n"+"\n".join(f"{a},{b}" for a,b in zip(x,y))).encode())
    stream.name="overlap.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:stream)
    a=app();button(a,"Analyze").click().run()
    a.checkbox(key="upload_wavelength_verified").check()
    a.selectbox(key="upload_geometry").select("Powder θ–2θ scan")
    a.checkbox(key="instrument_reviewed").check()
    checkbox(a,"Assume size").check()
    button(a,"Continue to analysis").click().run()
    detailed_mode(a)
    checkbox(a,"Selected window").check().run()
    button(a,"Analyze").click().run()
    assert not a.exception and not a.metric
    assert any("peak does not support" in e.value and "Next:" in e.value for e in a.error)
    assert any("No peaks contributed to a size estimate" in node.proto.imgs[0].alt for node in a.get("image"))
    cards = assert_method_results(a, {})
    assert any("peak" in caption.value.lower() for caption in cards["Scherrer"].caption)


def test_results_invalidated_when_editing_conditions_or_changing_data():
    a=confirm_example(load_example(app()))
    button(a,"Analyze").click().run()
    assert a.metric and not a.exception
    cards = assert_method_results(a, {"Scherrer": "40.05 nm"})
    assert any("Gaussian FWHM" in item.value for item in cards["Scherrer"].caption)
    assert any("assumed constant" in w.value for w in a.warning)
    button(a,"Back to conditions").click().run()
    assert not a.metric and "workflow_result" not in a.session_state
    assert_no_method_results(a)
    a.number_input(key="demo_wavelength").set_value(.15).run()
    button(a,"Continue to analysis").click().run()
    button(a,"Analyze").click().run()
    # Isolation assumption survives adjustment; new size reflects new wavelength.
    assert a.metric and "workflow_result" in a.session_state
    assert float(a.metric[0].value.split()[0])<40
    button(a,"Change data").click().run()
    assert not a.metric and "workflow_data" not in a.session_state
    assert_no_method_results(a)
    assert a.selectbox(key="workflow_source").value == "Upload your own pattern"
    assert any(widget.label == "Angle unit in your file (2θ)" and widget.value == "degrees"
               for widget in a.selectbox)


def test_result_is_labeled_and_ml_gate_is_secondary():
    a=app()
    a.toggle(key="show_research_tools").set_value(True).run()
    confirm_example(load_example(a))
    button(a,"Analyze").click().run()
    assert not a.exception
    assert "nm" in a.metric[0].value
    assert a.metric[0].label == "Coherent-domain size"
    assert any(s.value=="Preliminary estimate" for s in a.subheader)
    assert button(a,"Predict with original LPA-NN").disabled
    assert button(a,"Predict with original LPA-NN").proto.type!="primary"
    assert any("One grain can contain several coherent domains" in m.value for m in a.caption)
    assert a.session_state["workflow_result"]["status_requested_ms"]<1000


def test_each_stage_has_only_one_primary_action():
    a=app()
    def primary_count():
        return sum(b.proto.type=="primary" for b in a.tabs[0].get("button"))
    assert primary_count()==1
    load_example(a)
    assert primary_count()==1
    confirm_example(a)
    assert primary_count()==1
    button(a,"Analyze").click().run()
    assert primary_count()==1 and not a.exception


def test_example_conditions_never_transfer_to_new_upload(monkeypatch):
    upload=BytesIO((ROOT/"examples/synthetic_40nm_gaussian.csv").read_bytes())
    upload.name="new_user_measurement.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:upload)
    a=confirm_example(load_example(app()))
    button(a,"Analyze").click().run()
    assert a.metric
    button(a,"Change data").click().run()
    button(a,"Analyze").click().run()
    assert not a.exception and not a.metric
    assert a.number_input(key="upload_wavelength").value==pytest.approx(1.5406)
    assert a.selectbox(key="upload_wavelength_unit").value=="angstrom"
    assert a.selectbox(key="upload_geometry").value=="Unknown / not declared"
    assert not a.checkbox(key="upload_wavelength_verified").value
    assert not checkbox(a,"Assume size").value
    assert next(s for s in a.selectbox if s.label=="Instrument broadening information").value=="Unknown"


def test_builtin_sample_default_path_and_back_buttons():
    a = load_example(app())
    assert next(s for s in a.selectbox if s.label == "Instrument broadening information").value == "Declared simplified constant width"
    assert a.checkbox(key="instrument_reviewed").value
    assert checkbox(a, "Assume size").value
    a.checkbox(key="demo_wavelength_verified").check().run()
    identity = a.session_state["workflow_data"]["identity"]
    button(a, "Back to data").click().run()
    assert a.session_state["workflow_stage"] == 1
    assert a.selectbox(key="workflow_source").value == "Synthetic Gaussian single peak · 40 nm"
    assert_no_method_results(a)
    button(a, "Analyze").click().run()
    assert a.session_state["workflow_data"]["identity"] == identity
    assert a.checkbox(key="demo_wavelength_verified").value

    button(a, "Continue to analysis").click().run()
    assert a.session_state["workflow_stage"] == 3
    assert checkbox(a, "Selected window").value
    assert a.session_state["workflow_peak"][:2] == pytest.approx((38.8, 41.2))
    button(a, "Analyze").click().run()
    assert not a.exception and not a.error
    assert float(a.metric[0].value.split()[0]) == pytest.approx(40.05, abs=.02)
    assert a.session_state["workflow_result"]["result"]["instrument_corrected"]
    button(a, "Back to conditions").click().run()
    assert a.session_state["workflow_stage"] == 2
    assert a.session_state["workflow_data"]["identity"] == identity
    assert not a.metric and "workflow_result" not in a.session_state
    button(a, "Back to data").click().run()
    a.selectbox(key="workflow_source").select("Synthetic Gaussian six peaks · 80 nm").run()
    assert a.session_state["workflow_stage"] == 1
    assert "workflow_data" not in a.session_state and "workflow_conditions" not in a.session_state
    assert_no_method_results(a)


def test_single_peak_trial_uses_documented_defaults_in_one_click():
    a = load_example(app())
    assert not a.checkbox(key="demo_wavelength_verified").value
    button(a, "Confirm and analyze sample").click().run()
    assert not a.exception and a.session_state["workflow_stage"] == 3
    assert a.metric[0].value == "40.05 nm"
    result = a.session_state["workflow_result"]["result"]
    assert result["instrument_corrected"]
    assert any(f"{result['fit'].center_deg:.4f}°" in node.proto.imgs[0].alt for node in a.get("image"))
    button(a, "Back to conditions").click().run()
    assert not a.metric and not a.get("image")
    assert not button(a, "Confirm and analyze sample").disabled


@pytest.mark.parametrize("profile", ["Gaussian", "Lorentzian"])
def test_selecting_six_peak_example_uses_its_simulated_conditions(profile):
    a = app()
    load_trial(a, f"Synthetic {profile} six peaks · 80 nm")
    assert a.session_state["workflow_conditions"]["instrument"] == pytest.approx(.07)
    a.checkbox(key="demo_wavelength_verified").check()
    button(a, "Continue to analysis").click().run()
    button(a, "Analyze").click().run()
    assert not a.exception
    result = a.session_state["multi_result"]["result"]
    assert result["summary"]["count"] == 6
    centers = ", ".join(f"{row['center_deg']:.4f}°" for row in result["peaks"])
    assert any(centers in node.proto.imgs[0].alt for node in a.get("image"))
    note = ("The simulated size is 80 nm, and 0.04% microstrain broadens the peaks, "
            "so Scherrer’s size-only estimate is lower.")
    if profile == "Gaussian":
        assert result["summary"]["median_nm"] == pytest.approx(80, rel=.002)
        assert not any("The simulated size is" in c.value for c in a.caption)
        cards = assert_method_results(a, {"Scherrer": f"{result['summary']['median_nm']:.2f} nm"})
        assert any("additive Lorentzian widths" in item.value for item in cards["Williamson–Hall"].caption)
    else:
        assert a.metric[0].value == "56.48 nm"
        assert any(m.label == "Coherent-domain size · Williamson–Hall" for m in a.metric)
        assert_method_results(a, {"Scherrer": "56.48 nm", "Williamson–Hall": "80.00 nm"})
        assert any(c.value == note for c in a.caption)
        assert result["wh"]["result"]["size_nm"] == pytest.approx(80, rel=.003)
        assert result["wh"]["result"]["microstrain"] == pytest.approx(.0004, rel=.003)
        a.toggle(key="show_research_tools").set_value(True).run()
        assert any(metric.label == "Microstrain (dimensionless)" for metric in a.metric)


def test_public_downloads_offer_the_guide_and_size_examples(monkeypatch, tmp_path):
    monkeypatch.setenv("XRD_CERIA_DATA_DIR", str(tmp_path))
    a = app()
    assert not a.exception
    synthetic = ["Synthetic Gaussian single peak · 40 nm", "Synthetic Gaussian six peaks · 80 nm",
                 "Synthetic Lorentzian six peaks · 80 nm"]
    assert a.selectbox(key="workflow_source").options == [
        "Upload your own pattern",
        "DEMO file.csv · Built-in 40 nm example",
        "Measured ceria · ESRF BM16 · Physics + GSAS-II",
        "Measured ceria · Compare two Cu instruments", *synthetic]
    guide_label = "Download illustrated guide (EN / 繁體中文)"
    landing_downloads = a.get("download_button")
    assert [item.proto.label for item in landing_downloads] == [guide_label]
    assert landing_downloads[0].proto.url.endswith(".pdf")
    assert not a.get("link_button")
    load_example(a)
    downloads = [item.proto.label for item in a.get("download_button")]
    assert downloads.count(guide_label) == 1
    assert [label for label in downloads if label != guide_label] == [
        label for sample in synthetic for label in (sample, "Conditions (JSON)")
    ]
    assert [item.proto.label for item in a.get("link_button")] == ["Download original measured ceria (.xy)"]


def test_built_in_demo_reaches_results_without_upload(monkeypatch):
    sample = (ROOT / "examples/synthetic_40nm_gaussian.csv").read_bytes()
    downloads = []
    real_download = st.download_button

    def capture_download(label, data, *args, **kwargs):
        if label == "Download DEMO file.csv":
            downloads.append((data, args, kwargs["on_click"]))
        return real_download(label, data, *args, **kwargs)

    monkeypatch.setattr(st, "download_button", capture_download)
    a = app()
    source = "DEMO file.csv · Built-in 40 nm example"
    a.selectbox(key="workflow_source").select(source).run()
    assert downloads == [(sample, ("DEMO file.csv", "text/csv"), "ignore")]
    assert not a.exception and "workflow_data" not in a.session_state
    assert not a.tabs[0].get("file_uploader")

    button(a, "Analyze").click().run()
    assert not a.exception and a.session_state["workflow_stage"] == 2
    loaded = a.session_state["workflow_data"]
    assert loaded["name"] == "DEMO file.csv"
    assert loaded["source_label"] == source
    assert loaded["example"] is None and not loaded["teaching"]
    conditions = a.session_state["workflow_conditions"]
    assert conditions["geometry"] == "Powder θ–2θ scan"
    assert conditions["instrument_mode"] == "Declared simplified constant width"
    assert conditions["instrument"] == pytest.approx(0.1)
    assert not a.checkbox(key="upload_wavelength_verified").value
    assert not a.checkbox(key="instrument_reviewed").value
    button(a, "Back to data").click().run()
    assert a.selectbox(key="workflow_source").value == source
    button(a, "Analyze").click().run()
    a.checkbox(key="upload_wavelength_verified").check()
    a.checkbox(key="instrument_reviewed").check()
    checkbox(a, "Assume size is the main cause").check()
    button(a, "Continue to analysis").click().run()
    assert not a.exception and a.session_state["workflow_stage"] == 3
    assert a.multiselect[0].value[0] == pytest.approx(39.9925, abs=0.0001)
    checkbox(a, "I checked that each selected peak").check()
    button(a, "Analyze").click().run()
    assert not a.exception and not a.error
    assert_method_results(a, {"Scherrer": "40.05 nm"})


def test_open_width_only_trial_returns_to_data_selection():
    a = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40)
    a.session_state["workflow_stage"] = 3
    a.session_state["workflow_source"] = "Measured NIST ZnO · APS 11-BM"
    a.session_state["workflow_data"] = {"example": {"data_kind": "experimental"}}
    a.session_state["workflow_result"] = {"retired": True}
    a.run()
    assert not a.exception
    assert a.selectbox(key="workflow_source").value == "Upload your own pattern"
    assert "workflow_result" not in a.session_state
