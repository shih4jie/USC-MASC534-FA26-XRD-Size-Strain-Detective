"""Analytical formula and fit recovery, with an independent math calculation."""
import math
from pathlib import Path
import json
import numpy as np
from physics.simulation import simulate_peak
from physics.scherrer import scherrer_size_nm
from physics.broadening import correct_fwhm
from xrd.peak_fitting import fit_peak


def run_analytical():
    records=[]
    # Independent scalar expression avoids using the production forward formula
    # to define the expected answer.
    expected_rad=.9*.15406/(40*math.cos(math.radians(20)))
    expected_deg=expected_rad*180/math.pi
    from physics.simulation import peak_profile
    x=np.linspace(38.5,41.5,2001)
    for profile in ["Gaussian","Lorentzian"]:
        for instrument in [0.,.1]:
            observed=math.sqrt(expected_deg**2+instrument**2) if profile=="Gaussian" else expected_deg+instrument
            if profile=="Gaussian":
                y=20+1000*np.exp(-4*math.log(2)*((x-40)/observed)**2)
            else:
                y=20+1000/(1+4*((x-40)/observed)**2)
            fit=fit_peak(x,y,profile)
            if not fit.usable:raise AssertionError(fit.warnings)
            corrected=float(correct_fwhm(fit.fwhm_deg,instrument,profile))
            recovered=float(scherrer_size_nm(fit.center_deg,corrected,.15406,.9))
            records.append({"profile":profile,"true_size_nm":40.,"center_deg":40.,
                            "wavelength_nm":.15406,"shape_factor":.9,
                            "instrument_fwhm_deg":instrument,"expected_size_fwhm_deg":expected_deg,
                            "expected_observed_fwhm_deg":observed,"fitted_fwhm_deg":fit.fwhm_deg,
                            "recovered_size_nm":recovered,"relative_error":abs(recovered-40)/40})
    return records


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out=Path("validation/results");out.mkdir(parents=True,exist_ok=True)
    records=run_analytical()
    (out/"analytical.json").write_text(json.dumps({"source":"Synthetic independent analytical expressions; validation/analytical_tests.py","results":records},indent=2)+"\n")
    s=simulate_peak(size_nm=40,instrument_deg=.1)
    f=fit_peak(s["two_theta_deg"],s["intensity"])
    fig,axes=plt.subplots(2,1,figsize=(7,5),sharex=True,height_ratios=[3,1])
    axes[0].plot(f.x,f.observed,label="Known Gaussian example: D=40 nm")
    axes[0].plot(f.x,f.fitted,"--",label="Peak fit")
    axes[0].set_ylabel("Intensity (a.u.)");axes[0].legend()
    axes[1].plot(f.x,f.residual);axes[1].set(xlabel="2theta (degrees)",ylabel="Residual (a.u.)")
    fig.suptitle("Source: synthetic Gaussian; lambda=0.15406 nm; K=0.9; instrument=0.1 deg")
    fig.tight_layout();fig.savefig(out/"analytical.png",dpi=160);plt.close(fig)
    print(json.dumps(records,indent=2))


if __name__=="__main__":main()
