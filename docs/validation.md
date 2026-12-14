# Validation report — 2026-11-30

## Evidence and reproducibility

Run from project root after installing requirements-dev.txt:

```sh
python -m validation.analytical_tests
python -m validation.sensitivity_study
python -m pytest -q
```

Optional original runtime reproduction needs requirements-ml.txt and the pinned
reference checkout: `python -m validation.reproduce_spinel`.

| Experiment | Source and protocol | Actual result | Interpretation |
|---|---|---|---|
| Primary LPA-NN benchmark | Official monoclinic ZrO₂ Size split from SVQART V1 | 7,997 held-out patterns. MAE 1.284 nm, RMSE 1.977 nm, mean absolute relative error 2.965%, residual sample SD 1.905 nm | Accuracy against simulator-assigned coherent-domain sizes |
| Measured ceria demonstration | ESRF BM16 powder XRD, with matched annealed CeO₂ instrument reference | Scherrer median 30.25 nm and recorded GSAS-II size 24.63 nm. Difference 5.62 nm (20.48%) | Comparison of two physics-based estimates on one measured pattern |
| A, analytical | Independent scalar equations; 40 nm; 2θ 40°; λ .15406 nm; K .9; Gaussian/Lorentzian × instrument 0/.1° | 4/4 recovered 40 nm; maximum relative error 1.776×10⁻¹⁶ | Correct units/equations and matched-model fitting |
| B, supplementary ZrO₂ benchmark | LPA-NN Size CNN architecture trained on new COD + GSAS-II simulations | 240 held-out patterns; MAE 1.51 nm, RMSE 2.31 nm, mean absolute relative error 2.30% | Accuracy within this separate simulation configuration |
| C, sensitivity | 27 conditions × 5 repeats, seeds 534–538; synthetic Gaussian isolated peaks | 45/135 rejected; accepted mean error .2390836%, max 4.8493622% | Error is conditional on acceptance; all .05-noise trials failed quality gates |
| D, Spinel runtime reproduction | Original Spinel exp_data (126 patterns), ESRF BM01 reaction | Runtime inference reproducible; original measured signal viewable in app | Numerical reproduction on authors’ unlabeled inputs |

The official simulation split supplies the ML benchmark for this report.
The ceria scan demonstrates the measured workflow. LPA-NN accuracy on
experimental XRD remains unverified.

## Official LPA-NN Size validation

Training used the authors’ SVQART V1 training archive with 64,774 optimization
patterns and 7,197 internal validation patterns. The epoch-5 checkpoint had
the lowest internal validation loss. All 7,997 published test records were
evaluated after checkpoint selection. Test reference sizes span 5.01–99.98 nm.
The mean signed prediction error was −0.529 nm. The sample standard deviation
of signed errors was 1.905 nm. It describes dispersion across simulations
around the mean residual. [SVQART V1](https://doi.org/10.57745/SVQART) ·
[Metrics and provenance](../validation/results/lpa_nn_size_benchmark.json) ·
[Prediction pairs](../validation/results/lpa_nn_size_predictions.csv) ·
[Prediction and residual plots](../validation/results/lpa_nn_size_benchmark.png)

## Experimental workflow on ESRF BM16 ceria

The guided Streamlit workflow uses the published 0.39982 Å wavelength and
analyzer-capillary geometry. Four local Voigt fits with a measured annealed
CeO₂ reference supply instrument-corrected widths for the Scherrer median
of 30.25 nm. The recorded GSAS-II Rietveld refinement gives an isotropic
size of 24.63 nm at Rwp 8.91%. The methods assume negligible microstrain
or fix it at zero. The 20.48% difference is relative to the arithmetic mean
of the two estimates and describes agreement on the same scan. Evaluating
Size accuracy on measured XRD requires independently characterized and
instrument-compatible monoclinic ZrO₂ specimens.
[Measured scan and fit-peak markers](../validation/results/ceria_bm16_measured_pattern.png) ·
[Calibration and fit protocol](ceria_bm16_refinement.md)

## Analytical experiment detail

The expected size-only FWHM is calculated with Python's scalar math library:
(.9 × .15406)/(40 cos(20°)) × 180/pi = .21135339463352226°.
Peak arrays are constructed from explicit Gaussian or Lorentzian equations,
then fit with the production fitter. Instrument widths are combined using the
assumed profile law. Gaussian .1° instrument gives .23381671758690267° observed;
Lorentzian gives .3113533946335223°. Correcting and applying Scherrer recovers
40 nm to floating-point precision. These are algorithm checks within an ideal
model, not evidence that arbitrary real peaks follow that model.

## Sensitivity experiment detail

Sizes {20,60,150} nm, noise sigma/peak height {0,.01,.05}, instrument FWHM
{0,.05,.2}°, x=37..43° in .005° steps, peak at 40°, λ=.15406 nm, K=.9, no strain,
amplitude=1000, flat background=20. Noise is additive independent Gaussian.
The instrument width is exactly known for correction. A common set of seeds
across conditions supports controlled comparison; these are only five
realizations, not an estimate of universal coverage or a large stochastic study.

Every 5% noise fit is rejected by the fit-quality rules. Some noisy tails become
negative, producing a separate warning. Failures are retained, not assigned
zero error. Successful trial errors exclude failures and must always be read
alongside the rejection rate. No ML perturbation results are claimed.

## Original model reproduction

Pinned commit and SHA256 identities are in `lpa_nn_model_audit.md` and the JSON
runtime report. Original HDF5 stores Keras 2.7.0. Direct load with TF2.20/Keras
3.15.1 and an equivalent Log10Layer succeeded, compile=False; no retraining,
layer replacement or random weights. All original tensors were evaluated twice:
maximum absolute repeat difference in normalized outputs 0.0. This checks stable
execution in one modern environment; equivalence against the author's original
TF2.10 runtime has not been tested. Units and inverse normalization follow the
original notebook. No scientific accuracy threshold has been passed.

The uploaded-data inference gate cannot be enabled by passing `validated=True`
or a checkpoint path in a user-supplied config. Future model activation requires
reviewed code, a labeled benchmark and documented input-domain compatibility.

## Supplementary COD + GSAS-II simulation benchmark

We trained the LPA-NN Size CNN architecture on new monoclinic ZrO₂ patterns
simulated with COD 9016714 and GSAS-II. The generator used Cu Kα₁ at 1.54059 Å,
Bragg–Brentano geometry, 15–120° 2θ in 0.01° increments, zero microstrain,
and isotropic coherent-domain sizes of 10–150 nm. The training, validation,
and test sets contained 2,400, 160, and 240 patterns, respectively. All noise
realizations from the same underlying profile stayed within its split.
Normalization was fitted on training labels. The validation split selected
the checkpoint, which was then scored on the untouched test split.

The reported errors use the simulator-assigned coherent-domain size as the
reference. The mean absolute relative error averages each pattern's absolute
size error divided by its reference size. Experimental accuracy validation
remains pending.

[Metrics and run configuration](../validation/results/zro2_gsas_size_benchmark.json) ·
[All 240 prediction–reference pairs](../validation/results/zro2_gsas_size_predictions.csv) ·
[Prediction and residual plots](../validation/results/zro2_gsas_size_benchmark.png)

## QA history and remaining limitations

Initial test run: 28 passed, 3 failed. Two parser tests exposed rejection of the
common `2theta` header; the UI teaching example hit the same bug. Fixed by
testing whether the full angle field parses numerically rather than whether its
first character is a digit. Rerun: **31 passed**, including original checkpoint
loading and UI interaction; no skips in that run. An exact noiseless Gaussian
fit also exposed a covariance-diagnostic artifact during development: zero
residual variance gives zero covariance. Diagnostic now uses dimensionless
parameter correlation only when residual variance is nonzero.

The published simulation benchmark was completed after that run, as reported
above. Unknown-profile and mixed-phase performance, transfer across
instruments, uncertainty coverage and independently characterized experimental
accuracy remain outside the validated scope.

## Follow-up ML integration verification

Full publisher-paper inspection now establishes the Spinel experimental
wavelength (0.071724 nm) and sapphire-capillary/BM01 context. It also distinguishes
the published five-output network from the released two-output checkpoint and
the paper's integral-breadth conventions from the app's FWHM conventions.
See `ml_integration_status.md` for exact evidence and remaining metadata gaps.

New tests cover known wrong wavelength/phase/instrument/grid, missing metadata,
float32 overflow/underflow, and config flags that must not enable an unvalidated
prediction. An actual original experimental row was serialized as CSV on the
notebook plotting grid, parsed with the upload reader and executed through the
trained checkpoint. Tensor equality is exact; normalized output difference is
0.0 versus direct-array input. This is not a held-out labeled sample.

Follow-up full suite: **49 passed in 7.95 s**, no failed or skipped tests.
Original physics tests and Streamlit teaching workflow passed at that stage.
The **Spinel** checkpoint has **0** compatible labeled held-out samples. This
is explicitly recorded in
`validation/results/spinel_benchmark_status.json`. The public prediction button
stays disabled even when the known wavelength/phase/grid checks match.

## Explicit user metadata and example analysis follow-up

At this stage, **53 tests passed in 13.11 s**. The app leaves upload
material and geometry unknown, accepts an editable approximate Cu wavelength,
and requires explicit wavelength confirmation and supported geometry before
size analysis. No geometry is inferred from the source.

The complete noisy synthetic CSV example recovered 40.0519904 nm for the known
40 nm input (0.129976% relative error), under explicitly declared teaching
assumptions, with a preliminary result category. The same workflow was verified
through the live browser upload control. See `example_workflow_status.md` and
`validation/results/example_workflows.json`. This is not a result for the
user's unprovided experimental scan. Original Spinel runtime and physics tests
passed at that stage.

## Independent testing and QA

Van Phong Dong documented live-app checks with measured EICP calcite, an
upload of synthetic case C, and a check of the stored LPA-NN predictions.
The [reviewed QA report](Testing_QA_Report_XRD_Size_Strain_Detective_VPDong.pdf)
identifies the observations from his original run. His measured scan lacks
an independent domain-size reference.

The December 13, 2026 rerun used all detected candidates from the
[six simulated scans](../validation/independent_qa/). Run
`python -m validation.independent_qa.reproduce` from the repository root.
The script prints both uncorrected and declared-width estimates and checks
that unconfirmed isolation withholds sizes. A separate stress test assumes
isolation even for known doublets. With the declared 0.06° instrument width,
the signed errors for single-line cases D and F were +0.69% and +1.38%.
The blended case C gave −34.16%. Case E had four accepted peaks out of six
detected (42.20 nm), versus five of seven in the earlier selection (41.0 nm).
See the [rerun CSV](../validation/independent_qa/EXPECTED_app_results.csv)
for the signed errors relative to each simulated size.

## Synthetic FCC aluminum

[The aluminum study](../validation/fcc_aluminum/) reproduces Yijia Wang’s
[PR #3 tables](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/3)
from simulated intensities. The first six fits use the strongest peak and a
fixed ±1.2° window. The nine strained scans use all five peaks and automatic
fit windows. All fits use a declared Lorentzian instrument width. Error
percentages use unrounded estimates. The reference lengths and strains are
simulation inputs, so these checks cannot establish experimental accuracy.

Run the following commands from the repository root with the test dependencies
installed. The first command generates a download package, results table and
figure. The second checks the uploaded-format CSV data and all 15 analyses.

```sh
python -m validation.fcc_aluminum.reproduce --out tmp/fcc_al
python -m pytest -q tests/test_fcc_aluminum.py
```
