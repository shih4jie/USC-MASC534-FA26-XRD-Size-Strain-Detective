"""Reproduce the original experimental inference, NOT an accuracy benchmark."""
import json
from pathlib import Path
import numpy as np
from ml.lpa_nn_adapter import (verify_spinel_assets,load_spinel_normalization,
                               load_original_spinel,predict_original_spinel,SPINEL_SHA256)


def main():
    import tensorflow as tf
    folder=Path("third_party/LPA-NN/Spinel")
    verify_spinel_assets(folder)
    lo,hi=load_spinel_normalization(folder)
    model=load_original_spinel(folder)
    data=np.load(folder/"data.npz",allow_pickle=False)["exp_data"]
    first=predict_original_spinel(model,data,lo,hi)
    second=predict_original_spinel(model,data,lo,hi)
    np.testing.assert_allclose(first["raw_normalized"],second["raw_normalized"],rtol=1e-6,atol=1e-7)
    assert np.isfinite(first["size_nm"]).all() and np.all(first["size_nm"]>0)
    output=Path("validation/results");output.mkdir(parents=True,exist_ok=True)
    # These are a reproduction artifact; never displayed as validated upload sizes.
    np.savetxt(output/"spinel_reproduction.csv",
               np.column_stack([np.arange(1,len(data)+1)*5.8,first["size_nm"],first["microstrain_percent"]]),
               delimiter=",",header="time_min,size_nm,microstrain_percent",comments="")
    report={"source":"Original LPA-NN Spinel/03_Spinel.ipynb and bundled data.npz",
            "purpose":"Numerical inference reproduction; not independent accuracy validation",
            "sample_count":len(data),"input_shape":list(model.input_shape),
            "output_shape":list(model.output_shape),"tensorflow":tf.__version__,
            "numpy":np.__version__,"asset_sha256":SPINEL_SHA256,
            "label_minimum":lo.tolist(),"label_maximum":hi.tolist(),
            "repeat_max_abs_difference_normalized":float(np.max(abs(first["raw_normalized"]-second["raw_normalized"]))),
            "independent_ground_truth":False,"mae_nm":None,"rmse_nm":None,
            "uploaded_data_inference_enabled":False}
    (output/"spinel_reproduction.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
