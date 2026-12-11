# Real experimental XRD analysis — NIST SRM1979

This is a public measured ZnO reference example, **not the user's unprovided Cu
measurement**. The existing physics engine and original LPA-NN gate are retained.
No trained weights or physics equations were changed.

## Acquired data and measurement record

Mendenhall, M. H.; Cline, J. P.; Black, D. R. (2020), *Diffraction data for
SRM 1979*, NIST, [DOI 10.18434/M32269](https://doi.org/10.18434/M32269).
Downloaded November 17, 2026 UTC (November 16 local time). The ZIP is 9,538,231
bytes and its SHA-256 matches NIST metadata:
`1642638f56c36d7fd77929762638b794f3d3684e9bdc69301fc09496881d9544`.
The metadata snapshot is `docs/nist_srm1979_source_metadata.json`.

The first non-resource-fork member, `5866_15_nm_022.cif`, was selected before
fitting: run 5866, bottle 22, ZnO nominal 15 nm component. Original ZIP and CIF
are retained under `data/nist_srm1979/` (Git-ignored; acquisition command below).
The upload-ready export is `examples/nist_srm1979_5866_experimental.csv`, with
provenance and hashes in its JSON sidecar. The NIST source is acknowledged;
[NIST data terms](https://www.nist.gov/open/license) apply. The export is a
modified representation, dated in the header: two columns selected, no intensity
or coordinate values altered, no interpolation or background subtraction.
NIST provides its data as-is; this analysis is not a NIST certification.

| Condition | Evidence used |
|---|---|
| Material | Released CIF: ZnO, space group 186; nominal component name is not a true Scherrer size |
| Instrument and geometry | APS 11-BM capillary powder scan with analyzer detector; certification paper §4.3 and CIF instrument references |
| Specimen | Paper §4.3: 0.8 mm Kapton capillary, spun during collection |
| Temperature | Released CIF: 295 K |
| Wavelength | **0.414190 Å = 0.041419 nm**, refined value in this released CIF |
| Angular data | 45,504 measured values on released corrected axis, 1.9990–47.4879° 2θ |
| Sampling | Approximately .001°; rounding/axis correction makes actual spacing nonuniform; actual coordinates retained |
| Source intensity | `data_data_pd_proc_str_wppm_11bmb_5866_corrected_angles_meas`, measured intensity; identical to original measured-block intensities |
| Excluded data | Topas calculated sample pattern; it is neither measured intensity nor an instrumental profile |
| Instrument width | No numerical local pure-profile width/IPF usable by this application is supplied in this archive |

The [certification paper](https://doi.org/10.6028/jres.125.020), §4.3, gives
the earlier wavelength 0.414217 Å and a 0–40° collection range. The data release
explicitly says instrument parameters/fits were recomputed. This analysis uses
the **released CIF wavelength and released axis**, not a combination of versions.
The CIF block ID timestamps are release/export identifiers, not asserted
acquisition dates. These are published measurement records; a complete original
instrument log and numerical IPF have not been obtained.

## Physics result

Selected reflection: ZnO 002, assigned using the released c-axis length
5.20875 Å and Bragg's law. It is resolved from the neighboring strong reflections
near 8.44° and 9.59°. Local window: **8.85–9.40° 2θ**. The two existing pure
profiles were fitted separately with their joint linear background, using the
existing unweighted fitter. Released least-squares weights are retained in the
original CIF but are not used by this simplified fitter.

| Pure-profile approximation | Center (°) | Observed FWHM (° 2θ) | R² | Residual RMSE / amplitude | Conditional apparent Scherrer D (nm) |
|---|---:|---:|---:|---:|---:|
| Gaussian | 9.120267 | 0.064692 | 0.992256 | 0.023846 | 33.1201 |
| Lorentzian | 9.120318 | 0.056032 | 0.996289 | 0.014644 | 38.2387 |

**Primary result: no justified instrument-corrected, size/strain-separated size.**
Reliability category: **Insufficient information**. Both fits pass the existing
numerical diagnostics, but this does not prove a pure profile or size dominance.
The conservative workflow therefore leaves size dominance unchecked and reports
the measured peak width while withholding a size.

The last column is only a conditional calculation with K=.9 and **all observed
width attributed to finite coherent-domain size**, with no instrument correction
and no strain/defect separation. It is classified **Preliminary estimate**;
it is not a validated material size or grain size. For the prespecified windows
8.90–9.34°, 8.85–9.40° and 8.80–9.44°, the six pure-profile calculations span
**33.0766–38.8604 nm**. This is model/window sensitivity, **not a confidence
interval**. Systematic residuals remain; see the saved fit/residual figure.

NIST reports anisotropic broadening, stacking faults and microstrain in this
material. Its certification uses Fourier mean column lengths with instrumental
deconvolution, not this FWHM Scherrer convention. Neither the nominal “15 nm”
label nor certified mean column lengths are interchangeable ground truth for
the table above. No MAE, RMSE or “accuracy” is calculated against them.
A defensible corrected size would require the matched numerical IPF/calibration
and a suitable mixed-profile/full-pattern or Fourier treatment that separates
instrumental and defect/strain effects. The current simple pure-profile module
cannot reproduce the certification analysis.

## Reproduce and use in Streamlit

```sh
curl -L --fail 'https://data.nist.gov/od/ds/mds2-2269/srm_1979_cifs_20201110a.zip' -o /tmp/srm1979.zip
MPLCONFIGDIR="$PWD/.mplconfig" .venv/bin/python -m validation.nist_experimental --archive /tmp/srm1979.zip
```

1. In **Analyze My XRD**, choose **Upload your own pattern**, upload the
   experimental CSV, and select **Analyze**. Confirm the scan conditions in the next step.
2. Enter the material description, wavelength **0.414190 angstrom**, and
   **Powder capillary scan (analyzer detector)**. Explicitly verify the units.
   Select Lorentzian, leave instrument information Unknown and size dominance
   unchecked. Continue to analysis.
3. Choose the reflection near 9.12°, open Advanced: exact fit window, enable exact
   bounds and enter 8.85–9.40°, confirm isolation
   after inspecting the plot, and Analyze. Read the width/residuals and the
   explicit explanation that a justified size is unavailable. Do not mark the
   instrument calibrated or size dominance established merely to obtain a number.

The geometry option was added because 11-BM analyzer scanning is not a 2D-ring
integration or an assumed flat-specimen θ–2θ measurement. Unknown remains the
upload default. The method label now says “Peak fit; size withheld” when no
Scherrer result exists. Numeric window bounds in an advanced expander allow
precise selection of a narrow real reflection on a wide full scan; invalid
intervals give an actionable explanation and disable Analyze. Four tabs and
scientific gates are preserved.

## Measured verification

Baseline: **63 passed in 57.67 s**, run before changes. Final complete suite:
**67 passed in 60.62 s** (after correcting the insufficient-size explanation),
no failures/skips and no existing tests removed or
weakened. Additional tests check
the pinned real-data export, rejection of calculated/truncated CIF blocks,
conditional versus withheld size, ML rejection, and the real CSV through the
Streamlit workflow with explicit conditions. The automated file picker boundary
is substituted; the browser check uses the actual picker.

Warm parser + metadata check + Lorentzian fit, five measured runs:
**0.070870, 0.127774, 0.071450, 0.088495, 0.071146 s**; median **0.071450 s**.
Environment: macOS 27.0.1 arm64, Python 3.12.4, NumPy 2.5.5. This timing excludes
browser rendering, initial loading/peak detection and network, and must not be
reported as end-to-end browser performance. Earlier synthetic browser timings
and full UI acceptance remain separately documented in `ui_acceptance.md`.
No human usability study was performed; that criterion remains **pending**.

Machine-readable report: `validation/results/nist_experimental.json`.
Fit/residual figure: `validation/results/nist_experimental_fit.png`.

The real browser file picker successfully uploaded the CSV, retained unknown
geometry/unverified approximate Cu wavelength until explicitly edited, accepted
the sourced capillary geometry and exact window, and displayed **Insufficient
information**, FWHM .05603° and R² .99629 with size withheld. The processing
status was observed; this run was not instrumented to establish a one-second
browser response bound. The ML diagnostics rejected the point count, grid,
wavelength, declared ZnO phase and APS11-BM instrument; the ML button was disabled.
An incorrect generic explanation initially blamed missing isolation even though
isolation had been confirmed; it was corrected to the actual unresolved
size/strain/instrument contributions, and covered by a regression assertion.

Result layouts checked at **1280×800** (document 1280/1280 client/scroll width;
main 1269/1269) and **390×844** (document 390/390; main 379/379): no horizontal
page overflow. The mobile method, category and important limitations fit together
after one downward scroll from the top. Screenshots, opened and visually checked:
`validation/results/nist_desktop_result.jpg` (1280×800) and
`validation/results/nist_mobile_result.jpg` (390×844). These result-view checks
do not claim a new five-user usability study or a new five-run browser benchmark.

## ML evidence and remaining dependency

The public upstream repository and Dataverse were rechecked during this work.
HEAD remains `87f54292b29ae8b2ff40b00b6b9fb549d36ea23f`; deposit V1 still contains
only Readme plus four generic Size/Size_strain train/test archives. There is no
new paired Spinel held-out archive or general trained checkpoint.
Evidence: `validation/results/ml_public_assets_recheck.json`.

**Compatible labeled Spinel samples: 0; MAE and RMSE: unavailable, not zero.**
The ZnO 11-BM data cannot validate the MgAl2O4/MgO/Al2O3 ESRF BM01 checkpoint:
phase system, wavelength, channel grid and instrumental response differ.

The priority request to the original model authors is a checkpoint-linked bundle:

- Exact two-output HDF5 identity plus matching normalization, output order, units
  and size/strain conventions; or a documented replacement checkpoint.
- Independent held-out intensities with true labels, sample IDs, phase labels,
  split/seed and non-overlap evidence for that exact model. The 126 experimental
  rows without labels and figure-derived Rietveld values do not fulfill this.
- Exact training angular coordinates/endpoints, wavelength, intensity/background
  and noise generation/preprocessing, physical parameter domains and generator
  code/configuration.
- Numerical matched instrument profile (U,V,W,X,Y,Z or full configuration),
  calibration standard corrections, detector/integration and capillary geometry,
  and scope of experimental validation; clarify released two versus paper five
  outputs.

No message to the authors has been sent. Until this bundle is available,
general experimental ML remains blocked. A new public real-data example closes
the physics workflow data gap; it does not close the original ML validation gap.
