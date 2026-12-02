import json
from pathlib import Path
import numpy as np
from physics.simulation import simulate_peak


def main():
    out=Path(__file__).resolve().parent
    s=simulate_peak(size_nm=40,instrument_deg=.1,noise=.005,seed=534)
    np.savetxt(out/"synthetic_40nm_gaussian.csv",
               np.column_stack([s["two_theta_deg"],s["intensity"]]),
               delimiter=",",header="2theta_deg,intensity",comments="")
    metadata={"source":"Synthetic teaching model; not experimental data",
              "generator":"python -m examples.generate","size_nm":40,
              "microstrain":0,"instrument_fwhm_deg":.1,"profile":"Gaussian",
              "two_theta_center_deg":40,"wavelength_nm":.15406,"shape_factor":.9,
              "noise_sigma_over_peak_amplitude":.005,"seed":534,
              "expected_size_fwhm_deg":s["size_fwhm_deg"],
              "expected_observed_fwhm_deg":s["observed_fwhm_deg"]}
    (out/"synthetic_40nm_gaussian.json").write_text(json.dumps(metadata,indent=2)+"\n")


if __name__=="__main__":main()
