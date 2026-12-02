# Download integrity and local availability

`validation/results/download_integrity.json` keeps **historical content
verification separate from current local availability**. Its `current_snapshot`
is the latest check; `verification_history` retains earlier complete checks.

On **November 18, 2026 at 13:59:28 Pacific time**, all six pinned NIST/Spinel
assets matched their recorded SHA-256 digests. The NIST ZIP and Spinel NPZ also
passed every ZIP-member CRC check. This historical result remains in the report.

The subsequent current check found the **Spinel CNN checkpoint cloud-only again**.
It therefore reports `pending_download` and does not read that placeholder. The
other five pinned assets were resident and passed their expected SHA-256 checks.
File size alone cannot establish that the checkpoint is currently available.
`pending_download` does not establish that a transfer is active or its progress.
Cloud synchronization may evict or restore files after any recorded snapshot.

| Asset group | Current verification meaning |
|---|---|
| Original Spinel CNN, normalization and experimental NPZ | Pinned byte sizes/digests; no model loading or unpickling is performed |
| NIST archive, selected measured CIF and upload CSV | Pinned byte sizes/digests; archive members additionally receive CRC checks |
| Three synthetic teaching CSVs | Readability and computed digests only; labeled `readable_unpinned`, never experimental measurements |
| Recursive project metadata inventory | File count, total logical size, and cloud-only count/list; no content reads or download-progress estimate |
| Five selected files in project `.venv` | Metadata samples only; this does not verify the complete environment |

The recursive inventory excludes `.git`, `.venv`, `__pycache__`, `.pytest_cache`,
`.mypy_cache`, `.ruff_cache`, `.cache`, `.mplconfig`, `node_modules`, and generated
`tmp` intermediates. It does not follow symlinks. Counts and logical-byte totals
are stored in the report with its timestamp. **Logical bytes are not downloaded
bytes**, and a file without a cloud-only flag is not automatically hash-verified.
Metadata errors or a bounded inventory timeout are reported as incomplete.

Run with an available Python interpreter, from any working directory:

```sh
python /path/to/XRD-MASC-534/validation/check_download_integrity.py
```

The checker resolves the project root from its own file and uses the running
interpreter (`sys.executable`) for bounded workers. Default limits are 20 seconds
per content read and 30 seconds for the recursive metadata inventory; both can
be adjusted up to 60 seconds. Cloud-only placeholders are skipped before reads;
timeouts prevent an unbounded wait if residency changes during a check. Existing
historical evidence is preserved; an unreadable previous report is not overwritten.
The checker does **not** download, restore, delete or rewrite inspected assets.

This is a scoped project availability/integrity check, **not an entire-filesystem
audit, a completeness check of all upstream datasets, or an ML accuracy
validation**. Correct model-file hashes do not supply missing labeled held-out
data or establish applicability to arbitrary experimental XRD patterns. The
original ML validation and compatibility gate remain in force.
