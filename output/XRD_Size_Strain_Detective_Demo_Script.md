# XRD Size–Strain Detective

## 10-minute browser demo · English narration and Traditional Chinese screen cues

**Before recording / 錄影前**

- 在公開網站開啟新的 **Analyze My XRD** 工作階段，回到頁首。開始時只看得到 **Analyze My XRD** 頁籤。錄影時直接選內建的 **40 nm** 合成圖譜。
- 中文提示是操作，英文是照念旁白。每頁左上方是錄影時間。提前念完就停在該段結果，讓觀眾看清楚，到下一段的時間再切畫面。

## 00:00–00:40 · What can a broad XRD peak tell us?

**畫面操作**　從 **XRD Crystallite Size Analyzer** 首頁開始。指 **Analyze My XRD** 和 **1 · Choose an XRD pattern**。依序指向上方 **1 Choose data → 2 Confirm conditions → 3 Analyze**，再指 **Data source**，先別點。

**English narration**

**【指向】頁名、Analyze My XRD 與第 1 步。**

Welcome to XRD Size–Strain Detective. I’m on **Analyze My XRD** in the **XRD Crystallite Size Analyzer**. Here is **1 · Choose an XRD pattern**. When a diffraction peak is broad, how much of that width comes from the material?

**【依序指向】1、2、3，再指 Data source。**

The workflow has three steps, **1 Choose data**, **2 Confirm conditions**, and **3 Analyze**. We’ll start with a built-in scan under **Data source**. The result estimates the size of a coherent domain, a region of the lattice that diffracts together.

## 00:40–01:20 · Load the built-in demonstration scan

**畫面操作**　在 **Data source** 選 **DEMO file.csv · Built-in 40 nm example**，指向 **Built-in synthetic scan with a 40 nm reference size**，再按 **Analyze**。等 **2 · Confirm conditions** 出現。

**English narration**

**【選擇並指向】Data source → DEMO file.csv · Built-in 40 nm example，指 40 nm 參考尺寸。**

In **Data source**, I’ll select **DEMO file.csv · Built-in 40 nm example**. This is a synthetic scan with a known coherent-domain size of **40 nm**. A known size lets us check how the analysis works under the stated assumptions.

**【點擊並等候】Analyze → 2 · Confirm conditions。**

I’ll click **Analyze** to load the built-in scan. When **2 · Confirm conditions** opens, I’ll check the demo settings before fitting the peak.

## 01:20–02:50 · Confirm the conditions, select one peak, and analyze

**畫面操作**　確認預填的 **1.540600 angstrom**、**Powder θ–2θ scan**、**Gaussian**、**Declared simplified constant width** 和 **0.1000°**。勾選三項確認。等 **Ready to continue**，按 **Continue to analysis**。在 **Review and choose peaks** 保留 **39.9925°**，捲到圖下方勾選峰分離。等 **Ready to analyze**，再按 **Analyze**。

**English narration**

**【確認並勾選】保留 1.540600 angstrom，再確認波長與角度單位。**

In **2 · Confirm conditions**, I’ll keep **Wavelength** at **1.540600** and **Wavelength unit** at **angstrom**. That’s **0.15406 nm**. I’ll check **I verified the wavelength and angular units for this measurement**.

**【核對預填】Powder θ–2θ scan、Gaussian。**

Under **Measurement geometry**, the demo uses **Powder θ–2θ scan**. I’ll keep the **Pure peak profile** at **Gaussian**.

**【核對預填】Declared simplified constant width 和 0.1000°。**

**Instrument broadening information** is set to **Declared simplified constant width**. The demo assumes **0.1000°** for **Instrument FWHM at this reflection (2theta degrees)**.

**【勾兩項並繼續】確認峰形、儀器及尺寸主導。看到 Ready to continue 再按 Continue to analysis。**

I’ll check **I reviewed the peak shape and instrument broadening above** and **Assume size is the main cause of sample peak broadening**. When I see **Ready to continue**, I’ll click **Continue to analysis**.

**【選峰】保留 Automatic multi-peak，只留 39.9925° 的主峰。**

I’ll keep **Automatic multi-peak**. In **Review and choose peaks**, I’ll keep only **39.9925°** under **Candidate peaks to include**. That’s the main peak near **40°**.

**【捲到圖下方】勾選峰分離確認。看到 Ready to analyze 再按 Analyze。**

Below the graph, I’ll check **I checked that each selected peak is separate and has no unresolved doublet**. Once I see **Ready to analyze**, I’ll click **Analyze**.

## 02:50–03:40 · Read the size and the corrected peak width

**畫面操作**　在 **Analysis results** 指 **Scherrer** 的 **40.05 nm**、另一個 K 的 **34.58 nm**，再指 **Preliminary estimate**。往下捲至圖旁的 **Peak width to size**，指校正峰寬及公式，在同一區塊說明峰寬和峰位給出的資訊。

**English narration**

**【指向】Scherrer 主結果 40.05 nm、另一個 K 的 34.58 nm，以及 Preliminary estimate。**

In **Analysis results**, **Scherrer** gives **40.05 nm** at **K = 0.900**. The same peak gives **34.58 nm** at **K = 0.777**. The size is a **Preliminary estimate** because the instrument width is assumed.

**【往下捲並指向】先指圖上 40° 的峰，再指 Peak width to size 的 Corrected 0.21107° 和公式。**

The peak at about **40°** tells us about lattice spacing through Bragg’s law. Under **Peak width to size**, Gaussian correction gives **0.21107°**. We subtract the squared instrument width from the squared observed width and take the square root. Scherrer uses the corrected width in radians to estimate coherent-domain size.

## 03:40–05:00 · See size, strain, and instrument broadening separately

**畫面操作**　展開 **Guide and research tools**，開啟 **Show research tools**。回頁首點 **ML Demo**，展開 **Physics simulator and synthetic parameter exploration**。保留 **Size dominated**、**Gaussian**、**40°**、**0.15406 nm** 與噪聲 **0**。一次移動一個滑桿，放開後等表格更新。用 **Observed** 那列比較，滑桿接近目標即可，英文讀約值。

**English narration**

**【展開】Guide and research tools → 開啟 Show research tools → 回頁首點 ML Demo。**

I’ll open **Guide and research tools**, turn on **Show research tools**, and go back to the top to click **ML Demo**.

**【展開】Physics simulator and synthetic parameter exploration。保留 Size dominated 與 Gaussian，捲到第一張圖下方。**

I’ll open **Physics simulator and synthetic parameter exploration**. With **Size dominated** and **Gaussian**, the **Observed** row starts at about **0.424 degrees**.

**【調尺寸】Coherent domain size (nm) 移到約 100。放開後看 Observed。試跑值 0.0901°。**

I’ll raise the **Coherent domain size** from twenty to about a hundred nanometers. The peak narrows to about **0.09 degrees**.

**【調微應變】Microstrain (dimensionless) 移到約 0.0030。放開後看 Observed。試跑值 0.2658°。**

Next I’ll raise **Microstrain** to about **0.003**. Variation in lattice spacing broadens the peak to about **0.27 degrees**.

**【調儀器並指表】Instrument FWHM (2theta degrees) 移到約 0.30°。放開後看 Observed。試跑值 0.3997°。**

I’ll raise **Instrument FWHM** to about **0.30 degrees**. The observed width is now about **0.40 degrees**. The table shows how size, strain, and the instrument can all affect one peak.

## 05:00–06:25 · Compare measured ceria on two Cu instruments

**畫面操作**　點 **Analyze My XRD**。必要時在上一個結果往下找到 **Change data**。回到 **Data source**，選 **Measured ceria · Compare two Cu instruments** → **Analyze**。在 **2 · Confirm conditions** 指平板 Bragg–Brentano 幾何及 **1.5406 Å / 1.5444 Å**，再指 **0.48** 和 **0.016**。勾選 **I reviewed the published conditions and the matched reference scans** → **Confirm and compare**。在 **3 · Compare Cu ceria sizes** 停在 **Recorded refinement**、**27.21 nm**、**27.81 nm**，捲至 **Absolute size difference 0.60 nm**。

**English narration**

**【回頁籤並換資料】Analyze My XRD → Change data，選雙 Cu 鈰氧化物範例，按 Analyze。**

I’ll return to **Analyze My XRD**, scroll down, and click **Change data**. In **Data source**, I’ll choose **Measured ceria · Compare two Cu instruments**, then click **Analyze**.

**【指向條件】Bragg–Brentano、兩個波長與兩組比例。**

On **2 · Confirm conditions**, both scans use flat-plate Bragg–Brentano geometry. Here are the copper wavelengths, **1.5406 Å** and **1.5444 Å**. Le Mans has a second-line intensity ratio of **0.48**, while Birmingham has **0.016**. The fits account for both lines and use each instrument’s own annealed reference.

**【勾選並點擊】勾 I reviewed the published conditions and the matched reference scans。等 Confirm and compare 可按再點。**

I’ll check **I reviewed the published conditions and the matched reference scans**, then click **Confirm and compare**.

**【指向結果並下捲】27.21、27.81 nm，接著指 0.60 nm。**

On **3 · Compare Cu ceria sizes**, **Recorded refinement** marks the saved fits. The main **Scherrer** estimates at **K = 0.900** are **27.21 nm** for **Le Mans** and **27.81 nm** for **Birmingham**. I’ll scroll to **Absolute size difference 0.60 nm**.

## 06:25–07:10 · Read what the Cu comparison means

**畫面操作**　留在 **3 · Compare Cu ceria sizes**。指向上一段已捲到的 **Absolute size difference 0.60 nm**，口頭回顧 **27.21 nm** 和 **27.81 nm**。指 **Microstrain not resolved**、**Preliminary estimates** 和下方參考掃描的說明。

**English narration**

**【停在同一結果頁】指 0.60 nm，口頭回顧 27.21 nm 和 27.81 nm。**

**Le Mans** and **Birmingham** measured the same powder. Their estimates, **27.21 nm** and **27.81 nm**, differ by **0.60 nm**. That shows how closely the instruments agree here.

**【指向差值上下】先指差值上方 Microstrain not resolved，再指下方黃色 Preliminary estimates 和參考掃描說明。**

Each instrument used its own sharp reference scan to estimate its contribution to peak width. **Microstrain not resolved** is one reason the app says **Preliminary estimates**. Both estimates could still share a bias. To check their accuracy, we would need an independent coherent-domain size for this powder.

## 07:10–08:25 · Compare published XRD and STEM numbers

**畫面操作**　在頁首點 **Validation**。於 **Validation dataset** 選 **Measured · Pt/C XRD and STEM**。指向 **Seven measured Pt/C samples** 和 **0.14 W**。指表格 **0.22 m/s** 那列的 **XRD domain 4.2 nm** 和 **STEM particle 5.5 nm**，接著指表下 **0.64 nm on average** 和 **Published comparison** 的配對限制。

**English narration**

**【回頁首點擊】Validation，選 Pt/C 的 XRD 和 STEM 比較。**

I’ll return to the top and click **Validation**. Under **Validation dataset**, I’ll select **Measured · Pt/C XRD and STEM**.

**【指向】7 組樣品、0.14 W，再指 0.22 m/s 那一列。**

The table shows **Seven measured Pt/C samples**, all prepared at **0.14 W**. Look at **0.22 m/s** under **Laser speed (m/s)**. **XRD domain (nm)** gives **4.2 nm**, while **STEM particle (nm)** gives **5.5 nm**.

**【指向表下】0.64 nm on average 和 Published comparison。**

Below the table, the STEM values are larger in all seven, by **0.64 nm on average**. STEM measures particle diameter, and a particle can contain multiple coherent domains. In **Published comparison**, the app explains that the public archive lacks a specimen-to-file mapping. A file-level test would need that mapping and an independent coherent-domain reference.

## 08:25–09:25 · Read the saved LPA-NN benchmark

**畫面操作**　保持 **Validation**，將 **Validation dataset** 改為 **Simulated · SVQART zirconia**。停在 **LPA-NN Size · Official SVQART V1 test set**，依序指 **7,997 held-out patterns**、**MAE 1.284 nm**、**RMSE 1.977 nm** 和 **Simulation results only**。展開 **Plots, training and error details**，指預測值和模擬參考值的對照圖。

**English narration**

**【切換資料集】留在 Validation，選 SVQART zirconia。**

I’ll stay in **Validation** and change **Validation dataset** to **Simulated · SVQART zirconia**.

**【逐項指向】7,997、MAE、RMSE，以及模擬限制。**

Here is **LPA-NN Size · Official SVQART V1 test set**, with **7,997 held-out patterns**. The results are **MAE 1.284 nm** and **RMSE 1.977 nm**. RMSE gives larger errors more weight. The note reads **Simulation results only**.

**【展開並指圖】點 Plots, training and error details，指左圖 Predicted size 對 Simulated size。**

I’ll expand **Plots, training and error details**. The left plot compares **Predicted size** with **Simulated size**. To check measured zirconia, we would need compatible scans, documented conditions, and independent coherent-domain size references.

## 09:25–10:00 · Close on the upload workflow

**畫面操作**　點 **Analyze My XRD** → **Change data**，在 **Data source** 選 **Upload your own pattern**。停在 **1 · Choose an XRD pattern**，最後用游標依序指上方 **1、2、3** 步驟。

**English narration**

**【回主頁籤並換資料】Analyze My XRD → Change data，選上傳自己的圖譜。**

I’ll return to **Analyze My XRD**, click **Change data**, and select **Upload your own pattern** under **Data source**.

**【停在第一步並依序指向】選資料、確認條件、分析。**

On **1 · Choose an XRD pattern**, the three steps are **1 Choose data**, **2 Confirm conditions**, and **3 Analyze**. When you report a size, include the method, how you treated instrument broadening, and the main limitation. Thank you.

## Recording references / 錄影核對資料

- Project methods and files. [README](../README.md) · [Synthetic upload CSV](DEMO%20file.csv) · [Teaching example settings](../examples/synthetic_40nm_gaussian.json)
- Cu sample and instrument references. [Cu ceria comparison](../docs/ceria_cu_comparison.md) · [Round-robin source data](https://mysite.du.edu/~balzar/s-s_rr.htm)
- Published Pt/C measurements. [Paper and Figure 3](https://doi.org/10.1002/smll.202511035) · [Supporting Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx)
- Held-out LPA-NN metrics. [Benchmark JSON](../validation/results/lpa_nn_size_benchmark.json) · [Prediction CSV](../validation/results/lpa_nn_size_predictions.csv) · [Official SVQART data](https://doi.org/10.57745/SVQART)
