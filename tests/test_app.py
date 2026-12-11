from pathlib import Path
from streamlit.testing.v1 import AppTest
from tests.workflow_helpers import assert_method_results, button, load_example, confirm_example


def test_streamlit_demo_and_simulator():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=40).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    assert not app.exception
    assert len(app.tabs)==4
    load_example(app)
    confirm_example(app)
    ml_button=next(b for b in app.button if b.label=="Predict with original LPA-NN")
    assert ml_button.disabled
    button(app,"Analyze").click().run()
    assert not app.exception
    assert any("40." in m.value for m in app.metric)
    assert_method_results(app, {"Scherrer": "40.05 nm"})
    assert any("Preliminary estimate" in s.value for s in app.subheader)


def test_validation_shows_simulation_accuracy_and_keeps_upload_prediction_disabled():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    assert app.selectbox(key="validation_dataset").value == "Simulated · SVQART zirconia"
    assert not app.exception
    validation = app.tabs[3]
    summary = next(element.value for element in validation.markdown if "held-out patterns" in element.value)
    assert "7,997" in summary and "Simulated monoclinic zirconia" in summary
    assert any("MAE 1.284 nm" in element.value and "RMSE 1.977 nm" in element.value
               for element in validation.markdown)
    assert any("average size error" in caption.value and "large errors" in caption.value
               and "same test set" in caption.value for caption in validation.caption)
    assert any("Simulation results only" in element.value and "independent coherent-domain size" in element.value
               for element in validation.info)
    details = next(item for item in validation.expander if item.label == "Plots, training and error details")
    assert not details.proto.expanded
    assert any("2.965%" in element.value for element in details.markdown)
    assert any("Residual sample standard deviation 1.905 nm" in element.value for element in details.markdown)
    assert any("measurement repeatability, and uncertainty for a single prediction" in element.value
               for element in details.caption)
    assert validation.dataframe[0].value["Test patterns"].sum() == 7997
    downloads = {element.proto.label for element in validation.get("download_button")}
    assert downloads == {"Download official test predictions"}

    app.selectbox(key="validation_dataset").select("Simulated · GSAS-II zirconia").run()
    assert not app.exception
    validation = app.tabs[3]
    summary = next(element.value for element in validation.markdown if "held-out patterns" in element.value)
    assert "240" in summary and "Simulated monoclinic zirconia" in summary
    assert any("MAE 1.51 nm" in element.value and "RMSE 2.31 nm" in element.value
               for element in validation.markdown)
    assert any("2.30%" in element.value for element in validation.markdown)
    assert any("Experimental accuracy" in element.value for element in validation.info)
    assert validation.dataframe[0].value["Test patterns"].sum() == 240
    downloads = {element.proto.label for element in validation.get("download_button")}
    assert downloads == {"Download ZrO₂ test predictions", "Download ZrO₂ sensitivity trials"}
    sensitivity = validation.dataframe[1].value
    assert len(sensitivity) == 5 and (sensitivity["accepted"] == 240).all()
    load_example(app)
    confirm_example(app)
    assert button(app, "Predict with original LPA-NN").disabled


def test_default_workspace_focuses_on_upload_and_physics(monkeypatch, tmp_path):
    monkeypatch.setenv("XRD_CERIA_DATA_DIR", str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40).run()
    assert not app.exception
    assert app.title[0].value == "XRD Crystallite Size Analyzer"
    assert [tab.label for tab in app.tabs] == ["Analyze My XRD"]
    assert app.tabs[0].get("file_uploader")
    assert not app.tabs[0].get("download_button")
    load_example(app)
    assert len(app.tabs[0].get("download_button")) == 6
    confirm_example(app)
    button(app, "Analyze").click().run()
    assert not app.exception
    methods = assert_method_results(app, {"Scherrer": "40.05 nm"})
    assert any("one reflection" in item.value for item in methods["Williamson–Hall"].caption)
    assert any("Synthetic Lorentzian six peaks · 80 nm" in item.value
               for item in methods["Williamson–Hall"].caption if item.value.startswith("Next · "))
    gsas_captions = " ".join(item.value for item in methods["GSAS-II (Rietveld)"].caption)
    assert "without a verified crystal structure" in gsas_captions and "BM16 ceria" in gsas_captions
    assert not any(item.label == "Predict with original LPA-NN" for item in app.button)
