# Synthetic FCC aluminum

Yijia Wang generated these face-centered cubic (FCC) aluminum patterns to test
two questions. How sensitive is a Scherrer size to instrument width? When
microstrain also broadens the peaks, can the fit recover both quantities?

[Download the 11 CSV scans and manifest](patterns.zip) ·
[All 15 analysis results](results.csv) ·
[Simulation and fitting code](reproduce.py) ·
[Original submission](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/3)

![Scherrer errors for three assumed instrument widths, size estimates by method and relative microstrain errors for nine strained cases](comparison.png)

## Try a scan in the [app](https://xrd-size-strain-detective.streamlit.app/)

1. Extract the ZIP. Under **Data source**, choose **Upload your own pattern** and
   upload one scan. The file `manifest.csv` lists the simulated inputs. Keep
   **degrees** for 2θ and click **Analyze**.
2. Set **Wavelength** to **1.5406** and the unit to **angstrom**. Confirm the
   wavelength and angle units. Choose **Powder θ–2θ scan**, **Lorentzian** and
   **Declared simplified constant width**. Set the instrument FWHM to **0.050°**.
   Keep K = 0.9. Confirm the profile and instrument settings.
3. Choose the appropriate case below before clicking **Continue to analysis**.
   The scans use 10% prominence, minimum separation 0.20° and no smoothing.
   Check peak isolation on the plot before the final **Analyze**.

### A. Instrument width and a single reflection

Use `al_fcc_100nm_true_inst_0p050deg.csv`. This simulation has zero strain.
Check **Assume size is the main cause of sample peak broadening**. Continue
and keep only the strongest peak, (111), near 38.47°. Under **Advanced: peak
detection, selection and fit windows**, select **Override automatic fit-window
half width** and enter **1.2°**. Confirm isolation and analyze. The result is
**99.84 nm**. Use **Back to conditions** to change the assumed width and repeat
with the same peak and fit window.

The simulation always includes 0.050° of instrumental FWHM. Each row uses
one unchanged file for all three assumptions. Parentheses give signed errors.

| Input size | Assume 0.040° | Assume 0.050° | Assume 0.060° |
|---|---:|---:|---:|
| 40 nm | 38.20 nm (−4.49%) | 40.02 nm (+0.05%) | 42.02 nm (+5.05%) |
| 100 nm | 89.25 nm (−10.75%) | 99.84 nm (−0.16%) | 113.28 nm (+13.28%) |

Subtracting too much instrumental width leaves a narrower sample peak and
raises the size estimate. The same 0.010° offset matters more at 100 nm
because the size contribution to the width is smaller.

### B and C. Five reflections with microstrain

Use `al_fcc_D100nm_eps0p3pct_inst0p050deg.csv` and the correct 0.050° width.
Leave the size-dominance assumption unchecked. Continue with automatic fit
windows (clear the override), then choose **Select all candidates** under
**Review and choose peaks**. Confirm isolation and the same-phase isotropic
Lorentzian assumption for these five simulated reflections. Click **Analyze**.
At 100 nm and 0.3% input strain, Scherrer gives **17.67 nm**. Williamson–Hall
gives **91.15 nm** and **0.2914%** microstrain (0.002914 as a fraction).

| Input size (nm) | Input strain | Scherrer median (nm) | W–H size (nm) | W–H strain |
|---:|---:|---:|---:|---:|
| 40 | 0.1% | 24.61 | 39.43 | 0.0970% |
| 40 | 0.2% | 17.80 | 39.00 | 0.1942% |
| 40 | 0.3% | 13.96 | 37.12 | 0.2820% |
| 70 | 0.1% | 33.64 | 69.88 | 0.0996% |
| 70 | 0.2% | 22.09 | 66.41 | 0.1931% |
| 70 | 0.3% | 16.44 | 65.50 | 0.2906% |
| 100 | 0.1% | 39.37 | 99.37 | 0.0995% |
| 100 | 0.2% | 24.46 | 95.58 | 0.1958% |
| 100 | 0.3% | 17.67 | 91.15 | 0.2914% |

The Scherrer median assigns all residual width to size. The Williamson–Hall
fit uses the change in width with angle to estimate size and strain together.
Across these nine cases the signed size errors were −82.33% to −38.49% for
Scherrer and −8.85% to −0.17% for Williamson–Hall. Relative strain errors
were −6.00% to −0.44%. The generator uses the same isotropic Lorentzian
assumptions as the analysis. These checks establish consistency under those
assumptions. Accuracy on measured aluminum requires an independent reference
and an instrument profile appropriate to the scan.

## Reproduce from the repository root

Install the [test requirements](../../requirements-dev.txt) and run

```sh
python -m validation.fcc_aluminum.reproduce --out tmp/fcc_al
python -m pytest -q tests/test_fcc_aluminum.py
```

The first command writes `patterns.zip`, `results.csv` and `comparison.png`.
The script passes each two-column CSV through the app's parser, peak detector
and fitter. The [tests](../../tests/test_fcc_aluminum.py) check the packaged
files and compare fitted values to the submitted tables. The six single-peak
fits use the (111) window described above. The nine multi-peak fits use all
five reflections. Blank W–H fields indicate that a single reflection cannot
constrain a slope and intercept.

**Simulation settings.** Cu Kα₁ at 1.5406 Å, cubic lattice parameter 4.0495 Å,
K = 0.9, and 30–90° in 0.01° steps on the 2θ axis. The (111), (200), (220),
(311) and (222) peaks have illustrative relative heights of 1000, 550, 350,
250 and 150. The simulation uses Bragg positions and adds the Lorentzian
widths Kλ/(D cos θ), 4ε tan θ and the instrument FWHM in consistent angular
units. Each scan has a sloping background and Gaussian noise (σ = 1.5).
The two unstrained scans share a random stream seeded with 534, in order
40 then 100 nm. Each strained scan uses a separate seed defined in
[the generator](reproduce.py).

**Precision.** Signed error is 100 × (estimate − input) / input, computed
before rounding. All sizes and microstrains match the displayed values in
PR #3. The contributor calculated some percentages from rounded sizes.
For example, the 40 nm scan at 0.040° gives 38.204568 nm, or −4.49%.
Using the displayed 38.20 nm gives −4.50%.

**Provenance.** Adapted from Yijia Wang’s
[simulation and plotting code](https://github.com/yijiaw-maker/USC-MASC534-FA26-XRD-Size-Strain-Detective/commit/38d0031afd719776b8d5b74c20bc3297e32c24be)
and [analysis summary](https://github.com/yijiaw-maker/USC-MASC534-FA26-XRD-Size-Strain-Detective/commit/143c55c1f7973ee75f6efbf2d8e2b708a64c0c8d).
The local workflow replaces Colab downloads and manual result entry with
a reproducible export from the fitted patterns.
