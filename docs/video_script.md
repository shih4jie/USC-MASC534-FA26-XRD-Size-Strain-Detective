# 10-minute walkthrough plan

Use the [speaking script and screen cues](../output/XRD_Size_Strain_Detective_Demo_Script.md).
Rehearse on the updated app with `massonbr.xy` available for the phase-screening
demonstration and the two-instrument Cu ceria example ready for comparison.
Validation shows the saved LPA-NN benchmark with the standard installation.
With the optional local checkpoint and test archive, also run one live example.

| Time | Demonstration and narration |
| --- | --- |
| 0:00–0:45 | Show Analyze My XRD. Ask what a broad peak can tell us about coherent-domain size. A coherent domain is a region over which diffraction stays phase coherent. An imaged particle or orientation-defined grain can contain several such domains. |
| 0:45–1:55 | Run the 40 nm example. Explain the Gaussian width correction, Scherrer’s equation and how Bragg’s law relates peak position to lattice spacing. |
| 1:55–3:10 | Upload the measured ceria scan and use the standard workflow. Verify its conditions and point out the four matching phase-reference peaks. Show the width-only outcome with peak isolation unconfirmed. |
| 3:10–4:20 | Use the simulator to change coherent-domain size, microstrain and instrument width. Track the observed width and explain why the three contributions matter. |
| 4:20–6:10 | Choose **Measured ceria · Compare two Cu instruments**. Explain how the Cu doublet is stronger at Le Mans and largely suppressed at Birmingham. Review the conditions and select **Confirm and compare**. Show the recorded apparent Scherrer sizes of 27.21 nm at Le Mans and 27.81 nm at Birmingham, a difference of 0.60 nm. |
| 6:10–6:35 | Explain the role of each instrument’s reference and why size becomes difficult to resolve when the sample contributes little extra broadening. Strain is unresolved in both sets of fitted widths. |
| 6:35–7:45 | Run the six-peak Lorentzian simulation. Explain the 56.48 nm Scherrer result and the 80.00 nm Williamson–Hall result with approximately 0.04% simulated microstrain. |
| 7:45–9:10 | Show the live LPA-NN example if the assets are available. Explain MAE 1.284 nm and RMSE 1.977 nm on the separate test set of 7,997 monoclinic ZrO₂ simulations. |
| 9:10–10:00 | Summarize what a user can report from a measured scan and describe the experimental reference data necessary to validate ML accuracy. |

Sources for recording include the [BM16 phase-screening scan](ceria_bm16_refinement.md),
[Cu ceria comparison](ceria_cu_comparison.md),
[SVQART benchmark](../validation/results/lpa_nn_size_benchmark.json),
[prediction plot](../validation/results/lpa_nn_size_benchmark.png),
[analytical checks](../validation/results/analytical.json),
and [sensitivity results](../validation/results/sensitivity.json).

**Recording pending.** After recording and uploading, verify the reviewer can
open the video and add its link to the README.
