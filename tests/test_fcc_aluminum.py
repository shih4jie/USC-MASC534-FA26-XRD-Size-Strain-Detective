"""Reproduce the displayed results in Yijia Wang's PR #3 using the app's actual fits."""
import csv
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest

from validation.fcc_aluminum.reproduce import patterns, run_cases
from xrd.io import read_pattern

HERE = Path(__file__).resolve().parents[1] / "validation" / "fcc_aluminum"


@pytest.fixture(scope="module")
def results():
    # Evaluate the exact bytes offered for download, independently of the saved results.
    with ZipFile(HERE / "patterns.zip") as archive:
        manifest = list(csv.DictReader(StringIO(archive.read("manifest.csv").decode("utf-8"))))
        scans = [(row["file"], int(row["true_size_nm"]), float(row["true_strain_pct"]),
                  archive.read(row["file"])) for row in manifest]
    rows = list(run_cases(scans))
    indexed = {(r["true_size_nm"], r["true_strain_pct"], r["assumed_fwhm_deg"]): r
               for r in rows}
    assert len(scans) == 11 and len(indexed) == len(rows) == 15
    return indexed


def test_download_matches_simulator():
    with ZipFile(HERE / "patterns.zip") as archive:
        assert len(archive.namelist()) == 12
        for name, _, _, data in patterns():
            generated, shipped = read_pattern(data), read_pattern(archive.read(name))
            np.testing.assert_allclose(shipped.two_theta_deg, np.linspace(30, 90, 6001))
            np.testing.assert_allclose(shipped.intensity, generated.intensity, rtol=1e-9)


@pytest.mark.parametrize("size,width,reported", [
    (40, .040, 38.20), (40, .050, 40.02), (40, .060, 42.02),
    (100, .040, 89.25), (100, .050, 99.84), (100, .060, 113.28),
])
def test_single_peak_sensitivity(results, size, width, reported):
    row = results[size, 0, width]
    assert row["accepted_peaks"] == 1
    assert row["instrument_fwhm_deg"] == .050
    assert row["scherrer_nm"] == pytest.approx(reported, abs=.005)
    assert row["wh_nm"] is row["wh_strain_pct"] is row["wh_strain_error_pct"] is None


@pytest.mark.parametrize("size,strain,scherrer,wh_size,wh_strain", [
    (40, .1, 24.61, 39.43, .0970), (40, .2, 17.80, 39.00, .1942),
    (40, .3, 13.96, 37.12, .2820), (70, .1, 33.64, 69.88, .0996),
    (70, .2, 22.09, 66.41, .1931), (70, .3, 16.44, 65.50, .2906),
    (100, .1, 39.37, 99.37, .0995), (100, .2, 24.46, 95.58, .1958),
    (100, .3, 17.67, 91.15, .2914),
])
def test_five_peak_recovery(results, size, strain, scherrer, wh_size, wh_strain):
    row = results[size, strain, .050]
    assert row["accepted_peaks"] == 5
    assert row["scherrer_nm"] == pytest.approx(scherrer, abs=.005)
    assert row["wh_nm"] == pytest.approx(wh_size, abs=.005)
    assert row["wh_strain_pct"] == pytest.approx(wh_strain, abs=.00005)
    assert row["scherrer_nm"] < row["wh_nm"] < size


def test_saved_errors_use_unrounded_fits(results):
    with (HERE / "results.csv").open(encoding="utf-8", newline="") as f:
        saved = list(csv.DictReader(f))
    assert len(saved) == len(results)
    for record in saved:
        size, strain, width = (float(record[k]) for k in
                               ("true_size_nm", "true_strain_pct", "assumed_fwhm_deg"))
        fit = results[size, strain, width]
        assert record["file"] == fit["file"]
        for estimate, error, target in [
            ("scherrer_nm", "scherrer_size_error_pct", size),
            ("wh_nm", "wh_size_error_pct", size),
            ("wh_strain_pct", "wh_strain_error_pct", strain),
        ]:
            if fit[estimate] is None:
                assert record[estimate] == record[error] == ""
                continue
            signed = (fit[estimate] - target) * 100 / target
            assert fit[error] == pytest.approx(signed)
            assert float(record[estimate]) == pytest.approx(fit[estimate], abs=1e-5)
            assert float(record[error]) == pytest.approx(signed, abs=1e-4)
