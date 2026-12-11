"""Reproduce paired Cu K-alpha CeO2 round-robin line-profile fits.

Download the eight original .xy files from the organizer's data page, then run
python -m validation.refine_ceria_cu --sources path/to/downloads
"""

import argparse
import csv
import json
from pathlib import Path
from platform import python_version

import numpy as np
import scipy
from scipy.optimize import least_squares
from scipy.special import voigt_profile
from scipy.stats import linregress, t

from physics.scherrer import scherrer_size_nm
from xrd.ceria import _voigt_fwhm
from xrd.ceria_cu import (
    ARTIFACTS, ASSETS, DATASET_URL, DOUBLET_RATIOS, GEOMETRY, PAPER_URL, SOURCE_DIGESTS, SOURCE_PAIRS, SOURCE_URL,
    RECORDED_SCHERRER_SHAPE_FACTOR as SHAPE_FACTOR, WAVELENGTHS_ANGSTROM, load_source_scans, sha256,
)


CELL_A_SEED_ANGSTROM = 5.411
REFLECTIONS = (
    ("111", 3), ("200", 4), ("220", 8), ("311", 11), ("222", 12),
    ("400", 16), ("331", 19), ("420", 20), ("422", 24), ("511 / 333", 27),
    ("440", 32), ("531", 35), ("442 / 600", 36), ("620", 40), ("533", 43), ("622", 44),
)
DATASETS = (
    ("le_mans", "Le Mans · Cu Kα doublet", SOURCE_PAIRS["le_mans"]),
    ("birmingham", "Birmingham · Cu Kα₁ with residual Kα₂", SOURCE_PAIRS["birmingham"]),
)
WINDOW_DEG = 1.10
WINDOW_CHECKS_DEG = (0.90, 1.30)


def _read_scan(name, content):
    # The original Birmingham broad range 3 repeats its header once internally.
    lines = content.decode("ascii").splitlines()
    data = np.loadtxt([line for line in lines[2:] if line.strip() and line not in lines[:2]])
    if (data.ndim != 2 or data.shape[1] != 2 or not np.isfinite(data).all()
            or np.any(np.diff(data[:, 0]) <= 0) or np.any(data[:, 1] < 0)):
        raise ValueError(f"{name} does not contain ordered 2θ and nonnegative counts.")
    return data


def _angle(norm_squared):
    spacing = CELL_A_SEED_ANGSTROM / np.sqrt(norm_squared)
    return np.rad2deg(2 * np.arcsin(np.asarray(WAVELENGTHS_ANGSTROM) / (2 * spacing)))


def _peak_fit(data, primary, separation, ratio, window, reference):
    lower, upper = window
    x, counts = data[(data[:, 0] >= lower) & (data[:, 0] <= upper)].T
    if len(x) < 25 or x[0] > primary - .50 or x[-1] < primary + separation + .50:
        raise ValueError("Incomplete peak window on this wavelength grid.")
    dx = np.median(np.diff(x))
    offsets = x - primary
    noise = np.sqrt(np.maximum(counts, 1.0))
    edge = max(3, len(x) // 10)
    background = np.median(np.r_[counts[:edge], counts[-edge:]])
    height = float(np.max(counts) - background)
    if height < 10 * np.sqrt(max(1., background)):
        raise ValueError("Peak signal is too weak for paired width correction.")

    def profile(pars):
        center, amp, sigma, gamma, baseline, slope = pars
        first = voigt_profile(offsets - center, sigma, gamma)
        second = voigt_profile(offsets - center - separation, sigma, gamma)
        return amp * (first + ratio * second) / voigt_profile(0, sigma, gamma) + baseline + slope * offsets

    def residual(pars):
        return (profile(pars) - counts) / noise

    width_guess = (.035, .025) if reference else (.08, .10)
    fit = least_squares(
        residual, [np.clip(offsets[np.argmax(counts)], -.20, .20), height, *width_guess, background, 0.],
        bounds=([-.25, 0, 1e-6, 1e-6, -np.inf, -np.inf], [.25, np.inf, .45, .70, np.inf, np.inf]),
        max_nfev=1000, x_scale="jac",
    )
    if not fit.success or np.any(fit.active_mask[:4]):
        raise ValueError("The peak center, amplitude or width reached a fit boundary.")
    center, amp, sigma, gamma, _, _ = fit.x
    predicted = profile(fit.x)
    weighted_rss = float(np.sum(fit.fun ** 2))
    normalizer = float(np.sum((counts / noise) ** 2))
    fwhm = _voigt_fwhm(sigma, gamma)
    normalized_rms = float(np.sqrt(np.mean((predicted - counts) ** 2)) / amp)
    if fwhm / dx < 4 or normalized_rms > .075:
        raise ValueError("Peak is undersampled or lacks a satisfactory local profile fit.")
    return {
        "center_deg": float(primary + center), "sigma_deg": float(sigma), "gamma_deg": float(gamma),
        "fwhm_deg": float(fwhm), "step_deg": float(dx), "points": len(x),
        "weighted_rss": weighted_rss, "weighted_normalizer": normalizer,
        "rwp_percent": float(100 * np.sqrt(weighted_rss / normalizer)),
        "residual_rms_counts": float(np.sqrt(np.mean((predicted - counts) ** 2))),
        "profile": np.column_stack((x, counts, predicted, counts - predicted)),
    }


def _fit_pairs(scans, ratio, half_width):
    rows = []
    failures = []
    angles = [_angle(norm) for _, norm in REFLECTIONS]
    for index, ((hkl, _), (primary, secondary)) in enumerate(zip(REFLECTIONS, angles)):
        lower, upper = primary - half_width, secondary + half_width
        if index:
            lower = max(lower, (angles[index - 1][1] + primary) / 2)
        if index + 1 < len(angles):
            upper = min(upper, (secondary + angles[index + 1][0]) / 2)
        pair = next(((s, r) for s, r in scans if max(s[0, 0], r[0, 0]) <= lower
                     and min(s[-1, 0], r[-1, 0]) >= upper), None)
        if pair is None:
            failures.append({"reflection": hkl, "reason": "Outside a complete matched scan window."})
            continue
        try:
            sample = _peak_fit(pair[0], primary, secondary - primary, ratio, (lower, upper), False)
            reference = _peak_fit(pair[1], primary, secondary - primary, ratio, (lower, upper), True)
        except ValueError as exc:
            failures.append({"reflection": hkl, "reason": str(exc)})
            continue
        gaussian_difference = sample["sigma_deg"] ** 2 - reference["sigma_deg"] ** 2
        lorentz_difference = sample["gamma_deg"] - reference["gamma_deg"]
        if lorentz_difference <= 0:
            failures.append({"reflection": hkl, "reason": "Lorentzian sample broadening did not exceed the reference."})
            continue
        theta = np.deg2rad(sample["center_deg"] / 2)
        fwhm = _voigt_fwhm(np.sqrt(gaussian_difference), lorentz_difference) if gaussian_difference >= 0 else None
        peak_size = (scherrer_size_nm(sample["center_deg"], fwhm, WAVELENGTHS_ANGSTROM[0] / 10, SHAPE_FACTOR)
                     if fwhm is not None else None)
        rows.append({
            "reflection": hkl, "nominal_ka1_deg": float(primary), "nominal_ka2_deg": float(secondary),
            "sample": sample, "reference": reference,
            "instrument_corrected_variance_deg2": float(gaussian_difference),
            "instrument_corrected_gamma_deg": float(lorentz_difference),
            "instrument_corrected_fwhm_deg": fwhm,
            "apparent_size_nm": peak_size,
            "scaled_variance_deg2": float(gaussian_difference * np.cos(theta) ** 2),
            "scaled_gamma_deg": float(lorentz_difference * np.cos(theta)),
        })
    return rows, failures


def _strain_trend(rows):
    theta = np.deg2rad([row["sample"]["center_deg"] / 2 for row in rows])
    regression = linregress(np.sin(theta) ** 2, [row["scaled_variance_deg2"] for row in rows])
    margin = t.ppf(.975, len(rows) - 2) * regression.stderr
    return float(regression.slope), [float(regression.slope - margin), float(regression.slope + margin)]


def _size_from_peaks(rows):
    sigma0 = np.sqrt(max(0., np.median([row["scaled_variance_deg2"] for row in rows])))
    gamma0 = np.median([row["scaled_gamma_deg"] for row in rows])
    # Both component widths already contain the cos(theta) multiplier from Scherrer's equation.
    scaled_fwhm = np.deg2rad(_voigt_fwhm(sigma0, gamma0))
    return float(SHAPE_FACTOR * (WAVELENGTHS_ANGSTROM[0] / 10) / scaled_fwhm)


def _dataset_result(dataset, scans_by_name):
    identifier, label, file_pairs = dataset
    ratio = DOUBLET_RATIOS[identifier]
    scans = [(scans_by_name[sample], scans_by_name[reference]) for sample, reference in file_pairs]
    rows, failures = _fit_pairs(scans, ratio, WINDOW_DEG)
    if len(rows) < 6:
        raise ValueError(f"{label} has too few matched resolved reflections for a size comparison.")
    checks = [(width, _fit_pairs(scans, ratio, width)[0]) for width in WINDOW_CHECKS_DEG]
    if any(len(selected) < 6 for _, selected in checks):
        raise ValueError(f"{label} does not have enough peaks for the window sensitivity check.")
    sensitivity = [{"half_window_deg": width, "size_nm": _size_from_peaks(selected),
                    "n_reflections": len(selected)} for width, selected in checks]
    slope, slope_interval = _strain_trend(rows)
    window_trends = [_strain_trend(selected)[1] for _, selected in checks]
    resolves_strain = all(interval[0] > 0 for interval in [slope_interval, *window_trends])
    if resolves_strain:
        status = "angular trend detected"
        reason = ("The positive Gaussian angular trend persisted across window choices. This model-based "
                  "trend also responds to instrument or line-shape mismatch. The size remains an apparent size.")
    else:
        status = "not resolved"
        reason = ("The corrected Gaussian width does not show a positive strain trend with a 95% interval "
                  "above zero across the fit-window checks. A zero or unresolved trend is not proof of zero strain.")
    rng = np.random.default_rng(534)
    sizes = [_size_from_peaks([rows[i] for i in rng.integers(len(rows), size=len(rows))]) for _ in range(2000)]
    angle_range = [float(min(sample[0, 0] for sample, _ in scans)),
                   float(max(sample[-1, 0] for sample, _ in scans))]
    file_info = [
        {"series": series, "filename": name, "url": SOURCE_URL + name,
         "range_deg": [float(table[0, 0]), float(table[-1, 0])],
         "step_deg": float(np.round(np.median(np.diff(table[:, 0])), 6)), "points": len(table)}
        for names, tables in zip(file_pairs, scans)
        for series, name, table in zip(("sample", "reference"), names, tables)
    ]
    fit_metrics = {
        f"{series}_rwp_percent": float(100 * np.sqrt(sum(row[series]["weighted_rss"] for row in rows)
                                                      / sum(row[series]["weighted_normalizer"] for row in rows)))
        for series in ("sample", "reference")
    }
    report = {
        "id": identifier, "label": label, "geometry": GEOMETRY,
        "wavelengths_angstrom": list(WAVELENGTHS_ANGSTROM), "doublet_ratio": ratio,
        "angular_range_deg": angle_range, "source_files": file_info,
        "size_nm": _size_from_peaks(rows),
        "size_interval_nm": [float(value) for value in np.percentile(sizes, (2.5, 97.5))],
        "window_sensitivity": sensitivity, "n_reflections": len(rows),
        "reflections": [row["reflection"] for row in rows], "excluded_reflections": failures,
        "strain": {"status": status, "reason": reason,
                   "gaussian_trend_slope_deg2": slope, "slope_interval_deg2": slope_interval,
                   "apparent_gaussian_rms_microstrain": float(np.deg2rad(np.sqrt(slope)) / 2)
                   if resolves_strain else None},
        "fit_metrics": fit_metrics,
    }
    return report, rows


def _write_artifacts(output, results):
    profiles = []
    diagnostics = []
    for report, rows in results:
        identifier = report["id"]
        for row in rows:
            diagnostic = {"dataset_id": identifier, **{k: v for k, v in row.items() if k not in ("sample", "reference")}}
            for series in ("sample", "reference"):
                fit = row[series]
                for key, value in fit.items():
                    if key not in ("profile", "weighted_rss", "weighted_normalizer"):
                        diagnostic[f"{series}_{key}"] = value
                profiles.extend((identifier, row["reflection"], series, *(f"{value:.7f}" for value in point))
                                for point in fit["profile"])
            diagnostics.append(diagnostic)

    diagnostic_path, profiles_path = (output / name for name in ARTIFACTS)
    with diagnostic_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(diagnostics[0]))
        writer.writeheader()
        writer.writerows(diagnostics)
    with profiles_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["dataset_id", "reflection", "series", "two_theta_deg", "observed_counts",
                         "fitted_counts", "residual_counts"])
        writer.writerows(profiles)
    return {path.name: sha256(path.read_bytes()) for path in (diagnostic_path, profiles_path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", required=True, type=Path, help="Directory with the published .xy files.")
    parser.add_argument("--out", type=Path, default=ASSETS, help="Output directory for report and diagnostics.")
    args = parser.parse_args()
    scans = {name: _read_scan(name, content) for name, content in load_source_scans(args.sources).items()}
    results = [_dataset_result(dataset, scans) for dataset in DATASETS]
    args.out.mkdir(parents=True, exist_ok=True)
    artifact_digests = _write_artifacts(args.out, results)
    report = {
        "schema_version": 1,
        "method": ("Paired Cu Kα doublet-aware Voigt fits on the measured angle grids. Subtract the annealed "
                   "reference Gaussian variance and Lorentzian half-width reflection by reflection."),
        "size_definition": (f"Apparent FWHM-based Scherrer coherent-domain size with K = {SHAPE_FACTOR:.2f}, calculated from "
                            "the median corrected Voigt components scaled by cos θ. This size can include residual "
                            "strain broadening and differs from the publication's volume-weighted mean column length."),
        "reference": {"material": "Cubic CeO₂", "sample": "Broadened round-robin powder S1",
                      "instrument_profile": "Annealed round-robin powder S2 on each instrument",
                      "source_url": DATASET_URL, "article_url": PAPER_URL},
        "settings": {"primary_half_window_deg": WINDOW_DEG, "alternative_half_windows_deg": WINDOW_CHECKS_DEG,
                     "bootstrap_seed": 534, "bootstrap_draws": 2000,
                     "python": python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
        "datasets": [summary for summary, _ in results],
        "limitations": [
            "Both instruments measured the same powder. The two outputs are instrument checks for one sample.",
            "The annealed reference has finite breadth. Local symmetric Voigt fits do not model axial asymmetry, "
            "overlap tails or other instrument and sample effects exactly. Inspect the residuals.",
            "The two components of each doublet share fitted widths. Local count weights approximate Poisson "
            "statistics, and the reported weighted profile residuals apply to the fitted windows.",
            "The 95% reflection-resampling interval illustrates across-peak scatter for this specimen. It excludes "
            "systematic errors, shape-factor uncertainty, and uncertainties shared by the reflections.",
            "Gaussian angular trends assume isotropic widths, stable instrumental profiles and specified doublet ratios. "
            "Strain, size anisotropy and residual instrument effects may contribute to the same trend.",
        ],
        "file_sha256": SOURCE_DIGESTS,
        "artifact_sha256": artifact_digests,
    }
    (args.out / "refinement.json").write_text(json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
