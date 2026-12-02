"""Inference on the official held-out patterns for the reproduced Size model."""
from functools import lru_cache
import hashlib
import json
from stat import S_ISREG
from zipfile import BadZipFile, ZipFile

import numpy as np

from .lpa_nn_adapter import file_sha256, log10_layer_class
from .preprocessing import denormalize_minmax, original_input_tensor

SIZE_TEST_COUNT = 7997
SIZE_TEST_MD5 = "3474bd2510058d26d80e4f368a051a3f"
SIZE_CHECKPOINT_SHA256 = "7700739aa2b24caf8cb1f08cc0b524e42029a55e4f7fbb913d0e15baab7f1c26"
SIZE_NORMALIZATION_SHA256 = "49642ebf5e7a270dd494237b99ad8eed04e47a244a038dd04dd8b093bd58e23a"


def _assets(root):
    folder = root / "data/lpa_nn_size"
    return folder / "test_size.npz", folder / "run/CNN.keras", folder / "run/normalization.json"


def size_demo_available(root):
    for path in _assets(root):
        try:
            metadata = path.stat()
        except OSError:
            return False
        if not S_ISREG(metadata.st_mode) or getattr(metadata, "st_flags", 0) & 0x40000000:
            return False
    return True


@lru_cache(maxsize=1)
def _load_model(checkpoint):
    from tensorflow import keras

    model = keras.models.load_model(checkpoint, custom_objects={"Log10Layer": log10_layer_class()},
                                   compile=False)
    if tuple(model.input_shape) != (None, 10501, 1, 1) or tuple(model.output_shape) != (None, 1):
        raise ValueError("Unexpected Size checkpoint tensor shapes.")
    return model


def _read_row(archive, name, index, columns):
    # Read just one row to avoid materializing the full test matrix in the web process.
    with archive.open(name) as stream:
        if np.lib.format.read_magic(stream) != (1, 0):
            raise ValueError("Unexpected SVQART array header version.")
        shape, fortran_order, dtype = np.lib.format.read_array_header_1_0(stream)
        if shape != (SIZE_TEST_COUNT, columns) or fortran_order or dtype != np.dtype("<f8"):
            raise ValueError("Unexpected SVQART test array layout.")
        row_bytes = columns * dtype.itemsize
        stream.seek(index * row_bytes, 1)
        return np.frombuffer(stream.read(row_bytes), dtype=dtype, count=columns)


def predict_published_size(index, root):
    """Run the verified Size checkpoint on a row of the verified SVQART V1 test archive."""
    if isinstance(index, bool) or not isinstance(index, (int, np.integer)) or not 0 <= index < SIZE_TEST_COUNT:
        raise ValueError(f"Select a test pattern number from 1 to {SIZE_TEST_COUNT}.")
    if not size_demo_available(root):
        raise ValueError("The official test archive, checkpoint and normalization must be available locally.")
    test_set, checkpoint, normalization = _assets(root)
    if (file_sha256(checkpoint) != SIZE_CHECKPOINT_SHA256
            or file_sha256(normalization) != SIZE_NORMALIZATION_SHA256):
        raise ValueError("Checkpoint or normalization does not match the validated Size run.")
    with test_set.open("rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != SIZE_TEST_MD5:
            raise ValueError("The test archive does not match the official SVQART V1 MD5.")
        try:
            with ZipFile(stream) as archive:
                intensity = _read_row(archive, "test_data.npy", index, 10501)
                reference_nm = float(_read_row(archive, "test_label.npy", index, 24)[20] * 1000)
        except (BadZipFile, EOFError, KeyError) as error:
            raise ValueError("The verified test archive could not be read.") from error
    limits = json.loads(normalization.read_text())
    tensor = original_input_tensor(intensity)
    raw = _load_model(checkpoint)(tensor, training=False).numpy()
    prediction_nm = float(denormalize_minmax(raw, limits["minimum"], limits["maximum"])[0, 0] * 1000)
    if not (np.isfinite(reference_nm) and reference_nm > 0 and np.isfinite(prediction_nm) and prediction_nm > 0):
        raise ValueError("Expected finite positive reference and predicted sizes.")
    return {
        "prediction_nm": prediction_nm,
        "reference_nm": reference_nm,
        "intensity": intensity,
        # Grid from the published Size test notebook, for display.
        "two_theta_deg": 15 + 0.01 * np.arange(len(intensity)),
    }
