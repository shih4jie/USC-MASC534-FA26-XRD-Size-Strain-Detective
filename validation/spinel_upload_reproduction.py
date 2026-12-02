"""Verify CSV ingestion through the actual trained model, without approving it.

The CSV uses the author's plotting axis; it is a parser/runtime test, not a
claim that this is the certified training grid or an independent test sample.
"""
from io import StringIO
import json
from pathlib import Path
import numpy as np
from ml.compatibility import notebook_grid, model_requirements, WAVELENGTH_NM
from ml.inference import predict_crystallite_size
from ml.lpa_nn_adapter import (load_spinel_normalization, load_original_spinel,
                               predict_original_spinel, SPINEL_SHA256)
from ml.preprocessing import original_input_tensor
from xrd.io import read_pattern


def run(folder=Path("third_party/LPA-NN/Spinel")):
    lo, hi = load_spinel_normalization(folder)
    model = load_original_spinel(folder)
    with np.load(folder / "data.npz", allow_pickle=False) as data:
        row = data["exp_data"][0].copy()
        source_count = len(data["exp_data"])
        keys = list(data.files)
    text = StringIO()
    np.savetxt(text, np.column_stack([notebook_grid(), row]), delimiter=",",
               header="2theta_deg,intensity", comments="", fmt="%.17g")
    pattern = read_pattern(text.getvalue().encode(), source="Original Spinel row 0, CSV round trip with notebook plotting axis")
    np.testing.assert_array_equal(original_input_tensor(pattern.intensity), original_input_tensor(row))
    direct = predict_original_spinel(model, row, lo, hi)
    uploaded = predict_original_spinel(model, pattern.intensity, lo, hi)
    np.testing.assert_allclose(direct["raw_normalized"], uploaded["raw_normalized"], rtol=0, atol=0)
    public = predict_crystallite_size(pattern, {
        "wavelength_nm":WAVELENGTH_NM, "instrument":"ESRF BM01",
        "geometry":"capillary", "phases":["MgAl2O4","MgO","alpha-Al2O3"],
    })
    if public.predicted_crystallite_size is not None or public.eligible_for_prediction:
        raise AssertionError("Unvalidated upload was incorrectly approved.")
    return {
        "source":"Original LPA-NN Spinel/data.npz row 0; notebook plotting grid",
        "purpose":"CSV parser + trained-checkpoint runtime equivalence; not held-out accuracy validation",
        "source_sample_count":source_count, "csv_sample_count":1,
        "points_per_pattern":len(row), "original_archive_keys":keys,
        "asset_sha256":SPINEL_SHA256,
        "float32_tensor_equal":True,
        "max_abs_normalized_output_difference":float(np.max(abs(direct["raw_normalized"]-uploaded["raw_normalized"]))),
        "public_prediction_withheld":public.predicted_crystallite_size is None,
        "public_status":public.input_compatibility_status,
        "compatible_held_out_labeled_sample_count":0,
        "mae_nm":None, "rmse_nm":None,
        "prediction_vs_ground_truth":"Unavailable: no compatible labels; no scatter plot fabricated",
    }


def main():
    report=run()
    output=Path("validation/results");output.mkdir(exist_ok=True,parents=True)
    (output/"spinel_upload_reproduction.json").write_text(json.dumps(report,indent=2)+"\n")
    requirements=model_requirements()
    benchmark={"model_identifier":requirements["model_identifier"],
               "checkpoint_sha256":SPINEL_SHA256["CNN.hdf5"],
               "status":"blocked: compatible labeled held-out set not publicly supplied",
               "sample_count":0,"target_units":"nm","mae_nm":None,"rmse_nm":None,
               "prediction_vs_ground_truth":None,
               "experimental_examples_without_labels":report["source_sample_count"],
               "public_dataset":"doi:10.57745/SVQART V1: Size/Size_strain datasets used for monoclinic ZrO2 notebooks; not a matched Spinel test set",
               "remaining_blockers":requirements["remaining_blockers"]}
    (output/"spinel_benchmark_status.json").write_text(json.dumps(benchmark,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()
