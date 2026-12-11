import numpy as np
import pytest

from xrd.io import validate_pattern
from xrd.phase_identification import identify_phases


# Positions observed in the BM16 ceria refinement and the COD + GSAS-II
# zirconia test run, respectively. These are independent of the search grid.
CERIA_BM16 = (7.3354, 8.4727, 11.9943, 14.0744)
MONOCLINIC_CU = (24.04, 28.17, 31.44, 34.17, 40.70, 50.10)
CERIA_CU = (28.55, 33.08, 47.48, 56.34)


def sample(angles, bounds, filename="arbitrary.csv"):
    x = np.linspace(*bounds, 8001)
    y = 40 + x * .2
    for index, center in enumerate(angles):
        y += 800 / (1 + .3 * index) * np.exp(-.5 * ((x - center) / .04) ** 2)
    return validate_pattern(x, y, filename)


@pytest.mark.parametrize("centers, bounds, wavelength, phase, count", [
    (CERIA_BM16, (3, 29.2), .039982, "Cubic CeO₂", 4),
    (MONOCLINIC_CU, (20, 57), .154059, "Monoclinic ZrO₂", 6),
])
def test_identifies_candidates_from_measured_axis(centers, bounds, wavelength, phase, count):
    result = identify_phases(sample(centers, bounds, "disagrees_with_reference.csv"), wavelength)
    assert result.status == "candidate"
    candidate, = result.candidates
    assert candidate.phase == phase
    assert candidate.matched_count == candidate.expected_count == count
    assert candidate.matched_centers_deg == pytest.approx(centers, abs=.01)
    assert candidate.maximum_mismatch_deg < .05
    assert "Confirm the candidate" in result.reason


def test_declines_without_wavelength_or_adequate_coverage():
    result = identify_phases(sample(CERIA_BM16, (3, 29.2)), None)
    assert result.status == "wavelength_required" and not result.candidates
    truncated = identify_phases(sample((7.3354, 8.4727), (5, 10)), .039982)
    assert truncated.status == "insufficient_coverage" and not truncated.candidates


def test_filename_and_a_coincident_peak_do_not_identify_a_phase():
    result = identify_phases(sample((7.3354,), (3, 29.2), "massonbr.xy"), .039982)
    assert result.status == "no_match" and not result.candidates
    missing_required_line = identify_phases(sample(MONOCLINIC_CU[:1] + MONOCLINIC_CU[2:], (20, 57)), .154059)
    assert missing_required_line.status == "no_match" and not missing_required_line.candidates


def test_multiple_candidate_matches_are_not_ranked_as_a_unique_phase():
    mixture = sample(MONOCLINIC_CU + CERIA_CU, (20, 60))
    result = identify_phases(mixture, .154059)
    assert result.status == "ambiguous"
    assert {candidate.phase for candidate in result.candidates} == {"Cubic CeO₂", "Monoclinic ZrO₂"}


def test_background_and_random_noise_do_not_trigger_a_match():
    x = np.linspace(20, 60, 8001)
    y = 100 + x + np.random.default_rng(534).normal(0, .5, size=x.shape)
    result = identify_phases(validate_pattern(x, y), .154059)
    assert result.status == "no_match" and not result.candidates
