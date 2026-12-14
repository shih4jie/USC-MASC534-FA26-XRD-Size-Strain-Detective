# XRD Size–Strain Detective

**A Physics-Guided Machine Learning Tool for Crystallite Size Estimation and Reliability Assessment**  
**USC MASC 534 — Materials Characterization, Fall 2026**  
**[Open the live app](https://xrd-size-strain-detective.streamlit.app/)** · **[Download the walkthrough video (ZIP, 52.3 MB)](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/releases/download/walkthrough-2026-12-11/2026-12-11.22-21-24.mov.zip)** · [Public GitHub repository](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective)

Extract the ZIP and open the MOV file to watch the walkthrough.

## Team members

| Name | GitHub username |
| --- | --- |
| Shih-Chieh Lin | [shih4jie](https://github.com/shih4jie) |
| Qingshuang Kou | [cocokou0306-coder](https://github.com/cocokou0306-coder) |
| Yijia Wang | [yijiaw-maker](https://github.com/yijiaw-maker) |
| Van Phong Dong | [phongdongusc](https://github.com/phongdongusc) |

Shih-Chieh Lin is the proposal contact. See the [team contribution record](docs/team_contributions.md).

[10-minute walkthrough plan](docs/video_script.md) · [Full narration and screen cues](output/XRD_Size_Strain_Detective_Demo_Script.md) · [Screen-synced recording script (PDF)](output/pdf/XRD_Size_Strain_Detective_Final_Demo_Script.pdf)

Record the exact GitHub commit when submitting through the course channel.

## 1. Abstract / Overview

XRD line broadening reflects coherent-domain size, heterogeneous strain and
instrumental resolution. This interactive Streamlit tool lets experimentalists
fit an isolated reflection, inspect residuals, obtain a conditional Scherrer size,
and explore these contributions through a physically specified peak simulator.
Its research question is when simulation-trained LPA-NN predictions can be
trusted for experimental data and whether physical diagnostics identify failures.

The reproduced LPA-NN Size CNN achieved **1.284 nm MAE, 1.977 nm RMSE and
2.965% mean absolute relative error** on **7,997 official SVQART held-out
simulations** for monoclinic ZrO₂. A measured ceria scan from ESRF BM16
demonstrates the experimental analysis workflow. Instrument-corrected Scherrer
analysis and a recorded GSAS-II Rietveld refinement gave coherent-domain
sizes of **30.25 nm** and **24.63 nm**, respectively. **LPA-NN accuracy on
measured XRD patterns remains unverified.** Real uploads use physics analysis
under the declared measurement conditions.

Our contribution is the physics engine, input checks, integration, diagnostics,
validation experiments and interface. The CNN method and pretrained Spinel
weights belong to the published LPA-NN work [1,2]; we claim no novel architecture.

## 2. Introduction: Physical Background

Constructive interference of radiation scattered from lattice planes gives

```math
2d\sin\theta = n\lambda \qquad (1)
```

Here d is interplanar spacing, θ is half the measured 2θ angle, λ is wavelength
and n is integer diffraction order. Thus peak positions constrain lattice spacings.
Finite coherent domains broaden diffraction lines approximately as

```math
D = \frac{K\lambda}{\beta_D\cos\theta} \qquad (2)
```

D and λ have the same length unit (nm here). β is **FWHM on the 2θ axis in
radians**, not θ width or integral breadth. K=0.9 is an explicit illustrative
FWHM convention, adjustable by the user; it depends on domain shape, reflection,
size distribution and breadth definition [3]. An XRD coherent domain is not
necessarily a physical grain, agglomerate or particle.

For independent pure Gaussian contributions, variances add, so
β_sample²=β_observed²−β_instrument²; for pure Lorentzian convolution,
β_sample=β_observed−β_instrument. The general upload workflow supports these
pure-profile corrections and rejects nonpositive corrected widths. The
measured ceria workflow uses a separate reference-matched Voigt protocol.

For additive Lorentzian size and strain breadths, the simplified isotropic
uniform-deformation relation is

```math
\beta_{\mathrm{sample}}\cos\theta = \frac{K\lambda}{D} + 4\varepsilon\sin\theta \qquad (3)
```

The optional Williamson–Hall fit uses ≥3 identified, distinct same-phase
reflections and rejects invalid intercepts/slopes. ε describes heterogeneous
lattice-spacing broadening in this model; it is not residual stress. Gaussian
quadrature does not obey Eq. (3). See [physics derivation](docs/physics.md).

## 3. Methods: Product Description and Instructions

### Install and run

Tested on macOS arm64, Python 3.12.4. Dependencies are separated so physics and
the interface do not need TensorFlow. The exact installed environment is saved
in `requirements-lock.txt`; platform-specific wheels may differ elsewhere.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

Optional original-model reproduction:

```sh
python -m pip install -r requirements-ml.txt
git clone https://github.com/aboulle/LPA-NN.git third_party/LPA-NN
git -C third_party/LPA-NN checkout 87f54292b29ae8b2ff40b00b6b9fb549d36ea23f
python -m validation.reproduce_spinel
```

The original code and Spinel weights are fetched from the pinned reference
checkout. Their redistribution terms are unspecified. The published *dataset*
declares Etalab 2.0. Large data, weights and pickles are Git-ignored.
See the [model audit](docs/lpa_nn_model_audit.md).

### Quick verification after setup

| Task | Where to check | Expected result |
|---|---|---|
| Run the bundled teaching example | **Data source** → **Synthetic Gaussian single peak · 40 nm** → **Analyze** → **Confirm and analyze sample** | 40.05 nm, Scherrer, preliminary estimate. The instrument width is assumed. |
| Inspect the published-split ML evidence | **Guide and research tools** → **Show research tools** → **Validation** → **Simulated · SVQART zirconia** | 7,997 simulated test pairs and their error metrics. The saved evidence is included with the source. |
| Analyze the public measured example | **Data source** → **Measured ceria · ESRF BM16 · Physics + GSAS-II** → **Analyze** → confirm the published conditions and size-only assumption → **Confirm and analyze** | 30.25 nm by Scherrer and 24.63 nm from the recorded GSAS-II refinement. First access needs the public scan or its verified local cache. |

The first two checks work with the base installation and included artifacts.
Live CNN inference on official test patterns needs the local model, dataset and
optional ML dependencies described below.

### Three-step analysis and optional research tools

**Analyze My XRD** is the default workspace. Select **Upload your own pattern**
or one of the trial patterns under **Data source**. When a built-in example is
loaded, use **Download sample XRD data** to get the files and their conditions.
Open **Guide and research tools** below the analysis to turn on **Show research tools**.
This reveals **ML Demo** (including the physics simulator), **ML vs. Physics**,
and **Validation**.

1. **Choose data.** Upload CSV/TXT/XY/DAT and declare angular units, or select a
   labeled synthetic or measured trial pattern.
   Select the file’s angular unit before loading it. After choosing a file,
   **Choose file columns (optional)** is available for ambiguous headers or
   extra numerical columns. Select **Analyze** to load the selected data.
2. **Confirm conditions.** Verify the wavelength and units from your scan record,
   select the scan geometry, and confirm your review of the peak shape and
   instrument broadening. The editable 1.5406 Å example requires confirmation.
   An unknown geometry blocks analysis. Check the scan record or ask the
   instrument operator before continuing. If the instrument width is unavailable,
   select **Unknown**. Peak fitting can proceed and any size is uncorrected and
   preliminary. Leave the size assumption unchecked if unsure about strain or
   defects. Material, instrument name and phase names can stay blank. K is in
   **Optional · Sample details and advanced settings**.
3. **Analyze.** In automatic mode, the most prominent candidate is selected
   initially. Use **Review and choose peaks** to inspect it and add other clear,
   separated reflections. Select **Analyze** for widths or first confirm
   isolation and absence of unresolved doublets to request size estimates. In
   detailed mode, the shaded fit window must enclose the selected reflection.
   Confirm isolation to enable **Analyze**. The result groups coherent-domain
   size in nm, the method, evidence category and key limits. A width-only result
   displays FWHM in degrees 2θ with the reason size was withheld and the next
   step. Fit plots, residuals and full diagnostics remain expandable.

For a measured comparison, select **Measured ceria · ESRF BM16 · Physics + GSAS-II**
under **Data source** and select **Analyze**. Review the published 0.39982 Å
wavelength, analyzer capillary geometry and size-only fitting assumption,
then select **Confirm and analyze**. The same page shows calibrated
Scherrer and Rietveld coherent-domain sizes, their absolute difference and
the percentage relative to their mean. The matched reference, phase CIF,
instrument calibration and reproducibility instructions are described in
[the measured ceria comparison](docs/ceria_bm16_refinement.md).

A server with a GSAS-II-enabled Python can refine the file live. The standard
Streamlit install uses the recorded GSAS-II refinement for the exact public
file and explicitly labels it as recorded. Other uploads use the existing
Physics workflow. General GSAS-II refinement requires independently established
phase and instrument inputs and a verified refinement recipe.

**Measured ceria · Compare two Cu instruments** shows the same powder measured
at Le Mans and Birmingham. Each recorded fit uses its own annealed ceria
reference, giving apparent coherent-domain sizes of 27.21 and 27.81 nm. The
0.60 nm difference describes agreement on one powder. Microstrain was
unresolved. [Method, residuals and reproduction](docs/ceria_cu_comparison.md)

For **ML vs. Physics**, load the scan once in **Analyze My XRD**, confirm its
wavelength and geometry, and optionally declare its instrument and identified
phases. The comparison page names that scan and explains what each method needs.
LPA-NN checks compatibility. Predicting on experimental uploads requires separate
validation against independent size measurements. Run **Automatic multi-peak** analysis to compare its Scherrer median and
Williamson–Hall result. When using **Single reflection (detailed)**, confirm the
Scherrer window there. In **Set up Williamson–Hall (optional)**, select three or
more isolated same-phase reflections, review their fit windows, and enter
matching local Lorentzian instrument FWHM values and the calibration reference.
Select **Compare available methods** in either mode.

The comparison uses the same parsed pattern and measurement declarations for
all three entries. It shows the estimates in nm, compatibility and limitations,
peak fits and residuals, the Williamson–Hall regression and dimensionless
microstrain, and LPA-NN diagnostics. Each available pair is compared using
`100 × |D_A − D_B| / ((D_A + D_B) / 2)`. A difference above 25% flags a review
of assumptions. This is method disagreement. Accuracy requires a compatible
independent reference. Unavailable estimates are omitted from the size chart
and pairwise calculations.

In **ML Demo**, select **Predict size for this example** to compare a model
estimate with the size used to simulate an official SVQART test pattern. For
another pattern or model, open **Change example or model**. To estimate size
from your own scan, use **Analyze My XRD**. The live demo
needs the verified `data/lpa_nn_size/test_size.npz`,
`data/lpa_nn_size/run/CNN.keras` and `data/lpa_nn_size/run/normalization.json`
from the reproduced run, plus the optional ML dependencies.

Expand **What is needed for experimental uploads?** in ML Demo to see
the required phase, wavelength and spectral components, angular grid, raw
intensity and instrument calibration information. A measured held-out set with
independent coherent-domain reference sizes is needed to establish accuracy on
the intended instrument and sample domain.

**Validation** opens on **Simulated · SVQART zirconia** when the saved benchmark
is available. It identifies the test data, explains MAE and RMSE, and states what
still needs experimental validation. Open **Plots, training and error details**
for residuals and size-range results. The saved evidence and CSV work without
the raw archives or model weights. Other entries show the separate GSAS-II
simulation, physics studies and measured NIST and Spinel examples.

The Size benchmark's error details report the sample standard deviation of signed
prediction errors across the simulated test set. To estimate measurement repeatability,
use **Repeat measurement standard deviation** at the bottom of step 3 with
at least two independent size estimates from repeated scans of the same specimen
under the same settings and analysis method.

The interface stays in English. See [UI acceptance report](docs/ui_acceptance.md)
for the verified baseline, final tests, five-run timings, desktop/phone screenshots
and the explicitly pending five-person usability target.

Baseline estimation uses asymmetric least squares for detection/display only;
reported widths come from a joint peak + local linear-baseline least-squares fit
on actual angular coordinates. Conservative rules flag poor fit, undersampling,
truncation, possible overlap and ill-conditioned parameters. Hidden overlap,
spectral structure and phase identity still require experimental judgment.

Reliability labels are **qualitative evidence categories**, not calibrated
probabilities: supported under stated assumptions, preliminary estimate,
insufficient information, unsupported by current model, or analysis failed.
Fit R² is a profile diagnostic, not a confidence score or proof of size accuracy.

### Reproduce validation

```sh
python -m validation.analytical_tests
python -m validation.sensitivity_study
python -m pytest -q -m 'not ml'
```

The base tests run from a fresh checkout with `requirements-dev.txt`. After
installing the optional ML dependencies and the model assets described above,
run `python -m pytest -q` for the full suite.

Sample inputs and provenance: [examples/README.md](examples/README.md).
The reusable APIs are in `physics/`, `xrd/analysis.py`, and
`ml/inference.py::predict_crystallite_size`. ML inference returns a structured
unsupported result for uploads until validated integration is implemented.

## 4. Results: Quantitative Analysis and Validation

### Primary ML benchmark on the published SVQART test set

We reproduced the original LPA-NN Size notebook architecture for monoclinic
ZrO₂ using Keras 3 and the authors’ SVQART V1 training archive. Of its 71,971
simulated patterns, 64,774 were used for optimization and 7,197 for internal
validation. The lowest validation loss was at epoch 5. After checkpoint
selection, we evaluated all 7,997 patterns in the separate published test set.
The size references were assigned by the simulator. [Official SVQART dataset](https://doi.org/10.57745/SVQART)

Each simulated pattern contains 10,501 intensities. The checkpoint takes
positive float32 intensities in a `(batch, 10501, 1, 1)` tensor and applies
log₁₀ internally. The run used seed 534, batch size 32, and a starting
learning rate of 0.0001 for five epochs. Predictions below use the inverse
training-label scaling and are reported in nm. [Run configuration](validation/results/lpa_nn_size_benchmark.json)

| Held-out metric | Value |
|---|---:|
| Test patterns | 7,997 |
| Reference size range | 5.01–99.98 nm |
| Mean absolute error (MAE) | 1.284 nm |
| Root mean square error (RMSE) | 1.977 nm |
| Mean absolute relative error | 2.965% |
| Mean signed error (prediction − reference) | −0.529 nm |
| Sample standard deviation of signed errors | 1.905 nm |

| Simulated reference size | Test patterns | MAE (nm) | RMSE (nm) | Mean absolute relative error |
|---|---:|---:|---:|---:|
| Below 20 nm | 1,204 | 0.562 | 0.785 | 4.842% |
| 20 to below 50 nm | 2,454 | 1.196 | 1.744 | 3.714% |
| 50 to below 100 nm | 4,339 | 1.535 | 2.304 | 2.021% |

Absolute error rises across these size ranges while relative error falls.
The published Size test set contains no patterns with reference sizes of
100 nm or greater.

![Predicted versus reference size and signed errors on 7,997 simulated SVQART patterns](validation/results/lpa_nn_size_benchmark.png)

**Figure 1.** Reproduced LPA-NN Size checkpoint on the published SVQART V1
test split. The sample standard deviation describes the scatter of signed
errors across the simulated test set. Single-pattern prediction uncertainty
and experimental accuracy remain unverified. [Run summary and provenance](validation/results/lpa_nn_size_benchmark.json) ·
[All 7,997 prediction–reference pairs](validation/results/lpa_nn_size_predictions.csv)

With the pinned reference checkout and optional ML dependencies, save both
official archives in `data/lpa_nn_size/` and use a fresh output directory. The
two downloads total 6.73 GB. The training script verifies the archive sizes and
MD5 digests and loads the training intensity array into memory.

```sh
python -m validation.reproduce_size --data data/lpa_nn_size --output data/lpa_nn_size/reproduction
MPLBACKEND=Agg python -m validation.publish_size_benchmark --run data/lpa_nn_size/reproduction --output data/lpa_nn_size/reproduction/results
```

The second command saves the reproduced report in its own directory. The
app's live test-pattern demo looks for the checkpoint and normalization under
`data/lpa_nn_size/run/`.

### Demonstration on a measured ceria pattern

We loaded the public ceria round-robin scan in **Analyze My XRD**, confirmed
the recorded **0.39982 Å** wavelength and analyzer-capillary geometry at
**ESRF BM16**, and ran the analysis. The scan contains 6,551 measured
points over 3.0–29.2° 2θ. A matched annealed CeO₂ scan provides the
instrument-broadening baseline [8]. [IUCr ceria round-robin data](https://mysite.du.edu/~balzar/s-s_rr.htm)

![Measured ESRF BM16 ceria pattern with the four reflections used for Scherrer analysis](validation/results/ceria_bm16_measured_pattern.png)

**Figure 2.** Measured intensity of the broadened CeO₂ sample. Dashed markers
identify the four fitted reflections used for the Scherrer median.

| Method or comparison | Result |
|---|---:|
| Instrument-corrected Scherrer median from four local Voigt fits | 30.25 nm |
| Recorded GSAS-II Rietveld isotropic size | 24.63 nm |
| Absolute difference | 5.62 nm |
| Difference relative to the mean of the two estimates | 20.48% |
| GSAS-II sample fit Rwp | 8.91% |

Both methods estimate coherent-domain size. The Scherrer calculation assumes
size-dominated broadening and uses `K = 1`. The Rietveld refinement fixes
microstrain at zero. The difference describes agreement between models applied
to the same scan. The ceria demonstration evaluates the experimental analysis
workflow. Experimental accuracy of the monoclinic ZrO₂ CNN remains open.
[Ceria data, calibration and fit protocol](docs/ceria_bm16_refinement.md)

### Additional validation

**Analytical verification.** For D=40 nm, λ=0.15406 nm, K=0.9 and 2θ=40°,
an independently evaluated scalar formula gives β_D=0.21135339463352226°.
Four noiseless fits (Gaussian/Lorentzian, instrument FWHM 0/0.1°) recovered
40 nm with maximum relative error 1.78×10⁻¹⁶. This verifies formulas, unit
conversion and fitting in an exactly matched synthetic model; it does not prove
accuracy on real profiles.

![Synthetic analytical verification](validation/results/analytical.png)

**Figure 3.** Synthetic Gaussian 40 nm peak with 0.1° instrumental FWHM and joint
peak/background fit. Residuals are numerical. Source: our specified analytical
teaching model; exact quantities are in `validation/results/analytical.json`.

**Sensitivity.** 27 conditions × 5 fixed-seed realizations = 135 Gaussian fits:
D ∈ {20,60,150} nm; additive noise σ/amplitude ∈ {0,0.01,0.05}; known instrument
FWHM ∈ {0,0.05,0.2}°. There were 45 rejected fits (33.33% failure rate). Among
the 90 accepted fits, mean absolute relative size error was 0.2391%, maximum
4.8494%. Errors are conditional on acceptance; the failure rate must be reported
alongside them. All 5% noise cases were rejected by the conservative fit-quality
rules. Instrument calibration is exact in this experiment; no general instrument
uncertainty robustness is claimed. Raw trials retain all diagnostics.

![Synthetic physics sensitivity](validation/results/sensitivity.png)

**Figure 4.** Top: accepted-fit size error versus noise, averaged over the three
instrument conditions and five seeds. Bottom: rejected-fit percentage. Missing
high-noise error points indicate rejections, not zero error. Source:
`validation/sensitivity_study.py`, Gaussian
single peaks, zero strain, 2θ=40°, λ=0.15406 nm and K=0.9.

**Original ML numerical reproduction.** The hash-pinned 96,413,984-byte Spinel
checkpoint loaded directly with original Log10Layer behavior in TensorFlow
2.20.0 / Keras 3.15.1. All 126 original patterns were evaluated twice; maximum
repeat difference in normalized outputs was 0.0. Input shape is
(N,10501,1,1), output shape (N,2). Verified inverse label scaling converts µm to
nm. This is runtime reproducibility, **not an equivalent published test benchmark**.
The bundled Spinel archive lacks independent size labels, so its MAE/RMSE
remain unknown. The upstream revision supplies no Size or Size_strain checkpoint.
Our retrained Size checkpoint is evaluated separately in the primary benchmark.

See [validation report](docs/validation.md) and machine-readable artifacts in
`validation/results/`. No training-set accuracy is presented as test accuracy.

### Reproducible comparison of the physics methods

The [dataset audit and protocol](docs/task4_validation.md) distinguish simulated
generator labels, experimental peak-width evidence, and model applicability.
The matched synthetic cases use the same waveform and reference size for both
Scherrer and Williamson–Hall. Independent Lorentzian equations generate local
profiles and the production fitter recovers their widths. Robustness varies
noise, actual instrument width with exact calibration, microstrain, angular step
and overlap separately. The trial CSV reports reference and estimated size,
absolute and relative error, diagnostic warnings and rejection or failure reason.
The Validation dataset selector shows these trials and their aggregate metrics.

On the five shared zero-strain cases (10, 20, 40, 80 and 100 nm),
Scherrer RMSE was 1.42 × 10⁻¹⁴ nm and Williamson–Hall RMSE was
9.41 × 10⁻¹³ nm. Williamson–Hall also recovered the specified size and
microstrain in all five strained analytical cases. At 1% relative noise,
Scherrer and Williamson–Hall accepted 6/6 and 4/6 attempts, respectively.
Their accepted-only RMSEs were 0.343 and 0.307 nm on different subsets.
The matched-case table in Validation supports comparison on shared inputs.
At 5% noise neither method returned a size. See the protocol for the complete
sensitivity table and separate fit-failure and rejection counts.

![Synthetic predicted versus reference sizes and error distributions](validation/results/method_accuracy.png)

**Figure 5.** Scherrer and Williamson–Hall estimates on matched synthetic
cases and their errors against the assigned reference sizes.

![Synthetic robustness curves and outcome rates](validation/results/method_robustness.png)

**Figure 6.** Synthetic changes in size error and analysis outcomes under
the protocol's noise, strain, instrument, sampling and overlap conditions.

Run `python -m validation.method_comparison` to regenerate the figures and tables.
The NIST ZnO workflow is displayed separately and supports peak-width analysis
under the stated fitting assumptions. The certified Fourier column lengths and
nominal 15 nm component label do not establish FWHM Scherrer ground truth.
The original Spinel checkpoint still lacks a matching independent labeled split.
The Validation selector shows the official zirconia benchmark with its
separately trained Size checkpoint.

### Supplementary COD + GSAS-II simulation benchmark

We trained the original LPA-NN Size CNN architecture on a new
synthetic dataset generated with GSAS-II from COD 9016714. This benchmark
uses Cu Kα₁ (1.54059 Å) in simulated Bragg–Brentano geometry, a 15–120° 2θ
grid sampled every 0.01°, 10–150 nm isotropic coherent-domain sizes, zero
microstrain, and Poisson noise. Each split uses separate clean GSAS-II
profiles. Three noise realizations per training profile stay in the training
split. One realization per profile is used for validation and testing. The
validation split selects the checkpoint and the test split is scored afterward.

The completed run used 2,400 training patterns, 160 validation patterns and
240 held-out test patterns. The checkpoint selected at epoch 5 achieved a test
MAE of **1.514 nm**, RMSE of **2.310 nm** and mean absolute relative error of
**2.304%**. The training-set median baseline had a test MAE of 34.977 nm.
Reloading the checkpoint reproduced the saved test predictions within
floating-point tolerance. [Benchmark record](validation/results/zro2_gsas_size_benchmark.json) ·
[Per-pattern predictions](validation/results/zro2_gsas_size_predictions.csv)

![Predicted versus generator-reference size and residuals for 240 simulated ZrO₂ patterns](validation/results/zro2_gsas_size_benchmark.png)

**Figure 7.** Predictions and residuals for the held-out COD + GSAS-II simulations.
Reference sizes are the coherent-domain sizes set in the simulator.

On the same 240 held-out simulations, the frozen CNN's RMSE increased from
2.31 nm to 5.11 nm with added natural-log intensity noise σ = 0.15, and to
7.44 nm after 0.05° sampling followed by interpolation onto the CNN grid.
See the [paired sensitivity experiment](docs/task4_validation.md)
for the complete metrics, hashes and reproduction command.

With GSAS-II and its powder-profile binaries installed for the first command,
and the project ML dependencies installed for the second, run these commands
from the project root. Use fresh output directories for a new run.

```sh
python -m validation.simulate_zro2_size --output data/zro2_gsas_sim_v1
python -m validation.train_simulated_zro2_size --data data/zro2_gsas_sim_v1 --output data/zro2_gsas_sim_v1/model
```

The results apply to simulations from this configuration. Validation on
independently characterized experimental samples is pending.
[Structure entry](https://www.crystallography.net/cod/9016714.html) ·
[GSAS-II simulation documentation](https://advancedphotonsource.github.io/GSAS-II-tutorials/Simulation/SimTutorial.htm)

### Independent testing and QA

Van Phong Dong tested the live app with a measured calcite scan and supplied
six synthetic patterns with known domain sizes. The measured scan had no
independent size reference. The following errors apply to the **simulations**.

With a declared 0.06° Gaussian instrument width, the two Cu Kα₁ controls
returned **50.34 nm** for 50 nm (**+0.69%**) and **101.38 nm** for 100 nm
(**+1.38%**). The percentages use unrounded estimates. In case C, treating
an unresolved Kα₁/Kα₂ doublet as one isolated peak gave **65.84 nm** for
100 nm (**−34.16%**) despite R² = 0.9915. Leave peak isolation unconfirmed
when a doublet is possible. The app can then report the width without
assigning a size.

[Reviewed QA report](docs/Testing_QA_Report_XRD_Size_Strain_Detective_VPDong.pdf) ·
[Six patterns, results and rerun instructions](validation/independent_qa/)

### Synthetic FCC aluminum XRD analysis

Yijia Wang tested how instrument width and microstrain affect the size inferred
from simulated aluminum peaks. We reproduced all 15 analyses with the app’s
fitting code. Two unstrained scans each support three instrument settings.
Nine more scans combine three domain sizes with three microstrains.

**Instrument broadening.** The simulated instrument FWHM was 0.050° in 2θ.
Fitting the (111) line with a larger assumed instrument width removes more
broadening and increases the apparent Scherrer size. The 100 nm case is more
sensitive because its sample peak is narrower.

| Input domain size | Assumed 0.040° | Assumed 0.050° | Assumed 0.060° |
|---|---:|---:|---:|
| 40 nm | 38.20 nm | 40.02 nm | 42.02 nm |
| 100 nm | 89.25 nm | 99.84 nm | 113.28 nm |

**Size and strain.** At 100 nm and 0.3% microstrain, the median Scherrer
estimate was **17.67 nm**. With the same five peaks, Williamson–Hall gave
**91.15 nm and 0.2914% microstrain**. Across the nine strained cases, the
signed size errors ranged from −82.33% to −38.49% for Scherrer and from
−8.85% to −0.17% for Williamson–Hall. Relative strain errors ranged from
−6.00% to −0.44%. The simulations share the fit’s isotropic Lorentzian
assumptions. Accuracy on measured aluminum remains untested by these cases.

![Instrument width sensitivity and size and strain estimates for synthetic FCC aluminum](validation/fcc_aluminum/comparison.png)

[Download the 11 scans (ZIP)](validation/fcc_aluminum/patterns.zip) ·
[All 15 results (CSV)](validation/fcc_aluminum/results.csv) ·
[Upload settings, limits and reproduction steps](validation/fcc_aluminum/)

## 5. Discussion: Limitations and Future Improvements

The simplified pure-profile treatment deliberately excludes mixed profiles,
anisotropy, faulting, severe overlap, unresolved Kα doublets and changing
instrument response across a scan. The upload analyzer requires user-supplied
phase information for phase-specific analysis. The single-reflection teaching
simulator generates peak profiles from width equations. The selected K is a
physical assumption, and multiple broadening mechanisms can produce good fits.

The instrument resolution strongly limits large-D recovery. For Gaussian
correction, D∝(β_obs²−β_inst²)⁻¹/²: logarithmic differentiation yields
δD/D≈−β_obs δβ_obs/β_sample² + β_inst δβ_inst/β_sample², ignoring K/λ/angle
errors. Thus errors are amplified when sample width is small. This is a local
sensitivity relation, not a validated uncertainty interval.

| Technique | Quantity / spatial information | Strain/defects and practical limits |
|---|---|---|
| XRD line broadening | Ensemble, direction-dependent coherent domain size; no grain map | Strain, defects and instrument widths are confounded; representative powder and calibration needed |
| TEM | Local projected particle/domain images, diffraction and defect contrast | Thin specimen or dispersed particles; projection, contrast, selection bias and beam damage affect interpretation |
| SEM | Local surface morphology, particle/visible-grain boundaries | Conductive/prepared surface often needed; ordinary morphology does not measure coherent domain size or microstrain |
| EBSD | Spatial orientation and phase maps; grains depend on boundary definitions | Clean polished surface, interaction volume, mapping step and indexing limits; conventional orientation spread is not the XRD microstrain parameter |

NIST's combined diffraction/TEM study illustrates the need to distinguish
domain sizes from aggregated particles [4]. EBSD orientation-based grain
segmentation measures another quantity [5]. These methods complement one another;
agreement requires compatible measurands, sampling and weighting.

Follow-up ML work verified the Spinel experiment's **0.71724 angstrom** wavelength
and capillary context, added specific upload compatibility diagnostics, and
tested CSV input through the actual trained checkpoint with identical tensors
and outputs. A follow-up test suite covered explicit measurement metadata
and the complete synthetic CSV analysis workflow. The
known 40 nm noisy fixture recovers **40.052 nm** under its declared assumptions;
see [example workflow verification](docs/example_workflow_status.md). See the
[ML integration report](docs/ml_integration_status.md) for exact requirements,
zero available compatible labeled samples, and the distinction between the
paper's five-output model and the released two-output checkpoint.

A [real experimental NIST ZnO example](docs/real_experimental_analysis.md) now
includes an upload-ready CSV, wavelength/geometry records, source hashes and a
reproducible peak/residual analysis. It intentionally withholds a corrected size
when calibration and size dominance are unestablished. Conditional apparent
Scherrer values are reported separately; the nominal sample label is not used
as ground truth. This synchrotron reference is not the user's unprovided Cu scan.

Future experimental validation of the Size checkpoint requires a compatible
measured monoclinic ZrO₂ set with independently characterized coherent-domain
sizes and documented wavelength, instrument response, acquisition geometry
and angular sampling. Those data would support measured bias and error
estimates and give a basis for deciding whether to enable ML inference on
experimental uploads. The primary quantitative ML results in this report use
the completed published simulation benchmark.

### Team ownership and submission status

[Shih-Chieh Lin](docs/team_contributions.md#shih-chieh-lin) developed and deployed
the Streamlit app, implemented the XRD analysis algorithms, validated LPA-NN Size
on simulated patterns and produced the final walkthrough video. Qingshuang Kou
reviewed the proposal’s terminology and formatting. Yijia Wang tested Scherrer and
Williamson–Hall estimates on [simulated FCC aluminum patterns](validation/fcc_aluminum/)
and reviewed the submission requirements. Van Phong Dong contributed
independent testing and QA. See the [contribution record](docs/team_contributions.md)
for details on all four [team members](#team-members).

- **Proposal, November 30, 2026.** [Current Word draft](docs/XRD_Size_Strain_Detective_Proposal.docx)
- **Final, December 14, 2026.** Provide the repository URL and final commit
  identifier. The [recorded walkthrough](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/releases/tag/walkthrough-2026-12-11) is available on GitHub Releases.
  [Walkthrough plan](docs/video_script.md) · [Contribution record](docs/team_contributions.md) · [Course checklist](docs/submission_checklist.md)

AI-use acknowledgment: OpenAI Codex assisted with repository inspection, code,
numerical experiments, debugging and documentation. Claude (Anthropic) assisted
Van Phong Dong with live-app testing, analysis and the QA report. Students must critically
verify the physics, references, assumptions and results and be able to explain
them. No student verification or authorship is implied by AI-generated artifacts.

## 6. References

1. A. Souesme, R. Guinebretière, O. Castelnau and A. Boulle, “High-throughput
   determination of crystallite size and microstrain from x-ray diffraction data
   with deep neural networks,” *Mach. Learn.: Sci. Technol.* **7**, 025054 (2026),
   [doi:10.1088/2632-2153/ae55f9](https://doi.org/10.1088/2632-2153/ae55f9).
   Original implementation: [LPA-NN](https://github.com/aboulle/LPA-NN), pinned above.
2. A. Boulle and A. Souesme, “Training and testing XRD dataset for crystallite
   size and microstrain determination using deep neural networks,” Recherche
   Data Gouv, V1 (2025), [doi:10.57745/SVQART](https://doi.org/10.57745/SVQART).
3. J. I. Langford and A. J. C. Wilson, “Scherrer after sixty years: A survey and
   some new results in the determination of crystallite size,” *J. Appl. Cryst.*
   **11**, 102–113 (1978), [doi:10.1107/S0021889878012844](https://doi.org/10.1107/S0021889878012844).
4. J. P. Cline, M. H. Mendenhall, J. J. Ritter, D. R. Black, A. Henins,
   J. E. Bonevich, P. S. Whitfield and J. J. Filliben, “The Certification of
   Standard Reference Material 1979: Powder Diffraction Line Profile Standard
   for Crystallite Size Analysis,” *J. Res. NIST* **125**, 125020 (2020),
   [doi:10.6028/jres.125.020](https://doi.org/10.6028/jres.125.020).
5. Oxford Instruments, “Displaying Electron Backscatter Diffraction (EBSD) Data,”
   [technical documentation](https://www.ebsd.com/ebsd-techniques/displaying-ebsd-data)
   (accessed November 16, 2026).
6. G. K. Williamson and W. H. Hall, “X-ray line broadening from filed aluminium
   and wolfram,” *Acta Metall.* **1**, 22–31 (1953),
   [doi:10.1016/0001-6160(53)90006-6](https://doi.org/10.1016/0001-6160(53)90006-6).
7. P. Scardi, “Whole powder pattern modelling: microstructure determination
   from powder diffraction data,” *International Tables for Crystallography*,
   [chapter 3.6](https://onlinelibrary.wiley.com/iucr/itc/Ha/ch3o6v0001/).
8. D. Balzar, N. Audebrand, M. Daymond et al., “Size–strain line-broadening
   analysis of the ceria round-robin sample,” *J. Appl. Cryst.* **37**, 911–924
   (2004), [doi:10.1107/S0021889804022551](https://doi.org/10.1107/S0021889804022551).

Reference identities and accessible primary-source summaries were checked.
The complete ML experimental-condition audit remains explicitly unfinished.
