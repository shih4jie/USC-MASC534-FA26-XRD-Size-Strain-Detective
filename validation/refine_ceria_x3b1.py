"""Fit the paired NSLS X3B1 ceria round-robin scans with GSAS-II."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from xrd.ceria import sha256
from xrd.ceria_x3b1 import (
    COMMON_RANGE_DEG, DATASET_URL, GEOMETRY, PAPER_URL, REFERENCE_SHA256,
    SAMPLE_SHA256, STRUCTURE_PATH, STRUCTURE_SHA256, WAVELENGTH_ANGSTROM, read_pair,
)


GSAS_REVISION = "46b3d7b541d344f9506848c37b35737b1a87ddac"
OPTICS_URL = "https://mysite.du.edu/~balzar/Documents/AXRA_V40.PDF"
SENSITIVITY_RANGE_DEG = (26.25, COMMON_RANGE_DEG[1])
REDUCED_PARAMETERS = ("U", "W", "X", "Y", "SH/L")
EXTENDED_PARAMETERS = ("U", "V", "W", "X", "Y", "Z", "SH/L")
INITIAL_PROFILE = (
    "#GSAS-II instrument parameter file; do not add/delete items!\n"
    "Type:PXC;Bank:1;Diff-type:Bragg-Brentano\n"
    f"Lam:{WAVELENGTH_ANGSTROM};Zero:0.;Polariz.:1.;Azimuth:0.\n"
    "U:0.;V:0.;W:0.03;X:0.7;Y:0.;Z:0.;SH/L:0.002\n"
)


def setup_project(table, cif, profile, work, name, start_size_um, limits):
    from GSASII import GSASIIfiles, GSASIIscriptable

    GSASIIfiles.G2SetPrintLevel("warn")
    xye = work / f"{name}.xye"
    # GSAS-II may include the first channel above a configured upper limit.
    # Retain only originally acquired channels inside the shared fit interval.
    table = table[(table[:, 0] >= limits[0]) & (table[:, 0] <= limits[1])]
    np.savetxt(xye, table, fmt="%.12g")
    project = GSASIIscriptable.G2Project(newgpx=str(work / f"{name}.gpx"))
    phase = project.add_phase(str(cif), phasename="Ceria cubic fluorite")
    hist = project.add_powder_histogram(str(xye), str(profile), phases=[phase], fmthint="xye")
    if hist.SampleParameters["Type"] != "Bragg-Brentano":
        raise ValueError("Expected the flat-plate reflection carrier for the X3B1 recipe.")
    if not (np.array_equal(hist.getdata("x"), table[:, 0])
            and np.array_equal(hist.getdata("Yobs"), table[:, 1])):
        raise ValueError("GSAS-II changed the native angles or observed intensities.")
    if not np.allclose(hist.getdata("Yweight"), table[:, 2]**-2, rtol=1e-12, atol=0):
        raise ValueError("GSAS-II changed the original counting weights.")
    hist.set_refinements({
        "Limits": [float(table[0, 0]), float(table[-1, 0])],
        "Background": {"type": "chebyschev-1", "refine": True, "no. coeffs": 8},
        "Sample Parameters": ["Scale"],
        "Instrument Parameters": ["Zero"],
    })
    phase.set_refinements({"Cell": True})
    phase.setSampleProfile(hist, "microstrain", "isotropic", 0., LGmix=1.)
    phase.setSampleProfile(hist, "size", "isotropic", start_size_um, LGmix=.9)
    project.set_Controls("cycles", 65)
    project.data["Controls"]["data"]["min dM/M"] = 1e-5
    return project, phase, hist


def strongest_correlations(covariance):
    matrix = covariance["covMatrix"]
    scale = np.sqrt(np.diag(matrix))
    norm = np.outer(scale, scale)
    corr = np.divide(matrix, norm, out=np.zeros_like(matrix), where=norm > 0)
    varied = covariance["varyList"]
    return [
        {"parameters": [varied[i], varied[j]], "correlation": float(corr[i, j])}
        for i, j in zip(*np.where(np.triu(np.abs(corr), k=1) >= .90))
    ]


def diagnostics(project, phase, hist, limits, half_window):
    cov = project["Covariance"]["data"]
    values = cov["Rvals"]
    x = np.asarray(hist.getdata("x"))
    residual = np.asarray(hist.getdata("Residual"))
    weight = np.asarray(hist.getdata("Yweight"))
    in_fit = (x >= limits[0]) & (x <= limits[1])
    in_fit &= weight > 0
    residual_sq = weight * residual**2
    reflections = hist.data["Reflection Lists"][phase.name]["RefList"]
    first_peaks = []
    for reflection in reflections[:4]:
        center = float(reflection[5])
        if not limits[0] + half_window <= center <= limits[1] - half_window:
            continue
        nearby = in_fit & (np.abs(x - center) <= half_window)
        hkl = "".join(str(int(index)) for index in reflection[:3])
        first_peaks.append({
            "hkl": hkl, "center_deg": center, "points": int(np.count_nonzero(nearby)),
            "weighted_residual_rms": float(np.sqrt(np.mean(residual_sq[nearby]))),
        })
    return {
        "converged": bool(values.get("converged")),
        "svd_zero_count": int(values["SVD0"]),
        "rwp_percent": float(hist.get_wR()),
        "gof": float(values["GOF"]),
        "points": int(values["Nobs"]),
        "weighted_residual_rms": float(np.sqrt(np.mean(residual_sq[in_fit]))),
        "varied_parameters": list(cov["varyList"]),
        "absolute_correlation_at_least_0_90": strongest_correlations(cov),
        "cell_a_angstrom": float(phase.get_cell()["length_a"]),
        "zero_deg": float(hist.InstrumentParameters["Zero"][1]),
        "low_angle_residual_half_window_deg": half_window,
        "first_four_reflection_residuals": first_peaks,
    }


def calibration_widths(instrument, limits):
    first, last = np.deg2rad(np.asarray(limits) / 2)
    u, v, w, x, y, z = (float(instrument[key][1]) for key in "UVWXYZ")
    tan_first, tan_last = np.tan([first, last])
    t = [tan_first, tan_last]
    if u > 0 and tan_first < -v / (2 * u) < tan_last:
        t.append(-v / (2 * u))
    theta = [first, last]
    if x > 0 and np.sin(first) < -y / x < np.sin(last):
        theta.append(np.arcsin(-y / x))
    sigma_squared = u * np.square(t) + v * np.asarray(t) + w
    lorentzian_fwhm = x / np.cos(theta) + y * np.tan(theta) + z
    return {
        "minimum_gaussian_variance_centideg_sq": float(sigma_squared.min()),
        "minimum_lorentzian_fwhm_centideg": float(lorentzian_fwhm.min()),
    }


def calibrate(reference, cif, work, limits, parameters, *, stage=False, lebail=False):
    from GSASII import GSASIIfiles

    initial = work / "initial.instprm"
    initial.write_text(INITIAL_PROFILE)
    project, phase, hist = setup_project(reference, cif, initial, work, "annealed_reference", 10., limits)
    if stage:
        hist.set_refinements({"Instrument Parameters": ["W", "X", "SH/L"]})
        project.refine()
    hist.set_refinements({"Instrument Parameters": list(parameters)})
    project.refine()
    if lebail:
        phase.set_refinements({"LeBail": True})
        for _ in range(3):
            project.refine()
    inst, additional = hist.data["Instrument Parameters"]
    result = diagnostics(project, phase, hist, limits, .040)
    result["instrument_parameters"] = {name: float(inst[name][1]) for name in (*EXTENDED_PARAMETERS, "Polariz.")}
    result.update(calibration_widths(inst, limits))
    profile = work / "calibrated_x3b1.instprm"
    with profile.open("w") as output:
        GSASIIfiles.WriteInstprm(output, inst, additional, Sample=hist.SampleParameters)
    return result, profile


def refine_sample(sample, cif, profile, work, limits):
    project, phase, hist = setup_project(sample, cif, profile, work, "broadened_sample", .030, limits)
    project.refine()
    phase.set_HAP_refinements({
        "Size": {"type": "isotropic", "refine": True, "LGmix": {"value": .65, "refine": True}},
    }, histograms=[hist])
    project.refine()
    size_um, _, mixing = phase.data["Histograms"][hist.name]["Size"][1]
    return {
        **diagnostics(project, phase, hist, limits, .350),
        "exploratory_size_nm": float(size_um * 1000),
        "lorentzian_mixing": float(mixing),
    }


def assess(recipe, pair, work):
    full_work = work / "full"
    narrow_work = work / "above_low_angle_peaks"
    extended_work = work / "all_profile_terms"
    lebail_work = work / "lebail_reference"
    for directory in (full_work, narrow_work, extended_work, lebail_work):
        directory.mkdir(exist_ok=True)
    calibration, profile = calibrate(pair.reference, STRUCTURE_PATH, full_work, COMMON_RANGE_DEG, REDUCED_PARAMETERS)
    sample_fit = refine_sample(pair.sample, STRUCTURE_PATH, profile, full_work, COMMON_RANGE_DEG)
    narrow_cal, narrow_profile = calibrate(
        pair.reference, STRUCTURE_PATH, narrow_work, SENSITIVITY_RANGE_DEG, ("W", "X", "Y", "SH/L"),
    )
    narrow_fit = refine_sample(pair.sample, STRUCTURE_PATH, narrow_profile, narrow_work, SENSITIVITY_RANGE_DEG)
    rejected, _ = calibrate(
        pair.reference, STRUCTURE_PATH, extended_work, COMMON_RANGE_DEG, EXTENDED_PARAMETERS, stage=True,
    )
    lebail, _ = calibrate(
        pair.reference, STRUCTURE_PATH, lebail_work, COMMON_RANGE_DEG, REDUCED_PARAMETERS, lebail=True,
    )
    return {
        **recipe,
        "status": "withheld",
        "size_nm": None,
        "review_reason": (
            "The matched reference fit leaves large systematic residuals around the strongest low-angle peaks. "
            "The broadened fit also disagrees with the stated counting errors. A numerical size is available "
            "for research, but this evaluation does not establish a release-quality calibration."
        ),
        "next_step": (
            "Verify the X3B1 reference profile with a converged fit constrained to physical widths. Check "
            "the low-angle residuals against the stated counting errors and document any scan-specific optics "
            "or intensity corrections before using the size."
        ),
        "calibration": calibration,
        "sample_fit": sample_fit,
        "sensitivity_fit": {
            "fit_limits_deg": SENSITIVITY_RANGE_DEG,
            "purpose": "Exclude the five lowest-angle fluorite reflections and change the reference width model.",
            "calibration": narrow_cal,
            "sample_fit": narrow_fit,
        },
        "rejected_calibration": {
            **rejected,
            "rejection": "Nonconverged calibration with nonpositive Gaussian and Lorentzian width components.",
        },
        "exploratory_lebail_reference": {
            **lebail,
            "rejection": "Free reflection intensities reduce the residual but the solver does not converge.",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, help="Retain the GSAS-II projects and solver listings.")
    options = parser.parse_args()

    pair = read_pair(options.sample.read_bytes(), options.reference.read_bytes())
    if sha256(STRUCTURE_PATH.read_bytes()) != STRUCTURE_SHA256:
        raise ValueError("The structure does not match COD 9009008 revision 291735.")
    recipe = {
        "beamline": "Brookhaven National Synchrotron Light Source X3B1",
        "geometry": GEOMETRY,
        "wavelength_angstrom": WAVELENGTH_ANGSTROM,
        "source_url": DATASET_URL,
        "method_url": PAPER_URL,
        "beamline_optics_url": OPTICS_URL,
        "sample_sha256": SAMPLE_SHA256,
        "reference_sha256": REFERENCE_SHA256,
        "structure_sha256": STRUCTURE_SHA256,
        "fit_limits_deg": COMMON_RANGE_DEG,
        "gsas_revision": GSAS_REVISION,
        "dependencies": {package: version(package) for package in ("numpy", "scipy", "PyCifRW")},
        "weighting": "Inverse square of the stated native counting standard deviation. "
        "Only acquired points inside each fit interval are used, with no resampling.",
        "assumptions": [
            "The GSAS-II Bragg-Brentano sample-parameter type is a flat-plate reflection carrier. "
            "The X3B1 beam is parallel. Parafocusing displacement, transparency and surface roughness are fixed at zero.",
            "Source wavelength fixed, angular zero fitted separately for each scan, and polarization fixed to "
            "unity for horizontally polarized light in the vertical scattering geometry.",
            "Cubic fluorite structure with fixed atom positions, occupancies and displacement factors.",
            "Each scan has a refined scale, cubic lattice parameter and eight-term Chebyshev background.",
            "The annealed S2 domain size is fixed at 10 µm to approximate negligible size broadening. "
            "The matched calibrated width terms are fixed in the S1 fit.",
            "Microstrain is fixed to zero. Size-related broadening can absorb some unresolved microstrain or anisotropy.",
        ],
        "size_definition": "GSAS-II isotropic profile size parameter in nm, with refined Gaussian–Lorentzian mixing and microstrain fixed to zero.",
    }
    with TemporaryDirectory(prefix="xrd-ceria-x3b1-") as scratch:
        work = (options.work_dir or Path(scratch)).resolve()
        work.mkdir(parents=True, exist_ok=True)
        report = assess(recipe, pair, work)
    options.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
