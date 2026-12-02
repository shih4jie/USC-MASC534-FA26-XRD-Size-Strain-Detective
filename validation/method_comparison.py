"""Regenerate the labeled synthetic comparison: python -m validation.method_comparison."""
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy

from ml.evaluation import error_metrics
from physics.broadening import correct_fwhm
from physics.scherrer import scherrer_size_nm
from physics.williamson_hall import williamson_hall
from xrd.peak_fitting import fit_peak

RESULTS = Path(__file__).resolve().parent / "results"
METHODS = ("Scherrer", "Williamson–Hall")
CONFIG = {
    "dataset_id": "isolated-lorentzian-v1", "kind": "synthetic",
    "sizes_nm": [10, 20, 40, 80, 100], "angles_deg": [30, 45, 60, 80, 100],
    "wavelength_nm": .15406, "K": .9, "profile": "Lorentzian",
    "seeds": [534, 535, 536], "robustness_sizes_nm": [20, 80],
    "analytical_strains": [0., .001], "amplitude": 1000., "background": 20.,
    "minimum_half_window_deg": 2., "half_window_in_fwhm": 4., "neighbor_offset_in_fwhm": .8,
    "baseline": {"noise": 0., "instrument": .04, "strain": 0., "step": .004, "overlap": 0.},
    "levels": {"noise": [0., .01, .05], "instrument": [0., .04, .4],
               "strain": [0., .0005, .002], "step": [.004, .02, .08],
               "overlap": [0., .5, 1.]},
}


def trial(size, settings, seed, factor, level):
    rng = np.random.default_rng(seed)
    widths, centers, examples, diagnostics = [], [], [], []
    profile = CONFIG["profile"]
    wavelength, k = CONFIG["wavelength_nm"], CONFIG["K"]
    for index, center in enumerate(CONFIG["angles_deg"]):
        theta = np.deg2rad(center / 2)
        # Independent reference equations. Widths add for Lorentzian convolution.
        width = np.rad2deg(k * wavelength / (size * np.cos(theta))
                          + 4 * settings["strain"] * np.tan(theta)) + settings["instrument"]
        half_window = max(CONFIG["minimum_half_window_deg"], CONFIG["half_window_in_fwhm"] * width)
        x = center + np.arange(-half_window, half_window, settings["step"])
        amplitude = CONFIG["amplitude"]
        y = CONFIG["background"] + amplitude / (1 + (2 * (x - center) / width)**2)
        if index == 0 and settings["overlap"]:
            neighbor = center + CONFIG["neighbor_offset_in_fwhm"] * width
            y += settings["overlap"] * amplitude / (1 + (2 * (x - neighbor) / width)**2)
        y += rng.normal(0, amplitude * settings["noise"], len(x))
        reason, fit, corrected = "", None, None
        if index == 0 and settings["overlap"]:
            reason = "Known second reflection inside target window"
        else:
            try:
                fit = fit_peak(x, y, profile)
                if fit.usable:
                    corrected = float(correct_fwhm(fit.fwhm_deg, settings["instrument"], profile))
                else:
                    reason = "; ".join(fit.warnings)
            except (ValueError, RuntimeError) as exc:
                reason = str(exc)
        diagnostics.append(reason)
        if corrected is not None:
            centers.append(fit.center_deg)
            widths.append(corrected)
        examples.append({"center_deg": center, "x": x.tolist(), "observed": y.tolist(),
                         "fit": fit.fitted.tolist() if fit else None, "reason": reason})
    rows = []
    for method in METHODS:
        size_pred, strain_pred, reason, warnings = None, None, "", []
        status = "predicted"
        try:
            if method == "Scherrer":
                if settings["strain"] or settings["overlap"]:
                    status, reason = "input_rejected", ("Nonzero simulated microstrain invalidates size-only inference"
                        if settings["strain"] else diagnostics[0])
                elif diagnostics[0]:
                    status, reason = "fit_failed", diagnostics[0]
                else:
                    size_pred = float(scherrer_size_nm(centers[0], widths[0], wavelength, k))
            elif len(widths) < 3:
                status, reason = "fit_failed", "Fewer than three usable isolated reflections"
            else:
                wh = williamson_hall(centers, widths, wavelength, k)
                size_pred, strain_pred, warnings = wh["size_nm"], wh["microstrain"], wh["warnings"]
        except (ValueError, RuntimeError) as exc:
            status, reason = "fit_failed", str(exc)
        error = size_pred - size if size_pred is not None else None
        rows.append(dict(method=method, factor=factor, level=level, seed=seed, truth_nm=size,
                         predicted_nm=size_pred, error_nm=error, abs_error_nm=abs(error) if error is not None else None,
                         relative_error=abs(error)/size if error is not None else None,
                         true_microstrain=settings["strain"], predicted_microstrain=strain_pred,
                         status=status, reason=reason, warnings="; ".join(warnings), usable_reflections=len(widths)))
    return rows, examples


def summarize(group):
    accepted = group[group.status == "predicted"]
    metrics = error_metrics(accepted.truth_nm, accepted.predicted_nm) if len(accepted) else {}
    return dict(attempts=len(group), sample_count=len(accepted), mae_nm=metrics.get("mae"),
                rmse_nm=metrics.get("rmse"), bias_nm=float(accepted.error_nm.mean()) if len(accepted) else None,
                failure_rate=float((group.status == "fit_failed").mean()),
                input_rejection_rate=float((group.status == "input_rejected").mean()))


def main():
    rows, representative = [], {}
    base = CONFIG["baseline"]
    for size in CONFIG["sizes_nm"]:
        for strain in CONFIG["analytical_strains"]:
            result, examples = trial(size, {**base, "strain": strain}, CONFIG["seeds"][0], "analytical", strain)
            rows.extend(result)
            if size == 40 and strain == 0:
                representative["Successful isolated reflection"] = examples[0]
    for factor, levels in CONFIG["levels"].items():
        for level in levels:
            for size in CONFIG["robustness_sizes_nm"]:
                for seed in CONFIG["seeds"]:
                    result, examples = trial(size, {**base, factor: level}, seed, factor, level)
                    rows.extend(result)
                    if factor == "overlap" and level == 1 and size == 80 and seed == 534:
                        representative["Rejected overlapping reflection"] = examples[0]
                    if factor == "step" and level == .08 and size == 80 and seed == 534:
                        representative["Undersampled reflection"] = examples[0]
    df = pd.DataFrame(rows)
    analytical = df[df.factor == "analytical"]
    common = analytical[analytical.level == 0.]
    assert (common.status == "predicted").all()
    assert common.abs_error_nm.max() < 1e-7
    strained_wh = analytical[(analytical.level > 0) & (analytical.method == METHODS[1])]
    assert (strained_wh.status == "predicted").all()
    assert strained_wh.abs_error_nm.max() < 1e-7
    assert np.allclose(strained_wh.predicted_microstrain, .001, atol=1e-10, rtol=0)
    summary = [{"factor": factor, "level": float(level), "method": method, **summarize(group)}
               for (factor, level, method), group in df.groupby(["factor", "level", "method"])]
    keys = ["factor", "level", "truth_nm", "seed"]
    predicted = df[df.status == "predicted"]
    shared = predicted.groupby(keys).filter(lambda group: group.method.nunique() == len(METHODS))
    paired = [{"factor": factor, "level": float(level), "method": method, **summarize(group)}
              for (factor, level, method), group in shared.groupby(["factor", "level", "method"])]
    RESULTS.mkdir(exist_ok=True)
    df.to_csv(RESULTS / "method_trials.csv", index=False)
    report = {"config": CONFIG, "summary": summary, "paired_summary": paired, "examples": representative,
              "analytical_max_abs_error_nm": float(analytical.abs_error_nm.max()),
              "environment": {"python": platform.python_version(), "platform": platform.platform(),
                              "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__}}
    (RESULTS / "method_comparison.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    axes[0].plot([10, 100], [10, 100], "k--", label="Exact agreement")
    residuals = df.loc[(df.factor != "analytical") & (df.status == "predicted"), "error_nm"]
    limit = max(1e-6, float(residuals.abs().max()))
    bins = np.linspace(-limit, limit, 22)
    for method, marker, color in zip(METHODS, ["o", "+"], ["tab:blue", "tab:orange"]):
        a = common[common.method == method]
        style = {"facecolors": "none", "edgecolors": color} if marker == "o" else {"color": color}
        axes[0].scatter(a.truth_nm, a.predicted_nm, marker=marker, label=method, **style)
        b = df[(df.method == method) & (df.factor != "analytical") & (df.status == "predicted")]
        axes[1].hist(b.error_nm, bins=bins, histtype="step", label=method, color=color)
    axes[0].set(xlabel="Reference size (nm)", ylabel="Predicted size (nm)", title="Shared zero-strain analytical cases")
    axes[1].set(xlabel="Prediction minus reference (nm)", ylabel="Count", title="Accepted robustness trials only")
    for ax in axes:
        ax.legend()
    fig.suptitle("Synthetic Lorentzian reflections")
    fig.savefig(RESULTS / "method_accuracy.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(3, 5, figsize=(17, 8), layout="constrained", sharey="row")
    for col, factor in enumerate(CONFIG["levels"]):
        for method in METHODS:
            g = sorted((r for r in summary if r["factor"] == factor and r["method"] == method), key=lambda r:r["level"])
            for ax, metric in zip(axes[:, col], ["rmse_nm", "failure_rate", "input_rejection_rate"]):
                ax.plot([r["level"] for r in g], [np.nan if r[metric] is None else r[metric] for r in g], "o-", label=method)
        axes[0, col].set_title(factor)
        for ax in axes[:, col]:
            ax.set_xticks(CONFIG["levels"][factor])
        axes[-1, col].set_xlabel({"noise":"Noise / amplitude", "instrument":"FWHM (° 2θ)", "strain":"Microstrain",
                                  "step":"Step (° 2θ)", "overlap":"Neighbor / target amplitude"}[factor])
        for ax in axes[1:, col]:
            ax.set_ylim(-.05, 1.05)
    for ax, label in zip(axes[:, 0], ["RMSE (nm)", "Fit/regression failure", "Input rejection"]):
        ax.set_ylabel(label)
        ax.legend(fontsize=7)
    fig.suptitle("Synthetic robustness: one factor at a time, six trials per level and method")
    fig.savefig(RESULTS / "method_robustness.png", dpi=150)
    plt.close(fig)
    print(f"{len(df)} method attempts; maximum analytical error {report['analytical_max_abs_error_nm']:.3g} nm")


if __name__ == "__main__":
    main()
