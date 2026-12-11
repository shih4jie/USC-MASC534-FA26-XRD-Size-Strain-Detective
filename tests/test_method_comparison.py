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
    fixed_k = next(section for section in app.tabs[3].expander
                   if section.label == "Recorded comparison · two fixed Scherrer factors")
    assert not fixed_k.proto.expanded
    assert any("SRM 660b" in caption.value and "unavailable" in caption.value for caption in fixed_k.caption)
    assert any("Fourier mean column lengths" in caption.value for caption in fixed_k.caption)
    summary, peaks = (table.value for table in fixed_k.dataframe)
    assert summary["K = 0.900 difference (nm)"].tolist() == [5.95, 18.30]
    assert summary["K = 0.777 difference (nm)"].tolist() == [1.45, 1.81]
    assert len(peaks) == 36 and peaks["Run"].nunique() == 9
    assert set(peaks["Reflection"]) == {"010", "002", "110", "004"}
    app.selectbox(key="validation_dataset").select("Measured · Original Spinel patterns").run()
    assert not app.exception
    assert any("Size MAE and RMSE unavailable" in message.value and "no independent size labels" in message.value
               for message in app.tabs[3].warning)


def test_validation_shows_published_pt_pairs_with_their_measurement_limits():
    app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=90).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    app.selectbox(key="validation_dataset").select("Measured · Pt/C XRD and STEM").run()
    assert not app.exception

    validation = app.tabs[3]
    paired = validation.dataframe[0].value
    assert paired.columns.tolist() == ["Laser speed (m/s)", "XRD domain (nm)", "STEM particle (nm)"]
    assert list(paired.itertuples(index=False, name=None)) == [
        (1.30, 1.6, 2.1), (1.08, 1.8, 2.1), (0.86, 2.2, 2.6), (0.65, 2.7, 3.6),
        (0.43, 3.2, 3.9), (0.22, 4.2, 5.5), (0.11, 5.6, 6.0),
    ]
    assert any("Sauter mean particle diameter" in caption.value and "0.64 nm on average" in caption.value
               and "no uncertainty" in caption.value
               for caption in validation.caption)
    assert any("raw XRD file" in message.value and "coherent-domain reference" in message.value
               for message in validation.info)
    assert any("Table S1" in element.value and "SMLL-22-e11035-s001.docx" in element.value
               for element in validation.markdown)
