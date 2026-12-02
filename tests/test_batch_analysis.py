"""Actual multi-reflection fits with independent scalar-formula fixtures."""
import math
import numpy as np
import pytest

from physics.units import wavelength_nm
from physics.williamson_hall import williamson_hall
from xrd.batch_analysis import analyze_peaks
from xrd.io import validate_pattern

ANGLES = np.array([25., 35., 47., 61., 77., 95.])


def pattern(profile="Gaussian", size=80., strain=0., instrument=.07):
    x = np.arange(15., 110., .005)
    y = 20. + .03 * (x - 50.)
    for i, angle in enumerate(ANGLES):
        theta = math.radians(angle / 2)
        size_width = math.degrees(.9 * .15406 / (size * math.cos(theta)))
        strain_width = math.degrees(4 * strain * math.tan(theta))
        if profile == "Gaussian":
            observed = math.sqrt(size_width**2 + instrument**2)
            contribution = np.exp(-4 * math.log(2) * ((x - angle) / observed)**2)
        else:
            observed = size_width + strain_width + instrument
            contribution = 1 / (1 + 4 * ((x - angle) / observed)**2)
        y = y + (1000 + 100 * i) * contribution
    return validate_pattern(x, y, source="Synthetic independent known size fixture; not experimental")


def calibration(profile, width=.07):
    return {"mode": "constant", "profile": profile, "fwhm_deg": width,
            "calibrated": True, "reference": "Known synthetic instrument width"}


@pytest.mark.parametrize("profile", ["Gaussian", "Lorentzian"])
def test_multiple_peak_known_size_and_profile_specific_correction(profile):
    result = analyze_peaks(pattern(profile), ANGLES, wavelength_nm(1.5406, "angstrom"),
        profile=profile, instrument=calibration(profile),
        size_dominated=True, isolated_confirmed=True)
    assert result["summary"]["count"] == len(ANGLES)
    # Lorentzian tails of other reflections are intentionally present; their
    # small local-background mismatch is not treated as exact-model accuracy.
    tolerance = 1e-6 if profile == "Gaussian" else .003
    assert result["summary"]["median_nm"] == pytest.approx(80., rel=tolerance)
    for row in result["peaks"]:
        assert row["fit"].usable
        assert row["observed_fwhm_deg"] > row["sample_fwhm_deg"]
        assert row["instrument_fwhm_deg"] == pytest.approx(.07)
        assert row["size_nm"] == pytest.approx(80., rel=tolerance)
    assert "confidence interval" in result["summary"]["interpretation"]


def test_fitted_lorentzian_size_strain_wh_recovers_both_quantities():
    result = analyze_peaks(pattern("Lorentzian", strain=.0004), ANGLES, .15406,
        profile="Lorentzian", instrument=calibration("Lorentzian"),
        same_phase_confirmed=True, isolated_confirmed=True)
    wh = result["wh"]
    assert wh["status"] == "available", wh["reason"]
    assert wh["result"]["size_nm"] == pytest.approx(80., rel=.005)
    assert wh["result"]["microstrain"] == pytest.approx(.0004, rel=.01)
    assert wh["result"]["n_reflections"] == 6
    assert np.max(np.abs(wh["result"]["residuals"])) < 1e-5
    assert all(row["status"] == "apparent Scherrer" for row in result["peaks"])
    assert result["summary"]["max_nm"] > result["summary"]["min_nm"]


def test_unknown_instrument_supports_only_uncorrected_apparent_scherrer():
    result = analyze_peaks(pattern(), ANGLES, .15406, isolated_confirmed=True)
    assert result["summary"]["count"] == 6
    assert result["summary"]["max_nm"] < 80.
    assert result["category"] == "Preliminary estimate"
    assert not result["instrument_corrected"]
    assert result["wh"]["status"] == "withheld"
    assert any("uncorrected" in note for note in result["warnings"])


def test_isolation_requires_explicit_confirmation_even_when_fit_is_good():
    result = analyze_peaks(pattern(), ANGLES, .15406, instrument=calibration("Gaussian"))
    assert result["summary"]["count"] == 0
    assert all(row["fit"].usable and row["status"] == "width only" for row in result["peaks"])
    assert all(row["size_nm"] is None for row in result["peaks"])


def test_invalid_instrument_correction_is_recorded_per_peak_not_forced():
    result = analyze_peaks(pattern("Lorentzian"), ANGLES, .15406, profile="Lorentzian",
        instrument=calibration("Lorentzian", 1.), isolated_confirmed=True,
        same_phase_confirmed=True)
    assert result["summary"]["count"] == 0
    assert not result["instrument_corrected"]
    assert all(row["size_nm"] is None and row["sample_fwhm_deg"] is None for row in result["peaks"])
    assert all(any("exceed" in warning for warning in row["warnings"]) for row in result["peaks"])
    assert result["wh"]["status"] == "withheld"


def test_angle_dependent_reference_is_bounded_and_never_extrapolated():
    info = {"mode": "table", "angles_deg": [30., 90.], "widths_deg": [.07, .07],
            "profile": "Gaussian", "calibrated": True, "reference": "Synthetic local reference"}
    result = analyze_peaks(pattern(), ANGLES, .15406, instrument=info,
        isolated_confirmed=True, size_dominated=True)
    assert result["summary"]["count"] == 4
    assert result["summary"]["median_nm"] == pytest.approx(80., rel=1e-6)
    for row in [result["peaks"][0], result["peaks"][-1]]:
        assert row["size_nm"] is None
        assert any("extrapolation" in note for note in row["warnings"])


@pytest.mark.parametrize("info", [
    {"mode": "constant", "fwhm_deg": .1, "profile": "Lorentzian"},
    {"mode": "constant", "fwhm_deg": -.1, "profile": "Gaussian"},
    {"mode": "constant", "fwhm_deg": .1, "profile": "Gaussian", "calibrated": True},
    {"mode": "constant", "fwhm_deg": .1, "profile": "Gaussian", "calibrated": True, "reference": None},
    {"mode": "table", "angles_deg": [40, 30], "widths_deg": [.1, .1], "profile": "Gaussian"},
])
def test_mismatched_or_malformed_calibration_is_rejected(info):
    with pytest.raises(ValueError):
        analyze_peaks(pattern(), ANGLES, .15406, instrument=info)


def test_wh_needs_three_same_phase_corrected_lorentzian_reflections():
    p = pattern("Lorentzian", strain=.0004)
    base = dict(profile="Lorentzian", instrument=calibration("Lorentzian"), isolated_confirmed=True)
    unidentified = analyze_peaks(p, ANGLES, .15406, **base)
    assert unidentified["wh"]["status"] == "withheld"
    assert "same identified phase" in unidentified["wh"]["reason"]
    two = analyze_peaks(p, [35., 77.], .15406, same_phase_confirmed=True, **base)
    assert two["summary"]["count"] == 2
    assert two["wh"]["status"] == "withheld"
    assert "At least three" in two["wh"]["reason"]


def test_assumed_instrument_width_does_not_claim_calibrated_wh():
    info = calibration("Lorentzian"); info["calibrated"] = False; info["reference"] = ""
    result = analyze_peaks(pattern("Lorentzian", strain=.0004), ANGLES, .15406,
        profile="Lorentzian", instrument=info, same_phase_confirmed=True, isolated_confirmed=True)
    assert result["wh"]["status"] == "available"
    assert result["wh"]["category"] == "Preliminary estimate"
    assert any("assumed correction" in note for note in result["wh"]["result"]["warnings"])


def test_wh_rejects_nonpositive_intercept_and_narrow_angular_range():
    angles = np.array([30., 50., 70., 100.]); theta = np.deg2rad(angles / 2)
    x = 4 * np.sin(theta)
    beta = np.rad2deg((.001 * x - .0001) / np.cos(theta))
    with pytest.raises(ValueError, match="Nonpositive"):
        williamson_hall(angles, beta)
    with pytest.raises(ValueError, match="angular span"):
        williamson_hall([30., 30.1, 30.2], [.2, .201, .202])


def test_wh_dominant_leverage_withholds_primary_size_but_retains_diagnostics():
    angles = np.array([30., 30.1, 30.2, 120.]); theta = np.deg2rad(angles / 2)
    beta = np.rad2deg((.9 * .15406 / 80 + .001 * 4 * np.sin(theta)) / np.cos(theta))
    result = williamson_hall(angles, beta)
    assert result["size_nm"] is None
    assert not result["size_justified"]
    assert result["conditional_size_nm"] == pytest.approx(80)
    assert result["diagnostics"]["dominant_leverage"]
    assert result["n_reflections"] == 4
    assert len(result["residuals"]) == 4


def test_wh_weak_positive_intercept_is_not_promoted_to_a_size():
    angles = np.array([30., 50., 70., 100.]); theta = np.deg2rad(angles / 2)
    x = 4 * np.sin(theta)
    y = .0003 + .002 * x + np.array([.001, -.001, -.001, .001])
    result = williamson_hall(angles, np.rad2deg(y / np.cos(theta)))
    assert result["intercept"] > 0
    assert result["size_nm"] is None
    assert result["diagnostics"]["weak_intercept"]
    assert result["conditional_size_nm"] > 0


def test_empty_candidates_do_not_invent_peaks_or_sizes():
    result = analyze_peaks(pattern(), [], .15406, isolated_confirmed=True)
    assert result["peaks"] == []
    assert result["summary"]["count"] == 0
    assert result["summary"]["median_nm"] is None
    assert any("No detected" in warning for warning in result["warnings"])
