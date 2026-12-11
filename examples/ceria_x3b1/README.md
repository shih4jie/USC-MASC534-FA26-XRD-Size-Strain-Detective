# NSLS X3B1 ceria measurement and reference

The IUCr size–strain round robin measured cubic CeO₂ sample S1 and an annealed
CeO₂ reference S2 at NSLS X3B1. The recorded wavelength was **0.6998 Å**. The
flat-plate parallel-beam setup used a double Si (111) monochromator and a flat
Ge (111) analyzer. [Organizer's data page](https://mysite.du.edu/~balzar/s-s_rr.htm) · [Published measurement conditions](https://doi.org/10.1107/S0021889804022551)

| Original file | Role | Native angle grid (°2θ) | SHA-256 |
|---|---|---|---|
| [`stephbr.xy`](https://mysite.du.edu/~balzar/stephbr.xy) | Broadened sample S1 | 7,723 points, 2.000–79.220°, 0.010° step | `e6ef89c8e52480ae709612396304af42e4896d8e9fcb3d4081a645be171dd41d` |
| [`stephsh.xy`](https://mysite.du.edu/~balzar/stephsh.xy) | Annealed reference S2 | 24,000 points, 12.000–59.998°, 0.002° step | `44c93fbbc069363bb863c1cd25f2077eb0f5a3754298bb8f896506258231b1c6` |

Turn on **Show research tools**, select **Measured ceria · Brookhaven** in
**Analyze My XRD**, and choose **Analyze** to load the original pair.
The app fetches the files from the organizer or reads verified
copies from `data/ceria_x3b1`. Set `XRD_X3B1_DATA_DIR` to use another cache
directory. **Original data and manual upload** also accepts the two unmodified
files. Both routes verify the file bytes before reading the native 2θ, intensity
and counting standard deviation. Corrections use complete peak windows inside
the shared 12.000–59.998° range.

The cubic CeO₂ phase structure uses the existing [COD 9009008 revision 291735
CIF](../ceria_bm16/9009008.cif).

## Comparison results

The app fits local symmetric Voigt profiles to both scans on their
native grids with inverse-variance counting weights. It subtracts the
reference Gaussian variance and Lorentzian half-width from the corresponding
sample terms. The median of the apparent Scherrer sizes at (422), (333)/(511)
and (440) is **30.04 nm** at **K = 1**. These three of 17 pairs passed residual,
sampling, separation and correction checks. Unresolved microstrain and any
remaining broadening of the annealed reference affect this preliminary size.
The linear Williamson–Hall implementation needs additive Lorentzian widths.
The corrected profiles here contain both Gaussian and Lorentzian terms.

The recorded GSAS-II run withheld size. Its reduced full-range model returned
Rwp **23.83%** for the reference and **14.52%** for the sample. The reference
low-angle residuals exceeded the stated counting errors. The unrestricted
calibration also failed to converge and produced nonphysical widths. See the
[solver review](../../validation/results/ceria_x3b1_gsas.json) for the fitted
range, profile assumptions, diagnostic values and sensitivity fits.

To reproduce the GSAS-II review, use a Python environment with the recorded
GSAS-II revision, powder-profile binary and dependencies in the JSON. From
the project root, run the module with both original files.

```sh
python -m validation.refine_ceria_x3b1 --sample stephbr.xy --reference stephsh.xy \
  --out x3b1_review.json
```
