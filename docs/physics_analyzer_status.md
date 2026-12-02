# Automatic multi-peak physics analyzer

This extension keeps the existing Streamlit application, four tabs, single-peak
workflow, physics simulator and original LPA-NN compatibility gate. Uploaded
experimental intensities are parsed, detected and fitted; no fixture values are
substituted for an upload. All data sources remain identified.

## Scientific workflow

The automatic workflow is upload, confirm measurement metadata, detect candidate
maxima, inspect/select reflections, fit raw intensities with local backgrounds,
correct instrumental broadening when supplied, and calculate conditional physics
quantities. A detected local maximum is a candidate, not a phase identification
or an automatically valid crystallographic reflection.

Detection uses a detection-only asymmetric least-squares baseline, optional
Savitzky–Golay smoothing, prominence filtering and angular separation on the
actual measured axis. Fitting continues to use the original unsmoothed intensity
and coordinates, with a jointly optimized local linear background. No intensity
normalization or resampling is required by the physics pipeline. Neighbor-bounded
windows and the existing residual, sampling, overlap and truncation checks reject
unsuitable fits; rejected candidates remain in diagnostics with their reasons.

Scherrer size uses `D = K λ / (β cos θ)`, θ = half the measured 2θ angle and β
= FWHM on the 2θ axis **in radians**. The user-editable K=.9 is an example
convention. Each suitable peak receives its own result. The median, arithmetic
mean, sample standard deviation and range describe variation across accepted
reflections; they are not uncertainty intervals or proof of isotropic size.
Unknown strain/defect contributions make these **apparent Scherrer estimates**.
Unknown instrumental width additionally makes them **uncorrected**. Coherent
domain size is not physical grain, particle or agglomerate size.

Instrument data are either unknown, an explicitly declared constant pure-profile
width, or an angle/FWHM calibration table. A calibration table contains the
instrumental width after negligible/removal of the reference's intrinsic width;
it is not a raw reference intensity scan. Matching wavelength, geometry, profile
and reference treatment must be explicitly confirmed. Gaussian widths use
quadrature subtraction; Lorentzian widths use linear subtraction. Observed
widths no greater than instrumental width are rejected. Table interpolation is
linear only inside the supplied range, and extrapolation is prohibited. An
assumed width is identified as assumed, even if a regression can be executed.

The simplified uniform-deformation Williamson–Hall fit uses corrected
**Lorentzian** FWHM only: `x = 4 sin θ`, `y = βsample cos θ`, with slope ε and
intercept Kλ/D. At least three distinct usable reflections, explicit same-phase
and isolation confirmation, an instrumental correction, and sufficient angular
leverage are required. Gaussian quadrature is not inserted into the additive
Lorentzian equation. Nonpositive intercepts and incompatible negative slopes are
rejected. Weak intercepts and extreme leverage/extrapolation withhold the main
size; residuals and regression diagnostics remain available. Microstrain is
dimensionless heterogeneous lattice-spacing broadening, not residual stress.
Regression standard errors are not a calibrated experimental uncertainty.

## Reproducible numerical validation

Run from the existing project environment:

```sh
MPLCONFIGDIR="$PWD/.mplconfig" .venv/bin/python -m validation.multi_peak_workflows
.venv/bin/python -m pytest -q
```

The validation harness constructs six analytical synthetic reflections at
25°, 35°, 47°, 61°, 77° and 95°, using independent scalar equations. These
are declared synthetic reflections sharing a size/strain law, not an invented
real material or identified crystalline phase. Known inputs: D=80 nm,
λ=.15406 nm, K=.9, instrument FWHM=.07°, .005° sampling, no added noise.
The Gaussian fixture has zero strain; the Lorentzian fixture has
ε=.0004 dimensionless = .04%. Their CSV and JSON sidecars are in `examples/`
as `multi_peak_gaussian_synthetic` and `multi_peak_lorentzian_synthetic`.
The program parses each CSV, detects its peaks, fits them and applies the actual
production correction and analysis. Both fixed 1.2° half-windows and automatic
windows are retained in the output. Lorentzian cross-peak tails remain present.

Validation covers known-size Gaussian recovery, additive-Lorentzian size/strain
recovery, observed widths below an excessive instrument width, only two
reflections, and a constructed positive-breadth data set with a negative W-H
intercept. Unit and parser checks are also in the automated suite.

Executed November 18, 2026 (America/Los_Angeles), with the actual production
parser, detector, local fitter, instrumental correction and W-H code:

| Check | Actual result | Interpretation |
|---|---|---|
| Gaussian, 6 reflections, known D=80 nm, known instrument=.07° | Per-peak size MAE **1.27898×10⁻¹³ nm**, RMSE **2.53947×10⁻¹³ nm**, n=6 | Noiseless same-model implementation verification; not experimental accuracy |
| Lorentzian, 6 reflections, D=80 nm and ε=.0004 | W-H **D=80.0014623 nm**, **ε=.000400009202** = **.0400009202%**, R²=.99999999983 | Absolute errors .00146231 nm and 9.20212×10⁻⁹; finite cross-peak tail/background effects remain |
| Lorentzian automatic windows, same fixture | W-H D=80.0005249 nm, ε=.000400002181 | Confirms the default automatic window path, in addition to fixed-window oracle checks |
| Lorentzian apparent Scherrer under known nonzero strain | Automatic-window median **56.4755 nm**, range **47.6014–66.6775 nm** | Individual Scherrer values retain strain broadening and must not be labeled true finite-size recovery |
| Excessive 2° instrument width | All 6 candidate sizes rejected | Observed widths do not exceed the instrumental correction |
| Only two corrected reflections | W-H withheld | Minimum independent-reflection requirement enforced |
| Positive observed breadths with negative exact W-H intercept | Rejected with explicit reason | No finite positive size is produced |
| Gaussian widths passed to the simplified linear W-H model | W-H withheld | Quadrature widths are not silently treated as additive Lorentzian widths |

Machine-readable evidence: `validation/results/multi_peak_workflows.json`.
Experimental peak-level CSV: `validation/results/multi_peak_experimental_peaks.csv`.
The synthetic and experimental figures are
`multi_peak_synthetic_validation.png` and `multi_peak_experimental_analysis.png`;
both were opened and visually inspected. The complete automated-suite count and
browser acceptance evidence are recorded separately by the application check.

Warm complete synthetic CSV parse → background/detection → six fits → correction
→ physics loop, five actual repetitions: **.111749, .101825, .099645, .098502,
.102668 s**; median **.101825 s**. This excludes browser rendering, network and
first imports. Environment: macOS 27.0.1 arm64, Python 3.12.4, NumPy 2.5.5.
The existing project `.venv` and some source/bytecode assets were cloud-evicted
and stalled reads. Validation therefore used an exact-dependency temporary
environment `/private/tmp/xrd-physics-venv`, a resident local copy of this harness,
and a temporary bytecode/Matplotlib cache. No physics or data were substituted.
The unchanged experimental export was restored from the pinned NIST ZIP and its
existing CSV SHA-256 was verified before use. These environment repairs are not
reported as algorithm execution time.

## Real experimental example and interpretation

The NIST SRM1979 run5866 bottle22 ZnO CSV is the existing measured-data export,
not a calculated Topas pattern. Its pinned SHA-256, provenance and measurement
metadata are retained in the JSON sidecar. The released wavelength is
**.414190 Å = .041419 nm**, and geometry is the APS11-BM powder-capillary
analyzer scan. These conditions belong only to this example; they must not be
silently transferred to a user's upload or inferred from an editable Cu example.

The available archive does not provide a numerical instrument profile suitable
for this application's pure-profile correction. Therefore its exploratory
Scherrer values are uncorrected and assume isolated reflections, the selected
pure profile and K=.9; finite strain/defects are unresolved. Williamson–Hall
must remain withheld without a justified correction and same-phase reflection
selection. NIST's nominal “15 nm” component label and certified Fourier mean
column lengths are not interchangeable Scherrer ground truth. No experimental
MAE/RMSE, grain-size accuracy or calibrated size is claimed.

At the UI-default detection settings (prominence fraction .1, minimum separation
.2°, no smoothing), **9** candidates were detected and **7** passed local fit
and width checks. The uncorrected apparent Scherrer median was **30.63797 nm**,
mean **30.73267 nm**, sample standard deviation **5.09656 nm**, and range
**22.29068–37.79293 nm**. Two neighboring candidates near 17.28° and 17.53°
were rejected because neighbor-bounded windows did not include the required
two FWHM on both sides. W-H was correctly withheld for missing instrumental
correction. The global isolation confirmation is a stated exploratory workflow
assumption, not automatic proof of a pure single reflection or phase assignment.

The sensitivity records deliberately retain candidate/acceptance changes:
prominence .05 and separation .2° yielded 15 candidates/12 accepted, apparent
median 30.20131 nm; prominence .025, separation .12° and 11-point detection
smoothing yielded 30/14, median 29.59803 nm. Low thresholds also propose
shoulder/tail artifacts; their conservative rejection can constrain neighboring
windows. The resulting medians therefore depend on candidate selection and
are not an isotropic-material-size claim. The prior single-reflection result
used a different fixed fitting window and should not be expected to match these
automatic-window values exactly.

Data DOI: https://doi.org/10.18434/M32269. Certification reference:
https://doi.org/10.6028/jres.125.020. Detailed prior acquisition and measurement
records are in `real_experimental_analysis.md`.

## Remaining limits

Pure Gaussian/Lorentzian local fitting is a deliberately limited physical model.
Mixed profiles, unresolved doublets, broad/overlapping reflections, anisotropy,
multiple phases and imperfect calibrations can prevent a defensible size.
Descriptive medians do not remove these biases. The current original Spinel
model is still subject to its separate held-out-label and domain-evidence gaps;
this physics extension does not validate or enable experimental ML predictions.

Human usability studies and browser responsiveness must be recorded separately
from backend timing and automated tests; none is inferred from a fit runtime.

## Completed application verification — November 18, 2026

The final complete current suite executed **129 tests: 129 passed, 0 failed,
0 errors, 0 skipped, in 95.37 seconds**. Evidence is
`validation/results/task1_pytest.xml`. The last previously verified historical
baseline was 67 passing tests; a fresh pre-edit baseline could not complete
because cloud-evicted source/dependency reads stalled. The earlier user records
of 31 or 53 tests are not reported as the current measured baseline.

The final run used the fresh exact-dependency temporary environment described
above. Four unchanged legacy test sources remained cloud-only, so their original
cached pytest assertion bytecode was executed with Python
`--check-hash-based-pycs never` and pytest `--assert=plain`. Assertions were not
removed or disabled. Other resident test sources were checked against their
cached source hashes. The original pinned Spinel weights, normalization and NPZ
were relocated to stable temporary storage after the project checkpoint was
evicted again. The pre-existing resident NIST CSV/metadata copies were used for
their production resource paths. Only test resource locations changed; model
functions, physics functions and test assertions were retained. Exact hashes,
resource paths and execution conditions are in
`validation/results/task1_cached_test_provenance.json`. `pip check` reported no
broken requirements in that environment. This does **not** establish that the
project's original `.venv` or all source files are fully available offline.

The browser workflow used the actual file picker, first with the measured NIST
CSV and then with the declared synthetic Lorentzian CSV. Changing data reset the
material to blank, geometry to Unknown, wavelength to the editable unverified
1.5406 Å example, profile to Gaussian and instrument information to Unknown.
NIST conditions were entered explicitly as .414190 Å and its released capillary
analyzer geometry; no user-upload geometry or phase was inferred. NIST produced
9 candidates/7 accepted and the 30.64 nm uncorrected apparent median. The
synthetic upload produced six accepted reflections, apparent Scherrer median
56.48 nm and W-H 80.00 nm / .000400002 strain under the explicitly declared .07°
assumed instrument width and synthetic shared-law/isolation assumptions. Both
Scherrer and W-H remained marked exploratory, with important warnings beside
their results. The new-upload LPA-NN action remained disabled.

| Acceptance check | Status and evidence |
|---|---|
| Real CSV upload → detection → fitting → correction/conditional physics → displayed results | Passed in actual browser and upload-boundary AppTest; NIST uses actual measured intensities |
| Scherrer per-peak values, summary, nm units and FWHM convention | Passed; independent analytical synthetic oracle and retained diagnostics |
| W-H with sufficient corrected, same-phase/isolation-confirmed Lorentzian reflections | Passed; six-reflection synthetic size/strain recovery, regression/residual plot and table |
| Invalid/insufficient cases | Passed; width/profile/reference/range rejection, too few reflections, weak/nonpositive intercept, unconfirmed isolation, unsupported ML, unknown geometry/wavelength and malformed/missing files are covered |
| Existing application, physics and four tabs preserved | Passed current complete 129-test suite and browser; original model remains separately gated |
| Three steps, empty-form ≤8 controls, one primary action per step | Passed existing UI workflow assertions, including explicit extra-column controls |
| Desktop 1280×800 and mobile 390×844 | Browser-checked; document widths 1280/1280 and 390/390, main widths 1269/1269 and 379/379 (client/scroll), with readable results/controls and table-contained scrolling |
| Processing status and ≤10 s median example analysis | Processing and completion states were observed. Five warm backend runs have .101825 s median; browser-inclusive five-run timing and a ≤1 s latency measurement remain **not measured**, not claimed |
| All key result fields within at most one downward scroll | Result screenshots show size, method, reliability and important limits; exact scroll-count acceptance was **not instrumented** |
| Five first-time human users, ≥4 finish within 3 min and identify method/limit | **Pending human validation**; automated tests are not a substitute |

Saved and visually reviewed browser evidence in `validation/results/`:
`task1_experimental_desktop.jpg`, `task1_experimental_mobile.jpg`,
`task1_wh_desktop.jpg`, `task1_wh_mobile.jpg`, `task1_wh_mobile_detail.jpg` and
`task1_wh_regression.jpg`. Temporary viewport overrides were reset after checking.

Main implementation files: `xrd/io.py`, `xrd/peak_detection.py`,
`xrd/batch_analysis.py`, `xrd/instrument_io.py`, `physics/williamson_hall.py`,
`ui/analyze.py` and `ui/multi_peak.py`. The small `ui/ml_explorer.py` evidence-read
guard prevents cloud-only saved reports from blocking the independent physics
page. Added parser/detector, batch and upload workflow tests extend existing
assertions. The synthetic fixtures and `validation/multi_peak_workflows.py`
provide the reproducible numerical checks. No UI framework or new UI package was
introduced, and no pseudo-Voigt correction was invented for the existing
pure-profile fitter.

Project download state is a separate unresolved environment condition. See
`download_integrity_status.md` and `validation/results/download_integrity.json`:
historical SHA/CRC verification is recorded separately from current local
availability. Even complete downloads would not supply missing compatible
labeled held-out Spinel data or establish general experimental ML accuracy.
