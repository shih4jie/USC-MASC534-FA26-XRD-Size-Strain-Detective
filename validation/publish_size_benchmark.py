"""Export the reproduced SVQART size benchmark for the Validation dashboard."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ml.benchmark import benchmark_predictions
from validation.ml_benchmark import save_benchmark_plot
from validation.reproduce_size import ARCHIVES, NOTEBOOK_SHA256, REVISION, ROOT


def publish(run, output):
    provenance = json.loads((run / "provenance.json").read_text())
    history = json.loads((run / "training_history.json").read_text())
    expected_archives = {name: {"bytes": size, "md5": md5} for name, (size, md5) in ARCHIVES.items()}
    if (provenance["archives"] != expected_archives or provenance["notebook_commit"] != REVISION
            or provenance["notebook_sha256"] != NOTEBOOK_SHA256):
        raise ValueError("The run does not identify the published Size archives and pinned notebook.")
    with (run / "CNN.keras").open("rb") as file:
        checkpoint_sha256 = hashlib.file_digest(file, "sha256").hexdigest()
    if checkpoint_sha256 != provenance["checkpoint_sha256"]:
        raise ValueError("The checkpoint does not match the recorded benchmark provenance.")
    if (len(history["val_loss"]) != provenance["epochs"]
            or int(np.argmin(history["val_loss"])) + 1 != provenance["best_epoch"]):
        raise ValueError("The recorded checkpoint selection does not match the validation history.")
    with np.load(run / "test_predictions.npz", allow_pickle=False) as predictions:
        truth, predicted = predictions["truth_nm"], predictions["predicted_nm"]
    if truth.shape != (7997,) or predicted.shape != truth.shape:
        raise ValueError("The run must contain one prediction per published test pattern.")

    errors = predicted - truth
    metrics = benchmark_predictions(truth, predicted)
    metrics.pop("prediction_pairs")
    report = {
        **metrics,
        "residual_sample_std_nm": float(np.std(errors, ddof=1)),
        "dataset_doi": "https://doi.org/10.57745/SVQART",
        "dataset_citation": "A. Boulle and A. Souesme (2025), SVQART V1, Recherche Data Gouv",
        "scope": "Held-out synthetic monoclinic ZrO₂ sizes. Experimental accuracy remains unverified.",
        "provenance": provenance,
        "training_history": history,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "lpa_nn_size_benchmark.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    np.savetxt(
        output / "lpa_nn_size_predictions.csv",
        np.column_stack((truth, predicted, errors, 100 * np.abs(errors) / truth)),
        delimiter=",", fmt="%.12g", comments="",
        header="reference_size_nm,predicted_size_nm,residual_nm,absolute_relative_error_percent",
    )
    save_benchmark_plot(
        truth, predicted, output / "lpa_nn_size_benchmark.png",
        title=f"LPA-NN · SVQART V1 · Monoclinic ZrO₂ simulation (n = {len(truth):,})",
        reference_label="Simulated size (nm)",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "data/lpa_nn_size/run")
    parser.add_argument("--output", type=Path, default=ROOT / "validation/results")
    options = parser.parse_args()
    publish(options.run, options.output)
