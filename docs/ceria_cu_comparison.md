# Measured ceria across two laboratory Cu instruments

The two laboratories measured the same broadened ceria material (S1) and a
separate annealed ceria reference (S2) for the IUCr powder diffraction round
robin. S2 provides a narrow-line reference for estimating each instrument’s
broadening. Agreement on S1 compares the methods under these measurement
conditions. Absolute size accuracy requires an independent compatible size
reference. [Round-robin data and setup](https://mysite.du.edu/~balzar/s-s_rr.htm) ·
[Balzar et al., sections 2.1–2.2 and Table 1](https://mysite.du.edu/~balzar/SSRR.pdf)

## Recorded inputs

| Instrument | Published configuration | Broadened S1 files | Annealed S2 files |
|---|---|---|---|
| Le Mans | Flat-plate Bragg–Brentano, graphite diffracted-beam monochromator, Cu Kα₂/Kα₁ intensity ratio 0.48 | `lebailbr.xy` | `lebailsh.xy` |
| Birmingham | Flat-plate Bragg–Brentano, incident-beam Ge(111) monochromator, residual Cu Kα₂/Kα₁ intensity ratio 0.016 | `langfbr1.xy`, `langfbr2.xy`, `langfbr3.xy` | `langfsh1.xy`, `langfsh2.xy`, `langfsh3.xy` |

The archive lists 1.5406 Å for Cu Kα₁ and 1.5444 Å for Cu Kα₂. Both Le Mans
files span 20–150° 2θ at 0.01° steps. The Birmingham files cover three ranges
separated at 64.5° and 102.5°. The archived broadened scan steps are 0.02°,
0.04°, and 0.05°. The annealed scan steps are 0.01°, 0.02°, and 0.02°, also
listed in the paper’s Table 1. The third Birmingham broadened file repeats its
text header at 138.1° and then resumes at 138.15°. These `.xy` files contain
angle and intensity. [Source files and wavelength metadata](https://mysite.du.edu/~balzar/s-s_rr.htm)

## Paired line-profile method

The fit uses the native 2θ coordinates for each scan. At each usable reflection,
fit a Cu Kα doublet with the published line ratio, a shared Voigt width within
each pair of spectral lines and a local linear background. Fit the broadened
and annealed peaks separately. The fitting weights use the observed intensities
as a counting-statistics approximation. Subtract the reference Gaussian variance
and the reference Lorentzian half width from their respective sample values.
A nonpositive corrected Lorentzian width, incomplete or undersampled window,
or inadequate local fit excludes the reflection.

Use the median angle-scaled components to obtain an effective corrected Voigt
FWHM and a Scherrer size with shape factor $K = 0.90$. The result is an apparent
coherent-domain size and can include residual strain broadening. Angular trends
in corrected Gaussian variance are checked across multiple fit-window sizes
before reporting resolved strain. The reflection-resampling interval quantifies
across-peak scatter under this procedure. It omits systematic uncertainties in
the instrument reference, line shape, and shape factor.

## Comparison results

| Result | Le Mans | Birmingham |
|---|---:|---:|
| Apparent Scherrer size | 27.21 nm | 27.81 nm |
| Across-peak 95% resampling interval | 26.56–28.09 nm | 27.17–28.16 nm |
| Matched reflections used | 16 | 16 |
| Sample Rwp across fitted windows | 3.46% | 1.63% |
| Annealed reference Rwp across fitted windows | 7.35% | 4.55% |
| Strain trend | Unresolved | Unresolved |

The size difference is 0.60 nm. Varying the nominal half-window between
0.90° and 1.30° 2θ changed the estimates by at most 0.34 nm relative to the
1.10° run. The local Rwp values describe how closely the Voigt models reproduce
the measured profiles over their fit windows. The unresolved strain trend leaves
zero and nonzero microstrain possible. The apparent Scherrer sizes use an
FWHM-based convention. Balzar et al. report separately defined column lengths
and spherical size estimates. [Definitions and original analyses](https://mysite.du.edu/~balzar/SSRR.pdf)

The app labels these results **Recorded refinement** and includes fit residuals
under **Fit and calibration details**. The calibration stays paired with its
original instrument. [Recorded results](../examples/ceria_cu/refinement.json) ·
[Peak diagnostics](../examples/ceria_cu/peak_diagnostics.csv) ·
[Measured and fitted profiles](../examples/ceria_cu/fit_profiles.csv)

## Reproduce the fits

With the original `.xy` files downloaded from the organizer’s page, regenerate
the results and diagnostic tables using the project's standard Python environment.

```sh
python -m validation.refine_ceria_cu --sources PATH_TO_XY_FILES --out PATH_TO_OUTPUT
```

This analysis uses local Voigt fits and an FWHM-based Scherrer calculation. The
[BM16 example](ceria_bm16_refinement.md) separately compares a Scherrer estimate
with a recorded GSAS-II full-pattern refinement on a synchrotron scan.
