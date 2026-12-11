"""Acquire separately, then reproduce a real-data analysis without changing physics.

This is a deliberately narrow extractor for the pinned NIST SRM1979 CIF, not a
general CIF reader. It selects measured intensities, never the calculated block.
Run: python -m validation.nist_experimental --archive path/to/NIST.zip
"""
import argparse
import hashlib
import json
import platform
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np

from ml.inference import predict_crystallite_size
from ui.measurement import measurement_metadata, require_physics_metadata
from xrd.analysis import analyze_window
from xrd.io import read_pattern

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA256 = "1642638f56c36d7fd77929762638b794f3d3684e9bdc69301fc09496881d9544"
MEMBER = "5866_15_nm_022.cif"
EXAMPLE = ROOT / "examples/nist_srm1979_5866_experimental.csv"
MANIFEST = EXAMPLE.with_suffix(".json")
GEOMETRY = "Powder capillary scan (analyzer detector)"
WINDOW = (8.85, 9.4)
WAVELENGTH_NM = .041419


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def measured_block(text, corrected=True, *, run_id=5866):
    """Reject unexpected structure; preserve released numeric precision/weights."""
    suffix = (f"proc_str_wppm_11bmb_{run_id}_corrected_angles_meas" if corrected
              else f"meas_str_wppm_11bmb_{run_id}_meas")
    marker = "data_data_pd_" + suffix + "\n"
    if text.count(marker) != 1:
        raise ValueError("Expected exactly one pinned measured CIF block.")
    block = text.split(marker, 1)[1].split("\ndata_", 1)[0]
    prefix = "proc" if corrected else "meas"
    count_lines = [line.split()[1] for line in block.splitlines() if line.startswith(f"_pd_{prefix}_number_of_points ")]
    if count_lines != ["45504"] or block.count("loop_") != 1:
        raise ValueError("Unexpected NIST point count or loop structure.")
    lines = block.split("loop_", 1)[1].strip().splitlines()
    expected = (["_pd_proc_2theta_corrected", "_pd_proc_intensity_total", "_pd_proc_ls_weight"] if corrected else
                ["_pd_meas_angle_2theta", "_pd_meas_intensity_total", "_pd_meas_ls_weight"])
    if [line.strip() for line in lines[:3]] != expected:
        raise ValueError("Not the expected measured intensity/weight loop.")
    rows = []
    for line in lines[3:]:
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 3:
            raise ValueError("Unexpected measurement row; refusing silent data loss.")
        rows.append([float(value) for value in fields])
    data = np.asarray(rows)
    if data.shape != (45504, 3) or not np.isfinite(data).all():
        raise ValueError("Invalid pinned measured data.")
    return data


def export_archive(archive):
    content = Path(archive).read_bytes()
    if sha256(content) != ARCHIVE_SHA256:
        raise ValueError("Archive does not match the published NIST SHA-256.")
    original = ROOT / "data/nist_srm1979"
    original.mkdir(parents=True, exist_ok=True)
    retained = original / "srm_1979_cifs_20201110a.zip"
    if Path(archive).resolve() != retained.resolve():
        shutil.copyfile(archive, retained)
    with zipfile.ZipFile(retained) as zipped:
        cif = zipped.read(MEMBER)
    (original / MEMBER).write_bytes(cif)
    text = cif.decode("utf-8")
    corrected, raw = measured_block(text), measured_block(text, corrected=False)
    if not np.array_equal(raw[:, 1:], corrected[:, 1:]):
        raise ValueError("Corrected block does not preserve measured intensities/weights.")
    if "_diffrn_radiation_wavelength            0.414190\n" not in text:
        raise ValueError("Released refined wavelength changed; review metadata.")
    header = ("Experimental NIST SRM1979 ZnO, APS11BM run5866 bottle22; not synthetic\n"
              "Source DOI 10.18434/M32269; measured intensity on NIST-corrected 2theta axis\n"
              "Exported 2026-11-17 UTC: two columns only; no resampling, baseline subtraction or intensity scaling\n"
              "Wavelength 0.414190 angstrom; capillary/analyzer powder scan; no instrument deconvolution\n"
              "two_theta_deg,intensity")
    np.savetxt(EXAMPLE, corrected[:, :2], delimiter=",", fmt="%.17g", header=header)
    manifest = {
        "data_kind": "experimental", "dataset_doi": "10.18434/M32269",
        "authors": "Mendenhall, Marcus H.; Cline, James P.; Black, David R. (2020), NIST",
        "download_url": "https://data.nist.gov/od/ds/mds2-2269/srm_1979_cifs_20201110a.zip",
        "license_url": "https://www.nist.gov/open/license",
        "archive_sha256": ARCHIVE_SHA256, "cif_member": MEMBER, "cif_sha256": sha256(cif),
        "csv_sha256": sha256(EXAMPLE.read_bytes()), "point_count": len(corrected),
        "source_block": "data_data_pd_proc_str_wppm_11bmb_5866_corrected_angles_meas",
        "not_used": "Topas calculated intensity block is not experimental data and was not exported.",
        "material": "ZnO SRM1979, nominal 15 nm component, run5866 bottle22",
        "wavelength_angstrom": .414190, "wavelength_nm": WAVELENGTH_NM,
        "wavelength_provenance": "Released CIF refined value; paper section4.3 gives earlier 0.414217 angstrom. Do not combine versions.",
        "geometry": GEOMETRY, "instrument": "APS 11-BM",
        "geometry_provenance": "Certification paper section4.3 and CIF 11BM analyzer-system citation; not inferred from wavelength.",
        "specimen": "0.8 mm Kapton capillary, spun >90 Hz (certification paper section4.3)",
        "temperature_K": 295, "angle_range_deg": corrected[[0, -1], 0].tolist(),
        "axis_note": "Released 4-decimal corrected coordinates; preserve their nonuniform rounding. No interpolation.",
        "processing": "Select corrected measured block; retain every angle/intensity, omit weights from two-column export. Local existing fitter is unweighted.",
        "calibration": "Angle calibration already applied by NIST; no numerical IPF/local pure-profile instrument width supplied in this archive. Calculated sample pattern is not an IPF.",
        "size_dominated_established": False, "instrument_fwhm_deg": None,
        "fit_window_deg": list(WINDOW), "reflection": "ZnO 002 (c-axis); assignment checked against released cell c=5.20875 angstrom",
        "shape_factor": .9, "ground_truth_for_scherrer_nm": None,
        "reference_note": "15 nm is a nominal component label, not a Scherrer ground truth. Certified Fourier mean column lengths are different measurands.",
        "source_paper": "https://doi.org/10.6028/jres.125.020",
        "export_date_utc": "2026-11-17", "user_measurement": False,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def analyze():
    manifest = json.loads(MANIFEST.read_text())
    if sha256(EXAMPLE.read_bytes()) != manifest["csv_sha256"]:
        raise ValueError("Experimental CSV changed; regenerate from pinned source.")
    pattern = read_pattern(EXAMPLE.read_bytes(), source=manifest["material"] + "; experimental NIST")
    metadata = measurement_metadata(material=manifest["material"], wavelength_value=.414190,
        wavelength_unit="angstrom", geometry=GEOMETRY, wavelength_verified=True)
    require_physics_metadata(metadata)
    records, fits = [], []
    # Prespecified local windows and both supported pure profiles. This is model
    # sensitivity, not an uncertainty interval or independent size validation.
    for window in [(8.9, 9.34), WINDOW, (8.8, 9.44)]:
        for profile in ["Gaussian", "Lorentzian"]:
            strict = analyze_window(pattern, *window, WAVELENGTH_NM, profile=profile,
                isolated_confirmed=True, size_dominated=False)
            conditional = analyze_window(pattern, *window, WAVELENGTH_NM, profile=profile,
                isolated_confirmed=True, size_dominated=True)
            records.append({"window_deg": list(window), "fit": strict["fit"].summary(),
                "size_nm": strict["size_nm"], "category": strict["category"],
                "warnings": strict["warnings"], "instrument_corrected": strict["instrument_corrected"],
                "conditional_apparent_scherrer_nm": conditional["size_nm"],
                "conditional_category": conditional["category"], "conditional_warnings": conditional["warnings"]})
            if window == WINDOW:
                fits.append(strict["fit"])
    # Warm one complete actual parser+fit call, then five measured repetitions.
    def workflow():
        uploaded = read_pattern(EXAMPLE.read_bytes(), source=pattern.source)
        require_physics_metadata(metadata)
        return analyze_window(uploaded, *WINDOW, WAVELENGTH_NM, profile="Lorentzian",
            isolated_confirmed=True, size_dominated=False)
    workflow()
    times = []
    for _ in range(5):
        start = perf_counter(); workflow(); times.append(perf_counter() - start)
    ml = predict_crystallite_size(pattern, metadata)
    if ml.predicted_crystallite_size is not None:
        raise AssertionError("Unvalidated ZnO/11BM data incorrectly enabled Spinel prediction.")
    conditional_sizes = [r["conditional_apparent_scherrer_nm"] for r in records if r["conditional_apparent_scherrer_nm"] is not None]
    report = {"run_at_utc": datetime.now(timezone.utc).isoformat(), "manifest": manifest,
        "metadata": metadata, "primary_conclusion": "Peak width measured; no justified instrument-corrected, size/strain-separated size. Pure-profile Scherrer values are conditional apparent estimates only.",
        "primary_size_nm": None, "analyses": records,
        "conditional_sensitivity_range_nm": [min(conditional_sizes), max(conditional_sizes)],
        "performance": {"scope": "warm parser + metadata check + Lorentzian fit; excludes browser/network", "runs_s": times, "median_s": float(np.median(times)),
            "environment": {"platform": platform.platform(), "python": platform.python_version(), "numpy": np.__version__}},
        "ml": {"prediction_nm": None, "status": ml.input_compatibility_status, "checks": ml.compatibility_checks,
            "compatible_labeled_samples": 0, "MAE_nm": None, "RMSE_nm": None},
        "interpretation": ["No measured IPF correction; angular calibration does not remove instrumental width.",
            "ZnO has anisotropic size, stacking faults and microstrain; one 002 reflection cannot establish size dominance or an isotropic size.",
            "High R-squared does not establish a pure profile; residuals and profile/window sensitivity remain material.",
            "No accuracy metric against nominal 15 nm or Fourier mean column length: these are not the same measurand.",
            "This public synchrotron dataset is not the user's unspecified Cu scan, and is incompatible with the Spinel CNN."]}
    out = ROOT / "validation/results"
    out.mkdir(exist_ok=True)
    (out / "nist_experimental.json").write_text(json.dumps(report, indent=2) + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), layout="constrained")
    axes[0].plot(pattern.two_theta_deg, pattern.intensity, linewidth=.6)
    axes[0].axvspan(*WINDOW, color="orange", alpha=.35, label="002 fit window")
    axes[0].set(xlabel="2θ (degrees), NIST-corrected axis", ylabel="Measured intensity (a.u.)", title="Experimental NIST SRM1979 ZnO · APS 11-BM · run5866 bottle22")
    axes[0].legend()
    axes[1].plot(fits[0].x, fits[0].observed, ".", markersize=2, label="Measured")
    for fit in fits:
        axes[1].plot(fit.x, fit.fitted, label=f"{fit.profile}: FWHM {fit.fwhm_deg:.5f}°, R² {fit.r_squared:.5f}")
        axes[2].plot(fit.x, fit.residual / fit.amplitude, label=fit.profile)
    axes[1].set(ylabel="Intensity (a.u.)", title="Unweighted local peak + linear background fits; no instrumental deconvolution")
    axes[2].set(xlabel="2θ (degrees)", ylabel="Residual / fitted amplitude", title="Systematic residual structure limits pure-profile interpretation")
    axes[1].legend(); axes[2].legend(); axes[2].axhline(0, color="black", linewidth=.5)
    fig.savefig(out / "nist_experimental_fit.png", dpi=160)
    plt.close(fig)
    print(json.dumps({"primary_size_nm": None, "conditional_range_nm": report["conditional_sensitivity_range_nm"],
        "median_workflow_s": report["performance"]["median_s"], "ml": ml.input_compatibility_status}, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.archive:
        export_archive(args.archive)
    analyze()


if __name__ == "__main__":
    main()
