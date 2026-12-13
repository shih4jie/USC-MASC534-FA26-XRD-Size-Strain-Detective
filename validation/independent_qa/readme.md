# Calcite QA with six simulated XRD patterns

Van Phong Dong contributed these patterns and the measured calcite walkthrough in
[PR #1](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/1).
The [reviewed report](../../docs/Testing_QA_Report_XRD_Size_Strain_Detective_VPDong.pdf)
and [rerun table](EXPECTED_app_results.csv) distinguish observations from the live
app from the offline stress test below. Only the six simulated patterns have
known coherent-domain sizes. The measured EICP scan has no independent size
reference, and its raw data are outside this set.

## What can go wrong with a good fit?

A single Gaussian can fit a blend of two X-ray wavelengths closely. In case C
the fit to calcite (104) has R² = 0.9915. The fitted width is 0.13844°,
compared with 0.1017° for the instrument-broadened Kα₁ component alone.
Treating the blend as one isolated line gives 65.84 nm for a 100 nm input.
With peak isolation left unconfirmed, the analysis withholds the size.

![Case C Gaussian fit to the blended peak and signed size errors for cases A through F](fig_known_answer.png)

## Offline results

Each row is the median Scherrer estimate over the accepted peaks. The two size
columns use the same detected candidates. **Unknown** uses the observed width.
**Declared** uses a constant Gaussian instrument FWHM of 0.06° on the 2θ axis.
The signed error is 100 × (declared estimate − input) / input, calculated
before rounding. A negative value means the estimate is too small.

| Case | Input (nm) | Cu spectrum | Step (°) | Unknown (nm) | Declared (nm) | Signed error | Accepted / detected |
|---|---:|---|---:|---:|---:|---:|---:|
| A | 20 | Kα₁ + Kα₂ | 0.01 | 19.24 | 19.43 | −2.85% | 4 / 7 |
| B | 50 | Kα₁ + Kα₂ | 0.01 | 40.34 | 42.15 | −15.70% | 3 / 7 |
| C | 100 | Kα₁ + Kα₂ | 0.01 | 59.34 | 65.84 | −34.16% | 1 / 7 |
| D | 50 | Kα₁ | 0.01 | 47.40 | 50.34 | +0.69% | 3 / 7 |
| E | 50 | Kα₁ + Kα₂ | 0.02 | 40.40 | 42.20 | −15.60% | 4 / 6 |
| F | 100 | Kα₁ | 0.01 | 82.25 | 101.38 | +1.38% | 3 / 7 |

The two single-line cases use the same Gaussian model as the estimator. Their
errors describe internal consistency under these assumptions. They cannot
establish the accuracy of experimental measurements.

### Why case E changed

The [original results](https://github.com/phongdongusc/USC-MASC534-FA26-XRD-Size-Strain-Detective/blob/305cb537e14ed7db71668db27c2ca203e62a1389/validation/independent_qa/EXPECTED_app_results.csv)
reported 39.3 nm and 41.0 nm for case E, with five of seven peaks accepted
and a declared-width error of −18%. The original report describes a selection
between 23° and 49°. The rerun uses every candidate detected across the scan.
It finds six candidates in E and accepts four. The original seven peak windows
are unavailable for an exact replay.

## Reproduce from the repository root

After installing the [test dependencies](../../requirements-dev.txt), run

```sh
python -m validation.independent_qa.reproduce --figure calcite-qa.png > calcite-qa.csv
python -m pytest -q tests/test_calcite_qa.py
```

The [script](reproduce.py) uses a prominence fraction of 0.10, minimum separation
of 0.20°, automatic fit windows and all detected peaks. The interactive app
can start with a smaller selection. The script checks that leaving peak
isolation unconfirmed withholds all sizes. It then deliberately marks the
synthetic peaks as isolated and size dominated to expose the effect of an
unresolved doublet. **On real scans, leave isolation unconfirmed if you
cannot rule out a doublet.** Verify the source spectrum and use a suitable
doublet model or a verified single-line scan before reporting a size.

## Input conventions

[Simulation parameters](TRUTH_calcite_synthetic_set.csv) identify each XY file.
The contributor used 17 calcite reflections based on a measured scan, Gaussian
Scherrer widths with K = 0.9, λ₁ = 1.540598 Å, and 0.06° instrumental broadening
added in quadrature. For A, B, C and E, λ₂ = 1.544426 Å contributes half the Kα₁
intensity. The scans cover 15–80° in 2θ with a sloping background and Poisson
noise (seed 534). The table's `observed_fwhm_104_deg` is the broadened width
of a single component before combining the two wavelengths.
