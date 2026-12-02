"""Train the original Size CNN on the separately generated GSAS-II benchmark."""
import argparse
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np

from ml.benchmark import benchmark_predictions
from ml.preprocessing import denormalize_minmax, original_input_tensor
from validation.reproduce_size import NOTEBOOK_SHA256, REVISION, notebook_namespace, run_cell
from validation.simulate_zro2_size import AXIS, SEED, sha256


def read_split(folder, manifest, name):
    path = folder / f"{name}.npz"
    if sha256(path) != manifest["archive_sha256"][path.name]:
        raise ValueError(f"Input archive changed: {path.name}")
    with np.load(path, allow_pickle=False) as data:
        axis = data["two_theta_deg"]
        intensity = data["intensity"]
        size_nm = data["size_nm"]
        seeds = data["profile_rng_seed"]
    count = manifest["split_counts"][name]["patterns"]
    if (not np.array_equal(axis, AXIS) or intensity.shape != (count, len(AXIS))
            or size_nm.shape != (count,) or seeds.shape != (count,)
            or not np.isfinite(size_nm).all() or np.any(size_nm <= 0)):
        raise ValueError(f"Invalid simulated {name} data.")
    return original_input_tensor(intensity), size_nm, set(seeds), set(size_nm)


def check_disjoint(a, b):
    if a[2] & b[2] or a[3] & b[3]:
        raise ValueError("A clean GSAS-II profile or size label occurs in multiple splits.")


def plot_results(truth, predicted, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 11})
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    bounds = [min(truth.min(), predicted.min()), max(truth.max(), predicted.max())]
    a.scatter(truth, predicted, alpha=.62, s=16, color="#126782")
    a.plot(bounds, bounds, linestyle="--", linewidth=1, color="#4d4d4d", label="Exact agreement")
    a.set(xlabel="Simulated reference size (nm)", ylabel="CNN prediction (nm)",
          xlim=bounds, ylim=bounds, aspect="equal")
    a.legend(frameon=False)
    b.axhline(0, linestyle="--", linewidth=1, color="#4d4d4d")
    b.scatter(truth, predicted - truth, alpha=.62, s=16, color="#126782")
    b.set(xlabel="Simulated reference size (nm)", ylabel="Prediction minus reference (nm)")
    for ax in (a, b):
        ax.grid(alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle(f"Monoclinic ZrO₂ · GSAS-II held-out simulation · n = {len(truth)}")
    fig.savefig(output / "zro2_gsas_size_benchmark.png", dpi=180)
    plt.close(fig)


def train(folder, output, evidence):
    sim = json.loads((folder / "simulation.json").read_text())
    if sim.get("simulation_only") is not True:
        raise ValueError("This runner requires the generated simulation manifest.")
    output.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=True)
    cells, ns = notebook_namespace()
    tf, keras = ns["tf"], ns["keras"]
    keras.utils.set_random_seed(SEED)
    for idx in (7, 8):
        run_cell(cells, idx, ns)
    train_split = read_split(folder, sim, "train")
    val_split = read_split(folder, sim, "validation")
    check_disjoint(train_split, val_split)
    target_um = train_split[1][:, None] / 1000
    normalizer = ns["NormalizeL"](target_um, norm="MinMax")
    lo, hi = normalizer.ymin, normalizer.ymax

    def dataset(split, shuffle=False):
        labels_um = split[1][:, None] / 1000
        scaled = normalizer.forward(labels_um.copy()).astype(np.float32)
        ds = tf.data.Dataset.from_tensor_slices((split[0], scaled))
        if shuffle:
            ds = ds.shuffle(len(labels_um), seed=SEED, reshuffle_each_iteration=True)
        return ds.batch(32).prefetch(2)

    ns.update(save_path=str(output), train_dataset=dataset(train_split, shuffle=True),
              val_dataset=dataset(val_split))
    started = perf_counter()
    run_cell(cells, 10, ns)
    elapsed = perf_counter() - started
    checkpoint = output / "CNN.keras"
    model = keras.models.load_model(checkpoint, compile=False,
                                  custom_objects={"Log10Layer": ns["Log10Layer"]})
    history = ns["cnn_hist"].history
    # The test archive is read only after validation selected a checkpoint.
    test_split = read_split(folder, sim, "test")
    check_disjoint(train_split, test_split)
    check_disjoint(val_split, test_split)
    raw = np.concatenate([model(test_split[0][i:i + 32], training=False).numpy()
                          for i in range(0, len(test_split[1]), 32)])
    truth = test_split[1]
    predicted = denormalize_minmax(raw, lo, hi)[:, 0] * 1000
    report = benchmark_predictions(truth, predicted)
    report.update({
        "scope": "New synthetic GSAS-II split. Accuracy is limited to this simulated domain.",
        "benchmark_train_median_baseline_mae_nm": float(np.abs(truth - np.median(train_split[1])).mean()),
        "notebook_commit": REVISION, "notebook_sha256": NOTEBOOK_SHA256,
        "checkpoint": str(checkpoint), "checkpoint_sha256": sha256(checkpoint),
        "dataset": sim, "random_seed": SEED, "epochs": 5, "batch_size": 32,
        "optimizer": "Adam", "initial_learning_rate": 1e-4,
        "training_seconds": elapsed, "best_epoch": int(np.argmin(history["val_loss"])) + 1,
        "training_history": history,
        "normalization": {"unit": "micrometre", "min": lo.tolist(), "max": hi.tolist(),
                          "fitted_on": "train only"},
        "versions": {"python": platform.python_version(), "tensorflow": tf.__version__,
                     "keras": keras.__version__, "numpy": np.__version__},
    })
    (output / "normalization.json").write_text(json.dumps(report["normalization"], indent=2) + "\n")
    (evidence / "zro2_gsas_size_benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    np.savetxt(evidence / "zro2_gsas_size_predictions.csv",
               np.column_stack((truth, predicted, predicted - truth, 100 * abs(predicted - truth) / truth)),
               delimiter=",", comments="",
               header="reference_size_nm,predicted_size_nm,residual_nm,absolute_relative_error_percent")
    plot_results(truth, predicted, evidence)
    print(json.dumps({k: report[k] for k in ("sample_count", "mae", "rmse",
                                           "mean_absolute_relative_error_percent",
                                           "nonpositive_prediction_count", "training_seconds")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, default=Path("validation/results"))
    args = parser.parse_args()
    train(args.data, args.output, args.evidence)
