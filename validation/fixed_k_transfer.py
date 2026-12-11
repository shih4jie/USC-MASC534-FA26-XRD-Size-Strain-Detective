"""Apply two frozen Scherrer factors to the local ceria and NIST ZnO scans."""

import argparse
import csv
import json
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
from scipy.special import voigt_profile

from physics.paired_profile import _fit_blockers, _fit_window, analyze_paired_profiles
from physics.scherrer import scherrer_size_nm
from validation.nist_experimental import ARCHIVE_SHA256, measured_block
from validation.refine_ceria_cu import (
    DATASETS, SHAPE_FACTOR as CU_RECORDED_K, _dataset_result, _read_scan,
)
from xrd import ceria, ceria_cu, ceria_x3b1


FACTORS = {"k0900_nm": .900, "k0777_nm": .777}
CERIA_PAPER = "https://journals.iucr.org/j/issues/2004/06/00/ks0213/index.html#T4"
NIST_CERTIFICATE = "https://tsapps.nist.gov/srmext/certificates/1979.pdf"
NIST_PAPER = "https://doi.org/10.6028/jres.125.020"
# Primary references are the four measurements' Table 4 D_R with the published
# strain treatment. The matched-standard strain constraint is a separate check.
CERIA_REFERENCES = {
    "ESRF BM16": (22.3, .1, 21.9),
    "NSLS X3B1": (23.6, .2, 22.4),
    "Le Mans Cu": (23.5, .2, 22.4),
    "Birmingham Cu": (22.7, .3, 22.7),
}
# SRM 1979 Tables 1 and 2: (hkl)-specific (value, Type A+B expanded uncertainty, k=2).
# Select the isolated low-angle, stacking-fault-insensitive (a) lines in both lots.
NIST_REFERENCES = {
    "15": {"010": (18.4, 3.0, 26.5, 2.9), "002": (18.9, 3.1, 28.6, 3.0),
           "110": (19.2, 3.5, 26.1, 2.8), "004": (18.8, 3.7, 26.7, 3.0)},
    "60": {"010": (76.1, 15.5, 112.4, 12.8), "002": (75.5, 12.3, 106.0, 12.0),
           "110": (71.6, 11.3, 106.5, 11.9), "004": (63.3, 10.5, 95.9, 11.1)},
}
NIST_HALF_WIDTH_DEG = .25


def estimates(size_per_unit_k):
    return {name: value * size_per_unit_k for name, value in FACTORS.items()}


def differences(rows, reference_key):
    """Descriptive numerical distances, with each observed row equally weighted."""
    result = {}
    for key in FACTORS:
        delta = np.asarray([row[key] - row[reference_key] for row in rows])
        result[key] = {
            "mean_absolute_difference_nm": float(np.mean(np.abs(delta))),
            "root_mean_square_difference_nm": float(np.sqrt(np.mean(delta**2))),
        }
    return result


def ceria_rows(bm16_dir, x3b1_dir, cu_dir):
    bm16_sample = (bm16_dir / ceria.SAMPLE_NAME).read_bytes()
    bm16_reference = ceria.read_measured((bm16_dir / ceria.REFERENCE_NAME).read_bytes(), ceria.REFERENCE_SHA256)
    local_reference = ceria.local_reference_fits(bm16_reference)
    bm16 = ceria.physics_comparison(bm16_sample, local_reference)

    x3b1_sample, x3b1_reference = (
        (x3b1_dir / name).read_bytes() for name in (ceria_x3b1.SAMPLE_NAME, ceria_x3b1.REFERENCE_NAME)
    )
    pair = ceria_x3b1.read_pair(x3b1_sample, x3b1_reference)
    x3b1 = analyze_paired_profiles(pair.sample, pair.reference, ceria_x3b1.WAVELENGTH_ANGSTROM)
    inputs = [
        ("ESRF BM16", bm16["size_nm"], len(bm16["reflections"]), len(bm16["reflections"]),
         ceria.WAVELENGTH_ANGSTROM, [r["reflection"] for r in bm16["reflections"]],
         "Median of four paired Voigt FWHM estimates."),
        ("NSLS X3B1", x3b1["size_nm"], x3b1["reflection_count"], len(x3b1["reflections"]),
         ceria_x3b1.WAVELENGTH_ANGSTROM, [r["reflection"] for r in x3b1["reflections"] if r["status"] == "Used"],
         "Median of screened paired Voigt FWHM estimates."),
    ]
    scans = {name: _read_scan(name, content) for name, content in ceria_cu.load_source_scans(cu_dir).items()}
    for label, dataset in zip(("Le Mans Cu", "Birmingham Cu"), DATASETS):
        report, peaks = _dataset_result(dataset, scans)
        inputs.append((label, report["size_nm"] / CU_RECORDED_K, report["n_reflections"],
                       report["n_reflections"] + len(report["excluded_reflections"]),
                       report["wavelengths_angstrom"][0], [r["reflection"] for r in peaks],
                       "FWHM from the pooled, paired Voigt width components with the Cu doublet modeled."))

    rows = []
    for label, basis, count, attempted, wavelength, hkls, method in inputs:
        reference, reported_esd, fixed_strain = CERIA_REFERENCES[label]
        rows.append({
            "instrument": label, "sample": "CeO2 round-robin S1",
            "wavelength_angstrom": wavelength, "reflections_used": count, "reflections_attempted": attempted,
            "hkl": ", ".join(hkls), "estimated_quantity": "Reference-corrected FWHM Scherrer apparent length",
            "peak_model": method, **estimates(basis),
            "reference_quantity": "Table 4 Rietveld volume-weighted domain length D_R",
            "rietveld_volume_length_nm": reference, "rietveld_reported_esd_nm": reported_esd,
            "rietveld_reference_strain_nm": fixed_strain,
        })
    return rows


def cif_value(text, tag):
    match = re.search(rf"^{re.escape(tag)}\s+([.\d]+)\s*$", text, flags=re.MULTILINE)
    if not match or float(match[1]) <= 0:
        raise ValueError(f"Missing positive numeric CIF value for {tag}.")
    return float(match[1])


def nist_rows(archive):
    content = archive.read_bytes()
    if ceria.sha256(content) != ARCHIVE_SHA256:
        raise ValueError("The NIST archive does not match the verified source.")
    rows = []
    with ZipFile(archive) as source:
        for name in sorted(source.namelist()):
            member = re.fullmatch(r"(\d+)_(15|60)_nm_\d+\.cif", name)
            if not member:
                continue
            run, lot = member.groups()
            cif = source.read(name)
            text = cif.decode()
            scan = measured_block(text, run_id=run)
            raw = measured_block(text, corrected=False, run_id=run)
            if not np.array_equal(scan[:, 1:], raw[:, 1:]) or np.any(scan[:, 2] <= 0) or np.any(np.diff(scan[:, 0]) <= 0):
                raise ValueError(f"Measured intensities, weights or corrected angles failed verification in {name}.")
            scan[:, 2] = 1. / np.sqrt(scan[:, 2])
            wavelength = cif_value(text, "_diffrn_radiation_wavelength")
            a, c = [cif_value(text, f"_cell_length_{component}") for component in ("a", "c")]
            for hkl, (area, area_u, volume, volume_u) in NIST_REFERENCES[lot].items():
                h, k, l = map(int, hkl)
                reciprocal_d = np.sqrt(4 * (h*h + h*k + k*k) / (3*a*a) + (l/c)**2)
                nominal = float(np.rad2deg(2 * np.arcsin(wavelength * reciprocal_d / 2)))
                fit = _fit_window(scan, nominal, NIST_HALF_WIDTH_DEG, reference=False)
                blockers = _fit_blockers(fit, "ZnO")
                center, width = fit["center_deg"], fit["fwhm_deg"]
                unit_size = scherrer_size_nm(center, width, wavelength / 10, 1.)
                # An area-normalized Voigt profile has integral breadth 1/V(0).
                # This diagnostic still includes the instrument broadening.
                breadth = 1. / voigt_profile(0., fit["sigma_deg"], fit["gamma_deg"])
                rows.append({
                    "run": run, "cif": name, "cif_sha256": ceria.sha256(cif), "lot_nominal_nm": int(lot),
                    "instrument": "APS 11-BM", "wavelength_angstrom": wavelength,
                    "hkl": hkl, "fit_status": "withheld" if blockers else "usable",
                    "fit_reason": " ".join(blockers), "fitted_2theta_deg": center, "observed_fwhm_deg": width,
                    "weighted_residual_rms": fit["weighted_residual_rms"],
                    **({key: None for key in FACTORS} if blockers else estimates(unit_size)),
                    "estimated_quantity": "Uncorrected observed FWHM Scherrer apparent length",
                    "observed_integral_breadth_length_nm": None if blockers else float(
                        scherrer_size_nm(center, breadth, wavelength / 10, 1.)),
                    "certified_fourier_area_column_nm": area, "certified_area_u_k2_nm": area_u,
                    "certified_fourier_volume_column_nm": volume, "certified_volume_u_k2_nm": volume_u,
                })
    if {lot: len({row["run"] for row in rows if row["lot_nominal_nm"] == lot}) for lot in (15, 60)} != {15: 5, 60: 4}:
        raise ValueError("Expected all five 15 nm and four 60 nm native runs.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bm16", type=Path, default=Path("tmp/ceria_sources"))
    parser.add_argument("--x3b1", type=Path, default=ceria_x3b1.DEFAULT_CACHE_DIR)
    parser.add_argument("--ceria-cu", type=Path, default=Path("tmp/ceria_cu_sources"))
    parser.add_argument("--nist", type=Path, default=Path("data/nist_srm1979/srm_1979_cifs_20201110a.zip"))
    parser.add_argument("--output", type=Path, default=Path("validation/results"))
    args = parser.parse_args()
    ce = ceria_rows(args.bm16, args.x3b1, args.ceria_cu)
    zn = nist_rows(args.nist)
    nist_summary = {}
    for lot in (15, 60):
        usable = [row for row in zn if row["lot_nominal_nm"] == lot and row["fit_status"] == "usable"]
        nist_summary[str(lot)] = {
            "usable_run_reflections": len(usable), "n_runs": len({row["run"] for row in usable}),
            "n_distinct_certified_reflections": len({row["hkl"] for row in usable}),
            "median_apparent_estimates_nm": {key: float(np.median([row[key] for row in usable])) for key in FACTORS},
            "area_column_numerical_difference": differences(usable, "certified_fourier_area_column_nm"),
            "volume_column_numerical_difference": differences(usable, "certified_fourier_volume_column_nm"),
        }
    summary = {
        "fixed_factors": FACTORS, "refit_performed": False,
        "metric_definition": "Descriptive absolute and RMS differences between different size definitions. "
                             "These are not validated size-accuracy metrics.",
        "ceria": {
            "reference_url": CERIA_PAPER, "source_url": ceria_cu.DATASET_URL, "n_independent_specimens": 1,
            "calibration": "Each instrument's own annealed S2 reference, whose finite breadth is included in the subtraction.",
            "reference_volume_numerical_difference": differences(ce, "rietveld_volume_length_nm"),
            "fixed_reference_strain_sensitivity": differences(ce, "rietveld_reference_strain_nm"),
            "rows": ce,
        },
        "nist_zno": {
            "reference_url": NIST_CERTIFICATE, "paper": NIST_PAPER, "archive_sha256": ARCHIVE_SHA256,
            "fit_half_window_deg": NIST_HALF_WIDTH_DEG, "reflections": list(NIST_REFERENCES["15"]),
            "calibration": "Released measured rows use angle correction from SRM 660c. The matched "
                           "SRM 660b instrument-breadth profiles from the certification study are unavailable. "
                           "Instrument broadening remains in the reported widths.",
            "note": "Runs within each powder lot share the same directional certified references.",
            "lots_nominal_nm": nist_summary,
        },
    }
    args.output.mkdir(parents=True, exist_ok=True)
    for label, rows in (("ceria", ce), ("nist", zn)):
        with (args.output / f"fixed_k_transfer_{label}.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    payload = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    (args.output / "fixed_k_transfer.json").write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
