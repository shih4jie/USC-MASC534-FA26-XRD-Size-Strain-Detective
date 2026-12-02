# 10-minute walkthrough plan

Assign speakers after confirming the team roster. Rehearse with the measured
ceria sample available locally and the published LPA-NN benchmark visible in
Validation. If the optional model files are available, check live inference on
one official test pattern before recording. The saved benchmark and plot work
with the standard app installation.

| Time | Demonstration and narration |
| --- | --- |
| 0:00–0:45 | Show Analyze My XRD. Ask what a broad peak can tell us about coherent-domain size. A coherent domain is a region over which diffraction stays phase coherent. An imaged particle or orientation-defined grain can contain several such domains. |
| 0:45–2:15 | Explain Bragg’s law and the Scherrer equation. Identify θ as half the measured 2θ and use FWHM in radians on the 2θ axis. Show when Gaussian variance subtraction or Lorentzian width subtraction applies. Explain how strain and instrument resolution can also broaden a peak. |
| 2:15–3:30 | Turn on Show research tools and open the physics simulator in ML Demo. Change domain size, microstrain and instrument width. Predict how the peak will change before adjusting each control. Point to the contribution table and discuss why a single reflection needs a size-dominance assumption. |
| 3:30–5:30 | In Analyze My XRD, load the measured ESRF BM16 ceria pattern. Confirm the reported 0.39982 Å wavelength, capillary geometry and size-only model. Show the matched annealed reference and fit diagnostics. The Scherrer median is 30.25 nm and the GSAS-II refinement is 24.63 nm. Label the GSAS-II result as recorded if the standard app is in use. Explain the 20.48% symmetric difference and how the size-only assumption and different profile definitions affect the estimates. |
| 5:30–7:45 | In Validation, show the official SVQART V1 test results for the LPA-NN Size architecture retrained on the authors’ monoclinic ZrO₂ simulations. Explain MAE 1.284 nm and RMSE 1.977 nm on 7,997 simulations. Open Plots, training and error details for the prediction plot, residuals and mean absolute relative error 2.965%. Describe checkpoint selection on the internal validation split. If the optional model files are present, show one live prediction in ML Demo. State that all references for this benchmark come from the simulator. |
| 7:45–9:00 | Show the analytical 40 nm case and the accepted and rejected cases in the sensitivity study. Explain the difference between benchmark residual spread and a sample standard deviation from repeated measurements of the same specimen. Compare the information obtained by XRD, TEM/SEM and EBSD. |
| 9:00–10:00 | Summarize what has been verified. The held-out benchmark evaluates simulated monoclinic ZrO₂, and ceria demonstrates the measured physics workflow. Establishing experimental LPA-NN accuracy needs compatible measured ZrO₂ with independent coherent-domain references. Show the README, setup instructions, validation files and the team’s actual contribution record. |

Sources for recording include the [ceria methods and fit](ceria_bm16_refinement.md),
[SVQART benchmark](../validation/results/lpa_nn_size_benchmark.json),
[prediction plot](../validation/results/lpa_nn_size_benchmark.png),
[analytical checks](../validation/results/analytical.json),
and [sensitivity results](../validation/results/sensitivity.json).

**Recording pending.** After recording and uploading, verify the reviewer can
open the video and add its link to the README.
