# English interface refinement — acceptance report

## First-use upload walkthrough — November 30, 2026

The browser upload control received `examples/synthetic_40nm_gaussian.csv` in
fresh sessions at **1280×800** and **390×844**, before and after the changes.
The synthetic conditions file supplied the wavelength and 0.1° instrument
width. The walkthrough explicitly declared powder θ–2θ geometry, Gaussian
profile, the assumed instrument width, size dominance and peak isolation.

| Observation | Before | After |
|---|---|---|
| Find the upload action | The optional example preceded the upload form. The appearance of column options after file selection could also shift the Load button. | Upload, angle unit and Load come first. Column options and the sample shortcut follow the primary action. |
| Know what still needs confirmation | Missing review was reported after pressing Continue. | The line above Continue names the first outstanding item or indicates readiness. |
| See where the next step begins | The Analyze heading landed above the viewport on both layouts (desktop −209 px, phone width −678 px). | The heading was visible after scrolling settled (desktop 202 px, phone width 223 px). |
| Pick a peak | The detector found three candidates and selected all three. The desktop run with all three returned no size. Keeping only the main peak recovered 40.05 nm. | The most prominent candidate, 39.9925° 2θ, was selected for review. Both layouts returned 40.05 nm after explicit review with no need to remove weaker candidates. |
| Read the result | Scherrer returned 40.05 nm on the corrected manual selection. | Both layouts showed 40.05 nm, Scherrer, Preliminary estimate and the assumed-width limit together. Page widths matched the 1280 px and 390 px viewports. |

The full regression suite passed **150 tests**. Four focused upload tests also
passed after the final adjustment that places optional columns below Load.
This was a browser walkthrough with a simulated fixture. The five-person
first-use study remains pending.

## November 30, 2026 update

The new secondary **Try 40 nm example** action opens the sample’s documented
settings for confirmation. Uploads still require explicit geometry and
wavelength confirmation. The single-reflection result places size, method,
reliability and interpretation together. Repeat-scan standard deviation is
available in step 3 and retains the entered sizes when switching scans.

| Check | Current evidence |
|---|---|
| Full regression suite | **147 passed** before the changes (69.65 s), **148 passed** afterward (69.91 s). |
| Three steps and initial controls | The initial main form has six controls, or eight with explicit column selection. The workflow test counts text areas and verifies the one-primary-action rule. |
| Desktop and mobile | Browser runs at **1280×800** and **390×844** loaded and analyzed the synthetic example. Main scroll widths matched main client widths at **1269 px** and **379 px**, respectively, at entry and at the result. The result showed **40.05 nm**, **Scherrer · Gaussian FWHM**, **Preliminary estimate**, and the assumed instrument-width warning within both viewports. |
| Measured comparison | The phone-sized browser completed the ceria confirmation and analysis. Scherrer gave **30.25 nm** and recorded GSAS-II gave **24.63 nm**. The size-only assumption stayed visible. |
| Research tools | The phone-sized **Validation** tab showed the saved result for **7,997 held-out simulations** without horizontal overflow. |
| Warm example timing | At 1280×800, five browser observations from the confirmation click to visible **40.05 nm** were **285, 285, 285, 294 and 285 ms**, median **285 ms**, after one discarded warm-up. The browser reloaded between runs with the same warm server. This measures visible result latency including browser automation overhead. |
| Human first-use target | **Pending.** No human participants took part. |

Environment: macOS **27.2.1** (arm64), Python **3.12.4**, Streamlit **1.67.0**.
This timing targets the confirmation shortcut and differs from the earlier
manual reflection selection protocol below.

## November 16, 2026 baseline workflow study

Date: November 16, 2026 (America/Los_Angeles). Existing Streamlit application,
same four tabs, scientific APIs, validation figures and original LPA-NN work.
No framework, dependency or physics-engine replacement.

## Verified baseline and final regression suite

Before changes: **53 passed in 14.35 s**, zero failures/skips. The baseline was
executed rather than inferred from the previous record; see
`validation/results/ui_baseline.json`.

Final code: **63 passed in 43.47 s**, zero failures/skips:

```sh
MPLCONFIGDIR="$PWD/.mplconfig" TF_CPP_MIN_LOG_LEVEL=2 .venv/bin/python -m pytest -q
```

The original 53 scientific/ML/parser/workflow assertions were preserved. The two
existing UI tests were adapted to explicitly load data and traverse the new
steps, rather than assuming the old automatically loaded sample. Their original
size, category, unknown metadata and disabled-ML assertions remain. Ten added
flow tests check control count, primary buttons, all requested recovery paths,
result invalidation and separation of example/upload conditions.

## Acceptance criteria

| # | Status | Evidence |
|---|---|---|
| 1: at most 3 main steps | PASS | Load data → Confirm conditions → Analyze. Results occupy the same third step. |
| 2: at most 8 initial controls | PASS | 6 controls including the optional column-selection checkbox; 8 if its two numeric column selectors are enabled. File uploader counted once. Tabs/expanders excluded. No physics analysis is available before the explicit conditions step. |
| 3: one primary action per step | PASS | Upload load / Continue to analysis / Analyze (or Analyze again in result state). Secondary example-load/back/edit actions. Automated check covers all four UI states. |
| 4: result and limits within one downward scroll | PASS | One-time result positioning; no extra manual scroll needed in the tested result views. Desktop size/method/category/limits all visible. Phone summary spans y=357.7–707.6 px in the final 390×844 view. |
| 5: six actionable errors; no traceback | PASS | Missing/bad file, unknown geometry, unverified wavelength, unusable fit, invalid instrument correction and ML incompatibility provide reason + next action. Full diagnostics are expandable. Automated negative scenarios pass. |
| 6a: feedback within 1 s | PASS | Five final browser observations: feedback visible within 301,411,529,285,541 ms (upper bounds including automation/DOM observation). Maximum .541 s. Backend status is requested separately within about 51–55 ms. |
| 6b: warm 5-run median ≤10 s | PASS | Final browser result-positioned times .695,.820,.894,.719,.849 s; median **.820 s**. Full Streamlit AppTest script median **.834 s**, measured separately. |
| 7: 1280×800 and 390×844 layouts | PASS | Browser inspected all four tabs at each size (8 cases). Document widths equal requested widths and main scrollWidth never exceeds clientWidth. Phone fields/controls operate; fit/residual images and diagnostics table remain inside page. |
| 8: ≥4 of 5 first-time humans finish ≤3 min and identify method + limitation | **PENDING VALIDATION / 待驗證** | **0 human participants.** Automation is not counted as a human study. Recruit five first-time participants and record independent times and explanations before assigning pass/fail. |

Control inventory (main tab, before load; counting optional controls
conservatively even when collapsed): radio 1, uploader 1, angle-unit selector 1,
buttons 2, optional column checkbox 1 = 6. Enabling explicit column selection
adds two numerical fields = 8. Step 2 visibly exposes wavelength+units,
confirmation, geometry for uploads, peak profile, instrumental model and
size-dominance assumption. Only optional K/column settings and technical details
are advanced. No required scientific condition is bypassed to meet the count.

## Actual example result

Source: `examples/synthetic_40nm_gaussian.csv`, seed 534, **synthetic**, known
input 40 nm. Explicitly confirmed Gaussian profile, wavelength .15406 nm,
assumed instrument FWHM .1 degree, K=.9, isolated reflection and negligible
strain/defect broadening. The selected candidate is near 39.9925 degrees, with
the default local fit window approximately 38.7916–41.1915 degrees.

- Recovered size: **40.0515283311 nm**, displayed **40.05 nm**.
- Absolute relative error to known synthetic input: approximately **.129%**.
- Method: **Scherrer, Gaussian FWHM**; coherent-domain length, not grain size.
- Category: **Preliminary estimate**, since the instrument width is an assumed
  constant, not established by calibration.
- Fit quality displayed: R² approximately .99962; FWHM approximately .23357° on
  2theta. Residuals, units, source, conditions and full warnings are retained.

This is not an analysis of the user's unprovided experimental pattern. Only an
approximate Cu wavelength (~1.54 angstrom) is known for that measurement;
material, geometry and file remain unknown. Upload material starts blank,
geometry starts unknown, wavelength is editable and initially unverified. The
example's exact wavelength, synthetic geometry or other assumptions never
transfer to a newly uploaded measurement.

## Timing protocol and environment

Same computer/process per series; one warm-up excluded; five repetitions.
Environment: **macOS 27.0.1, arm64, Python 3.12.4, Streamlit 1.67.0,
NumPy 2.5.5, SciPy 1.18.1**. These are observed local versions, not assumed
hardware specifications. No universal performance claim is made.

| Run | Full AppTest script round trip (s) | Browser visible feedback upper bound (s) | Browser result positioned (s) |
|---|---:|---:|---:|
| 1 | .834 | .301 | .695 |
| 2 | .837 | .411 | .820 |
| 3 | .862 | .529 | .894 |
| 4 | .816 | .285 | .719 |
| 5 | .794 | .541 | .849 |
| Median | **.834** | .411 | **.820** |

AppTest timings include each full Streamlit script rerun, including the existing
other tabs, but do not measure browser paint. Browser timings start immediately
before the Analyze click and await visible processing/completion feedback, then
the result and its position. The feedback numbers are observed upper bounds,
not backend timestamps presented as paint times. The browser and AppTest series
are separate measurements; raw precision is retained in the JSON records.

Commands/artifacts:

```sh
python -m validation.ui_acceptance
```

- `validation/results/ui_acceptance.json`: environment, control inventory, five
  script runs, sizes, backend status-call times, human-study status.
- `validation/results/ui_browser_acceptance.json`: browser timing series,
  viewport measurements, all eight tab cases and detailed DOM dimensions.
- `validation/results/qa.json`: final regression/acceptance summary.

## Layout and interaction evidence

At 390×844, main width/scrollWidth were both 379 px (remaining space is scrollbar
and browser layout). At 1280×800 both were normally 1269 px; one table view
used 1280/1280. No page-level horizontal overflow occurred in the eight cases.
With phone fit/residual and ML details expanded, plots and table were 313 px
wide, right edge 346 px. The table's internal scroll container had clientWidth
311 px and scrollWidth 803 px with overflow-x:auto; the page remained 390 px.

Before the positioning fix, repeated reruns kept the old Analyze-button scroll
offset and could place the size above the viewport. This was an actual failed
check. A short, constant-only `st.html` script now positions the result below
the fixed header once per completed analysis. A server-generated numeric token
ensures repeated results trigger it; no uploaded text or measurement data is
interpolated into executable HTML. All five final browser repetitions passed
the position check. This uses the existing pinned Streamlit API, **no new UI
package and no custom CSS**. Earlier failed observations remain in the raw
browser log and are superseded by accepted final observations.

Screenshots:

- `validation/results/ui_desktop_load.jpg` — entry at 1280×800.
- `validation/results/ui_mobile_load.jpg` — entry at 390×844.
- `validation/results/ui_mobile_conditions.jpg` — phone conditions view.
- `validation/results/ui_desktop_result.jpg` — desktop result and critical limits.
- `validation/results/ui_mobile_result.jpg` — phone result and critical limits.

## Changed files and retained scope

- `app.py`: delegates only Analyze My XRD to the guided presenter; short header.
- `ui/analyze.py`: staged controls, cached data preparation, explicit declarations,
  result-first summary, invalidation, status, advanced details and result focus.
- `ui/feedback.py`: scientific failure reasons and concrete recovery actions.
- `tests/test_app.py`, `tests/test_measurement_workflow.py`: preserved assertions,
  updated navigation setup.
- `tests/test_ui_workflow.py`, `tests/workflow_helpers.py`, `tests/__init__.py`:
  meaningful flow regressions and shared navigation fixtures.
- `validation/ui_acceptance.py`: reproducible warm timing/control inventory.
- README/report/JSON/screenshots: actual outcomes and pending human validation.

`physics/`, `xrd/`, `ml/`, original reference assets, other three tabs and the
existing scientific validation outputs were preserved. LPA-NN predictions remain
blocked; Scherrer is never labeled as ML. Full fit parameters, residuals,
diagnostics and JSON are available in expandable details. ML incompatibility
has a short reason and physics route near the result, rather than a prominent
unavailable primary button.

## Remaining work

The five-person first-use target is untested. Conduct it with people who have
not seen the app: start the timer at entry, ask them to load the labeled synthetic
example, confirm its stated conditions, select a reflection and analyze. Record
time, whether they name Scherrer, and whether they identify at least one real
limitation without coaching. Do not replace these observations with automated
results. Existing scientific ML blockers (compatible labeled validation data and
checkpoint-linked training/calibration metadata) are unchanged.
