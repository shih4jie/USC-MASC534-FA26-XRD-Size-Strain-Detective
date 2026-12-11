"""Conservative peak-position screening against a small, cited phase library."""
from dataclasses import dataclass
from math import isfinite, sqrt

import numpy as np
from scipy.signal import peak_prominences

from xrd.peak_detection import detect_peaks


@dataclass(frozen=True)
class PhaseCandidate:
    phase: str
    reference: str
    matched_centers_deg: tuple[float, ...]
    expected_count: int
    maximum_mismatch_deg: float

    @property
    def matched_count(self):
        return len(self.matched_centers_deg)


@dataclass(frozen=True)
class PhaseIdentification:
    status: str
    reason: str
    candidates: tuple[PhaseCandidate, ...] = ()


@dataclass(frozen=True)
class _PhaseReference:
    phase: str
    citation: str
    spacings_nm: tuple[float, ...]
    minimum_matches: int
    required_indices: tuple[int, ...]


# CeO₂: COD 9009008 cubic cell, a = 0.54110 nm. Use the (111), (200),
# (220) and (311) anchors used in the measured ESRF BM16 analysis.
# ZrO₂: COD 9016714 monoclinic cell. These are the (011), (-111), (111),
# (002), (-211), (-220) spacings of strong groups in the project's
# GSAS-II simulation, in increasing angle. Require both ZrO₂ (±111) lines.
_REFERENCES = (
    _PhaseReference("Cubic CeO₂", "COD 9009008 · ESRF BM16 anchors",
                    tuple(0.54110 / sqrt(h2) for h2 in (3, 4, 8, 11)), 4, ()),
    _PhaseReference("Monoclinic ZrO₂", "COD 9016714 · GSAS-II simulated anchors",
                    (.3698119, .3165612, .2841698, .2624227, .2214892, .1819569), 5, (1, 2)),
)


def _covered_anchors(reference, angles, wavelength_nm):
    bragg_sines = wavelength_nm / (2 * np.asarray(reference.spacings_nm))
    # Inaccessible spacings correspond to angles above the physical Bragg limit.
    accessible = bragg_sines < 1
    indices = np.flatnonzero(accessible)
    expected = 2 * np.rad2deg(np.arcsin(bragg_sines[accessible]))
    # Allow roughly 0.5% in d-spacing, bounded in angle to avoid progressively
    # wider or overlapping windows at high angles. This is a screening tolerance.
    tolerance = np.clip(2 * np.rad2deg(.005 * np.tan(np.deg2rad(expected / 2))), .06, .18)
    lower, upper = expected - tolerance, expected + tolerance
    starts, stops = np.searchsorted(angles, lower), np.searchsorted(angles, upper, side="right")
    covered = (lower >= angles[0]) & (upper <= angles[-1]) & (stops - starts >= 3)
    return indices[covered], expected[covered], tolerance[covered]


def identify_phases(pattern, wavelength_nm):
    """Return candidate matches for a validated Pattern and declared wavelength.

    A few indexed anchors can screen the references below. They cannot establish
    phase purity, select a calibration, authorize a refinement, or enable ML.
    """
    if wavelength_nm is None or not isfinite(wavelength_nm) or wavelength_nm <= 0:
        return PhaseIdentification("wavelength_required", "Confirm the X-ray wavelength to check phase candidates.")

    angles, intensity = pattern.two_theta_deg, pattern.intensity
    covered = []
    for reference in _REFERENCES:
        indices, expected, tolerance = _covered_anchors(reference, angles, wavelength_nm)
        if len(indices) >= reference.minimum_matches and set(reference.required_indices).issubset(indices):
            covered.append((reference, indices, expected, tolerance))
    if not covered:
        return PhaseIdentification("insufficient_coverage", "The scan range or sampling covers too few reference peaks for a phase suggestion.")

    centers, baseline = detect_peaks(angles, intensity, prominence_fraction=.025, max_peaks=60)
    steps = np.diff(intensity)
    noise = 1.4826 * np.median(np.abs(steps - np.median(steps))) / sqrt(2)
    peak_indices = np.searchsorted(angles, centers)
    prominent = peak_prominences(intensity - baseline, peak_indices)[0] >= 6 * noise
    centers = centers[prominent]

    candidates = []
    for reference, indices, expected, tolerance in covered:
        matched = {}
        for index, angle, window in zip(indices, expected, tolerance):
            matches = [center for center in centers if abs(center - angle) <= window]
            if matches:
                center = min(matches, key=lambda value: abs(value - angle))
                matched[int(index)] = (float(center), abs(float(center - angle)))
        distinct = len({center for center, _ in matched.values()}) == len(matched)
        if (distinct and len(matched) >= reference.minimum_matches
                and set(reference.required_indices).issubset(matched)):
            candidates.append(PhaseCandidate(reference.phase, reference.citation,
                                             tuple(center for center, _ in matched.values()),
                                             len(indices), max(error for _, error in matched.values())))

    if len(candidates) == 1:
        return PhaseIdentification("candidate", "Reference peaks line up. Confirm the candidate with independent phase evidence before using it for analysis.", tuple(candidates))
    if candidates:
        return PhaseIdentification("ambiguous", "Several references match. Review the phase evidence before choosing reflections for analysis.", tuple(candidates))
    return PhaseIdentification("no_match", "No phase candidate matches enough distinct peaks in the current reference library.")
