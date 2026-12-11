"""Paired monochromatic Voigt line profiles for the NSLS X3B1 ceria recipe."""

import numpy as np
from scipy.optimize import curve_fit

from physics.scherrer import scherrer_size_nm
from xrd.ceria import _peak, _voigt_fwhm


# Cubic fluorite positions from COD 9009008, a = 5.411 Å. Degenerate
# reflections appear as one observed group. Only these groups are attempted.
REFLECTIONS = (
    ("111", 3), ("200", 4), ("220", 8), ("311", 11), ("222", 12),
    ("400", 16), ("331", 19), ("420", 20), ("422", 24), ("333/511", 27),
    ("440", 32), ("531", 35), ("442/600", 36), ("620", 40), ("533", 43),
    ("622", 44), ("444", 48),
)
SAMPLE_HALF_WINDOW_DEG = .45
REFERENCE_HALF_WINDOW_DEG = .08
MAX_WEIGHTED_RESIDUAL_RMS = 3.
MIN_FWHM_POINTS = 5
MAX_2THETA_CENTER_DIFFERENCE_DEG = .06


def _native_scan(table, label):
    data = np.asarray(table, dtype=float)
    if data.ndim != 2 or data.shape[1] != 3 or len(data) < 12:
        raise ValueError(f"{label} scan needs 2θ in degrees, intensity, and counting standard deviation.")
    angles, intensity, errors = data.T
    if (not np.isfinite(data).all() or np.any(errors <= 0) or np.max(intensity) <= 0
            or angles[0] <= 0 or angles[-1] >= 180 or np.any(np.diff(angles) <= 0)):
        raise ValueError(f"{label} scan needs increasing 2θ, a finite positive signal, and positive counting errors.")
    return data


def _fit_window(table, nominal, half_window, *, reference):
    selected = table[np.abs(table[:, 0] - nominal) <= half_window]
    if len(selected) < 12:
        raise ValueError("Too few native points for a peak fit and background.")

    angles, observed, errors = selected.T
    offsets = angles - nominal
    step = float(np.median(np.diff(angles)))
    minimum_width = step / 50
    maximum_width = half_window / 2
    peak_offset = np.clip(offsets[np.argmax(observed)], -.9 * maximum_width, .9 * maximum_width)
    initial_widths = (.002, .001) if reference else (.02, .02)
    sigma_guess, gamma_guess = np.clip(initial_widths, 2 * minimum_width, .9 * maximum_width)
    params, covariance = curve_fit(
        _peak, offsets, observed,
        p0=(peak_offset, np.ptp(observed), sigma_guess, gamma_guess, np.min(observed), 0.),
        bounds=([-maximum_width, 0., minimum_width, minimum_width, -np.inf, -np.inf],
                [maximum_width, np.inf, maximum_width, maximum_width, np.inf, np.inf]),
        sigma=errors, absolute_sigma=True, maxfev=2000,
    )
    offset, height, sigma, gamma, _, _ = params
    components_resolved = (np.isfinite(covariance).all() and abs(offset) < .999 * maximum_width
                           and min(sigma, gamma) > 1.001 * minimum_width and max(sigma, gamma) < .999 * maximum_width)
    center = float(nominal + offset)
    fwhm = float(_voigt_fwhm(sigma, gamma))
    fitted = _peak(offsets, *params)
    residual = observed - fitted
    inside = np.abs(angles - center) <= fwhm / 2
    points_in_fwhm = int(inside.sum())
    half_width_points = np.r_[center - fwhm / 2, angles[inside], center + fwhm / 2]
    return {
        "center_deg": center, "fwhm_deg": fwhm, "sigma_deg": float(sigma), "gamma_deg": float(gamma),
        "points": len(selected), "points_in_fwhm": points_in_fwhm,
        "weighted_residual_rms": float(np.sqrt(np.mean((residual / errors) ** 2))),
        "peak_height_to_error": float(height / np.median(errors)),
        "largest_fwhm_gap_fraction": float(np.max(np.diff(half_width_points)) / fwhm),
        "has_peak_tails": bool(min(center - angles[0], angles[-1] - center) >= fwhm),
        "components_resolved": bool(components_resolved),
        "angle_deg": angles.tolist(), "observed": observed.tolist(), "fitted": fitted.tolist(),
        "residual": residual.tolist(), "counting_esd": errors.tolist(),
    }


def _fit_blockers(fit, label):
    blockers = []
    if not fit["components_resolved"]:
        blockers.append(f"{label} fit reached a Voigt parameter limit or could not resolve both components.")
    if fit["weighted_residual_rms"] > MAX_WEIGHTED_RESIDUAL_RMS:
        blockers.append(f"{label} weighted residual RMS is {fit['weighted_residual_rms']:.2f}, above the screening limit of {MAX_WEIGHTED_RESIDUAL_RMS:g}.")
    if fit["points_in_fwhm"] < MIN_FWHM_POINTS or fit["largest_fwhm_gap_fraction"] > .25:
        blockers.append(f"{label} has too few well-spaced acquired points across its FWHM.")
    if not fit["has_peak_tails"]:
        blockers.append(f"{label} window does not contain both peak tails.")
    if fit["peak_height_to_error"] < 10:
        blockers.append(f"{label} peak is too weak relative to the counting errors.")
    return blockers


def analyze_paired_profiles(sample, reference, wavelength_angstrom, *, shape_factor=1.0):
    """Fit the X3B1 ceria recipe on two native grids with stated counting errors.

    Pair and instrument identity are caller responsibilities. The shape factor
    defaults to 1 to match the reviewed exploratory X3B1 method. The weighted
    residual cutoff screens gross model mismatch and does not validate accuracy.
    """
    sample = _native_scan(sample, "Sample")
    reference = _native_scan(reference, "Reference")
    if not np.isfinite(wavelength_angstrom) or wavelength_angstrom <= 0:
        raise ValueError("Supply the verified wavelength in angstroms.")
    if not np.isfinite(shape_factor) or shape_factor <= 0:
        raise ValueError("Shape factor must be positive and finite.")

    overlap = [float(max(sample[0, 0], reference[0, 0])), float(min(sample[-1, 0], reference[-1, 0]))]
    bragg_sines = wavelength_angstrom * np.sqrt([n for _, n in REFLECTIONS]) / (2 * 5.411)
    accessible = bragg_sines < 1
    anchors = [reflection for reflection, in_range in zip(REFLECTIONS, accessible) if in_range]
    positions = 2 * np.rad2deg(np.arcsin(bragg_sines[accessible]))
    reflections = []
    sizes = []
    for index, ((hkl, _), nominal) in enumerate(zip(anchors, positions)):
        nominal = float(nominal)
        row = {"reflection": hkl, "nominal_deg": nominal, "status": "Excluded", "reason": "",
               "sample": None, "reference": None, "corrected_fwhm_deg": None, "size_nm": None}
        reflections.append(row)
        if nominal - SAMPLE_HALF_WINDOW_DEG < overlap[0] or nominal + SAMPLE_HALF_WINDOW_DEG > overlap[1]:
            row["reason"] = "A complete pair of fit windows is outside the shared sample and reference coverage."
            continue
        neighbors = np.delete(positions, index)
        if np.any(np.abs(neighbors - nominal) <= 2 * SAMPLE_HALF_WINDOW_DEG):
            row["reason"] = "Fit window overlaps a neighboring ceria reflection window in this recipe."
            continue
        try:
            row["sample"] = sample_fit = _fit_window(sample, nominal, SAMPLE_HALF_WINDOW_DEG, reference=False)
            row["reference"] = reference_fit = _fit_window(reference, nominal, REFERENCE_HALF_WINDOW_DEG, reference=True)
        except (RuntimeError, ValueError, FloatingPointError) as exc:
            row["reason"] = f"A Voigt peak fit was not resolved. {exc}"
            continue
        blockers = _fit_blockers(sample_fit, "Sample") + _fit_blockers(reference_fit, "Reference")
        center_difference = abs(sample_fit["center_deg"] - reference_fit["center_deg"])
        if center_difference > MAX_2THETA_CENTER_DIFFERENCE_DEG:
            blockers.append(f"The fitted centers differ by {center_difference:.3f}° 2θ, beyond the matching tolerance.")
        gaussian_variance = sample_fit["sigma_deg"] ** 2 - reference_fit["sigma_deg"] ** 2
        gamma = sample_fit["gamma_deg"] - reference_fit["gamma_deg"]
        row.update(center_difference_deg=center_difference, corrected_variance_deg2=gaussian_variance,
                   corrected_gamma_deg=gamma)
        if gaussian_variance <= 0 or gamma <= 0:
            blockers.append("Both sample Voigt components must exceed their reference values for a resolved correction.")
        if blockers:
            row["reason"] = " ".join(blockers)
            continue

        corrected = float(_voigt_fwhm(np.sqrt(gaussian_variance), gamma))
        size = float(scherrer_size_nm(sample_fit["center_deg"], corrected, wavelength_angstrom / 10, shape_factor))
        row.update(status="Used", corrected_fwhm_deg=corrected, size_nm=size)
        sizes.append(size)

    warnings = ["Apparent Scherrer size assumes size accounts for the corrected broadening. Microstrain and residual reference effects can bias it."]
    if len(sizes) < 3:
        warnings.append("Fewer than three reflection pairs passed screening. Review the excluded peaks before interpreting a size.")
    return {
        "size_nm": float(np.median(sizes)) if sizes else None,
        "profile": "Voigt", "category": "Preliminary estimate" if sizes else "Insufficient information",
        "shape_factor": float(shape_factor), "reflection_count": len(sizes), "reflections": reflections,
        "overlap_deg": overlap if overlap[0] < overlap[1] else None,
        "fit_settings": {"sample_half_window_deg": SAMPLE_HALF_WINDOW_DEG, "reference_half_window_deg": REFERENCE_HALF_WINDOW_DEG,
                         "max_weighted_residual_rms": MAX_WEIGHTED_RESIDUAL_RMS, "min_fwhm_points": MIN_FWHM_POINTS,
                         "max_center_difference_deg": MAX_2THETA_CENTER_DIFFERENCE_DEG},
        "wh": {"status": "unavailable", "size_nm": None, "microstrain": None,
               "reason": "The corrected profiles combine Gaussian and Lorentzian widths. The linear Williamson–Hall model here needs additive Lorentzian widths from at least three isolated reflections. Use a verified mixed-profile size–strain model or a scan and calibration that justify the Lorentzian assumptions."},
        "warnings": warnings,
    }
