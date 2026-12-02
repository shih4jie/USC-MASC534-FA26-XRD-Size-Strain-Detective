"""Reproduce the pinned LPA-NN Size notebook on the published V1 split.

Run from the project root: python -m validation.reproduce_size --data data/lpa_nn_size
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys

from ml.benchmark import benchmark_predictions

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "third_party/LPA-NN/Size"
REVISION = "87f54292b29ae8b2ff40b00b6b9fb549d36ea23f"
NOTEBOOK_SHA256 = "b32dc51b0fabc457547621b25a8ad4cfc69ab4ddb3b6c99fce1ddc5602ef1a81"
UTILITIES_SHA256 = "8ca52827aa14ebe5ea88696db713413dea73078d97384749b4d8cd4bbf8efa5f"
ARCHIVES = {
    "train_size.npz": (6059958836, "0cd31ac9458eb33d94b6022769761c95"),
    "test_size.npz": (673347924, "3474bd2510058d26d80e4f368a051a3f"),
}


def archive_evidence(path):
    expected_length, expected_md5 = ARCHIVES[path.name]
    if not path.is_file():
        raise ValueError(f"Missing published archive: {path}")
    if path.stat().st_size != expected_length:
        raise ValueError(f"Wrong file size for {path.name}; download the complete V1 archive.")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "md5").hexdigest()
    if digest != expected_md5:
        raise ValueError(f"Published MD5 mismatch for {path.name}.")
    return {"bytes": expected_length, "md5": digest}


def notebook_namespace():
    notebook = (UPSTREAM / "01a_train_size.ipynb").read_bytes()
    util_path = UPSTREAM / "utilities.py"
    if hashlib.sha256(notebook).hexdigest() != NOTEBOOK_SHA256:
        raise ValueError("Training notebook does not match the audited revision.")
    if hashlib.sha256(util_path.read_bytes()).hexdigest() != UTILITIES_SHA256:
        raise ValueError("Notebook utilities do not match the audited revision.")
    import numpy as np
    import tensorflow as tf

    spec = importlib.util.spec_from_file_location("lpa_nn_size_utilities", util_path)
    utilities = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = utilities
    spec.loader.exec_module(utilities)
    namespace = {
        "np": np, "tf": tf, "keras": tf.keras, "Log10Layer": utilities.Log10Layer,
        "NormalizeL": utilities.NormalizeL, "input_shape": (10501, 1, 1),
        "list_phases": ["m_ZrO2"], "list_labels": ["size"],
    }
    return json.loads(notebook)["cells"], namespace


def run_cell(cells, index, namespace):
    source = "".join(cells[index]["source"])
    if index == 10:
        # Keras 3 requires its native extension for this full-model callback.
        source = source.replace('"/CNN.hdf5"', '"/CNN.keras"')
    exec(compile(source, f"01a_train_size.ipynb:cell-{index}", "exec"), namespace)


def prepare_training_data(path, namespace, output):
    np, tf = namespace["np"], namespace["tf"]
    with np.load(path, allow_pickle=False) as archive:
        patterns = archive["train_data"]
        all_labels = archive["train_label"]
    if patterns.shape != (71971, 10501) or all_labels.shape != (71971, 24):
        raise ValueError("Unexpected published training array dimensions.")
    labels = all_labels[:, [20]]
    if not np.isfinite(labels).all() or np.any(labels <= 0) or labels.min() == labels.max():
        raise ValueError("Invalid labelled monoclinic ZrO2 training size range.")
    # Match the notebook: MinMax uses the published training archive only,
    # then one permutation and 10% internal validation. No second pattern copy.
    normalizer = namespace["NormalizeL"](labels, norm="MinMax")
    labels = normalizer.forward(labels.copy())
    indices = np.arange(len(patterns))
    np.random.shuffle(indices)
    cutoff = int(len(indices) * 0.1)
    np.save(output / "internal_validation_indices.npy", indices[:cutoff])
    np.save(output / "optimization_indices.npy", indices[cutoff:])

    def generator():
        for index in indices:
            row = patterns[index].astype(np.float32)
            if not np.isfinite(row).all() or np.any(row <= 0):
                raise ValueError("Notebook Log10Layer requires positive finite float32 intensities.")
            yield row[:, None, None], labels[index].astype(np.float32)

    dataset = tf.data.Dataset.from_generator(
        generator,
        output_signature=(tf.TensorSpec((10501, 1, 1), tf.float32), tf.TensorSpec((1,), tf.float32)),
    ).apply(tf.data.experimental.assert_cardinality(len(indices)))
    namespace["train_dataset"] = dataset.skip(cutoff).batch(32).prefetch(tf.data.AUTOTUNE)
    namespace["val_dataset"] = dataset.take(cutoff).batch(32).prefetch(tf.data.AUTOTUNE)
    (output / "normalization.json").write_text(json.dumps({
        "label_column": 20, "method": "MinMax", "unit": "micrometre",
        "minimum": normalizer.ymin.tolist(), "maximum": normalizer.ymax.tolist(),
    }, indent=2) + "\n")
    return normalizer, cutoff


def evaluate(path, model, namespace, normalizer):
    from ml.preprocessing import original_input_tensor

    np = namespace["np"]
    with np.load(path, allow_pickle=False) as archive:
        patterns, labels = archive["test_data"], archive["test_label"]
    if patterns.shape != (7997, 10501) or labels.shape != (7997, 24):
        raise ValueError("Unexpected published test array dimensions.")
    outputs = []
    for start in range(0, len(patterns), 32):
        tensor = original_input_tensor(patterns[start:start + 32])
        outputs.append(model(tensor, training=False).numpy())
    predicted_nm = normalizer.backwards(np.concatenate(outputs))[:, 0].astype(float) * 1000
    return labels[:, 20].astype(float) * 1000, predicted_nm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/lpa_nn_size")
    parser.add_argument("--output", type=Path, default=ROOT / "data/lpa_nn_size/run")
    parser.add_argument("--seed", type=int, default=534)
    parser.add_argument("--check-architecture", action="store_true")
    args = parser.parse_args()

    try:
        if not args.check_architecture:
            train_path, test_path = (args.data / name for name in ARCHIVES)
            # Test metadata is checked again after training. No test labels or
            # intensities are opened until model selection is complete.
            archives = {path.name: archive_evidence(path) for path in (train_path, test_path)}
        cells, ns = notebook_namespace()
        np, tf, keras = ns["np"], ns["tf"], ns["keras"]
        keras.utils.set_random_seed(args.seed)
        for index in (7, 8):
            run_cell(cells, index, ns)
        model = ns["cnn"]
        if tuple(model.input_shape) != (None, 10501, 1, 1) or tuple(model.output_shape) != (None, 1):
            raise ValueError("Unexpected Size notebook model dimensions.")
        if args.check_architecture:
            print(f"Notebook architecture built: {model.input_shape} -> {model.output_shape}, "
                  f"{model.count_params():,} parameters. Training and evaluation were not run.")
            return

        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False)
        ns["save_path"] = str(output)
        normalizer, val_count = prepare_training_data(train_path, ns, output)
        run_cell(cells, 10, ns)
        checkpoint = output / "CNN.keras"
        del ns["train_dataset"], ns["val_dataset"]
        selected = keras.models.load_model(checkpoint, compile=False,
                                           custom_objects={"Log10Layer": ns["Log10Layer"]})
        history = ns["cnn_hist"].history
        with checkpoint.open("rb") as stream:
            checkpoint_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
        if archive_evidence(test_path) != archives[test_path.name]:
            raise ValueError("Test archive changed after training.")
        truth_nm, prediction_nm = evaluate(test_path, selected, ns, normalizer)
        metrics = benchmark_predictions(truth_nm, prediction_nm)
        provenance = {
            "source": "Recherche Data Gouv SVQART V1, monoclinic ZrO2 label column 20",
            "test_split": "All 7997 published test_size.npz rows, evaluated after checkpoint selection",
            "checkpoint_sha256": checkpoint_sha256,
            "preprocessing": "Positive float32 with two singleton dimensions; log10 inside CNN",
            "notebook_commit": REVISION, "notebook_sha256": NOTEBOOK_SHA256,
            "checkpoint_format": "Keras 3 native .keras format",
            "archives": archives, "seed": args.seed, "batch_size": 32, "epochs": 5,
            "learning_rate": 1e-4, "validation_count": val_count,
            "optimization_count": 71971 - val_count, "best_epoch": int(np.argmin(history["val_loss"])) + 1,
            "versions": {"python": platform.python_version(), "tensorflow": tf.__version__,
                         "keras": keras.__version__, "numpy": np.__version__},
        }
        np.savez(output / "test_predictions.npz", truth_nm=truth_nm, predicted_nm=prediction_nm)
        (output / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
        (output / "metrics.json").write_text(json.dumps({**metrics, "provenance": provenance}, indent=2) + "\n")
        (output / "training_history.json").write_text(json.dumps(history, indent=2) + "\n")
        print(json.dumps({key: metrics[key] for key in ("sample_count", "mae", "rmse",
                          "mean_absolute_relative_error_percent", "nonpositive_prediction_count")}))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Size reproduction stopped: {exc}\n")


if __name__ == "__main__":
    main()
