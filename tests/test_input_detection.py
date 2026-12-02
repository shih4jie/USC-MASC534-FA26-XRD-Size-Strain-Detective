"""Measured-text inference and detection preprocessing regression tests."""
import numpy as np
import pytest

from xrd.io import read_pattern
from xrd.peak_detection import detect_peaks, estimate_baseline


@pytest.mark.parametrize("delimiter", [",", ";", "\t", " "])
def test_named_columns_and_delimiter_are_detected_without_reordering_measurements(delimiter):
    angles = np.linspace(25, 27, 21)
    intensities = 100 + np.arange(21) ** 2
    lines = [delimiter.join(["elapsed", "Intensity", "2Theta"])]
    lines += [delimiter.join(map(str, (index, intensity, angle)))
              for index, (angle, intensity) in enumerate(zip(angles, intensities))]
    pattern = read_pattern("\n".join(lines), source="Measured export")
    np.testing.assert_array_equal(pattern.two_theta_deg, angles)
    np.testing.assert_array_equal(pattern.intensity, intensities)
    assert pattern.source == "Measured export"
    assert pattern.sampling_interval_deg == pytest.approx(.1)
    assert pattern.sampling_uniform
    assert not pattern.warnings  # Successful inference is not a scientific limitation.


@pytest.mark.parametrize("header", ["Counts,2θ (degrees)", "Intensity,2Theta [deg]", "I,angle"])
def test_reversed_two_column_headers(header):
    content = header + "\n" + "\n".join(f"{50+i*i},{30+i*.1}" for i in range(20))
    pattern = read_pattern(content)
    assert pattern.two_theta_deg[[0, -1]] == pytest.approx([30, 31.9])
    assert pattern.intensity[[0, -1]] == pytest.approx([50, 411])


def test_commented_whitespace_header_and_units_do_not_create_data_columns():
    content = "# Instrument notes\n# 2 theta (deg) Intensity (counts)\n"
    content += "\n".join(f"{20+i*.02} {10+i}" for i in range(20))
    pattern = read_pattern(content)
    assert pattern.sampling_interval_deg == pytest.approx(.02)
    assert len(pattern.intensity) == 20


def test_numeric_metadata_before_header_is_not_a_measurement_row():
    content = "Temperature,295\nScan identifier,123\n2Theta,Intensity\n"
    content += "\n".join(f"{20+i*.02},{10+i}" for i in range(20))
    assert len(read_pattern(content).intensity) == 20


def test_malformed_first_row_after_named_header_is_not_discarded():
    content = "2Theta,Intensity\nmalformed,data\n"
    content += "\n".join(f"{20+i*.02},{10+i}" for i in range(20))
    with pytest.raises(ValueError, match="Malformed"):
        read_pattern(content)


def test_column_inference_preserves_explicit_unit_confirmation():
    angles = np.linspace(30, 32, 20)
    content = "Intensity,2Theta [rad]\n" + "\n".join(f"{10+i},{a}" for i, a in enumerate(np.deg2rad(angles)))
    np.testing.assert_allclose(read_pattern(content, angle_unit="radians").two_theta_deg, angles)
    # The label is a column identifier, not authority to silently change units.
    np.testing.assert_allclose(read_pattern(content).two_theta_deg, np.deg2rad(angles))


@pytest.mark.parametrize("bad_row", ["bad,missing", ",10", "20,"])
def test_malformed_first_measurement_after_a_header_is_never_discarded(bad_row):
    content = "2theta,intensity\n" + bad_row + "\n"
    content += "\n".join(f"{20+i*.02},{10+i}" for i in range(20))
    with pytest.raises(ValueError, match="line 2"):
        read_pattern(content)


def test_ambiguous_named_angles_require_explicit_column_selection():
    content = "2Theta,Angle,Intensity\n" + "\n".join(f"{20+i*.02},{21+i*.02},{10+i}" for i in range(20))
    with pytest.raises(ValueError, match="Ambiguous"):
        read_pattern(content)
    assert read_pattern(content, columns=(1, 2)).two_theta_deg[0] == 21


def test_ambiguous_extra_columns_stay_explicit_and_bad_rows_are_never_dropped():
    rows = "\n".join(f"{i},{20+i*.01},{i+1}" for i in range(20))
    with pytest.raises(ValueError, match="explicitly select"):
        read_pattern(rows)
    with pytest.raises(ValueError, match="Ambiguous"):
        read_pattern("2Theta,angle,intensity\n" + rows)
    valid = "time,2Theta,intensity\n" + rows
    for bad in [",20.3,", "21,,30", "missing,not,data", "21,20.3,32,extra"]:
        with pytest.raises(ValueError):
            read_pattern(valid + "\n" + bad)
    with pytest.raises(ValueError, match="Malformed"):
        read_pattern("Intensity,2Theta\n10,\n" + "\n".join(f"{i+10},{20+i*.01}" for i in range(20)))


def test_optional_smoothing_and_prominence_change_candidates_not_input():
    x = np.linspace(10, 70, 6001)
    y = 20 + .1*x
    for center, amplitude in [(20, 100), (40, 70), (60, 15)]:
        y += amplitude*np.exp(-.5*((x-center)/.12)**2)
    original = y.copy()
    loose, base = detect_peaks(x, y, .08, smoothing=True, smoothing_window=11,
                               min_separation_deg=1)
    strict, _ = detect_peaks(x, y, .3, min_separation_deg=1)
    np.testing.assert_allclose(np.sort(loose), [20, 40, 60], atol=.01)
    np.testing.assert_allclose(np.sort(strict), [20, 40], atol=.01)
    assert np.median(abs(base - (20+.1*x))) < .1
    np.testing.assert_array_equal(y, original)


def test_separation_is_measured_on_nonuniform_actual_angular_coordinates():
    x = np.r_[np.arange(18, 19.9, .01), np.arange(19.9, 20.4, .001), np.arange(20.4, 25, .01)]
    y = 20 + .02*x
    for center, amplitude in [(20.05, 100), (20.2, 80), (24, 40)]:
        y += amplitude*np.exp(-.5*((x-center)/.015)**2)
    all_candidates, _ = detect_peaks(x, y, .05, min_separation_deg=0)
    separated, _ = detect_peaks(x, y, .05, min_separation_deg=.2)
    assert len(all_candidates) == 3
    assert len(separated) == 2
    np.testing.assert_allclose(np.sort(separated), [20.05, 24], atol=.011)
    limited, _ = detect_peaks(x, y, .05, min_separation_deg=0, max_peaks=1)
    assert limited == pytest.approx([20.05], abs=.002)


@pytest.mark.parametrize("options", [{"prominence_fraction": 0}, {"prominence_fraction": np.nan},
    {"min_separation_deg": -.1}, {"max_peaks": 0}, {"smoothing": True, "smoothing_window": 10}])
def test_detection_parameters_reject_invalid_settings(options):
    with pytest.raises(ValueError):
        detect_peaks(np.linspace(20, 21, 101), np.arange(101), **options)


def test_invalid_detection_axis_and_baseline_parameters_fail_clearly():
    with pytest.raises(ValueError, match="increasing angular axis"):
        detect_peaks(np.arange(20)[::-1], np.arange(20))
    with pytest.raises(ValueError, match="smoothness"):
        estimate_baseline(np.arange(20), smoothness=-1)
    with pytest.raises(ValueError, match="iterations"):
        estimate_baseline(np.arange(20), iterations=0)
