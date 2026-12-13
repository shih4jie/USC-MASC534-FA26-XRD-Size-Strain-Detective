"""Regression checks for the six synthetic patterns contributed in PR #1."""
import csv

import pytest

from validation.independent_qa.reproduce import HERE, run_cases


@pytest.fixture(scope="module")
def cases():
    # run_cases also checks that unconfirmed isolation withholds every size.
    return list(run_cases())


def test_calcite_saved_results(cases):
    with (HERE / "EXPECTED_app_results.csv").open(newline="", encoding="utf-8") as f:
        saved = list(csv.DictReader(f))
    assert len(saved) == len(cases) == 6
    for expected, (row, _) in zip(saved, cases):
        for key in ("file", "true_size_nm", "Ka2", "step_deg", "accepted_declared", "detected"):
            assert str(row[key]) == expected[key]
        for value, error in (("unknown_nm", "signed_error_unknown_pct"),
                             ("declared_0_06_deg_nm", "signed_error_declared_pct")):
            size = float(row[value])
            signed = 100 * (size / float(row["true_size_nm"]) - 1)
            assert size == pytest.approx(float(expected[value]), abs=0.005)
            assert signed == pytest.approx(float(row[error]), abs=0.00001)
            assert signed == pytest.approx(float(expected[error]), abs=0.005)


def test_calcite_doublet_and_single_line_controls(cases):
    case = {row["file"].split("_")[2]: (row, peaks) for row, peaks in cases}
    assert set(case) == set("ABCDEF")
    for name, expected in (("C", -34.16), ("D", 0.69), ("F", 1.38)):
        assert float(case[name][0]["signed_error_declared_pct"]) == pytest.approx(expected, abs=.005)
    fitted, = [p["fit"] for p in case["C"][1] if p["size_nm"] is not None]
    assert fitted.fwhm_deg == pytest.approx(.13844, abs=.00001)
    assert fitted.r_squared == pytest.approx(.9915, abs=.0001)
    assert (case["E"][0]["accepted_declared"], case["E"][0]["detected"]) == (4, 6)
