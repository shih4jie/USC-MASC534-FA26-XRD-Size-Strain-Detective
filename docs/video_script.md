# 10-minute walkthrough plan

Use the [screen-synced PDF](../output/pdf/XRD_Size_Strain_Detective_Final_Demo_Script.pdf) or the [editable English narration](../output/XRD_Size_Strain_Detective_Demo_Script.md). Follow each Traditional Chinese action cue where it appears in the narration, then read the English line below it.

| Recording time | Click or point | What to explain |
| --- | --- | --- |
| 00:00–00:50 | **Analyze My XRD** → **1 · Choose an XRD pattern** | A diffraction peak’s position and its width provide different information. Identify the goal, an apparent coherent-domain length from an XRD scan. |
| 00:50–02:05 | **Synthetic Gaussian single peak · 40 nm** → **Analyze** → **Confirm and analyze sample** | Point to **40.05 nm** at K = 0.900 and **34.58 nm** at K = 0.777. Both values use the same peak and the same assumed instrument width. |
| 02:05–03:10 | **Peak width to size** → **How this result was calculated** | Show the Gaussian correction with **0.10°** instrument FWHM, the Scherrer equation, and Bragg’s law using half the plotted angle. |
| 03:10–04:35 | **Guide and research tools** → **Show research tools** → **ML Demo** → **Physics simulator and synthetic parameter exploration** → **Physical regime** → **Size dominated** | Hold the angle and wavelength fixed. Change size **20 → 100 nm**, strain **0.0001 → 0.0030**, and instrument width **0.03 → 0.30°** one at a time. Use the **Observed** row to read each width because the plot axis rescales. |
| 04:35–06:05 | **Analyze My XRD** → **Change data** → **Measured ceria · Compare two Cu instruments** → **Analyze** → **Confirm and compare** | Review the two matched instrument references. Show **27.21 nm**, **27.81 nm**, and **0.60 nm** difference at K = 0.900, using **16 fitted reflections per instrument**. |
| 06:05–07:00 | **Fit and calibration details** → **Instrument** and **Reflection** | Point to the sample and annealed reference fits for reflection **111**. Discuss the residual and unresolved microstrain. The size difference compares two measurements of the same powder. |
| 07:00–08:20 | **Validation** → **Measured · Pt/C XRD and STEM** | Seven published pairs. At **0.22 m/s**, XRD shows **4.2 nm** and STEM shows **5.5 nm**. Mean STEM–XRD difference **0.64 nm**. Distinguish particles from coherent domains and identify the missing file-to-specimen mapping. |
| 08:20–09:25 | **Validation** → **Simulated · SVQART zirconia** → **Plots, training and error details** | **7,997** held-out simulations, **MAE 1.284 nm**, **RMSE 1.977 nm**. Experimental accuracy requires compatible measured scans with independent coherent-domain size references. |
| 09:25–10:00 | **Analyze My XRD** → **Change data** → **Upload your own pattern** | Close on the upload entry. Summarize the three things to report with a number, its method, instrument treatment, and main limitation. |

Recording sources include the [Cu ceria fit](ceria_cu_comparison.md), [Pt/C paper and Figure 3](https://doi.org/10.1002/smll.202511035), [Pt/C Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx), and [saved SVQART benchmark](../validation/results/lpa_nn_size_benchmark.json).

The walkthrough script and screen cues are ready for rehearsal. After recording and uploading, verify reviewer access and add the video link to the README.
