# Original LPA-NN upload integration — November 16, 2026

## Outcome

The trained checkpoint runs, and CSV ingestion now has an actual checkpoint
round-trip test. **A scientifically validated prediction for a new experimental
pattern is still blocked.** The current public assets do not contain a compatible
labeled held-out Spinel dataset, nor the complete training/instrument configuration.
The existing physics application is preserved. No physics module was modified.

The previous generic disabled message has been replaced by a structured
compatibility report: numerical input, angular axis, wavelength, phase mixture,
instrument identity, geometry, calibration, training-grid evidence and held-out
accuracy. The one-click ML button remains disabled unless scientific eligibility
can be established; currently no uploaded input qualifies. User config flags
cannot bypass missing evidence.

## What was verified directly

Sources: original repository revision
`87f54292b29ae8b2ff40b00b6b9fb549d36ea23f`, its original Spinel HDF5 and
normalization pickle, and the published 2026 paper downloaded from the publisher.
Remote GitHub HEAD remains the audited revision. The live Dataverse deposit is
still V1 with the same five files; no additional Spinel test archive or general
trained checkpoint is present. These checks were performed on November 16, 2026.

| Requirement | Verified value / evidence | Remaining qualification |
|---|---|---|
| Target system | MgAl2O4 forming in MgO + alpha-Al2O3, paper section 5 | Does not cover arbitrary phases or compositions |
| Wavelength | 0.71724 angstrom = 0.071724 nm, section 5 | This is the experimental context; exact checkpoint-linked generator configuration is absent |
| Experimental specimen | Sapphire capillary, ESRF BM01, 1200 C, section 5 | Numerical detector/integration and resolution configuration are absent |
| Input | (N,10501,1,1), float32, actual checkpoint | Equal point count alone does not ensure physical compatibility |
| Angular span | Paper Fig.11: approximately 5.8–27 degrees | Rounded paper range is insufficient to reconstruct training channels |
| Notebook grid | linspace(5.8438,27.0799,10501,endpoint=False); last 27.0778777069 degrees; step 0.0020222931 degrees | Explicitly for plotting only; not certified as the training grid |
| Preprocessing | Add batch/channel axes; positive finite intensities; log10 inside model | No clipping, background removal, min-max intensity scaling or resampling in original notebook |
| Input normalization | No external intensity normalization in notebook | Valid intensity/background/counting envelope is not fully recorded for this checkpoint |
| Label inverse | y = z*(ymax-ymin)+ymin, original MinMax object | Preserve output order and physical conventions |
| Size output | output 0 in micrometres, multiply by 1000 for nm | GSAS-II/Rietveld size parameter; not automatically FWHM Scherrer D with K=.9 |
| Strain output | output 1 multiplied by 1e-4 gives percent; by 1e-6 gives dimensionless notebook quantity | Paper integral-breadth convention differs from the explorer's effective strain convention |
| Saved outputs | 2 outputs in released HDF5 | Published Spinel application describes 5 outputs including 3 fractions |
| Trained asset | SHA256 6efd1ed8a8e28861195c0b59de1c3986db60f808055049762682b6ddcad93edc | Published metrics cannot automatically be assigned to this two-output file |

MinMax size endpoints: 0.005000218943448111 and 0.4999994246784009 µm.
Raw strain endpoints: 500.0103388021799 and 19999.985880403925. These are
normalization endpoints, not a demonstrated accuracy or applicability envelope.
`docs/lpa_nn_spinel_requirements.json` records the requirements in machine-readable
form. Passing its measurable checks cannot replace missing scientific validation.

## Why it cannot be a general XRD predictor

The CNN receives intensities indexed by angular channel, not a structure,
wavelength or calibration as additional inputs. A new wavelength shifts reflection
positions and changes widths; another material changes the reflection pattern;
another instrument changes resolution. These are physical distribution changes,
not ordinary file-format differences. The paper fixes instrument coefficients
U,V,W,X,Y,Z per configuration after LaB6 NIST660c calibration (section 2.2).
It advocates generating data and retraining for other materials/instruments.

The released 15–120-degree general Size/Size_strain notebooks select monoclinic
ZrO2 labels. Their deposited test archives cannot be used as a Spinel checkpoint
benchmark merely because both have 10501 channels. Resampling a laboratory Cu
scan onto the Spinel grid does not correct instrument response, phase context,
or the information lost at another wavelength. No such transformation is approved.

The physics module's single Gaussian or Lorentzian peaks also cannot supply
compatible ground truth: the Spinel CNN learned multiphase full-pattern data
with a specific instrument. Neither the app's Scherrer values nor values read
from the paper's Rietveld comparison figure are independent known true sizes.
Section 5.2 explicitly discusses the ambiguity between RR and CNN estimates.

## Held-out evaluation result

| Quantity | Actual result |
|---|---|
| Available compatible held-out samples with known size truth | **0** |
| MAE (nm) | **Unavailable** |
| RMSE (nm) | **Unavailable** |
| Prediction-versus-ground-truth plot | **Unavailable; no valid pairs to plot** |
| Original experimental patterns without labels | 126 |
| General published test samples per archive | 7997; not a matched Spinel benchmark |

This is an availability finding, not an evaluation with zero error. No invented
metrics, synthetic lookalike benchmark or paper-figure digitization is presented.
The paper's within-threshold accuracy and reported RR deviations are not MAE/RMSE
and were obtained under protocols that do not establish this checkpoint's score.

## Executed upload-to-model verification

`python -m validation.spinel_upload_reproduction` takes original experimental
row 0, pairs it with the author's plotting axis solely for this parser test,
writes a CSV representation at 17 significant digits, parses it with the real
upload reader, forms the model tensor, and executes the actual trained checkpoint.
Compared with direct input of the original row:

- Float32 input tensors were identical.
- Maximum absolute normalized prediction difference was **0.0**.
- The public inference API correctly returned no crystallite size and
  `Insufficient information`, despite matching known wavelength/phase context.

The test proves functional parser/backend integration, not held-out accuracy.
Files: `validation/results/spinel_upload_reproduction.json` and
`validation/results/spinel_benchmark_status.json`. The model loader no longer
requires experimental example data just to load its checkpoint/normalization.
Additional checks reject float64 intensities that overflow/underflow in float32.

Complete automated suite: **49 passed in 7.95 s**, including all previous
physics/UI checks and added compatibility/CSV-to-trained-checkpoint tests.

Live browser verification also uploaded the experimental CSV into the real
Streamlit file control. With 0.71724 angstrom, the declared three phases and
ESRF BM01, the measured input checks passed and the evidence category correctly
remained `Insufficient information`; ML prediction stayed disabled. Screenshot:
`validation/results/ml_upload_compatibility.png`. The old long-running app process
initially retained the previous imported API class after source updates; restarting
that same confirmed project process cleared the cached imports. No runtime error
remained after restart. Restart Streamlit after updating imported ML modules.

## Exact blockers and completion path

1. Obtain a **held-out Spinel dataset with true size labels linked to this exact
   two-output checkpoint**, or a complete matching checkpoint+test-set pair.
   Need dataset IDs, units, train/validation/test membership, and evidence that
   test rows were not used to fit or select the model. The public release does
   not supply these Spinel tensors or split IDs.
2. Obtain its **training/generator configuration**: exact 2theta channels,
   wavelength, U,V,W,X,Y,Z resolution coefficients, phase/structural range,
   detector/integration and intensity/background/noise envelope. A beamline name
   and rounded angular range alone are inadequate.
3. Resolve the **checkpoint-to-publication relationship** (2 versus 5 outputs),
   label measurand/convention and trained parameter bounds. Then evaluate the
   actual checkpoint on the untouched matching test split, saving MAE/RMSE,
   residuals, size-dependent error and prediction/ground-truth pairs.
4. Only after validation define the approved upload domain and activate the
   public predictor. For other materials/instruments, obtain or train a suitable
   original-architecture model with its own untouched test split. Training a
   general ZrO2 model would not solve arbitrary-material prediction.

There is no longer a TensorFlow installation blocker. Available storage has
increased since the initial MVP, but acquiring/running the general ZrO2 training
set would not supply the missing Spinel validation or a general experimental model.
No training or arbitrary archive download was performed as a substitute.

## Request for checkpoint-linked validation assets

The public Spinel tree and releases were checked again on November 18, 2026.
The tree still contains the notebook, two-output HDF5, normalization object,
utilities and experimental archive. The archive contains only `exp_data.npy`.
The HAL record, the publisher paper's data availability statement and the
published SVQART file inventory did not identify a matching labeled Spinel
test split. The published BM01 settings establish experimental context.
The exact training axis and numerical instrument profile remain unverified.

The following message is ready for the corresponding author listed in the
paper (`alexandre.boulle@cnrs.fr`). It has not been sent.

> **Subject: Held-out validation data for the released LPA-NN Spinel checkpoint**
>
> Dear Dr. Boulle,
>
> We are reproducing the LPA-NN Spinel example for a USC MASC 534 course
> project. We successfully ran the released two-output `Spinel/CNN.hdf5`
> checkpoint on the 126 experimental patterns. The file's SHA-256 is
> `6efd1ed8a8e28861195c0b59de1c3986db60f808055049762682b6ddcad93edc`.
> We would like to assess crystallite-size MAE and RMSE for that exact model.
>
> Could you share a held-out set compatible with this checkpoint, with
> MgAl2O4 size labels, target definition and units, and the split or sample
> IDs needed to verify independence from training and model selection?
> A labeled synthetic split would support a simulation benchmark. If a
> compatible experimental set with independently determined size references
> exists, we would also be interested in its measurement and reference methods.
>
> Could you also share the exact 2theta grid and model input processing,
> the GSAS-II instrument parameter file or BM01 calibration coefficients,
> and any detector integration and intensity conventions needed to match
> the training configuration? Section 5 describes a five-output model.
> Could you clarify how it relates to the released two-output checkpoint?
>
> Thank you for making the model and examples available.

Once received, verify the checkpoint and dataset IDs, split membership,
measurand and units, grid, wavelength, geometry, instrument response and
preprocessing before fixed-weight evaluation. Report synthetic and
experimental accuracy separately if both are available. Until validation
establishes an experimental domain, the public upload gate stays disabled.

## Primary sources

- A. Souesme et al., *Mach. Learn.: Sci. Technol.* **7**, 025054 (2026),
  [publisher](https://doi.org/10.1088/2632-2153/ae55f9), sections 2.1, 2.2, 3.2, 5,
  Fig.11. Publisher PDF SHA256
  `f3206c9f26b5a8fd6b44ce873660ebb15066ee93d69f666f575b5b0959066a41`.
  Local ignored reference: `third_party/papers/lpa_nn_2026.pdf`.
- [Original repository](https://github.com/aboulle/LPA-NN), pinned above.
- [Dataset](https://doi.org/10.57745/SVQART), live V1 metadata checked this session.

The published article is CC BY 4.0; local reference PDF is not added to Git.
Repository code/checkpoint licensing remains unspecified at the inspected revision.
