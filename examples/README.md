# Sample input provenance

`synthetic_40nm_gaussian.csv` is a generated teaching input, not a measured
pattern. Its JSON sidecar declares wavelength, profile, instrument width, size,
noise and seed. Regenerate with `python -m examples.generate`.

Suggested inputs: degrees; wavelength .15406 nm; supported powder geometry;
Gaussian; fit window about 38.8–41.2°; declared simplified constant instrument
FWHM .1°; K .9; confirm isolated/no doublet and size dominance. The estimate
remains preliminary when the instrument width is an assumed constant.

The upload form leaves material blank and geometry unknown. For this synthetic
fixture, deliberately enter its teaching assumptions and its exact sidecar
wavelength (1.5406 angstrom); do not treat these as metadata for a different
experimental scan. With geometry unknown, size analysis is blocked. Run
`python -m validation.example_workflows` for the reproducible complete analysis;
see `docs/example_workflow_status.md` for the measured recovery and UI test.

## Real experimental reference

`nist_srm1979_5866_experimental.csv` is real measured ZnO intensity from NIST
[DOI 10.18434/M32269](https://doi.org/10.18434/M32269), not a simulation. Its JSON
sidecar records acquisition sources, actual refined wavelength **0.414190 Å**,
capillary/analyzer geometry, hashes, export changes and scientific limitations.
It is a public synchrotron reference, not the user's unspecified Cu measurement.
The measured CIF block was exported with the released corrected axis; the
calculated Topas pattern was excluded. No interpolation or normalization.

Use the existing uploader and explicitly enter conditions from the sidecar.
See [the complete analysis and reproduction guide](../docs/real_experimental_analysis.md).
Instrumental calibration/size dominance are not established by this file, so
the primary result is peak width with size withheld; optional Scherrer numbers
are conditional, apparent estimates. No ML prediction is supported for it.

Real Spinel data are only in the separately obtained, Git-ignored original
reference clone. No experimental data are redistributed here because the
repository's asset licensing is unspecified. They can be plotted in Validation
using the original notebook plotting grid, which has not been certified as
upload-compatibility metadata. No independent size reference is bundled.
