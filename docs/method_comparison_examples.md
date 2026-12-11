# Test the three XRD physics methods

Open **Analyze My XRD**. Start with the Lorentzian teaching example to compare Scherrer and Williamson–Hall on the same peaks. Then load measured BM16 ceria to compare Scherrer and GSAS-II Rietveld on the same experimental pattern. These are two separate comparisons with different broadening models and known conditions.

| Example | What you can check | Expected result with the example settings |
|---|---|---|
| **Synthetic Lorentzian six peaks · 80 nm** | Effect of microstrain on a size-only calculation. The simulator sets 80 nm and 0.0400% microstrain. | Apparent Scherrer median **≈56.48 nm**. Williamson–Hall **≈80.00 nm** and **≈0.0400%** microstrain from six peaks. |
| **Measured ceria · ESRF BM16 · Physics + GSAS-II** | Compare a four-peak Scherrer estimate and a full-pattern Rietveld estimate after calibration with matched annealed ceria. Both use the size-only protocol. | Scherrer **30.25 nm**, recorded GSAS-II **24.63 nm**, and **5.62 nm** difference. |
| **Measured ceria · Brookhaven** · research tools | Load the original sample and its matched reference to see how instrument broadening is corrected. | Apparent Scherrer **30.04 nm** from three accepted pairs. Williamson–Hall is withheld for the mixed peak shape. |
| **Synthetic Gaussian single peak · 40 nm** | Basic Scherrer workflow, with a declared simulated instrument width. | Scherrer **40.05 nm**, **Preliminary estimate**. |
| **Synthetic Gaussian six peaks · 80 nm** | Scherrer with Gaussian instrument correction. | Scherrer median **80.00 nm**. The additive-Lorentzian Williamson–Hall fit is withheld. |
| **Measured ceria · Compare two Cu instruments** | Compare the same powder measured on two lab instruments, each with its own annealed standard. | Paired-Voigt apparent Scherrer **27.21 nm** (Le Mans) and **27.81 nm** (Birmingham). Microstrain was unresolved. |
| **NIST SRM 1979 ZnO** · manual upload | Verify the analyzer can fit a real peak and withhold size when numerical instrument broadening and size dominance are unestablished. | Lorentzian FWHM **0.05603° 2θ** for ZnO (002). Size withheld. |

## What each method needs

| Method | Minimum supported input | What stops a result |
|---|---|---|
| **Scherrer** | A verified wavelength and supported powder-scan geometry. One isolated, resolved reflection with a justified peak shape and shape factor. The local fitter needs at least 12 points in its window and five median sampling steps per FWHM. | If isolation or fit quality is insufficient, the app withholds size. If instrument width is unknown, any Scherrer size is an uncorrected apparent estimate. The detailed workflow also requires confirmation that size dominates the broadening. |
| **Williamson–Hall** | At least three usable, separated reflections from the same identified phase with a broad angular distribution. Use an applicable instrument correction and additive Lorentzian sample widths. | Too few peaks, an unsupported peak shape, lack of correction, or a weak size intercept can prevent a reportable result. A correction based on an assumed instrument width gives a preliminary result. |
| **GSAS-II Rietveld** | A full scan with enough resolved information to constrain the phase and profile, verified crystal structures, a matching instrument-profile calibration, and a tested fitting setup for that pattern. | One local peak width cannot constrain a full-pattern model. In the app, the verified refinement setup applies to the original BM16 ceria scan. |

These are coherent-domain sizes. The app reports the observed FWHM when a fit supports a width and the conditions for a size are missing. When two estimates are available on the same scan, inspect their calibration and broadening assumptions before interpreting the difference. [Ceria round-robin study](https://journals.iucr.org/j/issues/2004/06/00/ks0213/index.html)

## 1. Compare Scherrer and Williamson–Hall

1. From **Data source**, choose **Synthetic Lorentzian six peaks · 80 nm** and select **Analyze**. The example sets the wavelength to **1.5406 Å**, six isolated reflections, **K = 0.90**, and a simulated Lorentzian instrument FWHM of **0.07°**.
2. Check **I reviewed the synthetic example settings** and select **Continue to analysis**. Choose **Analyze** to use all six preselected reflections.
3. Read both estimates. Scherrer attributes the remaining breadth to size, so it returns a smaller apparent size on this pattern. Williamson–Hall uses the angular dependence of the Lorentzian breadths to estimate size and strain. Expand the regression diagnostics to see the slope and residuals.

For a size-only control, choose **Synthetic Gaussian single peak · 40 nm** in **Data source**, select **Analyze**, then **Confirm and analyze sample**. The six-peak Gaussian example demonstrates that Gaussian broadening requires a different correction and that six peaks alone do not make the additive-Lorentzian Williamson–Hall fit applicable. All three teaching patterns are analytical simulations. Their selected conditions are available beside each download. [Lorentzian CSV](../examples/multi_peak_lorentzian_synthetic.csv) · [Gaussian six-peak CSV](../examples/multi_peak_gaussian_synthetic.csv) · [Gaussian single-peak CSV](../examples/synthetic_40nm_gaussian.csv) · [Synthetic validation record](../validation/results/multi_peak_workflows.json)

## 2. Compare Scherrer and GSAS-II Rietveld

1. Choose **Measured ceria · ESRF BM16 · Physics + GSAS-II** from **Data source**, or upload the original `massonbr.xy` with the angle unit set to degrees. Select **Analyze**. Keep the original file bytes so the app can match the sample to its recorded calibration and refinement.
2. Review **0.39982 Å**, the analyzer capillary geometry, cubic CeO₂, and the fixed-zero-microstrain assumption. Confirm the conditions and run the comparison. The guided built-in example opens the comparison directly. An original file upload asks you to verify the conditions before you select **Compare Physics and GSAS-II**.
3. Read each method’s result and calibration evidence. The standard app uses the saved GSAS-II result for the checked original pattern. A live fit needs a configured GSAS-II Python environment. The difference between the two estimates quantifies method disagreement. Accuracy requires an independent reference with the same size definition.

The local Scherrer correction uses a mixed Voigt profile. The simplified additive-Lorentzian Williamson–Hall result is unavailable for this matched-reference comparison. [Original measured scan](https://mysite.du.edu/~balzar/massonbr.xy) · [Annealed reference](https://mysite.du.edu/~balzar/massonsh.xy) · [BM16 method and reproduction](ceria_bm16_refinement.md)

## 3. Try another measured pattern

- For Brookhaven X3B1, expand **Guide and research tools** and turn on **Show research tools**. In **Analyze My XRD**, choose **Measured ceria · Brookhaven** and select **Analyze** to load both scans. Review the published **0.6998 Å** flat-plate conditions, check the review box, and choose **Continue to analysis** → **Analyze paired scans**. Open **Peak fits and calibration details** to see the included reflections and why other pairs were excluded. [Original files and measurement details](../examples/ceria_x3b1/README.md)
- Choose **Measured ceria · Compare two Cu instruments**, review the instrument and reference-scan conditions, and select **Confirm and compare**. Open **Fit and calibration details** for the recorded, doublet-aware reflection fits and residuals. Each instrument has its own angular sampling and calibration. [Original lab data](https://mysite.du.edu/~balzar/s-s_rr.htm) · [Cu comparison record](../examples/ceria_cu/refinement.json)
- For NIST ZnO, use **Upload your own pattern** and upload the measured CSV in degrees. Verify **0.414190 Å** and **Powder capillary scan (analyzer detector)**, choose **Lorentzian**, and leave instrument broadening **Unknown**. Tick the peak shape and instrument review box, leave size dominance unchecked, then continue. Choose **Single reflection (detailed)**, select the peak near **9.12°**, and enter **8.85–9.40° 2θ** as the exact fit bounds. Confirm peak isolation and select **Analyze**. The nominal **15 nm** specimen label and certified Fourier column lengths describe different quantities from an FWHM-based Scherrer size. [Measured CSV](../examples/nist_srm1979_5866_experimental.csv) · [Measurement conditions](../examples/nist_srm1979_5866_experimental.json) · [NIST certification](https://doi.org/10.6028/jres.125.020)
