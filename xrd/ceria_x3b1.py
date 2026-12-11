"""Identify and parse the verified NSLS X3B1 ceria sample/reference pair."""

from dataclasses import dataclass
from http.client import HTTPException
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import ssl
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import certifi
import numpy as np

from .ceria import CIF_SHA256 as STRUCTURE_SHA256
from .ceria import SOURCE, sha256


LOG = logging.getLogger(__name__)
ASSETS = Path(__file__).resolve().parents[1] / "examples" / "ceria_x3b1"
DEFAULT_CACHE_DIR = ASSETS.parents[1] / "data" / "ceria_x3b1"
GSAS_REVIEW_PATH = ASSETS.parents[1] / "validation" / "results" / "ceria_x3b1_gsas.json"
STRUCTURE_PATH = ASSETS.with_name("ceria_bm16") / "9009008.cif"
DATASET_URL = SOURCE + "s-s_rr.htm"
PAPER_URL = "https://doi.org/10.1107/S0021889804022551"
SAMPLE_NAME = "stephbr.xy"
REFERENCE_NAME = "stephsh.xy"
SAMPLE_URL = SOURCE + SAMPLE_NAME
REFERENCE_URL = SOURCE + REFERENCE_NAME
SAMPLE_SHA256 = "e6ef89c8e52480ae709612396304af42e4896d8e9fcb3d4081a645be171dd41d"
REFERENCE_SHA256 = "44c93fbbc069363bb863c1cd25f2077eb0f5a3754298bb8f896506258231b1c6"
WAVELENGTH_ANGSTROM = 0.6998
GEOMETRY = "Flat-plate parallel beam (analyzer detector)"
COMMON_RANGE_DEG = (12.000, 59.998)
MATERIAL = "Cubic CeO₂"
INSTRUMENT = "NSLS X3B1"
MAX_SCAN_BYTES = 700_000
DOWNLOAD_TIMEOUT_SECONDS = 8


@dataclass(frozen=True)
class VerifiedPair:
    """Native rows of 2θ in degrees, intensity, and its standard deviation."""

    sample: np.ndarray
    reference: np.ndarray


def _read_scan(content, role):
    try:
        table = np.loadtxt(BytesIO(content), skiprows=2, comments=None, ndmin=2)
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"The X3B1 {role} scan needs three numeric columns for 2θ, intensity and counting error.") from exc
    if table.shape[0] < 2 or table.shape[1] != 3 or not np.isfinite(table).all():
        raise ValueError(f"The X3B1 {role} scan needs three finite numeric columns for 2θ, intensity and counting error.")
    if np.any(np.diff(table[:, 0]) <= 0) or np.any(table[:, 2] <= 0):
        raise ValueError(f"The X3B1 {role} scan needs increasing 2θ and positive counting errors.")
    table.setflags(write=False)
    return table


def read_pair(sample_content: bytes, reference_content: bytes) -> VerifiedPair:
    """Verify the two explicit roles by contents and preserve each native grid."""
    if not isinstance(sample_content, bytes) or not sample_content:
        raise ValueError(f"Upload the original broadened X3B1 sample ({SAMPLE_NAME}) in the sample field.")
    if not isinstance(reference_content, bytes) or not reference_content:
        raise ValueError(f"Upload the original annealed X3B1 reference ({REFERENCE_NAME}) in the reference field.")

    sample_digest, reference_digest = sha256(sample_content), sha256(reference_content)
    if sample_digest == REFERENCE_SHA256 and reference_digest == SAMPLE_SHA256:
        raise ValueError(f"The sample and reference are reversed. Put {SAMPLE_NAME} in the sample field and "
                         f"{REFERENCE_NAME} in the reference field.")
    if sample_digest != SAMPLE_SHA256:
        raise ValueError(f"The sample does not match the original broadened X3B1 scan. Download {SAMPLE_NAME} "
                         "again and upload it in the sample field without editing the file.")
    if reference_digest != REFERENCE_SHA256:
        raise ValueError(f"The reference does not match the original annealed X3B1 scan. Download {REFERENCE_NAME} "
                         "again and upload it in the reference field without editing the file.")

    return VerifiedPair(_read_scan(sample_content, "sample"), _read_scan(reference_content, "reference"))


def _read_cached_scan(path: Path, expected_sha256: str) -> bytes | None:
    try:
        with path.open("rb") as stream:
            content = stream.read(MAX_SCAN_BYTES + 1)
    except OSError:
        return None
    return content if len(content) <= MAX_SCAN_BYTES and sha256(content) == expected_sha256 else None


def _download_scan(url: str, filename: str, expected_sha256: str, context: ssl.SSLContext) -> bytes:
    try:
        with urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS, context=context) as response:
            content = response.read(MAX_SCAN_BYTES + 1)
    except (HTTPException, OSError) as exc:
        raise OSError(f"Could not retrieve the published Brookhaven scan ({filename}).") from exc
    if len(content) > MAX_SCAN_BYTES or sha256(content) != expected_sha256:
        raise ValueError(f"The published Brookhaven scan ({filename}) does not match the verified original.")
    return content


def _cache_scans(directory: Path, downloads: dict[str, bytes]) -> None:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=directory, prefix=".download-") as scratch:
            for name, content in downloads.items():
                path = Path(scratch) / name
                path.write_bytes(content)
                path.replace(directory / name)
    except OSError as exc:
        LOG.warning("The verified Brookhaven scans could not be cached: %s", exc)


def load_example_pair(cache_dir: Path | None = None) -> VerifiedPair:
    """Load the organizer's two exact scans, using validated local copies if available."""
    if cache_dir is None:
        configured = os.environ.get("XRD_X3B1_DATA_DIR")
        cache_dir = Path(configured) if configured else DEFAULT_CACHE_DIR

    scans = []
    downloads = {}
    context = None
    sources = (
        (SAMPLE_NAME, SAMPLE_URL, SAMPLE_SHA256),
        (REFERENCE_NAME, REFERENCE_URL, REFERENCE_SHA256),
    )
    for name, url, digest in sources:
        content = _read_cached_scan(cache_dir / name, digest)
        if content is None:
            if context is None:
                context = ssl.create_default_context()
                context.load_verify_locations(cafile=certifi.where())
            content = _download_scan(url, name, digest, context)
            downloads[name] = content
        scans.append(content)
    pair = read_pair(*scans)
    if downloads:
        _cache_scans(cache_dir, downloads)
    return pair


def load_gsas_review(path: Path = GSAS_REVIEW_PATH) -> dict:
    """Return the recorded solver review only for the exact X3B1 scan and CIF."""
    report = json.loads(path.read_text(encoding="utf-8"))
    expected = {
        "sample_sha256": SAMPLE_SHA256,
        "reference_sha256": REFERENCE_SHA256,
        "structure_sha256": STRUCTURE_SHA256,
        "wavelength_angstrom": WAVELENGTH_ANGSTROM,
        "fit_limits_deg": list(COMMON_RANGE_DEG),
        "status": "withheld",
        "size_nm": None,
    }
    if not isinstance(report, dict) or any(key not in report or report[key] != value
                                          for key, value in expected.items()):
        raise ValueError("The GSAS-II review does not match the verified X3B1 files and fit settings.")
    for key in ("review_reason", "next_step"):
        if not isinstance(report.get(key), str) or not report[key].strip():
            raise ValueError(f"The GSAS-II review is missing {key}.")
    for key in ("calibration", "sample_fit"):
        metrics = report.get(key)
        if not isinstance(metrics, dict) or any(
                not isinstance(metrics.get(metric), (int, float)) or not np.isfinite(metrics[metric])
                or metrics[metric] < 0 for metric in ("rwp_percent", "gof")):
            raise ValueError(f"The GSAS-II review is missing valid {key} diagnostics.")
    return report
