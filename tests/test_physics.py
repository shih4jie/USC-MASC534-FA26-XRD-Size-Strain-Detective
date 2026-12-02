import math
import numpy as np
import pytest
from physics.units import theta_rad, wavelength_nm, bragg_spacing_nm
from physics.scherrer import scherrer_size_nm, size_fwhm_deg
from physics.broadening import correct_fwhm, combine_fwhm, strain_fwhm_deg
from physics.williamson_hall import williamson_hall


def test_units_and_bragg():
    assert theta_rad(60)==pytest.approx(math.pi/6)
    assert wavelength_nm(1.5406,"angstrom")==pytest.approx(.15406)
    assert wavelength_nm(154.06,"pm")==pytest.approx(.15406)
    assert bragg_spacing_nm(60,.15406)==pytest.approx(.15406)


def test_independent_scherrer():
    expected=.9*.15406/(math.radians(.2)*math.cos(math.radians(20)))
    assert scherrer_size_nm(40,.2)==pytest.approx(expected,rel=1e-14)
    assert size_fwhm_deg(40,40)==pytest.approx(.21135339463352226)


@pytest.mark.parametrize("profile",["Gaussian","Lorentzian"])
def test_correction(profile):
    observed=combine_fwhm(.2,.1,profile)
    assert correct_fwhm(observed,.1,profile)==pytest.approx(.2)


@pytest.mark.parametrize("observed,instrument,profile",[(.1,.2,"Gaussian"),(.1,.1,"Lorentzian"),(.2,-.1,"Gaussian"),(.2,.1,"Voigt")])
def test_invalid_correction(observed,instrument,profile):
    with pytest.raises(ValueError):correct_fwhm(observed,instrument,profile)


@pytest.mark.parametrize("angle,beta,wl",[(0,.1,.15),(180,.1,.15),(40,0,.15),(40,.1,-.1),(np.nan,.1,.15)])
def test_invalid_scherrer(angle,beta,wl):
    with pytest.raises(ValueError):scherrer_size_nm(angle,beta,wl)


def test_wh_known_lorentzian():
    a=np.array([30.,50.,70.,100.])
    b=size_fwhm_deg(a,80)+strain_fwhm_deg(a,.001)
    result=williamson_hall(a,b)
    assert result["size_nm"]==pytest.approx(80)
    assert result["microstrain"]==pytest.approx(.001)
    with pytest.raises(ValueError):williamson_hall(a,b,profile="Gaussian")


def test_invalid_wh():
    with pytest.raises(ValueError):williamson_hall([30,60],[.1,.2])
    a=np.array([30.,50.,70.]);t=np.deg2rad(a/2)
    # Positive observed breadths but negative intercept.
    with pytest.raises(ValueError):williamson_hall(a,np.rad2deg((.01*4*np.sin(t)-.001)/np.cos(t)))
