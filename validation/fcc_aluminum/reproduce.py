"""Reproduce Yijia Wang's FCC Al simulations with the app's analysis pipeline.

Run from the project root: python -m validation.fcc_aluminum.reproduce --out tmp/fcc_al
"""
import argparse
import csv
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
import pandas as pd

from xrd.batch_analysis import analyze_peaks
from xrd.io import read_pattern
from xrd.peak_detection import detect_peaks

WAVELENGTH_A = 1.5406
LATTICE_A = 4.0495
K = 0.9
INSTRUMENT_DEG = 0.050
REFLECTIONS = [((1, 1, 1), 1000), ((2, 0, 0), 550), ((2, 2, 0), 350),
               ((3, 1, 1), 250), ((2, 2, 2), 150)]


def simulate(size_nm, strain_pct, rng):
    """Generate a two-column upload. The forward model is independent of the fitter."""
    x = np.arange(30.0, 90.001, 0.01)
    y = 20 + 0.05 * (x - 30)
    for (h, k, l), height in REFLECTIONS:
        d = LATTICE_A / np.sqrt(h*h + k*k + l*l)
        theta = np.arcsin(WAVELENGTH_A / (2*d))
        size_width = K * (WAVELENGTH_A / 10) / (size_nm * np.cos(theta))
        strain_width = 4 * (strain_pct / 100) * np.tan(theta)
        # Lorentzian FWHMs add on the same 2-theta axis, all in degrees.
        gamma = (np.degrees(size_width) + np.degrees(strain_width) + INSTRUMENT_DEG) / 2
        y += height * (gamma**2 / ((x - np.degrees(2*theta))**2 + gamma**2))
    y = np.clip(y + rng.normal(0, 1.5, size=len(x)), 0, None)
    df = pd.DataFrame({"2theta": x, "intensity": y})
    return df.to_csv(index=False, lineterminator="\n").encode("utf-8")


def patterns():
    """Yield the original eleven scans in the order used in the contributor's notebook."""
    # The second scan continues the same random stream as the first.
    rng = np.random.default_rng(534)
    for size in (40, 100):
        name = f"al_fcc_{size}nm_true_inst_0p050deg.csv"
        yield name, size, 0.0, simulate(size, 0.0, rng)
    for size in (40, 70, 100):
        for strain in (0.1, 0.2, 0.3):
            tag = f"{strain:.1f}".replace(".", "p")
            name = f"al_fcc_D{size}nm_eps{tag}pct_inst0p050deg.csv"
            seed = 53400 + size * 100 + round(strain * 100)
            yield name, size, strain, simulate(size, strain, np.random.default_rng(seed))


def analyze_scan(content, *, multi):
    """Return estimates using only the CSV and declared settings, without target labels."""
    pattern = read_pattern(content)
    centers, _ = detect_peaks(pattern.two_theta_deg, pattern.intensity, 0.10,
                              smoothing=False, min_separation_deg=0.20)
    if len(centers) != len(REFLECTIONS) or not 38 < centers[0] < 39:
        raise ValueError("Expected five FCC Al peaks with (111) most prominent.")
    selected = centers if multi else centers[:1]
    for assumed in ((INSTRUMENT_DEG,) if multi else (0.040, 0.050, 0.060)):
        result = analyze_peaks(
            pattern, selected, WAVELENGTH_A / 10, profile="Lorentzian", shape_factor=K,
            instrument={"mode": "constant", "profile": "Lorentzian", "fwhm_deg": assumed},
            isolated_confirmed=True, same_phase_confirmed=multi, size_dominated=not multi,
            window_half_width=None if multi else 1.2,
        )
        summary, wh = result["summary"], result["wh"]
        if summary["count"] != len(selected):
            raise ValueError(f"Only {summary['count']} of {len(selected)} peaks passed.")
        if multi and wh["status"] != "available":
            raise ValueError(wh["reason"])
        yield dict(
            assumed_fwhm_deg=assumed, accepted_peaks=summary["count"],
            scherrer_nm=summary["median_nm"],
            wh_nm=wh["result"]["size_nm"] if multi else None,
            wh_strain_pct=100 * wh["result"]["microstrain"] if multi else None,
        )


def run_cases(scans):
    """Score estimates before rounding. Each zero-strain pattern is used three times."""
    for name, size, strain, data in scans:
        for fit in analyze_scan(data, multi=strain > 0):
            yield dict(
                file=name, true_size_nm=size, true_strain_pct=strain,
                instrument_fwhm_deg=INSTRUMENT_DEG, **fit,
                scherrer_size_error_pct=100 * (fit["scherrer_nm"] / size - 1),
                wh_size_error_pct=100 * (fit["wh_nm"] / size - 1) if strain else None,
                wh_strain_error_pct=100 * (fit["wh_strain_pct"] / strain - 1) if strain else None,
            )


def csv_bytes(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in row.items()})
    return stream.getvalue().encode("utf-8")


def export(out):
    from .plot import plot_results

    scans = list(patterns())
    rows = list(run_cases(scans))
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.csv").write_bytes(csv_bytes(rows))
    manifest = [
        dict(file=name, true_size_nm=size, true_strain_pct=strain, wavelength_A=WAVELENGTH_A,
             instrument_fwhm_deg=INSTRUMENT_DEG, profile="Lorentzian", shape_factor=K,
             reflection_count=len(REFLECTIONS))
        for name, size, strain, _ in scans
    ]
    with ZipFile(out / "patterns.zip", "w") as archive:
        # Fixed timestamps keep the package independent of the export date.
        for name, _, _, data in scans:
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        archive.writestr(ZipInfo("manifest.csv"), csv_bytes(manifest), compress_type=ZIP_DEFLATED)
    plot_results(rows, out / "comparison.png")
    print(f"Saved {len(scans)} patterns, {len(rows)} analyses and the figure to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("tmp/fcc_al"))
    export(parser.parse_args().out)
