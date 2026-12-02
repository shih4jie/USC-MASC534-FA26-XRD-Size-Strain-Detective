from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.workflow_helpers import button, confirm_example, load_example


def test_repeatability_requires_independent_values_and_is_separate_from_the_single_scan():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app.py"), default_timeout=40).run()
    key = "repeat_scan_sizes_nm"
    assert not app.text_area
    confirm_example(load_example(app))
    app.text_area(key=key).set_value("40").run()
    assert any("unavailable (n = 1)" in message.value for message in app.info)
    assert not app.metric

    for invalid in ("39, missing, 41", "39, -40, 41", "39, nan, 41", "39, inf, 41"):
        app.text_area(key=key).set_value(invalid).run()
        assert any("finite, positive" in error.value for error in app.error)
        assert not app.metric

    app.text_area(key=key).set_value("39, 40\n41").run()
    assert [metric.value for metric in app.metric if metric.label == "Mean ± sample SD"] == ["40 ± 1 nm"]
    assert any("n = 3" in caption.value for caption in app.caption)

    button(app, "Analyze").click().run()
    assert not app.exception
    assert [metric.label for metric in app.metric] == ["Coherent-domain size", "Mean ± sample SD"]
    assert app.metric[1].value == "40 ± 1 nm"
    button(app, "Change data").click().run()
    assert not app.text_area
    confirm_example(load_example(app))
    assert app.text_area(key=key).value == "39, 40\n41"
    assert app.metric[0].value == "40 ± 1 nm"
