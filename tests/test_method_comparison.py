from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from validation.method_comparison import CONFIG, summarize, trial


def test_strain_requires_different_physics_methods():
    rows, _ = trial(40, {**CONFIG["baseline"], "strain": .001}, 534, "analytical", .001)
    scherrer, wh = rows
    assert scherrer["status"] == "input_rejected"
    assert scherrer["predicted_nm"] is None
    assert wh["predicted_nm"] == pytest.approx(40)
    assert wh["predicted_microstrain"] == pytest.approx(.001)


def test_summary_keeps_rejection_failure_and_error_denominators_separate():
    data = pd.DataFrame({"status": ["predicted", "predicted", "input_rejected", "fit_failed"],
                         "truth_nm": [10, 20, 10, 20], "predicted_nm": [12, 16, None, None],
                         "error_nm": [2, -4, None, None]})
    result = summarize(data)
    assert result == {"attempts": 4, "sample_count": 2, "mae_nm": 3, "rmse_nm": pytest.approx(10**.5),
                      "bias_nm": -1, "failure_rate": .25, "input_rejection_rate": .25}
    assert summarize(data.iloc[2:])["rmse_nm"] is None


def test_validation_dashboard_separates_experimental_and_synthetic_results():
    app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=90).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    app.selectbox(key="validation_dataset").select("Simulated · Lorentzian peak fits").run()
    assert not app.exception
    assert any("MAE, RMSE and bias" in caption.value for caption in app.caption)
    app.selectbox(key="validation_dataset").select("Simulated · Gaussian peak fits").run()
    assert not app.exception
    assert any("135 Gaussian trials" in element.value and "90 accepted" in element.value
               and "45 without a usable fit" in element.value for element in app.tabs[3].markdown)
    app.selectbox(key="validation_dataset").select("Measured · NIST zinc oxide").run()
    assert not app.exception
    assert any("Peak width measured" in message.value for message in app.warning)
    assert any("Size MAE and RMSE unavailable" in element.value for element in app.tabs[3].info)
    app.selectbox(key="validation_dataset").select("Measured · Original Spinel patterns").run()
    assert not app.exception
    assert any("Size MAE and RMSE unavailable" in message.value and "no independent size labels" in message.value
               for message in app.tabs[3].warning)
