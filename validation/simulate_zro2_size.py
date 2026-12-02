"""Generate labelled monoclinic ZrO2 powder patterns with GSAS-II.

Requires the GSAS-II scripting package and its compiled powder-profile modules.
Run as a module from the repository root.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "validation/inputs/zro2"
CIF = INPUTS / "9016714.cif"
INSTRUMENT = INPUTS / "cu_ka1_lab_sim.instprm"
GSAS_COMMIT = "46b3d7b541d344f9506848c37b35737b1a87ddac"
AXIS = np.linspace(15., 120., 10501)
SEED = 534
SPLITS = {"train": (800, 3), "validation": (160, 1), "test": (240, 1)}
SIZE_RANGE = (10., 150.)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def simulate_group(group):
    sizes, seeds, repeats = group
    # Each worker owns its project and temporary files. Keep GSAS diagnostics
    # quiet on success while allowing exceptions to propagate to the caller.
    with TemporaryDirectory(prefix="gsas-zro2-") as scratch:
        with open(os.devnull, "w") as quiet, redirect_stdout(quiet):
            from GSASII import GSASIIscriptable as g2

            g2.SetPrintLevel("error")
            project = g2.G2Project(newgpx=str(Path(scratch) / "zro2.gpx"))
            phase = project.add_phase(str(CIF), phasename="m-ZrO2")
            hist = project.add_simulated_powder_histogram(
                "m-ZrO2", str(INSTRUMENT), 15., 120., Npoints=10501,
                phases=[phase], scale=1.,
            )
            if hist.data["Sample Parameters"]["Type"] != "Bragg-Brentano":
                raise ValueError("Instrument file did not configure Bragg-Brentano geometry.")
            np.testing.assert_allclose(hist.getdata("x"), AXIS, atol=1e-10, rtol=0)
            if phase.data["General"]["SGData"]["SpGrp"].replace(" ", "") != "P21/c":
                raise ValueError("Unexpected space group for COD 9016714.")
            rows = []
            for size, seed in zip(sizes, seeds):
                phase.setSampleProfile(hist, "size", "isotropic", float(size / 1000), LGmix=1.)
                phase.setSampleProfile(hist, "microstrain", "isotropic", 0., LGmix=1.)
                project.refine()
                phase, hist = project.phases()[0], project.histograms()[0]
                if hist.data["Sample Parameters"]["Type"] != "Bragg-Brentano":
                    raise ValueError("GSAS-II histogram geometry changed.")
                raw_profile = hist.getdata("ycalc") - hist.getdata("background")
                if np.ma.getmaskarray(raw_profile).any():
                    raise ValueError("GSAS-II produced masked profile channels.")
                profile = np.asarray(raw_profile, dtype=float)
                if not np.isfinite(profile).all() or profile.min() < -1e-7 or profile.max() <= 0:
                    raise ValueError("Invalid GSAS-II diffraction intensity.")
                # Peak scale is sampled independently of size. This avoids a
                # fixed peak amplitude cue tied to the size label.
                profile = np.maximum(profile, 0) / profile.max()
                rng = np.random.default_rng(int(seed))
                for _ in range(repeats):
                    peak_counts = rng.uniform(3000., 12000.)
                    bg_level = rng.uniform(25., 120.)
                    slope = rng.uniform(-.35, .35)
                    shape = np.linspace(-1., 1., len(AXIS))
                    mean = profile * peak_counts + bg_level * (1 + slope * shape)
                    # One-count detector offset keeps the notebook's log10
                    # defined, even for zero Poisson samples.
                    observed = rng.poisson(mean).astype(np.float32) + 1.
                    rows.append((observed, size, peak_counts, bg_level, slope, seed))
    intensity, size, counts, background, slope, seed = zip(*rows)
    return (np.stack(intensity), np.asarray(size), np.asarray(counts),
            np.asarray(background), np.asarray(slope), np.asarray(seed, dtype=np.uint64))


def generate(output, workers):
    output.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    sources = np.random.SeedSequence(SEED).spawn(len(SPLITS))
    groups_by_split = {}
    all_sizes = []
    for (name, (count, repeats)), source in zip(SPLITS.items(), sources):
        rng = np.random.default_rng(source)
        sizes = rng.uniform(*SIZE_RANGE, size=count)
        seeds = rng.integers(0, 2**63, size=count, dtype=np.uint64)
        all_sizes.extend(sizes)
        groups_by_split[name] = [
            (sizes[i:i + 16], seeds[i:i + 16], repeats)
            for i in range(0, count, 16)
        ]
    if len(set(all_sizes)) != len(all_sizes):
        raise ValueError("Size labels overlap across clean-profile groups.")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name, groups in groups_by_split.items():
            rows = []
            for index, group_result in enumerate(pool.map(simulate_group, groups), 1):
                rows.append(group_result)
                if index % 10 == 0 or index == len(groups):
                    print(f"{name}: {index}/{len(groups)} GSAS-II groups", flush=True)
            arrays = [np.concatenate(values) for values in zip(*rows)]
            np.savez(output / f"{name}.npz", two_theta_deg=AXIS, intensity=arrays[0],
                     size_nm=arrays[1], peak_counts=arrays[2], background_counts=arrays[3],
                     background_slope=arrays[4], profile_rng_seed=arrays[5])
    manifest = {
        "simulation_only": True, "phase": "monoclinic ZrO2, P21/c",
        "cif_entry": "COD 9016714 revision 303136",
        "cif_source": "https://qiserver.ugr.es/cod/9016714.cif",
        "cif_sha256": sha256(CIF), "gsas_ii_source_commit": GSAS_COMMIT,
        "gsas_ii_binary_release": "v1.0.1 mac_arm_p3.12_n2.2 (build commit 5ee00ee)",
        "instrument_sha256": sha256(INSTRUMENT), "instrument_file": INSTRUMENT.name,
        "geometry": "Bragg-Brentano", "wavelength_angstrom": 1.54059,
        "angular_grid": {"min_deg": 15., "max_deg": 120., "step_deg": .01, "points": 10501},
        "microstrain": 0., "size_profile": "isotropic Lorentzian GSAS-II size",
        "size_range_nm": SIZE_RANGE, "seed": SEED,
        "noise": "Poisson with independent peak scale and sloped background plus one-count offset",
        "split_counts": {k: {"unique_gsas_profiles": n, "patterns": n * reps}
                         for k, (n, reps) in SPLITS.items()},
        "archive_sha256": {f"{name}.npz": sha256(output / f"{name}.npz") for name in SPLITS},
        "generation_seconds": perf_counter() - start,
    }
    (output / "simulation.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    generate(args.output, args.workers)
