"""Reproduce multi-peak physics checks on synthetic CSVs and measured NIST data.

The synthetic oracle uses scalar math equations independently of production
Scherrer/broadening functions. No experimental reference sizes are fabricated.
Run with the existing environment: python -m validation.multi_peak_workflows
"""
import csv
import hashlib
import io
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "validation/results"
CENTERS = (25., 35., 47., 61., 77., 95.)
SIZE_NM = 80.
WAVELENGTH_NM = .15406
K = .9
INSTRUMENT_DEG = .07
STRAIN = .0004


def synthetic_csv(profile="Gaussian", microstrain=0.):
    """Independent, declared analytical peak fixture, not a material simulation."""
    angles = np.arange(20., 100.0001, .005)
    intensities = 20. + .01 * (angles - 20.)
    oracle = []
    for j, center in enumerate(CENTERS):
        theta = math.radians(center / 2)
        size_rad = K * WAVELENGTH_NM / (SIZE_NM * math.cos(theta))
        strain_rad = 4 * microstrain * math.tan(theta)
        if profile == "Gaussian":
            if microstrain:
                raise ValueError("This oracle does not assert a Gaussian Williamson–Hall law.")
            sample_deg = math.degrees(size_rad)
            observed_deg = math.sqrt(sample_deg**2 + INSTRUMENT_DEG**2)
        elif profile == "Lorentzian":
            sample_deg = math.degrees(size_rad + strain_rad)
            observed_deg = sample_deg + INSTRUMENT_DEG
        else:
            raise ValueError("Only the two analytically specified pure profiles are fixtures.")
        amplitude = 1000. - j * 50.
        offset = (angles - center) / observed_deg
        if profile == "Gaussian":
            intensities += amplitude * np.exp(-4 * math.log(2) * offset**2)
        else:
            intensities += amplitude / (1 + 4 * offset**2)
        oracle.append({"center_deg": center, "sample_fwhm_deg": sample_deg,
            "observed_fwhm_deg": observed_deg,
            "apparent_scherrer_nm": K * WAVELENGTH_NM / (math.radians(sample_deg) * math.cos(theta))})
    buffer = io.StringIO()
    np.savetxt(buffer, np.column_stack([angles, intensities]), delimiter=",", fmt="%.17g",
        header="Synthetic independent analytical reflections; not an experimental material\n"
               f"profile={profile}; D={SIZE_NM} nm; strain={microstrain}; lambda={WAVELENGTH_NM} nm; K={K}; instrument={INSTRUMENT_DEG} degrees\n"
               "two_theta_deg,intensity")
    return buffer.getvalue().encode(), oracle


def _instrument(profile):
    return {"mode": "constant", "fwhm_deg": INSTRUMENT_DEG, "profile": profile,
        "calibrated": True,
        "reference": "Analytical synthetic fixture: exactly known pure-profile instrument FWHM; not an experimental calibration"}


def _jsonable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if hasattr(value, "summary"):
        return value.summary()
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def _core(content, profile, *, microstrain=0., instrument=None, automatic_window=False):
    from xrd.io import read_pattern
    from xrd.peak_detection import detect_peaks
    from xrd.batch_analysis import analyze_peaks
    pattern = read_pattern(content, source=f"Synthetic analytical {profile}; D={SIZE_NM} nm; strain={microstrain}")
    candidates, baseline = detect_peaks(pattern.two_theta_deg, pattern.intensity,
        prominence_fraction=.05, smoothing=False, min_separation_deg=.2)
    if len(candidates) != len(CENTERS) or not np.allclose(np.sort(candidates), CENTERS, atol=.01):
        raise AssertionError(f"Detected {candidates}; expected the six declared synthetic reflections.")
    result = analyze_peaks(pattern, candidates, WAVELENGTH_NM, profile=profile,
        shape_factor=K, instrument=_instrument(profile) if instrument is None else instrument,
        same_phase_confirmed=True, size_dominated=microstrain == 0,
        isolated_confirmed=True, window_half_width=None if automatic_window else 1.2)
    return pattern, candidates, baseline, result


def run():
    from xrd.io import read_pattern
    from xrd.peak_detection import detect_peaks
    from xrd.batch_analysis import analyze_peaks
    from physics.williamson_hall import williamson_hall
    OUT.mkdir(exist_ok=True)
    report = {"run_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"platform": platform.platform(), "python": platform.python_version(), "numpy": np.__version__},
        "synthetic_protocol": {"source": "Independent scalar equations in validation/multi_peak_workflows.py",
            "data_kind": "synthetic", "material": None, "note": "Six analytical independent reflections with a shared isotropic size/strain law; no crystal structure or real phase is asserted.",
            "size_nm": SIZE_NM, "wavelength_nm": WAVELENGTH_NM, "K": K,
            "centers_deg": list(CENTERS), "instrument_fwhm_deg": INSTRUMENT_DEG,
            "step_deg": .005, "noise": "none; cross-peak Lorentzian tails remain present"},
        "synthetic": {}, "invalid_cases": {}}
    plot_data = {}
    for profile, strain in [("Gaussian", 0.), ("Lorentzian", STRAIN)]:
        content, oracle = synthetic_csv(profile, strain)
        fixture_name = f"multi_peak_{profile.lower()}_synthetic.csv"
        (OUT / fixture_name).write_bytes(content)
        (ROOT / "examples" / fixture_name).write_bytes(content)
        fixture_metadata = {"data_kind": "synthetic", "experimental": False,
            "source": "Independent scalar-formula oracle; validation/multi_peak_workflows.py",
            "profile": profile, "known_size_nm": SIZE_NM, "microstrain": strain,
            "wavelength_nm": WAVELENGTH_NM, "wavelength_angstrom": WAVELENGTH_NM * 10,
            "shape_factor": K, "instrument_fwhm_deg": INSTRUMENT_DEG,
            "instrument_reference": _instrument(profile)["reference"],
            "geometry": "Synthetic powder-like independent reflections on a 2theta axis; no experimental acquisition",
            "material": None, "same_phase_assumption": "All six synthetic reflections explicitly share one isotropic size/strain law; not a real phase identification.",
            "centers_deg": list(CENTERS), "point_count": 16001,
            "fit_window_half_width_deg": 1.2, "noise": "none",
            "sha256": hashlib.sha256(content).hexdigest(), "oracle": oracle}
        (ROOT / "examples" / fixture_name).with_suffix(".json").write_text(json.dumps(fixture_metadata, indent=2) + "\n")
        pattern, candidates, baseline, result = _core(content, profile, microstrain=strain)
        sizes = [p["size_nm"] for p in result["peaks"] if p.get("size_nm") is not None]
        if len(sizes) != len(CENTERS):
            raise AssertionError(f"Expected all six fixture widths to be usable: {result}")
        summary = {"fixture_file": fixture_name, "oracle": oracle,
            "detected_count": len(candidates), "analysis": result}
        if profile == "Gaussian":
            errors = [abs(value - SIZE_NM) for value in sizes]
            summary["scherrer_error_nm"] = {"MAE": float(np.mean(errors)),
                "RMSE": float(np.sqrt(np.mean(np.square(errors)))), "sample_count": len(errors)}
            if max(errors) > .05:
                raise AssertionError(f"Gaussian known-size recovery exceeded .05 nm: {errors}")
            if result["wh"].get("result") is not None:
                raise AssertionError("Gaussian breadths incorrectly passed the additive-Lorentzian W-H gate.")
        else:
            wh = result["wh"].get("result")
            if wh is None:
                raise AssertionError(f"Corrected Lorentzian fixture did not yield W-H: {result['wh']}")
            summary["wh_error"] = {"size_absolute_nm": abs(wh["size_nm"] - SIZE_NM),
                "microstrain_absolute": abs(wh["microstrain"] - STRAIN)}
            if abs(wh["size_nm"] - SIZE_NM) / SIZE_NM > .01 or abs(wh["microstrain"] - STRAIN) > 1e-5:
                raise AssertionError(f"Lorentzian W-H recovery out of declared tolerance: {wh}")
            # Size/strain mixing must not make per-peak Scherrer a true-size benchmark.
            summary["scherrer_interpretation"] = "Apparent per-peak sizes retain the known strain contribution and are not estimates of the true size alone."
        _, _, _, automatic = _core(content, profile, microstrain=strain, automatic_window=True)
        summary["automatic_window_analysis"] = automatic
        report["synthetic"][profile] = summary
        plot_data[profile] = (pattern, candidates, baseline, result)

    content, _ = synthetic_csv("Lorentzian", STRAIN)
    pattern, candidates, _, _ = _core(content, "Lorentzian", microstrain=STRAIN)
    excessive = {**_instrument("Lorentzian"), "fwhm_deg": 2.}
    invalid = analyze_peaks(pattern, candidates, WAVELENGTH_NM, profile="Lorentzian",
        instrument=excessive, same_phase_confirmed=True, isolated_confirmed=True, window_half_width=1.2)
    if any(p.get("size_nm") is not None for p in invalid["peaks"]):
        raise AssertionError("Unresolved instrument correction produced a size.")
    report["invalid_cases"]["observed_not_wider_than_instrument"] = invalid
    insufficient = analyze_peaks(pattern, np.sort(candidates)[:2], WAVELENGTH_NM,
        profile="Lorentzian", instrument=_instrument("Lorentzian"),
        same_phase_confirmed=True, isolated_confirmed=True, window_half_width=1.2)
    if insufficient["wh"].get("result") is not None:
        raise AssertionError("Two reflections incorrectly enabled W-H.")
    report["invalid_cases"]["only_two_reflections"] = insufficient["wh"]
    # Construct a positive breadth vector whose exact regression intercept is negative.
    angles = np.array([30., 50., 70., 90.])
    radians = np.deg2rad(angles / 2)
    widths = np.rad2deg((-.0002 + .0005 * 4 * np.sin(radians)) / np.cos(radians))
    try:
        williamson_hall(angles, widths, WAVELENGTH_NM, K)
    except ValueError as exc:
        report["invalid_cases"]["nonpositive_wh_intercept"] = {"rejected": True, "reason": str(exc)}
    else:
        raise AssertionError("Nonpositive W-H intercept produced a valid size.")

    # Wavelength/geometry are sourced from the released experimental sidecar.
    metadata = json.loads((ROOT / "examples/nist_srm1979_5866_experimental.json").read_text())
    experimental = (ROOT / "examples/nist_srm1979_5866_experimental.csv").read_bytes()
    if hashlib.sha256(experimental).hexdigest() != metadata["csv_sha256"]:
        raise AssertionError("NIST experimental data changed from the pinned source export.")
    measured = read_pattern(experimental, source="Experimental NIST SRM1979 run5866 bottle22; DOI10.18434/M32269")
    real_candidates, real_baseline = detect_peaks(measured.two_theta_deg, measured.intensity,
        prominence_fraction=.025, smoothing=True, smoothing_window=11, min_separation_deg=.12)
    real_result = analyze_peaks(measured, real_candidates, metadata["wavelength_nm"],
        profile="Lorentzian", shape_factor=.9, instrument={"mode": "unknown"},
        same_phase_confirmed=False, size_dominated=False, isolated_confirmed=True)
    if real_result["wh"].get("result") is not None:
        raise AssertionError("NIST without a matching numerical instrument correction incorrectly produced W-H size.")
    report["experimental"] = {"source": metadata["dataset_doi"], "csv_sha256": metadata["csv_sha256"],
        "metadata": metadata, "detected_count": len(real_candidates), "analysis": real_result,
        "interpretation": "Exploratory apparent Scherrer estimates under inspected single-peak, Lorentzian/FWHM/K=.9 assumptions only. Instrument profile, size dominance and independent matching size truth are unavailable; no experimental accuracy metric is calculated. Some automatically proposed windows may be rejected.",
        "ground_truth_nm": None, "MAE_nm": None, "RMSE_nm": None,
        "ML": "Existing unvalidated Spinel upload predictions remain blocked."}
    plot_data["Experimental"] = (measured, real_candidates, real_baseline, real_result)

    # Warm the complete CSV parser->detection->fit->correction->calculation loop,
    # then repeat; this is explicitly not a browser responsiveness measurement.
    _core(content, "Lorentzian", microstrain=STRAIN)
    times = []
    for _ in range(5):
        start = perf_counter(); _core(content, "Lorentzian", microstrain=STRAIN)
        times.append(perf_counter() - start)
    report["performance"] = {"scope": "Warm synthetic CSV parse + background/detection + six fits + correction + physics; excludes browser rendering/network", "runs_s": times,
        "median_s": float(np.median(times))}
    (OUT / "multi_peak_workflows.json").write_text(json.dumps(_jsonable(report), indent=2, allow_nan=False) + "\n")

    with (OUT / "multi_peak_experimental_peaks.csv").open("w", newline="") as handle:
        fields = ["candidate_deg", "center_deg", "observed_fwhm_deg", "instrument_fwhm_deg", "sample_fwhm_deg", "size_nm", "status", "warnings"]
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader()
        for peak in real_result["peaks"]:
            row = {key: peak.get(key) for key in fields}; row["warnings"] = "; ".join(row["warnings"] or [])
            writer.writerow(row)
    _plots(plot_data)
    print(json.dumps({"Gaussian": report["synthetic"]["Gaussian"]["scherrer_error_nm"],
        "Lorentzian_WH": report["synthetic"]["Lorentzian"]["wh_error"],
        "experimental_detected": len(real_candidates), "experimental_summary": real_result["summary"],
        "experimental_WH": real_result["wh"]["status"], "warm_median_s": report["performance"]["median_s"]}, indent=2))
    return _jsonable(report)


def _plots(plot_data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for axis, key in zip(axes[0], ["Gaussian", "Lorentzian"]):
        pattern, candidates, _, result = plot_data[key]
        axis.plot(pattern.two_theta_deg, pattern.intensity, linewidth=.7, label="Supplied synthetic intensity")
        for row in result["peaks"]:
            fit = row.get("fit")
            if fit is not None:
                axis.plot(fit.x, fit.fitted, linewidth=1)
        axis.set(title=f"{key} analytical fixture · six fitted reflections", xlabel="2θ (degrees)", ylabel="Intensity (a.u.)")
    wh = plot_data["Lorentzian"][3]["wh"]["result"]
    x, y = np.asarray(wh["x"]), np.asarray(wh["y"])
    axes[1, 0].plot(x, y, "o", label="Instrument-corrected Lorentzian widths")
    order = np.argsort(x)
    axes[1, 0].plot(x[order], np.asarray(wh["fitted"])[order], label="Uniform-deformation regression")
    axes[1, 0].set(title=f"Synthetic W-H: D={wh['size_nm']:.3f} nm; ε={wh['microstrain']:.6f}", xlabel="4 sin θ (dimensionless)", ylabel="β sample cos θ (radians)")
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].axhline(0, color="black", linewidth=.5)
    axes[1, 1].plot(x, y - np.asarray(wh["fitted"]), "o")
    axes[1, 1].set(title="Synthetic W-H regression residuals", xlabel="4 sin θ", ylabel="Observed − fitted (radians)")
    fig.suptitle("Synthetic independent scalar-oracle validation, λ=.15406 nm, K=.9, known instrument=.07°")
    fig.savefig(OUT / "multi_peak_synthetic_validation.png", dpi=160); plt.close(fig)
    pattern, candidates, baseline, result = plot_data["Experimental"]
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
    axes[0].plot(pattern.two_theta_deg, pattern.intensity, linewidth=.6, label="Experimental measured intensity")
    axes[0].plot(pattern.two_theta_deg, baseline, linewidth=.7, label="Detection-only baseline")
    heights = np.interp(candidates, pattern.two_theta_deg, pattern.intensity)
    axes[0].plot(candidates, heights, "x", label="Automatically proposed peaks")
    axes[0].set(xlabel="2θ (degrees)", ylabel="Intensity (a.u.)", title="NIST SRM1979 ZnO · APS11-BM · run5866 bottle22 · λ=.041419 nm")
    axes[0].legend(fontsize=8)
    accepted = [r for r in result["peaks"] if r.get("size_nm") is not None]
    axes[1].plot([r["center_deg"] for r in accepted], [r["size_nm"] for r in accepted], "o")
    axes[1].set(xlabel="Fitted 2θ (degrees)", ylabel="Apparent Scherrer D (nm)", title="Exploratory only: unknown instrument response and strain/defect contributions; not grain size")
    fig.savefig(OUT / "multi_peak_experimental_analysis.png", dpi=160); plt.close(fig)


if __name__ == "__main__":
    run()
