# Measurement metadata and example workflow verification

User-provided measurement information: Cu source, approximately 1.54 angstrom.
Actual material, geometry and data file remain unspecified. No size prediction
for that unprovided measurement is claimed.

## Interface behavior

- Material/sample description is editable and initially blank. It is not treated
  as identified crystalline phases for the ML check.
- Upload wavelength is editable, initially 1.54 angstrom as provided by the user,
  and unverified until explicitly confirmed. Six decimal places accommodate the
  original Spinel wavelength in nm as well. The teaching example retains its
  separately documented wavelength; mode changes do not substitute it for an
  uploaded measurement.
- Upload geometry starts at `Unknown / not declared`. It is never inferred
  from Cu radiation, material or filename. Unknown/unsupported geometry blocks
  size analysis while leaving the supplied plot and applicability checks visible.
- A chosen geometry applies only to the analyzed example or measurement. The
  test's deliberate powder-geometry choice is not a claim about the user's scan.
- Declared material, wavelength and geometry are included in result metadata.
  Changing material invalidates the cached analysis result.

## Executed example workflow

Data: `examples/synthetic_40nm_gaussian.csv` and its JSON sidecar, a noisy
synthetic 40 nm isolated Gaussian peak. Its known wavelength is **1.5406
angstrom**, which is fixture metadata, not an inference from the user's
approximate Cu-source value. Explicit example assumptions: powder theta–2theta
geometry; K=.9; zero strain; Gaussian instrument FWHM=.1 degree; isolated peak;
noise sigma/peak amplitude=.005; seed 534.

`python -m validation.example_workflows` exercises actual text parsing,
metadata validation, peak fitting, profile-dependent instrument correction,
Scherrer analysis and the public ML gate. Results:

| Check | Result |
|---|---|
| Geometry left unknown | Analysis rejected with an actionable diagnostic |
| Explicit example geometry | Physics analysis completed |
| Recovered coherent-domain size | 40.0519904 nm (known input 40 nm) |
| Absolute relative error | 0.129976% |
| Fitted FWHM | 0.2335686821 degrees on 2theta |
| Fit R² | 0.9996173 |
| Evidence category | Preliminary estimate: instrumental width is assumed |
| Original Spinel ML | Withheld; wavelength/grid and validation requirements are not met |

The live Streamlit browser test uploaded the same CSV through the actual file
picker, confirmed unknown geometry blocks analysis, then deliberately selected
the teaching-example geometry and recovered **40.05 nm** on screen. Profile and
residual plots were rendered. Screenshot:
`validation/results/example_upload_analysis.png`. The default UI fit window
differs slightly from the fixed 38.8–41.2 degree script window, without changing
the displayed two-decimal result.

Automated suite: **53 passed in 13.11 s**, including the original physics and
original-checkpoint tests. New tests cover unknown material/geometry, unverified
wavelength, upload defaults, and the CSV-to-analysis workflow. Only the picker
boundary is substituted in the automated Streamlit test; the browser test uses
the real picker. Machine-readable results:
`validation/results/example_workflows.json` and `validation/results/qa.json`.

No physics engine or trained model weights were modified. Changes are confined
to measurement declarations, Streamlit integration, tests and validation records.
General experimental ML remains blocked for the reasons documented in
`ml_integration_status.md`. The available Spinel checkpoint is checked by the
automated original-data runtime tests; these do not constitute held-out accuracy.
