# Task 2 original LPA-NN integration

## Scope and implementation

The existing four-tab Streamlit application is retained. The second tab is now
**ML Explorer**, with the complete original physics simulator in an expandable
subsection. No physics module or existing test was deleted or weakened.

- `ml/predictor.py`: `predict_lpa_nn(pattern, metadata)` returns size in nm,
  microstrain in percent (currently null for new uploads), model identity,
  compatibility checks, warnings and an explicit accuracy-validation flag.
  Unknown or incompatible experimental inputs remain rejected. No interpolation,
  clipping, background subtraction or external normalization is added.
- `reproduce_original_measurement(index)` runs the real, hash-pinned original
  trained Spinel network on an exact original archive row. The UI shows size and
  microstrain as **unvalidated research outputs**, never reliable measurements.
  This separate reproduction path cannot accept arbitrary uploaded/synthetic
  patterns or user-selected weights. Input/model edits remove prior displays.
- `ui/ml_explorer.py`: upload and compatibility report, three model entries
  distinguishing absent Size/Size_strain weights, live original inference,
  model requirements, validation evidence and physics fallback. TensorFlow is
  imported only when original inference is requested.
- `ml/benchmark.py` and the existing benchmark CLI: MAE, RMSE, mean absolute
  relative error, individual prediction/truth/residual pairs and counts/errors
  by true-size intervals. Empty bins retain null metrics. These are reporting
  capabilities, not a newly performed scientific benchmark.

## Reinspection and training status

The existing audit was read before changes. Current upstream HEAD remains
`87f54292b29ae8b2ff40b00b6b9fb549d36ea23f` (GitHub API rechecked November 18,
2026). Size and Size_strain provide training/test notebooks, with no released
weights. Spinel supplies the existing trained two-output checkpoint. The six
residual convolution/pooling blocks, 1000-unit dense layer, log10 input layer,
10501-channel tensor and MinMax inverse transformations remain unchanged.

The general notebooks select m-ZrO2 label column 20 (size) and additionally 22
(microstrain). Configuration: Adam 1e-4, MSE, batch 32, example five epochs,
10% validation drawn from training after an unseeded shuffle, best validation
checkpoint and learning-rate reduction. The published separate test split is
never used for training. Exact historical shuffle membership/seed is unavailable.
No training run, new checkpoint or training convergence is claimed in this task.

Three public-data access attempts failed: persistent-ID metadata timed out at
40 s; numeric-ID metadata and an initial training-archive byte-range probe each
failed to connect at 10 s. The last successful saved deposit metadata is V1,
71,971 training / 7,997 test patterns, 24 labels. These general tensors are not
matched to the Spinel model. Host RAM is 64 GiB; initial free disk about 16 GiB.
A hypothetical resource shortage is not used as the reason for missing accuracy.
The actual current dependencies are inaccessible dataset endpoints and missing
checkpoint-linked Spinel labels/configuration.

## Scientific limits and acceptance

| Criterion | Evidence / status |
|---|---|
| Original trained model reproduction | Implemented through the original asset loader; current numerical verification recorded separately |
| Real trained inference | Available only on original hash-verified experimental rows as research reproduction |
| Independent held-out accuracy | Blocked: compatible labeled Spinel n=0; MAE/RMSE/relative errors and size-range accuracy unavailable |
| Compatible new uploaded measurements | Blocked: no validated upload domain; API intentionally returns no size |
| Unsupported inputs | Explicit compatibility checks and physics fallback retained |
| ML interface and physics preservation | Automated workflow checks recorded with this task's results |
| Compatible synthetic model-response demonstration | Blocked: no released full-pattern generator/configuration for this checkpoint |

The synthetic subsection retains controls for size, microstrain, noise and
instrument broadening. It cannot be fed to the CNN: a single Gaussian/Lorentzian
reflection is not a phase-specific GSAS-II multiphase training pattern. Changing
synthetic parameters therefore changes only the physics demonstration. No
fabricated synthetic ML response or calibrated uncertainty is displayed.

Required to complete the scientific predictor: matching labeled held-out Spinel
samples with split/label provenance; exact training angular grid, phase and
intensity envelope; matched numerical instrument/geometry/integration and
calibration configuration; clarification of released two-output versus published
five-output model. Alternatively reproduce the original general training with
its own untouched matching test set and establish its actual measurement domain.
General ZrO2 training would not establish arbitrary-material Cu XRD prediction.

## Environment recovery

The original `.venv` contains macOS iCloud `dataless` placeholders (including
NumPy and SciPy source files). A native process sample locates the stall in a
file read; this is not a numerical test failure. A separate environment was
created at `/private/tmp/xrd-task2-env` from the project's declared requirements,
without modifying the original environment. The original experimental archive
was restored from upstream only after verifying its exact existing SHA-256.
Fresh test processes use a local Python cache to avoid evicted cache files.
Tests that stall are not reported as passing.

No independent held-out scores or general experimental prediction are claimed.
This task remains scientifically incomplete until the dependencies above are
resolved; the interface is not evidence of validated inference.

## Actual numerical verification on November 18

The separate local environment successfully executed the original checkpoint:
126 original patterns, two full evaluations, maximum normalized-output repeat
difference **0.0**. Original measurement index 0 produced **97.6561015953 nm**
and **0.435544537456% microstrain**. These outputs lack independent ground truth;
they are not MAE, RMSE or evidence of experimental accuracy. Machine-readable
records: `validation/results/task2_original_inference.json`,
`validation/results/task2_ml_status.json`, and updated `spinel_reproduction.json`.

Last completed full suite: **105 passed, 11 failed in 76.70 seconds**. All five
new ML explorer/API/relative-error tests passed in that run, including actual
Streamlit-to-trained-checkpoint execution, agreement with the direct backend,
and removal of old outputs when the original measurement index changes.
Failures were in existing/other analysis workflows: required instrument-review
confirmation and the new default automatic analysis mode prevent older
single-reflection test sequences from advancing; two assertions also exposed
an inappropriate 1.5406 Å upload default. The approximate 1.54 Å default was
restored. An attempted wider workflow-test update stalled on iCloud placeholder
reads and was stopped before completion; no subsequent all-tests-pass result
is claimed. Existing assertions were not removed or weakened.

Subsequent runs can also hang reading evicted `pytest.ini`, test helper files or
validation JSON in this iCloud-backed project, even with local dependencies.
Resolve file availability and complete the workflow regression checks before
claiming the combined application passes its full suite. Dependency consistency
in the separate environment passed (`pip check`: no broken requirements).

The retained teaching-example test fixture was subsequently updated explicitly
to tick the new instrument review and select the retained detailed mode; no
assertion was removed. The full regression rerun remained blocked on unavailable
project files, so the last completed 105/11 result remains the reported result.
Stalled task-owned reruns were stopped rather than left running or counted as
passes. Before release, make the project files available offline and rerun the
full suite in the local environment; resolve all remaining workflow failures.
