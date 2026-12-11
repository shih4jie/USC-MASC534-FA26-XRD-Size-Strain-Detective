# XRD Size–Strain Detective

## 10-minute browser demo · English narration and Traditional Chinese screen cues

**Before recording / 錄影前**

- 在最新版網頁打開 **Analyze My XRD**。確認 **Synthetic Gaussian single peak · 40 nm** 的結果同時顯示 **34.58 nm** 和 **40.05 nm**，並確認 **Validation** 有 **Measured · Pt/C XRD and STEM**。
- 將 **Show research tools** 關閉，回到頁首，關閉個人分頁與通知。每行【中文操作】之後接要朗讀的英文。按提示操作，同時念下方英文；切換畫面後留一拍，讓觀眾讀到數字。
- 錄影前試跑 **Measured ceria · Compare two Cu instruments**。若示範時載入失敗，切到同一流程的已驗證畫面，念「Here is the saved comparison for these same two published scans.」

## 00:00–00:50 · What can a broad XRD peak tell us?

**畫面操作**　從 **XRD Crystallite Size Analyzer** 首頁開始。指 **Analyze My XRD** 和 **1 · Choose an XRD pattern**。依序指向上方 **1 Choose data → 2 Confirm conditions → 3 Analyze**，再指 **Data source**，先別點。

**English narration**

**【指向】頁名與 Analyze My XRD。**

Welcome to XRD Size–Strain Detective, developed for USC MASC 534. I’m on **Analyze My XRD** in the **XRD Crystallite Size Analyzer**. Here’s **1 · Choose an XRD pattern**. When a diffraction peak is broad, how much width comes from the material, and how much comes from the instrument?

**【依序指向】1、2、3，再指 Data source，先不點。**

Here are the three steps, **1 Choose data**, **2 Confirm conditions**, and **3 Analyze**. In **Data source**, I can upload a scan or use an example. We’ll estimate a coherent-domain size, the length of a region that diffracts together. One particle can contain several domains.

## 00:50–02:05 · Analyze the 40 nm teaching example

**畫面操作**　在 **Data source** 選 **Synthetic Gaussian single peak · 40 nm** → **Analyze**。在 **2 · Confirm conditions** 指 **0.15406 nm**、**0.1°** 和 **zero microstrain**，再點 **Confirm and analyze sample**。停在 **3 · Result** 的 **Scherrer** 卡片。先指主結果 **40.05 nm**，再指 **Scherrer shape factor comparison** 裡的 **K = 0.777 · 34.58 nm** 和 **K = 0.900 · 40.05 nm**。最後指 **Preliminary estimate**。

**English narration**

**【點擊】Data source，選 40 nm 合成單峰，按 Analyze。**

I’ll open **Data source**, select **Synthetic Gaussian single peak · 40 nm**, and click **Analyze**.

**【指向並確認】波長、儀器峰寬、零微應變，按 Confirm and analyze sample。**

On **2 · Confirm conditions**, I’ll check the wavelength of **0.15406 nm**, the assumed Gaussian instrument width of **0.1°**, and **zero microstrain**. Now I’ll click **Confirm and analyze sample**.

**【指向】Scherrer 主結果、兩個 K 值、Preliminary estimate。**

In **3 · Result**, the **Scherrer** card shows **40.05 nm**. Under **Scherrer shape factor comparison**, **K = 0.777** gives **34.58 nm**, and **K = 0.900** gives **40.05 nm**. Both use the same peak and instrument width. The generator used 0.900, while 0.777 was fitted to metal XRD references. The assumed instrument width is why this says **Preliminary estimate**.

## 02:05–03:10 · Follow the peak width through the equations

**畫面操作**　在同一頁往下捲到 **Peak width to size**。指 **0.10°** 的儀器峰寬、校正後峰寬，再指回 **40.05 nm**。展開 **How this result was calculated**，先指 Scherrer 公式，再指 Bragg 定律和 **2θ** 軸。

**English narration**

**【往下捲並指向】Peak width to size。依序指觀測、儀器、校正後峰寬，再指 40.05 nm。**

I’ll scroll to **Peak width to size** and point to **Observed**, **Instrument**, and **Corrected**. For a Gaussian peak, I square the observed width and the **0.10°** instrument width. I subtract the second square from the first, then take the square root. The corrected width enters the size equation in radians, giving **40.05 nm**. A narrower corrected peak gives a larger domain when the other inputs are fixed.

**【展開並指向】計算細節、Scherrer、Bragg、2θ 軸。**

I’ll expand **How this result was calculated** and point to **Peak width — Scherrer size**, then **Peak position — Bragg’s law**. Bragg’s law uses peak position to determine lattice spacing. On the **2θ (degrees)** axis above, theta is half the plotted angle.

## 03:10–04:35 · See size, strain, and instrument broadening separately

**畫面操作**　在頁底展開 **Guide and research tools**，開啟 **Show research tools**。回到頁首，點 **ML Demo** → **Physics simulator and synthetic parameter exploration**。選 **Size dominated**，保持 **Gaussian**、反射位置 **40°** 及波長 **0.15406 nm**。依序將 **Coherent domain size (nm)** 從 **20** 改為 **100**、**Microstrain (dimensionless)** 從 **0.0001** 改為 **0.0030**、**Instrument FWHM (2theta degrees)** 從 **0.03** 改為 **0.30**。每次只調一項，指表格 **Observed**。

**English narration**

**【往頁底捲】展開 Guide and research tools，開啟 Show research tools。**

At the bottom, I’ll expand **Guide and research tools** and turn on **Show research tools**.

**【回頁首點擊】ML Demo，展開物理模擬器。**

Back at the top, I’ll click **ML Demo** and expand **Physics simulator and synthetic parameter exploration**.

**【選擇與確認】Size dominated、Gaussian、0.15406 nm、40°；噪聲維持 0。**

I’ll select **Size dominated** under **Physical regime**. I’ll keep **Convolution profile** at **Gaussian**, **Explorer wavelength (nm)** at **0.15406 nm**, **Reflection position (2theta degrees)** at **40°**, and **Noise sigma / amplitude** at zero.

**【往下捲並指表格】Observed 起始峰寬 0.424°。**

I’ll scroll to **Observed**. The starting width is **0.424°** on the two-theta axis.

**【回到滑桿並調整】尺寸 20 → 100 nm；回表格指 Observed 的 0.090°。**

Back at the sliders, I’ll move **Coherent domain size (nm)** from **20** to **100**. The **Observed** row now reads **0.090°**.

**【調整微應變】0.0001 → 0.0030；回表格指 Observed 的 0.266°。**

I’ll raise **Microstrain (dimensionless)** from **0.0001** to **0.0030**. Microstrain reflects variation in lattice spacing. Back in **Observed**, the width is **0.266°**.

**【調整儀器峰寬】0.03° → 0.30°；回表格指 Observed 的 0.400°。**

I’ll raise **Instrument FWHM (2theta degrees)** from **0.03°** to **0.30°**, then return to **Observed**. The width is **0.400°**. A single peak width can reflect several effects. The plot rescales, so I’m reading the table.

## 04:35–06:05 · Compare measured ceria on two Cu instruments

**畫面操作**　點 **Analyze My XRD**。必要時在上一個結果往下找到 **Change data**。回到 **Data source**，選 **Measured ceria · Compare two Cu instruments** → **Analyze**。在 **2 · Confirm conditions** 指平板 Bragg–Brentano 幾何及 **1.5406 Å / 1.5444 Å**，再指 **0.48** 和 **0.016**。勾選 **I reviewed the published conditions and the matched reference scans** → **Confirm and compare**。在 **3 · Compare Cu ceria sizes** 停在 **Recorded refinement**、**27.21 nm**、**27.81 nm**，捲至 **Absolute size difference 0.60 nm**。

**English narration**

**【回頁籤並換資料】Analyze My XRD → Change data，選雙 Cu 鈰氧化物範例，按 Analyze。**

I’ll return to **Analyze My XRD**, scroll down, and click **Change data**. In **Data source**, I’ll choose **Measured ceria · Compare two Cu instruments**, then click **Analyze**.

**【指向條件】Bragg–Brentano、兩個波長與兩組比例。**

On **2 · Confirm conditions**, both scans use flat-plate Bragg–Brentano geometry. Here are the copper wavelengths, **1.5406 Å** and **1.5444 Å**. Le Mans has a second-line intensity ratio of **0.48**, while Birmingham has **0.016**. The fits account for both lines and use each instrument’s own annealed reference.

**【勾選並點擊】確認量測條件與配對參考，按 Confirm and compare。**

I’ll check **I reviewed the published conditions and the matched reference scans**, then click **Confirm and compare**.

**【指向結果並下捲】27.21、27.81 nm，接著指 0.60 nm。**

On **3 · Compare Cu ceria sizes**, **Recorded refinement** marks the saved fits. The main **Scherrer** estimates at **K = 0.900** are **27.21 nm** for **Le Mans** and **27.81 nm** for **Birmingham**. I’ll scroll to **Absolute size difference 0.60 nm**. This is agreement on one powder. Absolute accuracy needs an independent coherent-domain reference.

## 06:05–07:00 · Check what the measured fit supports

**畫面操作**　展開 **Fit and calibration details**。在 **Instrument** 選 **Le Mans**，在 **Reflection** 選 **111**。指圖上的 **S1 · Broadened sample**、**S2 · Annealed reference** 和下方殘差線，再指 **16 usable reflections**、樣品 **Rwp 3.46%** 以及微應變未解析的說明。

**English narration**

**【展開與選擇】Fit and calibration details，選 Le Mans 和 111。**

I’ll expand **Fit and calibration details**. Under **Instrument**, I’ll select **Le Mans**. Under **Reflection**, I’ll choose **111**.

**【指向】左右兩圖，再指下方殘差。**

Here is **S1 · Broadened sample**, and here is **S2 · Annealed reference**. The **Observed − fit (counts)** traces below show the residuals. A small width error matters more when the sample peak is nearly as narrow as its reference.

**【回捲並指向】16 個反射、Rwp 3.46%、微應變說明。**

I’ll scroll back to **16 usable reflections** and **Sample Rwp 3.46%** for Le Mans. That describes profile agreement. The discussion below says the strain trend was unresolved. This limits how confidently we interpret the apparent size.

## 07:00–08:20 · Compare published XRD and STEM numbers

**畫面操作**　在頁首點 **Validation**。於 **Validation dataset** 選 **Measured · Pt/C XRD and STEM**。指向 **Seven measured Pt/C samples** 和 **0.14 W**。指表格 **0.22 m/s** 那列的 **XRD domain 4.2 nm** 和 **STEM particle 5.5 nm**，接著指表下 **0.64 nm on average** 和 **Published comparison** 的配對限制。

**English narration**

**【回頁首點擊】Validation，選 Pt/C 的 XRD 和 STEM 比較。**

I’ll return to the top and click **Validation**. Under **Validation dataset**, I’ll select **Measured · Pt/C XRD and STEM**.

**【指向】7 組樣品、0.14 W，再指 0.22 m/s 那一列。**

The table shows **Seven measured Pt/C samples**, all prepared at **0.14 W**. Look at **0.22 m/s** under **Laser speed (m/s)**. **XRD domain (nm)** gives **4.2 nm**, while **STEM particle (nm)** gives **5.5 nm**.

**【指向表下】0.64 nm on average 和 Published comparison。**

Below the table, the STEM values are larger in all seven, by **0.64 nm on average**. STEM measures particle diameter, and a particle can contain multiple coherent domains. In **Published comparison**, the app explains that the public archive lacks a specimen-to-file mapping. A file-level test would need that mapping and an independent coherent-domain reference.

## 08:20–09:25 · Read the saved LPA-NN benchmark

**畫面操作**　保持 **Validation**，將 **Validation dataset** 改為 **Simulated · SVQART zirconia**。停在 **LPA-NN Size · Official SVQART V1 test set**，依序指 **7,997 held-out patterns**、**MAE 1.284 nm**、**RMSE 1.977 nm** 和 **Simulation results only**。展開 **Plots, training and error details**，指預測值和模擬參考值的對照圖。

**English narration**

**【切換資料集】留在 Validation，選 SVQART zirconia。**

I’ll stay in **Validation** and change **Validation dataset** to **Simulated · SVQART zirconia**.

**【逐項指向】7,997、MAE、RMSE，以及模擬限制。**

Here is **LPA-NN Size · Official SVQART V1 test set**, with **7,997 held-out patterns**. The results are **MAE 1.284 nm** and **RMSE 1.977 nm**. RMSE gives larger errors more weight. The note reads **Simulation results only**.

**【展開並指圖】預測值對照模擬參考值。**

I’ll expand **Plots, training and error details** and point to the comparison of predicted sizes with the simulator’s reference sizes. To check measured zirconia, we would need compatible scans, documented conditions, and independent coherent-domain size references.

## 09:25–10:00 · Close on the upload workflow

**畫面操作**　點 **Analyze My XRD** → **Change data**，在 **Data source** 選 **Upload your own pattern**。停在 **1 · Choose an XRD pattern**，最後用游標依序指上方 **1、2、3** 步驟。

**English narration**

**【回主頁籤並換資料】Analyze My XRD → Change data，選上傳自己的圖譜。**

I’ll return to **Analyze My XRD**, click **Change data**, and select **Upload your own pattern** under **Data source**.

**【停在第一步並依序指向】選資料、確認條件、分析。**

On **1 · Choose an XRD pattern**, the three steps are **1 Choose data**, **2 Confirm conditions**, and **3 Analyze**. When you report a size, include the method, how you treated instrument broadening, and the main limitation. Thank you.

## Recording references / 錄影核對資料

- Project methods and files. [README](../README.md) · [Teaching example settings](../examples/synthetic_40nm_gaussian.json)
- Cu sample and instrument references. [Cu ceria comparison](../docs/ceria_cu_comparison.md) · [Round-robin source data](https://mysite.du.edu/~balzar/s-s_rr.htm)
- Published Pt/C measurements. [Paper and Figure 3](https://doi.org/10.1002/smll.202511035) · [Supporting Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx)
- Held-out LPA-NN metrics. [Benchmark JSON](../validation/results/lpa_nn_size_benchmark.json) · [Prediction CSV](../validation/results/lpa_nn_size_predictions.csv) · [Official SVQART data](https://doi.org/10.57745/SVQART)
