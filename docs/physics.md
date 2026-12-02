# Physics and numerical conventions

## Bragg peak positions

Paths scattered from adjacent planes differ by 2d sin θ. Constructive
interference requires an integer wavelength difference: 2d sin θ=nλ. The
software accepts the measured scattering angle **2θ**, converts to radians and
halves it for trigonometry. d and λ are in nm; supported wavelength input units
are nm, angstrom (0.1 nm) and pm (0.001 nm). No wavelength is inferred from a
file or silently replaced with a training value.

## Finite size and FWHM

A finite sequence of lattice planes produces a finite-width reciprocal-space
maximum. Its reciprocal width scales as 1/D; conversion through the scattering
vector gives β_D∝λ/(D cos θ). The shape/breadth convention is included in K.
We implement D=Kλ/(β_D cos θ). β_D is the **full** width of intensity at half
its peak height above baseline on the 2θ axis, in radians. We do not use a
half-width, θ width or integral breadth. Default K=0.9 is only an explicit
illustrative FWHM assumption; anisotropic shape and size distribution alter it.

Integral breadth is area divided by peak height. For a pure Gaussian,
IB/FWHM=sqrt(pi/(4 ln 2)); for a pure Lorentzian, IB/FWHM=pi/2. Although these
ratios can convert widths, the associated Scherrer constant must also match the
chosen definition. This implementation never silently switches conventions.

The inferred quantity is a coherent diffraction domain length. A grain can
contain several coherently diffracting domains. Physical particle diameters,
grain diameters, number averages and diffraction-weighted lengths need not agree.

## Profile convolution and instrument correction

Normalized Gaussian convolution adds variances; because FWHM is proportional
to standard deviation, β_obs²=β_sample²+β_inst². Normalized Lorentzian/Cauchy
convolution adds widths: β_obs=β_sample+β_inst. The correction uses the same
assumed shape as the fitted peak and the instrument. It rejects β_obs≤β_inst,
negative instrument widths, nonfinite values and mixed-profile requests.

The application accepts an assumed constant local width or a calibrated local
reference width with a reference identifier and matching-condition confirmation.
This is not an angular instrument-response function. Calibration must be from
the same wavelength, geometry and settings; the standard's intrinsic width must
be negligible or removed. An arbitrary typed constant is labeled preliminary.
With no instrument calibration, only an apparent uncorrected Scherrer size is
offered, and only if the user explicitly assumes size dominance. It is not an
experimentally established instrument-corrected size.

Near instrument resolution, corrections are ill-conditioned. With Gaussian
β_s²=β_o²−β_i² and D=C/β_s, differentiation gives
dD/D=−β_o dβ_o/β_s²+β_i dβ_i/β_s². At β_s/β_o<0.3 we warn of instrument
dominance. This threshold is a transparent heuristic, not an accuracy guarantee.

## Strain broadening and Williamson–Hall

Differentiating Bragg's law gives a peak shift proportional to relative lattice
spacing change times tan θ. In the stated effective-width convention we use
β_e=4 ε tan θ. The relation between this ε and an RMS strain requires a specified
strain distribution and breadth convention; we do not identify them automatically.

For additive Lorentzian contributions:
β_s=Kλ/(D cos θ)+4 ε tan θ. Multiplication by cos θ yields
y=β_s cos θ=intercept+ε x, x=4 sin θ, intercept=Kλ/D.
Ordinary least squares is used for ≥3 distinct reflections with x span≥0.1.
Instrument widths must be removed before fitting. We reject nonpositive
intercepts and negative slopes; R²<0.95 warns against isotropic linearity.
No positive size is manufactured by clipping an invalid intercept. No precision
interval is shown. Same-phase identification and isotropic broadening are
external physical assumptions.

Gaussian contributions instead add in quadrature and do not satisfy the above
linear fit. The simulator correctly uses quadrature for Gaussian components;
the W-H implementation accepts only the additive Lorentzian case.
Microstrain is heterogeneous lattice-spacing variation. It is distinct from
macroscopic residual strain inferred from systematic peak shifts, and from
stress, which requires an elastic model and additional measurements.

## Peak fitting, diagnostic thresholds and unsupported cases

Asymmetric least squares estimates a smooth baseline for candidate detection
and display. It operates on sample indices; irregular spacing can distort this
display baseline. Reported widths instead use actual angles with a local linear
baseline fitted jointly with amplitude, center and FWHM. No global baseline
subtraction changes ML inputs or fitting data.

Conservative rejection rules: R²<0.98 or normalized RMSE>0.05; fewer than five
median sample steps per FWHM; less than two FWHM from fitted center to either
window boundary; multiple prominent smoothed maxima; ill-conditioned parameter
correlation matrix. Exact zero-residual synthetic fits legitimately have zero
estimated residual variance. Heuristic thresholds are not calibrated probabilities.

The model is unsupported for unresolved Kα doublets, severe overlap, unresolved
instrument response, strongly asymmetric or mixed profiles and unmodeled defect
broadening. The automatic checks cannot detect every hidden overlap or establish
phase identity. Residual inspection and experimental knowledge remain necessary.
No deconvolution of overlapping reflections or phase refinement is attempted.

The pure-profile simulator describes isolated reflections with assigned unit
intensities, not a physically complete crystal pattern. Gaussian additive noise
can yield negative intensity fluctuations; noise is not a Poisson counting model.

Sources: README references [3], [4], [6], [7].
