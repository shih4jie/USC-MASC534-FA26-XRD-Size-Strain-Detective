# 10-minute walkthrough plan

Use the [screen-synced PDF](../output/pdf/XRD_Size_Strain_Detective_Final_Demo_Script.pdf) or the [editable English narration](../output/XRD_Size_Strain_Detective_Demo_Script.md). Follow each Traditional Chinese action cue where it appears in the narration, then read the English line below it.

Choose **DEMO file.csv · Built-in 40 nm example** in **Data source** to rehearse with the synthetic scan. [DEMO file.csv](../output/DEMO%20file.csv) is available as a separate reference copy.

| Recording time | Click or point | What to explain |
| --- | --- | --- |
| 00:00–00:40 | **Analyze My XRD** → **1 · Choose an XRD pattern** | Introduce the three-step workflow and coherent-domain size, using a built-in scan. |
| 00:40–01:20 | **Data source** → **DEMO file.csv · Built-in 40 nm example** → **Analyze** | Show the known 40 nm reference size. Wait for **2 · Confirm conditions**. |
| 01:20–02:50 | **2 · Confirm conditions** → **Continue to analysis** → **Review and choose peaks** → **Analyze** | Review **1.540600 angstrom**, **Powder θ–2θ scan**, **Gaussian**, and **Declared simplified constant width** at **0.1000°**. Check the three confirmations. Keep only **39.9925°**, confirm isolation below the graph, and wait for **Ready to analyze**. |
| 02:50–03:40 | **Analysis results** → **Peak width to size** | Point to **40.05 nm** at K = 0.900 and **34.58 nm** at K = 0.777. Point to the peak near **40°** and the corrected width **0.21107°**. Explain how Scherrer uses width and Bragg’s law uses position. |
| 03:40–05:00 | **Guide and research tools** → **Show research tools** → **ML Demo** → **Physics simulator and synthetic parameter exploration** | From **Size dominated**, move the three sliders one at a time toward **100 nm**, **0.0030**, and **0.30°**. Wait for the table to update. The rehearsal gave **Observed** values of **0.4239°**, **0.0901°**, **0.2658°**, and **0.3997°**. Use rounded figures when speaking. |
| 05:00–06:25 | **Analyze My XRD** → **Change data** → **Measured ceria · Compare two Cu instruments** → **Analyze** → **Confirm and compare** | Review the matched instrument references. Show **27.21 nm**, **27.81 nm**, and the **0.60 nm** difference at K = 0.900. |
| 06:25–07:10 | Stay on **3 · Compare Cu ceria sizes**. Point to **Absolute size difference 0.60 nm**, **Microstrain not resolved**, and **Preliminary estimates**. | Read **27.21 nm** and **27.81 nm**. The sharp references estimate each instrument’s contribution to peak width. Close agreement on one powder can coexist with shared bias. An independent coherent-domain reference is needed to check accuracy. |
| 07:10–08:25 | **Validation** → **Measured · Pt/C XRD and STEM** | At **0.22 m/s**, XRD shows **4.2 nm** and STEM shows **5.5 nm**. Across seven pairs, the mean difference is **0.64 nm**. Distinguish particle diameter from coherent-domain size. |
| 08:25–09:25 | **Validation** → **Simulated · SVQART zirconia** → **Plots, training and error details** | **7,997** held-out simulations, **MAE 1.284 nm**, **RMSE 1.977 nm**. Experimental accuracy requires compatible measured scans with independent coherent-domain size references. |
| 09:25–10:00 | **Analyze My XRD** → **Change data** → **Upload your own pattern** | Close on the upload entry. Summarize the three things to report with a number, its method, instrument treatment, and main limitation. |

Recording sources include the [Cu ceria fit](ceria_cu_comparison.md), [Pt/C paper and Figure 3](https://doi.org/10.1002/smll.202511035), [Pt/C Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx), and [saved SVQART benchmark](../validation/results/lpa_nn_size_benchmark.json).

The walkthrough script and screen cues are ready for rehearsal. After recording and uploading, verify reviewer access and add the video link to the README.
