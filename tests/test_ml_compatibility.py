import numpy as np
import pytest
from ml.compatibility import assess_compatibility, notebook_grid, WAVELENGTH_NM, model_requirements
from ml.inference import predict_crystallite_size
from ml.preprocessing import original_input_tensor
from xrd.io import validate_pattern


def original_like_pattern():
    return validate_pattern(notebook_grid(), np.linspace(100,1000,10501))


def context():
    return {"wavelength_nm":WAVELENGTH_NM,"instrument":"ESRF BM01",
            "geometry":"capillary","phases":["MgAl2O4","MgO","alpha-Al2O3"]}


def check(report, name):
    return next(c for c in report["checks"] if c["name"]==name)


def test_correct_wavelength_and_plot_grid_never_substitute_for_validation():
    result=assess_compatibility(original_like_pattern(),context())
    for name in ["input_tensor","angular_axis","wavelength","phase_context","instrument_identity"]:
        assert check(result,name)["status"]=="pass"
    assert check(result,"held_out_accuracy")["status"]=="unverified"
    assert not result["eligible_for_prediction"]
    assert result["status"]=="Insufficient information"


@pytest.mark.parametrize("metadata,name",[
    ({"wavelength_nm":.15406},"wavelength"),
    ({"phases":["Si"]},"phase_context"),
    ({"instrument":"Laboratory Cu source"},"instrument_identity"),
    ({"geometry":"bragg_brentano"},"geometry"),
])
def test_known_domain_mismatches(metadata,name):
    report=assess_compatibility(original_like_pattern(),{**context(),**metadata})
    assert check(report,name)["status"]=="fail"
    assert not report["eligible_for_prediction"]


def test_wrong_grid_rejected_without_interpolation():
    pattern=validate_pattern(np.linspace(15,120,10501),np.linspace(10,100,10501))
    report=assess_compatibility(pattern,context())
    assert check(report,"angular_axis")["status"]=="fail"
    assert len(pattern.intensity)==10501 and pattern.two_theta_deg[0]==15


@pytest.mark.parametrize("wl",[None,0,-1,np.nan,np.inf,"unknown"])
def test_invalid_wavelength_is_not_verified(wl):
    report=assess_compatibility(original_like_pattern(),{**context(),"wavelength_nm":wl})
    assert check(report,"wavelength")["status"]=="unverified"


def test_missing_metadata_and_axis_reported():
    result=predict_crystallite_size(np.ones(10501),None)
    assert result.predicted_crystallite_size is None
    assert any(c["name"]=="angular_axis" and c["status"]=="unverified" for c in result.compatibility_checks)


@pytest.mark.parametrize("intensity",[1e100,1e-100])
def test_float32_overflow_and_underflow_are_not_silently_fixed(intensity):
    with pytest.raises(ValueError,match="float32"):
        original_input_tensor(np.full(10501,intensity))


def test_flags_and_fake_report_cannot_enable_public_prediction():
    result=predict_crystallite_size(original_like_pattern(),context(),{
        "validated":True,"mae_nm":0.,"sample_count":1000,"allow_unsupported":True,
    })
    assert not result.eligible_for_prediction
    assert result.predicted_crystallite_size is None and result.units=="nm"
    assert result.validation_evidence["labeled_sample_count"]==0


def test_verified_requirements_units_and_exclusive_endpoint():
    r=model_requirements()
    assert r["wavelength_nm"]==pytest.approx(.71724*.1)
    assert r["notebook_plotting_grid"]["last_deg"]==pytest.approx(27.07787770688506)
    assert not r["notebook_plotting_grid"]["certified_training_grid"]


@pytest.mark.ml
def test_actual_csv_to_original_checkpoint_and_public_gate():
    pytest.importorskip("tensorflow")
    from pathlib import Path
    if not Path("third_party/LPA-NN/Spinel/data.npz").exists():
        pytest.skip("Original reference assets absent")
    from validation.spinel_upload_reproduction import run
    report=run()
    assert report["float32_tensor_equal"]
    assert report["max_abs_normalized_output_difference"]==0
    assert report["public_prediction_withheld"]
    assert report["compatible_held_out_labeled_sample_count"]==0
