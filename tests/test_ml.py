from pathlib import Path
import numpy as np
import pytest
from ml.preprocessing import original_input_tensor,denormalize_minmax
from ml.inference import predict_crystallite_size
from ml.evaluation import error_metrics
from ml.lpa_nn_adapter import verify_spinel_assets,load_spinel_normalization


def test_preprocessing_exact_shape_no_rescaling():
    a=np.linspace(1,100,10501)
    t=original_input_tensor(a)
    assert t.shape==(1,10501,1,1)
    np.testing.assert_allclose(t[0,:,0,0],a,rtol=1e-7)
    for bad in [np.zeros(10501),np.ones(100),np.full(10501,np.nan)]:
        with pytest.raises(ValueError):original_input_tensor(bad)


def test_denormalization_does_not_mutate():
    p=np.array([[.5,.25]])
    np.testing.assert_allclose(denormalize_minmax(p,[.005,500],[.5,20000]),[[.2525,5375]])
    np.testing.assert_array_equal(p,[[.5,.25]])


def test_upload_inference_gate_cannot_be_bypassed():
    r=predict_crystallite_size(np.ones(10501),{"wavelength_nm":.15406},{"validated":True,"random_weights":True})
    assert r.predicted_crystallite_size is None
    assert r.units=="nm" and r.input_compatibility_status=="Unsupported by current model"
    assert r.diagnostic_warnings


def test_metrics():
    r=error_metrics([10,20],[11,18])
    assert r["mae"]==pytest.approx(1.5) and r["rmse"]==pytest.approx(np.sqrt(2.5))
    with pytest.raises(ValueError):error_metrics([],[])


def test_missing_checkpoint_fails_safely(tmp_path):
    with pytest.raises(ValueError,match="Missing"):verify_spinel_assets(tmp_path)


@pytest.mark.ml
def test_original_checkpoint_loading_and_repeatability():
    pytest.importorskip("tensorflow")
    folder=Path("third_party/LPA-NN/Spinel")
    if not folder.exists():pytest.skip("Original reference checkout is not present")
    from ml.lpa_nn_adapter import load_original_spinel,predict_original_spinel
    lo,hi=load_spinel_normalization(folder)
    model=load_original_spinel(folder)
    a=np.load(folder/"data.npz",allow_pickle=False)["exp_data"][:2]
    p=predict_original_spinel(model,a,lo,hi)
    q=predict_original_spinel(model,a,lo,hi)
    assert p["size_nm"].shape==(2,) and np.isfinite(p["size_nm"]).all()
    np.testing.assert_allclose(p["raw_normalized"],q["raw_normalized"],atol=1e-7,rtol=1e-6)
