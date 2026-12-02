"""Reproducible example analysis with explicit geometry and separate ML status."""
import json
from pathlib import Path
from xrd.io import read_pattern
from xrd.analysis import analyze_window
from ui.measurement import measurement_metadata, require_physics_metadata, UNKNOWN_GEOMETRY
from ml.inference import predict_crystallite_size


def main():
    root=Path(__file__).resolve().parents[1]
    sidecar=json.loads((root/"examples/synthetic_40nm_gaussian.json").read_text())
    pattern=read_pattern((root/"examples/synthetic_40nm_gaussian.csv").read_bytes(),source="Synthetic known 40 nm Gaussian fixture; not experimental data")
    unknown=measurement_metadata(material="",wavelength_value=1.54,wavelength_unit="angstrom",
                                 geometry=UNKNOWN_GEOMETRY,wavelength_verified=True)
    try:
        require_physics_metadata(unknown)
    except ValueError as exc:
        geometry_error=str(exc)
    else:
        raise AssertionError("Unknown geometry was incorrectly approved")
    declared=measurement_metadata(material="Synthetic isolated peak; no crystalline material assigned",
                                  wavelength_value=1.5406,wavelength_unit="angstrom",
                                  geometry="Powder θ–2θ scan",wavelength_verified=True)
    require_physics_metadata(declared)
    result=analyze_window(pattern,38.8,41.2,declared["wavelength_nm"],profile="Gaussian",
                          instrument_deg=.1,shape_factor=.9,size_dominated=True,
                          isolated_confirmed=True,instrument_calibrated=False)
    if result["size_nm"] is None:
        raise AssertionError(result["warnings"])
    ml=predict_crystallite_size(pattern,declared)
    if ml.predicted_crystallite_size is not None:
        raise AssertionError("Cu fixture was incorrectly approved for the Spinel CNN")
    report={"source":pattern.source,"metadata":declared,
            "unknown_geometry":{"metadata":unknown,"rejected":True,"reason":geometry_error},
            "physics":{"size_nm":result["size_nm"],"known_size_nm":sidecar["size_nm"],
                       "relative_error":abs(result["size_nm"]-sidecar["size_nm"])/sidecar["size_nm"],
                       "category":result["category"],"fit":result["fit"].summary(),"warnings":result["warnings"]},
            "ml":{"predicted_size_nm":None,"status":ml.input_compatibility_status,
                  "checks":ml.compatibility_checks},
            "user_measurement":"Cu source approximately 1.54 angstrom; material, geometry and file unknown. No result for that unprovided measurement is claimed."}
    output=root/"validation/results/example_workflows.json"
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"recovered_size_nm":result["size_nm"],"category":result["category"],
                      "unknown_geometry_rejected":True,"ml_status":ml.input_compatibility_status},indent=2))


if __name__=="__main__":main()
