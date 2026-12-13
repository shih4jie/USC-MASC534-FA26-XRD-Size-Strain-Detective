"""Offline calcite QA. Run python -m validation.independent_qa.reproduce from the root."""
import argparse
import csv
from pathlib import Path
import sys

from xrd.batch_analysis import analyze_peaks
from xrd.io import read_pattern
from xrd.peak_detection import detect_peaks

HERE = Path(__file__).resolve().parent


def run_cases():
    with (HERE / "TRUTH_calcite_synthetic_set.csv").open(newline="", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    for case in cases:
        pattern = read_pattern((HERE / case["file"]).read_bytes())
        centers, _ = detect_peaks(pattern.two_theta_deg, pattern.intensity, 0.10,
                                  min_separation_deg=0.20)
        instrument = dict(mode="constant", profile="Gaussian",
                          fwhm_deg=float(case["instrument_fwhm_deg"]))

        def evaluate(width_model, isolated):
            return analyze_peaks(pattern, centers, 0.1540598, profile="Gaussian",
                                 shape_factor=0.9, instrument=width_model,
                                 isolated_confirmed=isolated, size_dominated=True)

        # The normal isolation gate must withhold sizes. Override it ONLY here
        # to stress-test a single Gaussian against the known synthetic doublets.
        guarded = evaluate(instrument, False)
        if any(r["size_nm"] is not None for r in guarded["peaks"]):
            raise AssertionError(f'Unexpected size without isolation for {case["file"]}')
        raw = evaluate(None, True)
        declared = evaluate(instrument, True)
        target = float(case["true_size_nm"])
        uncorrected = raw["summary"]["median_nm"]
        estimate = declared["summary"]["median_nm"]
        row = dict(file=case["file"], true_size_nm=case["true_size_nm"],
                   Ka2=case["Ka2"], step_deg=case["step_deg"],
                   unknown_nm=f"{uncorrected:.6f}", declared_0_06_deg_nm=f"{estimate:.6f}",
                   signed_error_unknown_pct=f"{100*(uncorrected/target-1):+.6f}",
                   signed_error_declared_pct=f"{100*(estimate/target-1):+.6f}",
                   accepted_declared=declared["summary"]["count"], detected=len(centers))
        yield row, declared["peaks"]


def plot(cases, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    ink, blue, orange, teal = "#173345", "#286793", "#BA501B", "#007965"
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.25, 5))
    fig.subplots_adjust(left=.08, right=.975, bottom=.17, top=.83, wspace=.39)
    for ax in (left, right):
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#94A9B4")
        ax.tick_params(length=0, pad=6, colors=ink, labelsize=12)
        ax.set_axisbelow(True)
    fits = next(peaks for row, peaks in cases if "_C_" in row["file"])
    fit, = [r["fit"] for r in fits if r["size_nm"] is not None]
    left.grid(axis="y", color="#DFE7EB")
    left.scatter(fit.x, fit.observed, color=blue, s=15, label="Synthetic data")
    left.plot(fit.x, fit.fitted, color=orange, linewidth=2, label="One Gaussian")
    left.set_xlabel("2θ (degrees)", fontsize=13, color=ink, labelpad=9)
    left.set_ylabel("Intensity (counts)", fontsize=13, color=ink)
    left.set_title("C   |   Calcite (104) doublet", fontsize=15, loc="left",
                   weight="bold", color=ink, pad=27)
    left.legend(loc="lower left", bbox_to_anchor=(-.02, 1.0), fontsize=11,
                borderaxespad=0, ncol=2, frameon=False, labelcolor=ink)
    right.set_title("Size error with a 0.06° instrument width", fontsize=15,
                    loc="left", weight="bold", color=ink, pad=27)
    right.grid(axis="x", color="#DFE7EB")
    right.axvline(0, color=ink, linewidth=1.2)
    labels = []
    for i, (row, _) in enumerate(cases):
        labels.append(f'{row["file"].split("_")[2]}    {row["true_size_nm"]} nm')
        val = float(row["signed_error_declared_pct"])
        color = orange if row["Ka2"] == "True" else teal
        right.barh(i, val, height=.45, color=color)
        right.text(val + (-.7 if val < 0 else .7), i, f"{val:+.2f}%",
                   ha="right" if val < 0 else "left", va="center", fontsize=12,
                   color=color, weight="bold")
    right.set_yticks(range(len(labels)), labels)
    right.invert_yaxis()
    right.set_xlim(-46, 12)
    right.set_xlabel("Signed error relative to simulated size (%)", fontsize=12,
                     color=ink, labelpad=9)
    right.legend(handles=[Line2D([], [], lw=6, color=c, label=s) for c, s in
                          [(orange, "Cu Kα₁ + Kα₂"), (teal, "Cu Kα₁ only")]],
                 loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=11,
                 frameon=False, labelcolor=ink, borderaxespad=0)
    fig.savefig(path, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figure", type=Path, help="Save the two-panel plot here.")
    args = parser.parse_args()
    results = list(run_cases())
    out = csv.DictWriter(sys.stdout, fieldnames=list(results[0][0]), lineterminator="\n")
    out.writeheader()
    out.writerows(row for row, _ in results)
    if args.figure:
        plot(results, args.figure)
