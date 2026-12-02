import numpy as np
import pytest
from xrd.io import read_pattern,validate_pattern
from xrd.peak_fitting import fit_peak
from xrd.analysis import analyze_window
from physics.simulation import simulate_peak,peak_profile
from validation.analytical_tests import run_analytical


def test_analytical_recovery():
    results=run_analytical()
    assert len(results)==4
    assert max(r["relative_error"] for r in results)<1e-8


@pytest.mark.parametrize("delimiter,header",[(",","angle,intensity"),("\t","2theta\tI"),(" ","metadata\n2theta intensity"),(";","angle;intensity")])
def test_upload_to_analysis(delimiter,header):
    s=simulate_peak(size_nm=40,instrument_deg=.1)
    text=header+"\n"+"\n".join(delimiter.join(map(str,v)) for v in zip(s["two_theta_deg"],s["intensity"]))
    p=read_pattern(text)
    result=analyze_window(p,38.5,41.5,.15406,instrument_deg=.1,size_dominated=True,isolated_confirmed=True,instrument_calibrated=True)
    assert result["size_nm"]==pytest.approx(40,rel=1e-8)
    assert result["category"]=="Supported under stated assumptions"


def test_no_silent_estimate_or_correction():
    s=simulate_peak()
    p=validate_pattern(s["two_theta_deg"],s["intensity"])
    r=analyze_window(p,38.5,41.5,.15406,isolated_confirmed=True)
    assert r["size_nm"] is None
    r=analyze_window(p,38.5,41.5,.15406,isolated_confirmed=True,size_dominated=True)
    assert r["category"]=="Preliminary estimate" and not r["instrument_corrected"]
    with pytest.raises(ValueError):analyze_window(p,38.5,41.5,.15406)


def test_parser_rejects_invalid_rows_and_ambiguous_columns():
    valid="\n".join(f"{20+i*.01},{i+1}" for i in range(20))
    for text in [valid+"\n20.2,",valid+"\n20.1,1",valid+"\n20.2,nan",valid+"\nmalformed,data",valid+"\n20.3,1,2"]:
        with pytest.raises(ValueError):read_pattern(text)
    extra="\n".join(f"{i},{20+i*.01},{i+1}" for i in range(20))
    with pytest.raises(ValueError):read_pattern(extra)
    assert len(read_pattern(extra,columns=(1,2)).intensity)==20


def test_explicit_radians_and_sampling():
    x=np.linspace(30,31,100);y=20+np.arange(100)
    text="\n".join(f"{a},{b}" for a,b in zip(np.deg2rad(x),y))
    np.testing.assert_allclose(read_pattern(text,"radians").two_theta_deg,x)
    x[1]+=.001
    assert validate_pattern(x,y).warnings


def test_overlap_and_truncation_rejected():
    x=np.linspace(38,42,2001)
    y=20+peak_profile(x,39.7,.25,1000)+peak_profile(x,40.3,.25,800)
    assert not fit_peak(x,y).usable
    s=simulate_peak(x=np.linspace(39.9,40.1,30))
    assert not fit_peak(s["two_theta_deg"],s["intensity"]).usable
