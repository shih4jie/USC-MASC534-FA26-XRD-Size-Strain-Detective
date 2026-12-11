from io import BytesIO
from pathlib import Path
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from ui.measurement import measurement_metadata, require_physics_metadata, UNKNOWN_GEOMETRY
from tests.workflow_helpers import assert_method_results, assert_no_method_results, button, checkbox, detailed_mode

ROOT=Path(__file__).resolve().parents[1]


def test_cu_source_never_supplies_material_or_geometry():
    metadata=measurement_metadata(material="",wavelength_value=1.54,wavelength_unit="angstrom",
                                  geometry=UNKNOWN_GEOMETRY,wavelength_verified=True)
    assert metadata["wavelength_nm"]==pytest.approx(.154)
    assert metadata["material"] is None
    assert metadata["geometry"]==UNKNOWN_GEOMETRY
    with pytest.raises(ValueError,match="geometry"):
        require_physics_metadata(metadata)


def test_unverified_wavelength_is_not_a_measurement():
    metadata=measurement_metadata(material="Unspecified sample",wavelength_value=1.54,
                                  wavelength_unit="angstrom",geometry="Powder θ–2θ scan",
                                  wavelength_verified=False)
    assert metadata["wavelength_nm"] is None
    with pytest.raises(ValueError,match="Verify"):
        require_physics_metadata(metadata)


def test_upload_defaults_leave_unknowns_for_the_user(monkeypatch):
    upload=BytesIO((ROOT/"examples/synthetic_40nm_gaussian.csv").read_bytes())
    upload.name="synthetic_40nm_gaussian.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:upload)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=40).run()
    assert app.selectbox(key="workflow_source").value == "Upload your own pattern"
    button(app,"Analyze").click().run()
    assert not app.exception
    assert any("Required to continue" in item.value for item in app.markdown)
    assert any("phase names can stay blank" in item.value for item in app.caption)
    optional = next(e for e in app.expander if e.label.startswith("Optional · Sample details"))
    assert not optional.proto.expanded
    assert all(optional.text_input(key=key).value == "" for key in (
        "sample_material", "measurement_instrument", "measurement_phases",
    ))
    assert app.number_input(key="upload_wavelength").value==pytest.approx(1.5406)
    assert app.selectbox(key="upload_wavelength_unit").value=="angstrom"
    assert app.selectbox(key="upload_geometry").value==UNKNOWN_GEOMETRY
    assert not app.checkbox(key="upload_wavelength_verified").value


def test_actual_csv_analysis_requires_explicit_geometry(monkeypatch):
    # Substitute only the file-picker boundary. The app runs its actual parser,
    # metadata checks, fitter, instrument correction, Scherrer and ML gate.
    upload=BytesIO((ROOT/"examples/synthetic_40nm_gaussian.csv").read_bytes())
    upload.name="synthetic_40nm_gaussian.csv"
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:upload)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=40).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    assert app.selectbox(key="workflow_source").value == "Upload your own pattern"
    button(app,"Analyze").click().run()
    app.text_input(key="sample_material").set_value("Synthetic known-width fixture; not a real material")
    # The fixture explicitly records 1.5406 angstrom. This is not an inference
    # about the user's approximately 1.54 angstrom experimental measurement.
    app.number_input(key="upload_wavelength").set_value(1.5406)
    app.checkbox(key="upload_wavelength_verified").check()
    app.checkbox(key="instrument_reviewed").check()
    for box in app.checkbox:
        if box.label.startswith(("Selected window", "Assume size")):
            box.check()
    next(s for s in app.selectbox if s.label=="Instrument broadening information").select("Declared simplified constant width")
    app.run()
    assert any("An assumed instrument width gives a preliminary size estimate" in item.value for item in app.caption)
    button(app,"Continue to analysis").click().run()
    assert not app.exception
    assert any("geometry" in error.value for error in app.error)
    assert not app.metric
    assert_no_method_results(app)
    # A known teaching-example geometry is deliberately declared by the test.
    app.selectbox(key="upload_geometry").select("Powder θ–2θ scan").run()
    button(app,"Continue to analysis").click().run()
    selection = app.multiselect[0]
    assert len(selection.options) == 3
    assert selection.value == pytest.approx([39.9925], abs=.0001)
    checkbox(app, "I checked that each selected peak").check()
    button(app, "Analyze").click().run()
    auto_result = app.session_state["multi_result"]["result"]
    assert auto_result["summary"]["count"] == 1
    assert auto_result["summary"]["median_nm"] == pytest.approx(40.05, abs=.02)
    assert app.tabs[0].metric[0].label == "Coherent-domain size"
    methods = assert_method_results(app, {"Scherrer": "40.05 nm"})
    wh_captions = " ".join(item.value for item in methods["Williamson–Hall"].caption)
    assert "Only 1 reflection" in wh_captions and "same phase" in wh_captions
    assert any("crystal structure" in item.value or "phase CIF" in item.value
               for item in methods["GSAS-II (Rietveld)"].caption)
    detailed_mode(app)
    checkbox(app,"Selected window").check().run()
    button(app,"Analyze").click().run()
    assert not app.exception
    assert float(app.metric[0].value.split()[0])==pytest.approx(40,rel=.01)
    assert_method_results(app, {"Scherrer": app.metric[0].value})
    assert any(s.value=="Preliminary estimate" for s in app.subheader)
    assert next(b for b in app.button if b.label=="Predict with original LPA-NN").disabled
    checks=next(df.value for df in app.dataframe if {"name","status","detail"}.issubset(df.value.columns))
    assert checks.loc[checks.name=="wavelength","status"].item()=="fail"
    assert checks.loc[checks.name=="phase_context","status"].item()=="unverified"

    button(app, "Back to conditions").click().run()
    checkbox(app, "Assume size").uncheck()
    button(app, "Continue to analysis").click().run()
    detailed_mode(app)
    checkbox(app, "Selected window").check().run()
    button(app, "Analyze").click().run()
    assert not app.exception and not app.metric
    methods = assert_method_results(app, {})
    assert any("Observed peak width" in item.value for item in app.tabs[0].markdown)
    assert any("size" in item.value.lower() for item in methods["Scherrer"].caption)
