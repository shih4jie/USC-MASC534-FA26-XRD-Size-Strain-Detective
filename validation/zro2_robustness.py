"""Stress-test the frozen zirconia CNN on paired held-out simulations."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from ml.evaluation import error_metrics
from ml.preprocessing import denormalize_minmax
from validation.train_simulated_zro2_size import read_split
from validation.reproduce_size import notebook_namespace
from validation.simulate_zro2_size import sha256

SEED = 1534


def plot_summary(summary, path):
    import matplotlib.pyplot as plt

    baseline, *variants = summary
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.4), sharey=True, layout="constrained")
    for ax, factor, xlabel, base_level in zip(
        axes, ("log_noise", "sampling_step_deg"),
        ("Added log-intensity noise σ", "Sampling step (° 2θ)"), (0., .01)
    ):
        selected = [row for row in variants if row["factor"] == factor]
        x = [base_level, *[row["level"] for row in selected]]
        for key, label in (("mae_nm", "MAE"), ("rmse_nm", "RMSE")):
            ax.plot(x, [baseline[key], *[row[key] for row in selected]], "o-", label=label)
        ax.set(xlabel=xlabel, xticks=x, ylim=(0, None))
        ax.legend()
    axes[0].set_ylabel("Accepted prediction error (nm)")
    fig.suptitle("Synthetic ZrO₂ · fixed CNN · paired held-out sensitivity")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(folder, evidence):
    reference = json.loads((evidence / "zro2_gsas_size_benchmark.json").read_text())
    manifest = json.loads((folder / "simulation.json").read_text())
    if manifest != reference["dataset"] or not manifest.get("simulation_only"):
        raise ValueError("The simulation manifest must match the saved benchmark.")
    checkpoint = folder / "model/CNN.keras"
    if sha256(checkpoint) != reference["checkpoint_sha256"]:
        raise ValueError("Checkpoint hash does not match the saved benchmark.")
    tensor, truth, _, _ = read_split(folder, manifest, "test")
    _, ns = notebook_namespace()
    tf = ns["tf"]
    model = ns["keras"].models.load_model(
        checkpoint, compile=False, custom_objects={"Log10Layer": ns["Log10Layer"]})
    norm = reference["normalization"]
    noise = np.random.default_rng(SEED).standard_normal(tensor.shape).astype(np.float32)
    grid = np.arange(tensor.shape[1])
    conditions = [("baseline", 0.), ("log_noise", .05), ("log_noise", .15),
                  ("sampling_step_deg", .02), ("sampling_step_deg", .05)]
    summary, rows = [], []
    for factor, level in conditions:
        variant = tensor
        if factor == "log_noise":
            variant = tensor * np.exp(level * noise - level**2 / 2)
        if factor == "sampling_step_deg":
            indices = grid[::round(level / .01)]
            variant = np.array([np.interp(grid, indices, row[indices, 0, 0])
                                for row in tensor], dtype=np.float32)[:, :, None, None]
        valid = (np.isfinite(variant) & (variant > 0)).all(axis=(1, 2, 3))
        predictions = np.full(len(truth), np.nan)
        accepted_input = variant[valid]
        if len(accepted_input):
            raw = np.concatenate([model(accepted_input[i:i + 32], training=False).numpy()
                                  for i in range(0, len(accepted_input), 32)])
            predictions[valid] = denormalize_minmax(raw, np.asarray(norm["min"]),
                                                   np.asarray(norm["max"]))[:, 0] * 1000
        ok = valid & np.isfinite(predictions) & (predictions > 0)
        if factor == "baseline":
            archived = np.array([row["prediction_nm"] for row in reference["prediction_pairs"]])
            if not np.all(ok) or not np.allclose(predictions, archived, atol=5e-5, rtol=0):
                raise ValueError("Baseline predictions did not reproduce the archived test results.")
        metrics = error_metrics(truth[ok], predictions[ok]) if ok.any() else {
            "sample_count": 0, "mae": None, "rmse": None}
        summary.append({"factor": factor, "level": level, "attempts": len(truth),
                        "accepted": metrics["sample_count"], "mae_nm": metrics["mae"],
                        "rmse_nm": metrics["rmse"],
                        "bias_nm": float((predictions[ok] - truth[ok]).mean()) if ok.any() else None,
                        "input_rejection_rate": float((~valid).mean()),
                        "failure_rate": float((valid & ~ok).mean())})
        for i, (target, estimate) in enumerate(zip(truth, predictions)):
            rows.append((factor, level, i, target, estimate if ok[i] else "",
                         estimate - target if ok[i] else "",
                         "predicted" if ok[i] else "failure" if valid[i] else "input_rejected"))
    report = {"scope": "Synthetic ZrO2 held-out sensitivity with a fixed checkpoint",
              "checkpoint_sha256": reference["checkpoint_sha256"],
              "test_sha256": manifest["archive_sha256"]["test.npz"], "random_seed": SEED,
              "tensorflow": tf.__version__, "numpy": np.__version__, "summary": summary}
    (evidence / "zro2_robustness.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    with (evidence / "zro2_robustness_trials.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("factor", "level", "test_index", "truth_nm", "prediction_nm", "residual_nm", "status"))
        writer.writerows(rows)
    plot_summary(summary, evidence / "zro2_robustness.png")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("data/zro2_gsas_sim_v1"))
    parser.add_argument("--evidence", type=Path, default=Path("validation/results"))
    args = parser.parse_args()
    run(args.folder, args.evidence)
