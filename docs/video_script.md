# 10-minute walkthrough plan

Use the [screen-synced PDF](../output/pdf/XRD_Size_Strain_Detective_Final_Demo_Script.pdf) or the [editable English narration](../output/XRD_Size_Strain_Detective_Demo_Script.md). Follow each Traditional Chinese action cue where it appears in the narration, then read the English line below it.

The practice screen lets you download and upload the synthetic 40 nm teaching scan in one place. Keep a copy of [DEMO file.csv](../output/DEMO%20file.csv) handy for rehearsal.

| Recording time | Click or point | What to explain |
| --- | --- | --- |
| 00:00–00:40 | **Analyze My XRD** → **1 · Choose an XRD pattern** | Introduce the three-step workflow and the coherent-domain size it can estimate. Start with a downloadable practice scan. |
| 00:40–01:30 | **Data source** → **Practice upload · DEMO file.csv** → **Download DEMO file.csv** → **Upload** → **DEMO file.csv** → **degrees** → **Analyze** | Save the file if prompted, then upload that file on the same screen. Wait for the file name and **Choose file columns (optional)** before clicking **Analyze**. |
| 01:30–02:50 | **2 · Confirm conditions** → **Continue to analysis** → **Automatic multi-peak** → **Analyze** | Keep **1.540600 angstrom** (0.15406 nm). Use the synthetic **Powder θ–2θ scan**, **Gaussian** profile, and declared **0.1000°** instrument FWHM. Confirm both size and instrument assumptions, then keep only **39.9925°** and confirm isolation. |
| 02:50–03:40 | **Analysis results** → **Peak width to size** → **How this result was calculated** | The same fitted peak gives **40.05 nm** at K = 0.900 and **34.58 nm** at K = 0.777. Its assumed instrument width makes the size preliminary. Explain the Gaussian correction, Scherrer’s equation, and Bragg’s law. |
| 03:40–05:00 | **Guide and research tools** → **Show research tools** → **ML Demo** → **Physics simulator and synthetic parameter exploration** | At **Size dominated**, adjust size **20 → 100 nm**, strain **0.0001 → 0.0030**, and instrument width **0.03 → 0.30°** one at a time. Read **Observed** after each change because the plot rescales. |
| 05:00–06:25 | **Analyze My XRD** → **Change data** → **Measured ceria · Compare two Cu instruments** → **Analyze** → **Confirm and compare** | Review the matched instrument references. Show **27.21 nm**, **27.81 nm**, and the **0.60 nm** difference at K = 0.900. |
| 06:25–07:10 | **Fit and calibration details** → **Instrument** and **Reflection** | Point to both fits for reflection **111**, their residuals, and unresolved microstrain. The size difference compares two measurements of the same powder. |
| 07:10–08:25 | **Validation** → **Measured · Pt/C XRD and STEM** | At **0.22 m/s**, XRD shows **4.2 nm** and STEM shows **5.5 nm**. Across seven pairs, the mean difference is **0.64 nm**. Distinguish particle diameter from coherent-domain size. |
| 08:25–09:25 | **Validation** → **Simulated · SVQART zirconia** → **Plots, training and error details** | **7,997** held-out simulations, **MAE 1.284 nm**, **RMSE 1.977 nm**. Experimental accuracy requires compatible measured scans with independent coherent-domain size references. |
| 09:25–10:00 | **Analyze My XRD** → **Change data** → **Upload your own pattern** | Close on the upload entry. Summarize the three things to report with a number, its method, instrument treatment, and main limitation. |

Recording sources include the [Cu ceria fit](ceria_cu_comparison.md), [Pt/C paper and Figure 3](https://doi.org/10.1002/smll.202511035), [Pt/C Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx), and [saved SVQART benchmark](../validation/results/lpa_nn_size_benchmark.json).

The walkthrough script and screen cues are ready for rehearsal. After recording and uploading, verify reviewer access and add the video link to the README.
