# Original LPA-NN model audit

Inspected 2026-11-16, original git revision
`87f54292b29ae8b2ff40b00b6b9fb549d36ea23f`.
Evidence is the actual local checkout, not architecture guesses.

## Source inventory

| Component | Files | Checkpoint in tracked tree? |
|---|---|---|
| Size | 01a_train_size.ipynb, 01b_test_size.ipynb, utilities.py | No |
| Size_strain | 02a_train_size_strain.ipynb, 02b_test_size_strain.ipynb, utilities.py | No |
| Spinel | 03_Spinel.ipynb, utilities.py, CNN.hdf5, normL.class, data.npz | Yes |

No dependency lock or license file found. All notebooks identify a `TF2.10`
kernel and Python 3.10.8; this suggests the author's environment, not a verified
minimum version. TensorFlow 2.10 has no Python 3.12 wheel. Direct modern loading
has now succeeded in TF2.20/Keras3.15.1. NumPy and Matplotlib are required;
`%matplotlib ipympl` additionally requires the notebook widget backend.

## General Size / Size_strain notebooks

Input: `(batch, 10501, 1, 1)`, positive intensities, corresponding plotting grid
`np.arange(15, 120.01, .01)` degrees 2theta. No external intensity scaling or
baseline subtraction is applied. First layer computes `log(x)/log(10)` with no
clipping or epsilon: nonpositive values are invalid. The optional MinMaxScaling
input layer is commented out in Size. Labels are MinMax normalized using
training-wide minima/maxima stored in a pickled NormalizeL object. Its forward
and backwards operations mutate the input arrays; our adapter uses copies.

Architecture in training cell 8: Log10Layer; residual Conv2D blocks with filters
16, 32, 64, 128, 256, 512; kernel (10,1); first convolution stride (2,1), second
stride (1,1); ReLU after first and residual addition; projected shortcut when
filter count differs; MaxPool2D (2,1) after each block; Flatten; Dense 1000 ReLU;
linear output with 1 (Size) or 2 (Size_strain) neurons. Adam learning rate 1e-4,
MSE loss, batch 32, 5 example epochs, ReduceLROnPlateau factor .1/patience 10,
save best validation-loss full model to checkpoints/CNN.hdf5.

Target indices: 20 = monoclinic ZrO2 size in micrometres, 22 = microstrain in
the notebook's raw convention. Size is multiplied by 1000 for nm. Strain is
multiplied by 1e-4 for percent in Size_strain and Spinel plotting code (therefore
1e-6 for dimensionless strain). These are verified code transformations; the
physical strain distribution convention still needs the paper/generator audit.
The Size test plot incorrectly labels the *1000-converted axis as micrometres;
we explicitly use nm. Test cell's later `normL.forward(raw_pred)` is also not a
valid prediction denormalization and is not used by our adapter.

The notebooks expect train.npz and test.npz, while the repository deposit uses
train_size.npz/test_size.npz or train_size_strain.npz/test_size_strain.npz.
Training shuffles with no fixed seed then assigns the first floor(0.1*N)
samples to validation. Published held-out test is separate. With 71,971 rows:
7,197 validation and 64,774 training. Exact historical validation membership
cannot be reconstructed without the original unseeded permutation. Full-array
NPZ extraction/shuffle still occupies RAM: mmap_mode does not memory-map a
compressed archive member. The generator does not eliminate that allocation.

## Spinel experimental inference

Spinel notebook loads CNN.hdf5 with custom Log10Layer, then calls
`normL.backwards(cnn.predict(data))`. Data tensor is exp_data[:, :, None, None].
Actual data.npz contains only exp_data, shape `(126,10501)`, float64, all finite,
range 64.8409421182 to 22414.861065. No independent labels. Notebook plotting
grid: linspace(5.8438,27.0799,10501,endpoint=False), explicitly “for plotting
only”, so this is not sufficient evidence to accept arbitrary uploaded scans.
Times are `(1..126)*5.8` minutes; output is size of MgAl2O4 (nm) and strain (%).
README identifies MgO/Al2O3 reaction at 1200 C, ESRF BM01. Follow-up full-paper
inspection establishes wavelength **0.71724 angstrom (0.071724 nm)** and a
sapphire capillary (section 5). Exact checkpoint-linked resolution coefficients,
integration settings and training-grid provenance remain unavailable. See
`ml_integration_status.md` for the source investigation and compatibility checks.
The paper's approximate 5.8–27 degree range (Fig.11) does not certify the
notebook's plotting grid as training metadata.

| Asset | SHA256 |
|---|---|
| CNN.hdf5 | 6efd1ed8a8e28861195c0b59de1c3986db60f808055049762682b6ddcad93edc |
| normL.class | 2295185620e3ccbb977636af23c2fdaad8f2769f3139e7b4f8bf5c7a7bb7bb62 |
| data.npz | 80684b441b253fd80b7c115c8213e7084eb6c7575d3d41a7c32094e715d15d26 |

## Dataset provenance and license

The Dataverse API metadata (saved as upstream_dataset_metadata.json) identifies
V1, simulation data, Etalab 2.0 license, Python 3.10, NumPy 1.26, GSAS-II 5.6.
Each pattern has 10,501 points and 24 labels; training 71,971 rows; test 7,997.
Both training archives are 6,059,958,836 bytes each; both test archives
673,347,924 bytes each. See saved metadata for file IDs/checksums. The small
deposited README is saved as upstream_dataset_readme.md. No trained weights
are listed in that deposit. It does not give the wavelength or instrument
function; these remain unverified, rather than assumed to be Cu K-alpha.
The GitHub repository has no explicit code/weight license at the pinned commit.

## Saved checkpoint architecture inspection

HDF5 metadata confirms the six residual convolution/pooling blocks, 1000-unit
dense layer and two-output Spinel network. Saved Keras version is **2.7.0**,
older than the notebook kernel label. Final saved optimizer learning rate is
approximately 1e-6: a checkpoint state, not the general notebook's initial
learning rate. Configuration is in `spinel_checkpoint_architecture.json`.
MinMax limits from the pinned normalization asset are size
[.005000218943448111, .4999994246784009] µm and raw strain
[500.0103388021799, 19999.985880403925]. These are normalization bounds, not
a validated applicability range. No extra intensity normalization is introduced.

## Numerical reproduction status and minimum recovery path

**Phase 1 scientific acceptance is NOT met.** Reference checkout, audit, asset
identities, runtime shapes and tested conservative API are available. Initial
TensorFlow installation failed with `OSError: [Errno 28] No space left on device`
on arm64 Python3.12 with <0.4 GiB free. Space later increased to about 5.5 GiB,
and TF2.20/Keras3.15.1 installation succeeded. Original HDF5 loaded directly,
compile=False, with the original Log10Layer expression. All 126 experimental
examples were evaluated twice with finite outputs and maximum absolute repeat
difference 0.0 in normalized outputs. No architecture replacement, retraining
or random-weight predictions. See `validation/results/spinel_reproduction.json`
and its research reproduction CSV. This establishes repeatability in one modern
environment; cross-version equivalence against TF2.10 has not been measured.

No MAE/RMSE measured: bundled Spinel examples have no independent labels and
the deposited general datasets are incompatible with this specialized model.
General Size and Size_strain checkpoints remain absent. The initial installation
blocker is resolved; labeled accuracy validation and complete experimental
domain definitions are current blockers. Storage has increased since the original
MVP; storage alone is no longer the deciding blocker. General ZrO2 training would
not produce the missing Spinel test set or enable arbitrary-material prediction.
Upload ML inference remains disabled.

Recovery: obtain a compatible labeled held-out dataset/checkpoint pair and
complete checkpoint-linked instrument/training-grid/phase-domain verification.
The paper's experimental wavelength and specimen context are now established.
Preferably
also compare modern loading to Python3.10/TF2.10, preserving hashes and original
custom-layer behavior. `python -m validation.reproduce_spinel` reproduces the
current runtime evidence. For an actual accuracy benchmark,
evaluate untouched test rows. General Size training can use the original
notebooks after mapping the archive filenames and recording a seed, shuffle
indices, framework and checkpoint; this changes historical validation membership
and must be disclosed. Do not train on the published test split. Budget at least
the archive sizes plus extracted tensors and checkpoint storage; GPU recommended.

## Sources

- Original repository: https://github.com/aboulle/LPA-NN
- Dataset: https://doi.org/10.57745/SVQART (Boulle and Souesme, 2025, V1).
- Published paper (updated from deposit's submitted-paper metadata): A. Souesme,
  R. Guinebretiere, O. Castelnau and A. Boulle, *Machine Learning: Science and
  Technology* **7**, 025054 (2026), https://doi.org/10.1088/2632-2153/ae55f9.
  Full paper now inspected, especially sections 2.1, 2.2 and 5; see the follow-up
  integration report for verified conditions, conventions and remaining gaps.

## Follow-up: output conventions and held-out evaluation

The paper uses integral-breadth size tau and its own microstrain convention
(section 2.1). These cannot automatically be equated with the app's FWHM-based
Scherrer D at K=.9 or its 4-epsilon-tan(theta) teaching parameter. No working
physics code was changed. The paper's Spinel application describes a five-output
network (two microstructure quantities plus three phase fractions), whereas the
released HDF5 has two outputs. Its published scores cannot be assigned to this
exact checkpoint without checkpoint/test provenance.

Live source checks found the same GitHub HEAD and Dataverse V1 contents. No
compatible labeled Spinel held-out archive is supplied: labeled sample count 0,
MAE/RMSE and prediction-versus-truth plot unavailable. A real CSV round trip of
original row 0 produced the same float32 tensor and normalized prediction as
direct original-array input (maximum difference 0.0), while the public API
correctly withheld a scientific prediction. Full suite now 49 passing tests.
See `validation/results/spinel_upload_reproduction.json` and
`validation/results/spinel_benchmark_status.json`.
