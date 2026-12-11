"""Verify the built-in and manual Brookhaven analysis workflows."""

from io import BytesIO
import json
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from physics.paired_profile import analyze_paired_profiles
from tests.workflow_helpers import assert_method_results, assert_no_method_results, button, checkbox, load_trial
from ui.ceria_x3b1 import EXAMPLE_LABEL
from xrd import ceria_x3b1 as x3b1


ROOT = Path(__file__).resolve().parents[1]


def _scan_bytes(table):
    output = BytesIO()
    np.savetxt(output, table, header="test scan\nangle counts esd")
    return output.getvalue()


def test_pair_uses_contents_and_preserves_native_grids(monkeypatch):
    sample = _scan_bytes([[12, 200, 14], [12.01, 300, 17], [12.02, 100, 10]])
    reference = _scan_bytes([[11.999, 20, 4], [12.001, 3000, 55], [12.003, 20, 4]])
    monkeypatch.setattr(x3b1, "SAMPLE_SHA256", x3b1.sha256(sample))
    monkeypatch.setattr(x3b1, "REFERENCE_SHA256", x3b1.sha256(reference))
    pair = x3b1.read_pair(sample, reference)
    np.testing.assert_array_equal(pair.sample[:, 0], [12., 12.01, 12.02])
    np.testing.assert_array_equal(pair.reference, [[11.999, 20, 4], [12.001, 3000, 55], [12.003, 20, 4]])
    assert not pair.sample.flags.writeable
    with pytest.raises(ValueError, match="reversed"):
        x3b1.read_pair(reference, sample)
    with pytest.raises(ValueError, match="reference does not match"):
        x3b1.read_pair(sample, reference + b"\n")


@pytest.mark.parametrize("invalid", ["repeated angle", "zero counting error"])
def test_matched_bytes_still_require_valid_measurements(monkeypatch, invalid):
    sample = [[12., 200, 14], [12.01, 300, 17], [12.02, 100, 10]]
    if invalid == "repeated angle":
        sample[1][0] = 12.
    else:
        sample[1][2] = 0
    raw = _scan_bytes(sample)
    reference = _scan_bytes([[11.999, 20, 4], [12.001, 3000, 55]])
    monkeypatch.setattr(x3b1, "SAMPLE_SHA256", x3b1.sha256(raw))
    monkeypatch.setattr(x3b1, "REFERENCE_SHA256", x3b1.sha256(reference))
    with pytest.raises(ValueError, match="increasing 2θ and positive counting errors"):
        x3b1.read_pair(raw, reference)


def test_disjoint_scans_never_return_an_instrument_corrected_size():
    sample = np.column_stack((np.linspace(10, 15, 501), np.ones(501), np.ones(501)))
    reference = sample.copy()
    reference[:, 0] += 10
    result = analyze_paired_profiles(sample, reference, x3b1.WAVELENGTH_ANGSTROM)
    assert result["size_nm"] is None
    assert result["wh"]["size_nm"] is None
    assert all("coverage" in row["reason"] for row in result["reflections"])


def test_gsas_review_withholds_size_and_matches_original_pair(tmp_path):
    report = x3b1.load_gsas_review()
    assert report["size_nm"] is None
    assert report["calibration"]["rwp_percent"] == pytest.approx(23.83, abs=.01)
    report["reference_sha256"] = x3b1.SAMPLE_SHA256
    wrong_record = tmp_path / "wrong_pair.json"
    wrong_record.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="does not match"):
        x3b1.load_gsas_review(wrong_record)


class UploadedFile(BytesIO):
    def __init__(self, content, name):
        super().__init__(content)
        self.name = name


@pytest.fixture
def original_scans():
    source = ROOT / "tmp" / "public_xrd_search"
    names = (x3b1.SAMPLE_NAME, x3b1.REFERENCE_NAME)
    if not all((source / name).is_file() for name in names):
        pytest.skip("Download both original X3B1 scans into tmp/public_xrd_search for this test.")
    return {name: (source / name).read_bytes() for name in names}


def test_manual_pair_rejects_missing_and_changed_files(monkeypatch, original_scans):
    def unexpected_fetch():
        pytest.fail("Manual upload should only validate the supplied files.")

    monkeypatch.setattr(x3b1, "load_example_pair", unexpected_fetch)
    uploads = {"x3b1_sample": None, "x3b1_reference": None}
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: uploads.get(kwargs.get("key")))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    load_trial(app, EXAMPLE_LABEL, analyze=False)
    checkbox(app, "Use local Brookhaven files").check().run()
    button(app, "Analyze").click().run()
    assert any("Both files are required" in item.value for item in app.error)
    uploads["x3b1_sample"] = UploadedFile(original_scans[x3b1.SAMPLE_NAME], x3b1.SAMPLE_NAME)
    reference = original_scans[x3b1.REFERENCE_NAME]
    uploads["x3b1_reference"] = UploadedFile(reference + b"\n", x3b1.REFERENCE_NAME)
    button(app, "Analyze").click().run()
    assert any("reference does not match" in item.value for item in app.error)
    assert not app.metric and app.session_state["workflow_stage"] == 1
    assert_no_method_results(app)

    uploads["x3b1_reference"] = UploadedFile(reference, x3b1.REFERENCE_NAME)
    button(app, "Analyze").click().run()
    assert not app.exception and not app.error
    assert app.session_state["workflow_stage"] == 2
    assert app.session_state["workflow_data"]["x3b1_manual"] is True
    assert button(app, "Continue to analysis").disabled
    assert_no_method_results(app)
    assert any("Uploaded file" in item.value for item in app.tabs[2].markdown)
    assert any("uploaded Brookhaven" in item.value for item in app.tabs[2].info)


def test_built_in_pair_loads_only_on_analyze_and_runs_live_fits(monkeypatch, tmp_path, original_scans):
    monkeypatch.setenv("XRD_X3B1_DATA_DIR", str(tmp_path))
    for name, content in original_scans.items():
        (tmp_path / name).write_bytes(content)
    load_pair = x3b1.load_example_pair
    calls = []

    def load_cached_pair():
        calls.append(True)
        return load_pair()

    monkeypatch.setattr(x3b1, "load_example_pair", load_cached_pair)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    source = app.selectbox(key="workflow_source")
    assert source.value == "Upload your own pattern" and EXAMPLE_LABEL not in source.options
    app.toggle(key="show_research_tools").set_value(True).run()
    source = app.selectbox(key="workflow_source")
    assert source.value == "Upload your own pattern" and EXAMPLE_LABEL in source.options
    load_trial(app, EXAMPLE_LABEL, analyze=False)
    assert not calls and "workflow_data" not in app.session_state
    assert app.session_state["workflow_stage"] == 1
    first_step = app.tabs[0]
    assert not first_step.get("file_uploader")
    assert [item.label for item in first_step.button] == ["Analyze"]
    assert first_step.button[0].proto.type == "primary"
    data_options = next(item for item in first_step.expander if item.label == "Original data and manual upload")
    assert not data_options.proto.expanded
    assert any(x3b1.SAMPLE_URL in item.value for item in data_options.caption)
    assert any(x3b1.REFERENCE_URL in item.value for item in data_options.caption)

    button(app, "Analyze").click().run()
    assert not app.exception and not app.error
    assert len(calls) == 1 and app.session_state["workflow_stage"] == 2
    assert app.session_state["workflow_data"]["x3b1_manual"] is False
    assert button(app, "Continue to analysis").disabled
    app.checkbox(key="x3b1_conditions_reviewed").check().run()
    button(app, "Continue to analysis").click().run()
    button(app, "Analyze paired scans").click().run()
    assert not app.exception and not app.error
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics == {"Scherrer": "30.04 nm"}
    methods = assert_method_results(app, {"Scherrer": "30.04 nm"})
    assert any("K = 0.777 · **23.34 nm**" in item.value and "K = 0.900 · **27.04 nm**" in item.value
               for item in methods["Scherrer"].markdown)
    assert any("mixed-profile" in item.value for item in methods["Williamson–Hall"].caption)
    assert any("reference peaks" in item.value for item in methods["GSAS-II (Rietveld)"].caption)
    assert any("23.83%" in item.value for item in app.caption)
    result, _ = app.session_state["x3b1_result"]
    assert [row["reflection"] for row in result["reflections"] if row["status"] == "Used"] == [
        "422", "333/511", "440",
    ]
    assert any("weighted residual RMS" in row["reason"] for row in result["reflections"])

    assert any("Built-in measured example" in item.value for item in app.tabs[2].markdown)
    assert any("Brookhaven" in item.value and "uploaded Brookhaven" not in item.value for item in app.tabs[2].info)
    button(app, "Back to conditions").click().run()
    assert not app.metric and "x3b1_result" not in app.session_state
    assert_no_method_results(app)
    button(app, "Back to data").click().run()
    assert "workflow_data" not in app.session_state


def test_built_in_pair_load_error_has_recovery_and_no_results(monkeypatch):
    def unavailable():
        raise OSError("Publisher timed out.")

    monkeypatch.setattr(x3b1, "load_example_pair", unavailable)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    load_trial(app, EXAMPLE_LABEL)
    assert app.session_state["workflow_stage"] == 1 and "workflow_data" not in app.session_state
    assert not app.exception and not app.metric
    error = " ".join(item.value for item in app.error)
    assert "Brookhaven" in error and "Original data and manual upload" in error
    assert "Analyze" in error or "retry" in error.lower()
    assert_no_method_results(app)

    app.toggle(key="show_research_tools").set_value(False).run()
    source = app.selectbox(key="workflow_source")
    assert source.value == "Upload your own pattern" and EXAMPLE_LABEL not in source.options
    assert app.tabs[0].get("file_uploader")
    assert not app.exception and not app.error
