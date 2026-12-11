"""Data and provenance checks for the two laboratory Cu ceria measurements."""

from dataclasses import dataclass
import hashlib
import json
from math import isfinite
from pathlib import Path


SOURCE_URL = "https://mysite.du.edu/~balzar/"
DATASET_URL = SOURCE_URL + "s-s_rr.htm"
PAPER_URL = "https://journals.iucr.org/j/issues/2004/06/00/ks0213/index.html#T2"
ASSETS = Path(__file__).resolve().parents[1] / "examples" / "ceria_cu"
WAVELENGTHS_ANGSTROM = (1.5406, 1.5444)
RECORDED_SCHERRER_SHAPE_FACTOR = 0.9
GEOMETRY = "Flat-plate Bragg–Brentano"
INSTRUMENTS = {"le_mans": "Le Mans", "birmingham": "Birmingham"}
DOUBLET_RATIOS = {"le_mans": .48, "birmingham": .016}
SOURCE_PAIRS = {
    "le_mans": (("lebailbr.xy", "lebailsh.xy"),),
    "birmingham": tuple((f"langfbr{i}.xy", f"langfsh{i}.xy") for i in range(1, 4)),
}
ARTIFACTS = ("peak_diagnostics.csv", "fit_profiles.csv")
SOURCE_DIGESTS = {
    "lebailbr.xy": "60f6d32786d79b27600699619b2f98e80596a679bcdfab1bdf6c399d71b4b3e3",
    "lebailsh.xy": "68f40c766077489fc57f0a4de8f3e1ea689645bc8179ccbed8f56878e9722f5b",
    "langfbr1.xy": "4c84a0fb8546bc04c12d86316b3eaa00bced244df875ce92af73d400beda6820",
    "langfbr2.xy": "fbe42f048ef653731ebc767467d2a0b5fd0ed537c341901ed50b0a0379f812e4",
    "langfbr3.xy": "ef3d0f202bf1f88cd6adc7d92cbce56906cb358cca7e1c5b0ed490f785741068",
    "langfsh1.xy": "8b4c0562e3c25f2ed33bade08f03ba990f693c219f991bd408f73b2c6e7c8e9f",
    "langfsh2.xy": "87fc1b17a7f17d441333eafea2aec7ad21cff1e25cb89c1bab915585868be963",
    "langfsh3.xy": "387563d40cb287b0fc528616e38a65cf383382ed26927aca81cfaa3b277867ab",
}


@dataclass(frozen=True)
class RecordedComparison:
    identity: str
    report: dict
    json_bytes: bytes
    artifacts: dict[str, bytes]


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def load_source_scans(directory):
    """Read the original scans and verify both specimen and reference identities."""
    scans = {}
    for name, expected in SOURCE_DIGESTS.items():
        content = (directory / name).read_bytes()
        if sha256(content) != expected:
            raise ValueError(f"Original round-robin scan checksum mismatch: {name}.")
        scans[name] = content
    return scans


def load_recorded_comparison(folder=ASSETS):
    """Load the offline refinement for the exact, pinned source scans."""
    content = (folder / "refinement.json").read_bytes()
    report = json.loads(content)
    if report.get("schema_version") != 1 or report.get("file_sha256") != SOURCE_DIGESTS:
        raise ValueError("The Cu comparison does not match the verified sample and calibration scans.")

    datasets = report.get("datasets", [])
    if [dataset.get("id") for dataset in datasets] != list(INSTRUMENTS):
        raise ValueError("The record must contain both instrument refinements.")
    for dataset in datasets:
        identifier = dataset["id"]
        expected_sources = [pair for sample, reference in SOURCE_PAIRS[identifier]
                            for pair in (("sample", sample), ("reference", reference))]
        sources = [(item["series"], item["filename"]) for item in dataset["source_files"]]
        if (sources != expected_sources or dataset["doublet_ratio"] != DOUBLET_RATIOS[identifier]
                or dataset["wavelengths_angstrom"] != list(WAVELENGTHS_ANGSTROM)
                or dataset["geometry"] != GEOMETRY):
            raise ValueError(f"Inconsistent scan pairing or measurement conditions for {INSTRUMENTS[identifier]}.")
        size = dataset["size_nm"]
        if size is not None and (not isfinite(size) or size <= 0):
            raise ValueError("Invalid coherent-domain size in the Cu comparison record.")

    artifacts = {}
    for name in ARTIFACTS:
        data = (folder / name).read_bytes()
        if sha256(data) != report.get("artifact_sha256", {}).get(name):
            raise ValueError(f"The Cu comparison diagnostics do not match the record: {name}.")
        artifacts[name] = data
    return RecordedComparison(sha256(content), report, content, artifacts)
