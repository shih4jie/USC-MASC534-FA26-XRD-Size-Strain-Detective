"""135 fixed-seed Gaussian single-peak fits, 27 conditions x 5 realizations."""
import itertools
import json
from pathlib import Path
import numpy as np
import pandas as pd
from physics.simulation import simulate_peak
from xrd.io import validate_pattern
from xrd.analysis import analyze_window


def run_study():
    rows=[]
    x=np.linspace(37.,43.,1201)
    for size,noise,instrument in itertools.product([20.,60.,150.],[0.,.01,.05],[0.,.05,.2]):
        for repeat in range(5):
            seed=534+repeat
            s=simulate_peak(x=x,size_nm=size,noise=noise,instrument_deg=instrument,seed=seed)
            p=validate_pattern(x,s["intensity"],"Synthetic fixed-seed Gaussian")
            try:
                r=analyze_window(p,37,43,.15406,instrument_deg=instrument,
                                  size_dominated=True,isolated_confirmed=True,instrument_calibrated=True)
                estimate=r["size_nm"]
                notes=r["warnings"]
            except ValueError as exc:
                estimate=None;notes=[str(exc)]
            rows.append({"size_nm":size,"noise_fraction":noise,"instrument_fwhm_deg":instrument,
                         "seed":seed,"recovered_size_nm":estimate,
                         "relative_error":None if estimate is None else abs(estimate-size)/size,
                         "failed":estimate is None,"warnings":"; ".join(notes)})
    return pd.DataFrame(rows)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out=Path("validation/results");out.mkdir(parents=True,exist_ok=True)
    data=run_study();data.to_csv(out/"sensitivity_trials.csv",index=False)
    groups=data.groupby(["size_nm","noise_fraction","instrument_fwhm_deg"],as_index=False).agg(
        mean_relative_error=("relative_error","mean"),failure_rate=("failed","mean"),trials=("failed","size"))
    groups.to_csv(out/"sensitivity_summary.csv",index=False)
    report={"source":"Synthetic Gaussian isolated peaks, zero strain; validation/sensitivity_study.py",
            "trials":len(data),"conditions":len(groups),"seeds":[534,535,536,537,538],
            "fit_failures":int(data.failed.sum()),"failure_rate":float(data.failed.mean()),
            "mean_relative_error_successful":float(data.relative_error.mean()),
            "maximum_relative_error_successful":float(data.relative_error.max()),
            "wavelength_nm":.15406,"center_deg":40.,"shape_factor":.9,
            "instrument_calibration":"exact known synthetic width",
            "noise":"independent additive Gaussian, sigma=noise_fraction * peak amplitude",
            "ml_benchmark":"not performed; no compatible validated checkpoint/test pair"}
    (out/"sensitivity.json").write_text(json.dumps(report,indent=2)+"\n")
    fig,(ax,fail_ax)=plt.subplots(2,1,figsize=(7,6),sharex=True,height_ratios=[2,1])
    for size in sorted(groups.size_nm.unique()):
        g=groups[groups.size_nm==size].groupby("noise_fraction").mean(numeric_only=True)
        ax.plot(g.index,100*g.mean_relative_error,"o-",label=f"D={size:g} nm")
    ax.set(ylabel="Mean absolute relative error (%)")
    ax.legend();ax.set_title("Source: synthetic Gaussian, 135 fits; accepted fits only")
    fail=data.groupby("noise_fraction").failed.mean()
    fail_ax.plot(fail.index,100*fail,"s-",color="firebrick")
    fail_ax.set(xlabel="Noise sigma / peak amplitude",ylabel="Rejected (%)",ylim=(-5,105),xticks=[0,.01,.05])
    fail_ax.annotate("All 45 high-noise trials rejected",(.05,100),xytext=(.012,65),arrowprops={"arrowstyle":"->"},fontsize=9)
    fig.tight_layout();fig.savefig(out/"sensitivity.png",dpi=160);plt.close(fig)
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()
