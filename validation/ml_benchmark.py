"""CLI metrics/figures for already reproduced, provenance-documented test outputs.

No data/weights are bundled here. This script does not substitute Spinel's
unlabeled experimental examples for the published monoclinic-ZrO2 test split.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from ml.benchmark import benchmark_predictions


def save_benchmark_plot(truth, predicted, output, title, reference_label="True size (nm)"):
    import matplotlib.pyplot as plt

    errors = predicted - truth
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), layout="constrained")
    points = {"s": 5, "color": "#126782", "alpha": 0.4, "linewidths": 0}
    axes[0].scatter(truth, predicted, **points)
    axes[0].plot([truth.min(), truth.max()], [truth.min(), truth.max()], "k--",
                 linewidth=1, label="Exact agreement")
    axes[0].set(xlabel=reference_label, ylabel="Predicted size (nm)")
    axes[0].legend(frameon=False, fontsize="small")
    axes[1].hist(errors, bins=30, color="#126782")
    axes[1].set(xlabel="Residual (nm)", ylabel="Count")
    axes[2].scatter(truth, errors, **points)
    axes[2].axhline(0, color="black", linestyle="--", linewidth=1)
    axes[2].set(xlabel=reference_label, ylabel="Residual (nm)")
    fig.suptitle(title)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("predictions",help="NPZ with truth_nm and predicted_nm vectors")
    p.add_argument("--provenance",required=True,help="JSON with source, test_split, checkpoint_sha256, preprocessing")
    p.add_argument("--output",default="validation/results/ml")
    args=p.parse_args()
    provenance=json.loads(Path(args.provenance).read_text())
    for key in ["source","test_split","checkpoint_sha256","preprocessing"]:
        if not provenance.get(key):raise ValueError(f"Missing provenance: {key}")
    with np.load(args.predictions,allow_pickle=False) as arrays:
        truth,pred=arrays["truth_nm"],arrays["predicted_nm"]
    metrics=benchmark_predictions(truth,pred)
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    (out/"metrics.json").write_text(json.dumps({**metrics,"units":"nm","provenance":provenance},indent=2))
    save_benchmark_plot(truth, pred, out/"benchmark.png", "Source: "+provenance["source"])
    print(json.dumps(metrics))


if __name__=="__main__":main()
