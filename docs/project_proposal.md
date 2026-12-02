# XRD Size Strain Detective

**Physics guided crystallite size estimation and reliability assessment**

USC MASC 534 — Materials Characterization, Fall 2026  
Term Project Proposal | November 17, 2026  
Team members and GitHub usernames: [Student A], [Student B], [Student C]  
Proposal deadline: November 30, 2026 | Final submission: December 14, 2026

## Motivation and research questions

We propose an interactive tool that helps experimental users assess whether an X-ray diffraction (XRD) pattern supports a defensible crystallite-size estimate. Finite coherent domains, strain, defects and instrumental resolution all broaden peaks; a plausible fitted width or model output does not uniquely establish size. Coherent-domain length must also be distinguished from grain or particle size [1,2].

We ask when the published simulation-trained LPA-NN model can reliably estimate crystallite size from experimental patterns [3], and whether conventional physics can identify unsupported predictions. Our contribution is integration, physical interpretation and validation of established methods, rather than a new neural-network architecture.

## Physical principles and proposed product

We will refine the existing Python and Streamlit application with four tabs: Analyze My XRD, Physics Explorer, ML vs. Physics, and Validation. Its workflow is load data, confirm measurement conditions, and analyze a reflection.

Bragg’s law, 2d sin θ = nλ, relates peak position to interplanar spacing. Scherrer analysis gives D = Kλ/(βsize cos θ), with D in nm, θ half the measured 2θ angle, λ the wavelength, and β the 2θ FWHM in radians [1]. K = 0.9 is an adjustable illustrative convention. For pure Gaussian profiles, βsample² = βobserved² − βinstrument²; for pure Lorentzian profiles, βsample = βobserved − βinstrument. Mixed-profile deconvolution remains outside the validated scope.

For at least three distinct, identified same-phase reflections satisfying additive Lorentzian assumptions, Williamson–Hall analysis uses βsample cos θ = Kλ/D + 4ε sin θ to illustrate size–microstrain separation [2]. Invalid corrections or intercepts will be rejected. The simulator varies size, microstrain, wavelength, angle, resolution and noise to demonstrate competing broadening contributions.

CSV, TXT, XY and DAT uploads will be checked for units, sampling and numerical validity. Users must verify wavelength and geometry; material may remain unspecified. Fits, residuals, provenance and qualitative reliability categories will accompany results. Unsupported sizes will be withheld with an explanation. Comparisons with TEM, SEM and EBSD will distinguish coherent domains, imaged particles and orientation-defined grains.

## Quantitative validation

Four experiments support validation. Analytical synthetic peaks verify units, corrections and known-size recovery. A fixed-seed sensitivity grid measures how size, noise and instrument width affect fit errors and rejection rates. The primary ML benchmark evaluates the LPA-NN Size CNN architecture trained on new COD 9016714 + GSAS-II monoclinic ZrO₂ simulations. NIST SRM1979 ZnO provides a measured example for upload, fitting and interpretation [3–6].

The ZrO₂ benchmark uses simulator-assigned coherent-domain sizes as references. On 240 held-out simulated patterns, the CNN achieved 1.51 nm MAE, 2.31 nm RMSE and 2.30% mean absolute relative error. The test conditions use isotropic size broadening, zero microstrain and a fixed simulated Cu Kα₁ instrument profile. The NIST component designation and the unlabeled Spinel examples do not provide size ground truth for this benchmark.

## Feasibility and scope control

Preliminary work includes a four-tab MVP, 67 passing tests and a 135-fit sensitivity study. A synthetic 40 nm example recovers 40.05 nm. Real ZnO gives a Lorentzian FWHM of 0.05603°, but size remains withheld without instrument correction and size–strain separation. These are implementation checks, not experimental accuracy validation.

The original Spinel checkpoint runs on 126 unlabeled experimental patterns. A matching held-out set, complete training grid and instrument configuration remain missing. The quantitative ML deliverable uses the completed ZrO₂ simulation benchmark. Evaluation on the original SVQART split and validation on independently characterized experimental data remain future work [3,4]. The application offers physics analysis for uploads while experimental ML prediction remains disabled.

## Work plan and team responsibilities

| Member | Proposed technical responsibility |
|---|---|
| [Student A] | Physics, instrumental correction, simulator and analytical validation |
| [Student B] | LPA-NN audit, model/data compatibility and held-out evaluation if feasible |
| [Student C] | Upload workflow, Streamlit integration, end-to-end tests and packaging |

All members will share interpretation, literature review, final verification and the walkthrough. Actual contributions will be recorded separately.

Internal targets are November 25 for consolidated physics evidence, December 5 for documenting the ZrO₂ simulation benchmark, and December 10 for documentation and video preparation. Course submission dates are November 30 for the proposal and December 14 for final materials.

## Report outline and final deliverables

The README or Wiki will contain Abstract and Overview; Physical Background; Methods and User Instructions; Results and Validation; Limitations and Future Improvements; and References. Deliverables include code, dependencies, sample data, reproducible validation, team contributions, AI-use acknowledgment and a 10-minute video. The intended repository is USC-MASC534-FA26-XRD-Size-Strain-Detective; submission will include its URL and final commit.

## References

1. J. I. Langford and A. J. C. Wilson, “Scherrer after sixty years: A survey and some new results in the determination of crystallite size,” J. Appl. Cryst. 11, 102–113 (1978). https://doi.org/10.1107/S0021889878012844
2. G. K. Williamson and W. H. Hall, “X-ray line broadening from filed aluminium and wolfram,” Acta Metall. 1, 22–31 (1953). https://doi.org/10.1016/0001-6160(53)90006-6
3. A. Souesme, R. Guinebretière, O. Castelnau and A. Boulle, “High-throughput determination of crystallite size and microstrain from x-ray diffraction data with deep neural networks,” Mach. Learn.: Sci. Technol. 7, 025054 (2026). https://doi.org/10.1088/2632-2153/ae55f9 Original implementation: https://github.com/aboulle/LPA-NN
4. A. Boulle and A. Souesme, “Training and testing XRD dataset for crystallite size and microstrain determination using deep neural networks,” Recherche Data Gouv, V1 (2025). https://doi.org/10.57745/SVQART
5. J. P. Cline et al., “The Certification of Standard Reference Material 1979: Powder Diffraction Line Profile Standard for Crystallite Size Analysis,” J. Res. NIST 125, 125020 (2020). https://doi.org/10.6028/jres.125.020
6. M. H. Mendenhall, J. P. Cline and D. R. Black, “Diffraction data for SRM 1979,” National Institute of Standards and Technology (2020). https://doi.org/10.18434/M32269

AI assistance: OpenAI Codex assisted with software development, validation and proposal drafting. The team will review scientific claims, references and the final submission and document actual contributions.
