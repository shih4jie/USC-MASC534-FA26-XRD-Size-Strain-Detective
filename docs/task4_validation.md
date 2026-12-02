# Dataset audit and method comparison

| Dataset | Patterns / material | Wavelength, 2θ, geometry | Size and microstrain reference | Instrument assumptions |
|---|---|---|---|---|
| [LPA-NN deposit V1](https://doi.org/10.57745/SVQART), Size and Size_strain | Per variant: 71,971 training and 7,997 test patterns, 10,501 channels and 24 label fields. Monoclinic ZrO₂ target in the original notebooks. | Notebook grid 15–120° at 0.01°. Paper §2.3 illustrates Cu Kα1 and Bragg–Brentano geometry. The deposit does not certify the exact wavelength or instrument settings for each file. | Simulated generator labels. The evaluated Size-only test references span 5.01–99.98 nm. | GSAS-II line-profile synthesis with instrument parameters fixed per configuration. Exact per-archive calibration/configuration unverified. The [reproduced Size checkpoint](../validation/results/lpa_nn_size_benchmark.json) was evaluated on all 7,997 published Size test patterns. |
| [LPA-NN Spinel experiment](https://doi.org/10.1088/2632-2153/ae55f9) | 126 measured patterns, 10,501 points. MgAl₂O₄ formation from MgO and α-Al₂O₃. | 0.71724 Å, ESRF BM01 sapphire capillary at 1200 °C. Notebook plotting axis 5.8438–27.07788°. Exact training axis unverified. | Independent experimental size and microstrain labels unavailable. Paper refinement comparisons do not supply independent truth. | Fixed experiment-specific instrument response. Numerical checkpoint-linked calibration unavailable. |
| Local COD + GSAS-II zirconia benchmark | 2,400 training, 160 validation and 240 held-out patterns. Monoclinic ZrO₂ from COD 9016714. | Cu Kα₁ at 1.54059 Å, simulated Bragg–Brentano, 15–120° 2θ at 0.01° steps. | Simulator-assigned size, 10.51–149.57 nm in the test split. Zero microstrain. | Fixed simulated instrument profile documented in the benchmark record. |
| Existing synthetic examples | One noisy 40 nm teaching pattern. Four noiseless analytical cases and 135 seeded sensitivity attempts in archived studies. Defined peaks without assigned crystalline phase. | 0.15406 nm, local windows around 40°. Idealized geometry. | Simulated 40 nm analytical and teaching reference. Sensitivity uses 20, 60 and 150 nm. Zero microstrain. | Pure Gaussian or Lorentzian as documented in each experiment. Teaching instrument FWHM 0.1°, sensitivity 0, 0.05 and 0.2°. |
| Existing multi-peak physics fixtures | Two 16,001-point patterns with six defined reflections each. No assigned phase. | 0.15406 nm, 20–100° 2θ, idealized powder-like geometry. | Simulated 80 nm. Gaussian strain 0, Lorentzian strain 0.0004. | Exactly specified 0.07° FWHM, with each fixture using its own pure-profile law. |
| [NIST SRM1979 ZnO](https://doi.org/10.18434/M32269) | One selected measured pattern from nine released CIFs. Run 5866, bottle 22. | 0.414190 Å, 1.9990–47.4879° corrected 2θ. APS 11-BM capillary scan with analyzer detector. | Nominal 15 nm component designation. Independently published certified Fourier mean column lengths use a different measurand from Scherrer FWHM. No matched size or strain truth for this benchmark. | Published fundamental parameters correction. A numerical pure-profile IPF suitable for this workflow is absent from the selected archive. See [measurement record](real_experimental_analysis.md). |
| Task 4 Lorentzian comparison | 100 synthetic sets of five local reflections, no assigned material. 10 analytical and 90 robustness cases. | 0.15406 nm, local windows centered at 30, 45, 60, 80 and 100° 2θ. Idealized powder geometry. | Generator sizes 10, 20, 40, 80 and 100 nm. Dimensionless strain from 0 to 0.002. | Pure additive Lorentzian widths, with the exact generator instrument width supplied to both estimators. |
| Local LaTe₃ displacement archive | Electron microscopy and atomic-column displacement artifacts. Outside the powder XRD comparison. | No applicable powder XRD measurement configuration identified. | No benchmark size or strain label. | Not used. |

## Protocol

The reference profiles use independently written Lorentzian and broadening equations. The estimators use the production fitter and instrumental correction. Scherrer uses the 30° reflection and requires size-only sample broadening. Williamson–Hall uses at least three usable isolated reflections. Known overlap excludes the affected reflection before fitting. Positive known strain rejects the size-only assumption. These checks use simulation design information. Their rejection rates do not measure the ability to detect unknown overlap or unknown strain in blind uploads.

The robustness study varies one factor at a time across three settings, with two sizes (20 and 80 nm) and three fixed seeds (534–536). Noise is additive Gaussian relative to peak amplitude. The overlap challenge adds a neighbor at 0.8 target FWHM from the first reflection. Angular sampling changes the step size. Instrumental broadening varies the actual width with exact calibration available, so this experiment does not quantify calibration uncertainty. Shared noiseless zero-strain cases provide the direct paired physics comparison. Robustness summaries describe method-specific accepted subsets and may have different coverage. Repeated baseline runs across factors are design controls, not independent evidence.

Errors are prediction minus reference in nm. MAE, RMSE and signed bias use accepted predictions. A missing metric indicates zero accepted predictions. Input rejection means an independently known assumption conflicts with the requested method. Failure means fitting, usable-reflection count, correction or regression prevented a prediction. Both rates use all attempts for the corresponding method and setting. W–H regression warnings remain visible for conditional numerical returns. No confidence interval is inferred.

Experimental cases are separate. The ZnO peak-width diagnostics demonstrate qualitative behavior. The nominal reference label is unsuitable for accuracy scoring, and no numerical three-method agreement is reported because the methods do not share supported conditions. Anisotropy, stacking faults, microstrain, overlapping peaks and uncertainty in the instrument response can all change the relationship between FWHM and coherent-domain length. That length is distinct from grain size. Spinel inference reproducibility only checks runtime execution. Changes in phase, source wavelength, grid, resolution and specimen geometry can shift experimental patterns outside the simulation domain.

## Reproduce

Run from the repository root in the installed environment:

```sh
MPLCONFIGDIR="$PWD/.mplconfig" python -m validation.method_comparison
python -m validation.nist_experimental
python -m pytest -q
```

The synthetic configuration, seeds, exception reasons, representative profiles, numerical trials and figures are under `validation/results/`. The pinned model identity and blocked held-out status are in `spinel_benchmark_status.json` and the [model audit](lpa_nn_model_audit.md). For a future verified matched checkpoint/test pair, `python -m validation.ml_benchmark` computes metrics and plots from provenance-documented inference outputs. It requires held-out predictions in nm and does not train or certify the checkpoint.

## Computed results

Both methods recovered all five shared zero-strain sizes. Scherrer MAE was
8.53 × 10⁻¹⁵ nm and RMSE was 1.42 × 10⁻¹⁴ nm. Williamson–Hall MAE was
4.23 × 10⁻¹³ nm and RMSE was 9.41 × 10⁻¹³ nm. Williamson–Hall also recovered
all five sizes and dimensionless microstrain of 0.001 in the strained
analytical cases. The maximum absolute analytical size error across all
accepted cases was 2.10 × 10⁻¹² nm. These numerical roundoff values describe
recovery of the ideal generator, under exact measurement assumptions.

| Robustness condition | Scherrer | Williamson–Hall |
|---|---|---|
| 1% relative noise | 6/6 accepted, MAE 0.253 nm, RMSE 0.343 nm, bias −0.072 nm | 4/6 accepted, MAE 0.239 nm, RMSE 0.307 nm, bias +0.239 nm |
| 5% relative noise | 6/6 fit failures | 6/6 fit failures |
| 0.08° sampling step | 3/6 failures | 3/6 failures |
| 0.4° instrument FWHM, exact calibration | 6/6 accepted | 6/6 accepted |
| Microstrain 0.002 | 6/6 input rejections | 6/6 accepted |
| Equal-height overlapping neighbor | 6/6 input rejections | 6/6 accepted after excluding the affected reflection |

Across 90 robustness attempts per method, Scherrer returned 57 estimates,
with 9 failures and 24 input rejections. Williamson–Hall returned 79,
with 11 failures and zero dataset-level input rejections. It can proceed
after excluding the known overlapping reflection. The per-setting JSON
also reports shared accepted cases so method errors can be compared on the
same inputs. Coverage and sign of the bias should be read alongside RMSE.


## Execution record

The main experiment ran with Python 3.12.4, NumPy 2.5.5, pandas 3.1.1 and
SciPy 1.18.1 in a temporary pinned environment on macOS arm64. All 34
method/setting summaries were independently recomputed from the 200 saved
trials using Python's standard library. The Streamlit Validation component
passed a smoke check covering computed synthetic metrics, an overlapping peak
rejection, and the unavailable ML accuracy route. Logs are in
`validation/results/task4_artifact_checks.log` and
`validation/results/task4_dashboard_smoke.log`.

After Prompts 1–3 finished, all 200 attempts were regenerated against the
integrated physics code. The analytical error and robustness coverage reproduced
the results above. At 1% noise, the four jointly accepted cases gave RMSE of
0.342842 nm for Scherrer and 0.307115 nm for Williamson–Hall.

Earlier direct runs were disrupted by macOS cloud-offloaded files. The
integrated tests subsequently passed all 129 cases using verified local asset
copies and original cached assertions. See
`validation/results/task1_pytest.xml` and
`validation/results/task1_cached_test_provenance.json` for the execution scope.
The Task 4 rerun after handoff also passed all 129 tests in 89.48 seconds, with
zero failures or skips, using the same verified local asset locations and
cached assertions. See `validation/results/task4_verified_integrated_pytest.log`.

The [LPA-NN handoff](lpa_nn_task2.md) confirms that the released Spinel model
still has zero compatible labeled held-out cases. The published SVQART
zirconia archives were subsequently recovered. The reproduced Size model
achieved MAE 1.284 nm, RMSE 1.977 nm and mean absolute relative error 2.965%
on all 7,997 simulated held-out patterns.
[Run summary](../validation/results/lpa_nn_size_benchmark.json)

The [separate ZrO₂ simulation benchmark](validation.md)
uses the original Size CNN architecture with new GSAS-II training and test
data. Its 240 held-out predictions achieved MAE of 1.51 nm, RMSE of 2.31 nm
and mean absolute relative error of 2.30% against generator-assigned sizes.
Mean signed error was +0.45 nm. The Validation selector displays this result
under **Simulated · GSAS-II zirconia**.

The Streamlit integration was checked in a browser using the NIST ZnO CSV
through the upload and comparison flow. The 9.1184° reflection gave a
Lorentzian FWHM of 0.05603° 2θ and a fit R² of 0.99629. Missing compatible
calibration and validation evidence prevented reporting crystallite sizes or
pairwise differences for this scan. The browser also displayed the saved
ZrO₂ benchmark and its simulation limits. The full local pytest suite had
129 passing tests before the update and 130 passing tests after it.
An independent rerun reproduced the archived summaries for all 200 physics
method attempts. Reloading the hash-verified ZrO₂ checkpoint and held-out
archive reproduced all 240 size predictions within 0.000017 nm.

## ZrO₂ CNN robustness

The frozen checkpoint was evaluated on the same 240 held-out synthetic patterns
at every setting. Checkpoint and test-archive hashes are checked before inference.
The baseline must reproduce archived predictions within 0.00005 nm. For each
noisy variant, a common seeded Gaussian draw is applied in natural-log intensity
space with the correction that preserves expected intensity. For coarser sampling,
every second or fifth 2θ channel is retained, then linearly interpolated back to
the required 0.01° grid. This reconstruction is part of the synthetic stress
test. The experimental upload gate is unchanged.

| Condition | Accepted | MAE (nm) | RMSE (nm) | Bias (nm) |
|---|---:|---:|---:|---:|
| Baseline, 0.01° | 240/240 | 1.514 | 2.310 | +0.450 |
| Added log-intensity noise σ = 0.05 | 240/240 | 1.588 | 2.384 | +0.493 |
| Added log-intensity noise σ = 0.15 | 240/240 | 3.975 | 5.107 | +1.148 |
| 0.02° coarsening and interpolation | 240/240 | 1.319 | 2.036 | −0.808 |
| 0.05° coarsening and interpolation | 240/240 | 5.844 | 7.436 | −5.809 |

All settings had zero input rejections and zero failed predictions. Acceptance
here means finite positive numerical output on numerically valid inputs. The
coarsest grid substantially increased error and shifted estimates downward.
The small improvement at 0.02° describes this split and this resampling recipe.
The available CNN remains size-only with a fixed simulated instrument. The
physics robustness study separately covers strain, instrument width and overlap.

With the generated checkpoint and held-out archive described in the README,
run `python -m validation.zro2_robustness`. The JSON records seed 1534, hashes,
and aggregate metrics. The CSV contains all 1,200 paired attempts. The figure
and trial download appear in the ZrO₂ Validation view.
