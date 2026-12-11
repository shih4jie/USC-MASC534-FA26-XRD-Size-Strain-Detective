"""Direct example retrieval preserves the two pinned originals."""

from http.client import IncompleteRead
from io import BytesIO
import ssl

import numpy as np
import pytest

from xrd import ceria_x3b1 as x3b1


@pytest.fixture
def scans(monkeypatch):
    sample = b"Sample\n2theta intensity esd\n12.00 3 1\n12.01 5 2\n12.02 3 1\n"
    reference = b"Reference\n2theta intensity esd\n12.000 2 1\n12.002 6 2\n12.004 2 1\n"
    monkeypatch.setattr(x3b1, "SAMPLE_SHA256", x3b1.sha256(sample))
    monkeypatch.setattr(x3b1, "REFERENCE_SHA256", x3b1.sha256(reference))
    return sample, reference


def test_cold_download_and_warm_cache_keep_native_grids(tmp_path, monkeypatch, scans):
    sample, reference = scans
    cache = tmp_path / "explicit"
    monkeypatch.setenv("XRD_X3B1_DATA_DIR", str(tmp_path / "unused"))
    requests = []
    source = {x3b1.SAMPLE_URL: sample, x3b1.REFERENCE_URL: reference}

    class Response(BytesIO):
        def read(self, size=-1):
            assert size == x3b1.MAX_SCAN_BYTES + 1
            return super().read(size)

    def download(url, *, timeout, context):
        assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
        assert timeout == x3b1.DOWNLOAD_TIMEOUT_SECONDS
        requests.append(url)
        return Response(source[url])

    monkeypatch.setattr(x3b1, "urlopen", download)
    pair = x3b1.load_example_pair(cache)
    np.testing.assert_allclose(pair.sample[:, 0], [12., 12.01, 12.02])
    np.testing.assert_allclose(pair.reference[:, 0], [12., 12.002, 12.004])
    assert requests == [x3b1.SAMPLE_URL, x3b1.REFERENCE_URL]
    assert (cache / x3b1.SAMPLE_NAME).read_bytes() == sample
    assert (cache / x3b1.REFERENCE_NAME).read_bytes() == reference
    assert not list(cache.glob(".download-*"))
    assert not (tmp_path / "unused").exists()

    monkeypatch.setenv("XRD_X3B1_DATA_DIR", str(cache))
    cached = x3b1.load_example_pair()
    assert requests == [x3b1.SAMPLE_URL, x3b1.REFERENCE_URL]
    np.testing.assert_array_equal(cached.reference, pair.reference)


def test_only_invalid_cache_entry_is_replaced(tmp_path, monkeypatch, scans):
    sample, reference = scans
    valid = tmp_path / x3b1.SAMPLE_NAME
    valid.write_bytes(sample)
    damaged = tmp_path / x3b1.REFERENCE_NAME
    damaged.write_bytes(reference + b"\n")

    def download(url, **kwargs):
        assert url == x3b1.REFERENCE_URL
        return BytesIO(reference)

    original_id = valid.stat().st_ino
    monkeypatch.setattr(x3b1, "urlopen", download)
    x3b1.load_example_pair(tmp_path)
    assert valid.stat().st_ino == original_id
    assert valid.read_bytes() == sample
    assert damaged.read_bytes() == reference


def test_unverified_reference_does_not_publish_partial_cache(tmp_path, monkeypatch, scans):
    sample, reference = scans
    source = {x3b1.SAMPLE_URL: sample, x3b1.REFERENCE_URL: reference + b"\n"}
    monkeypatch.setattr(x3b1, "urlopen", lambda url, **kwargs: BytesIO(source[url]))
    with pytest.raises(ValueError, match="stephsh.xy.*verified original"):
        x3b1.load_example_pair(tmp_path)
    assert not list(tmp_path.iterdir())


def test_incomplete_response_has_actionable_file_name(tmp_path, monkeypatch, scans):
    def download(url, **kwargs):
        raise IncompleteRead(b"")

    monkeypatch.setattr(x3b1, "urlopen", download)
    with pytest.raises(OSError, match="stephbr.xy"):
        x3b1.load_example_pair(tmp_path)
    assert not list(tmp_path.iterdir())
