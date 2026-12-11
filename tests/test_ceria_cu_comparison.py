"""The public Cu example uses one verified offline result for each instrument."""

from pathlib import Path
import json
import shutil
import sys

import pytest
from streamlit.testing.v1 import AppTest

from tests.workflow_helpers import assert_method_results, assert_no_method_results, button, load_example, load_trial
from ui.ceria_cu import TRIAL_LABEL
from validation.refine_ceria_cu import main as refine_cu
from xrd import ceria_cu


ROOT = Path(__file__).resolve().parents[1]


def test_regenerate_refinements_from_verified_originals(monkeypatch, tmp_path):
    source = ROOT / "tmp" / "ceria_cu_sources"
    if not all((source / name).is_file() for name in ceria_cu.SOURCE_DIGESTS):
        pytest.skip("Download the eight Cu Round Robin scans into tmp/ceria_cu_sources for this reproduction.")
    monkeypatch.setattr(sys, "argv", ["refine_ceria_cu", "--sources", str(source), "--out", str(tmp_path)])
    refine_cu()
    measurements = ceria_cu.load_recorded_comparison(tmp_path).report["datasets"]
    assert [row["size_nm"] for row in measurements] == pytest.approx([27.21174535, 27.81301885], abs=.001)
    assert [row["strain"]["status"] for row in measurements] == ["not resolved", "not resolved"]


def test_record_verifies_original_calibration_pair_and_diagnostics(tmp_path):
    report = ceria_cu.load_recorded_comparison().report
    assert [row["n_reflections"] for row in report["datasets"]] == [16, 16]
    assert all(row["strain"]["status"] == "not resolved" for row in report["datasets"])
    for item in ("refinement.json", *ceria_cu.ARTIFACTS):
        shutil.copyfile(ceria_cu.ASSETS / item, tmp_path / item)

    report["file_sha256"]["lebailsh.xy"] = report["file_sha256"]["lebailbr.xy"]
    (tmp_path / "refinement.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="sample and calibration scans"):
        ceria_cu.load_recorded_comparison(tmp_path)

    report = ceria_cu.load_recorded_comparison().report
    report["datasets"][0]["source_files"][1]["filename"] = "langfsh1.xy"
    (tmp_path / "refinement.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="Inconsistent scan pairing"):
        ceria_cu.load_recorded_comparison(tmp_path)

    shutil.copyfile(ceria_cu.ASSETS / "refinement.json", tmp_path / "refinement.json")
    (tmp_path / "fit_profiles.csv").write_text("corrupt diagnostic file\n")
    with pytest.raises(ValueError, match="diagnostics do not match"):
        ceria_cu.load_recorded_comparison(tmp_path)


def test_cu_comparison_review_results_and_invalidation():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    load_trial(app, TRIAL_LABEL)
    assert app.session_state["workflow_stage"] == 2
    assert button(app, "Confirm and compare").disabled
    assert not app.metric

    app.checkbox(key="cu_ceria_reviewed").check().run()
    button(app, "Confirm and compare").click().run()
    assert not app.exception and not app.error
    assert app.session_state["workflow_stage"] == 3
    assert {metric.label: metric.value for metric in app.metric} == {"Le Mans": "27.21 nm", "Birmingham": "27.81 nm"}
    methods = assert_method_results(app, {"Scherrer": ("27.21 nm", "27.81 nm")})
    assert any("Le Mans · K = 0.777 · **23.49 nm**" in item.value for item in methods["Scherrer"].markdown)
    assert any("Birmingham · K = 0.777 · **24.01 nm**" in item.value for item in methods["Scherrer"].markdown)
    assert any("Absolute size difference 0.60 nm" in item.value for item in app.markdown)
    assert any("Recorded refinement" in item.value for item in app.caption)
    assert any("Microstrain and residual instrument effects" in item.value for item in app.warning)
    assert len(app.get("image")) == 1  # Observed, fitted and residual profiles.

    app.toggle(key="show_research_tools").set_value(True).run()
    assert not app.exception
    assert any("calibrated comparison of the two Cu instruments" in item.value for item in app.info)

    button(app, "Back to conditions").click().run()
    assert not app.metric and "cu_ceria_result_identity" not in app.session_state
    assert_no_method_results(app)
    button(app, "Back to data").click().run()
    load_example(app)
    button(app, "Confirm and analyze sample").click().run()
    assert app.metric[0].value == "40.05 nm"
    assert "cu_ceria" not in app.session_state["workflow_data"]


def test_invalid_cu_assets_surface_a_recovery_message(monkeypatch):
    def corrupt(_):
        raise ValueError("The recorded source digest does not match.")

    monkeypatch.setattr(ceria_cu, "load_recorded_comparison", corrupt)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    load_trial(app, TRIAL_LABEL)
    assert app.session_state["workflow_stage"] == 1
    assert not app.exception and not app.metric
    assert any("could not be verified" in item.value for item in app.error)
    source_link = f"[open the original round-robin data]({ceria_cu.DATASET_URL})"
    assert any(source_link in item.value for item in app.error)
