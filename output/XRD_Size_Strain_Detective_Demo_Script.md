# XRD Size–Strain Detective

## 10-minute browser demo · English narration and Traditional Chinese screen cues

**Before recording / 錄影前**

- 在最新版網頁打開 **Analyze My XRD**。確認 **Synthetic Gaussian single peak · 40 nm** 的結果同時顯示 **34.58 nm** 和 **40.05 nm**，並確認 **Validation** 有 **Measured · Pt/C XRD and STEM**。
- 將 **Show research tools** 關閉，回到頁首，關閉個人分頁與通知。只朗讀英文段落，中文留作點擊和指示用。每次更換畫面後留一拍，讓觀眾讀到數字。
- 錄影前試跑 **Measured ceria · Compare two Cu instruments**。若示範時載入失敗，切到同一流程的已驗證畫面，念「Here is the saved comparison for these same two published scans.」

## 00:00–00:50 · What can a broad XRD peak tell us?

**畫面操作**　從 **XRD Crystallite Size Analyzer** 首頁開始。指 **Analyze My XRD** 和 **1 · Choose an XRD pattern**。依序指向上方 **1 Choose data → 2 Confirm conditions → 3 Analyze**，再指 **Data source**，先別點。

**English narration**

Welcome to XRD Size–Strain Detective, developed for USC MASC 534. Imagine you collect a powder diffraction scan and see a broad peak. How much of the width comes from the material, and how much comes from the instrument? That distinction matters before we put a size in a report. Here we estimate a coherent-domain size. A domain is a region of the lattice that diffracts coherently, and one particle can contain several domains. I’ll start with a simulated peak, compare two measurements of the same powder, and then show what our validation actually measures.

## 00:50–02:05 · Analyze the 40 nm teaching example

**畫面操作**　在 **Data source** 選 **Synthetic Gaussian single peak · 40 nm** → **Analyze**。在 **2 · Confirm conditions** 指 **0.15406 nm**、**0.1°** 和 **zero microstrain**，再點 **Confirm and analyze sample**。停在 **3 · Result** 的 **Scherrer** 卡片。先指主結果 **40.05 nm**，再指 **Scherrer shape factor comparison** 裡的 **K = 0.777 · 34.58 nm** 和 **K = 0.900 · 40.05 nm**。最後指 **Preliminary estimate**。

**English narration**

This teaching scan was generated with a domain size of forty nanometers, a Gaussian instrument width of 0.10 degrees, and zero microstrain. With the declared settings, the fitted Scherrer result is 40.05 nanometers. The app also displays 34.58 nanometers at a shape factor of 0.777. Both estimates come from the same fitted peak and the same assumed instrument width. Only the multiplier K changes. The generator and the main calculation use 0.900, which explains why the main result is close to forty here. The lower coefficient was fitted to XRD reference sizes from supported platinum, palladium, and iridium particles. It is useful to see how strongly that choice moves the reported number. The app labels the size a preliminary estimate because the instrument width is assumed.

## 02:05–03:10 · Follow the peak width through the equations

**畫面操作**　在同一頁往下捲到 **Peak width to size**。指 **0.10°** 的儀器峰寬、校正後峰寬，再指回 **40.05 nm**。展開 **How this result was calculated**，先指 Scherrer 公式，再指 Bragg 定律和 **2θ** 軸。

**English narration**

The plot is on the two-theta axis. For the assumed Gaussian profile, we square the observed width, subtract the squared instrument width, and take the square root. That gives the corrected width. The Scherrer equation uses that width in radians and divides by it. With the wavelength and shape factor fixed, a smaller corrected width means a larger coherent domain. Bragg’s law answers a different question. It uses the peak position to relate the wavelength to the spacing between lattice planes. In both equations, theta is half the angle shown on the plot. This is why the app asks you to check angle and wavelength units. A calibrated instrument profile and a well-resolved peak help make the estimate interpretable.

## 03:10–04:15 · See size, strain, and instrument broadening separately

**畫面操作**　在頁底展開 **Guide and research tools**，開啟 **Show research tools**。回到頁首，點 **ML Demo** → **Physics simulator and synthetic parameter exploration**。選 **Size dominated**，保持 **Gaussian**、反射位置 **40°** 及波長 **0.15406 nm**。依序將 **Coherent domain size (nm)** 從 **20** 改為 **100**、**Microstrain (dimensionless)** 從 **0.0001** 改為 **0.0030**、**Instrument FWHM (2theta degrees)** 從 **0.03** 改為 **0.30**。每次只調一項，指表格 **Observed**。

**English narration**

This simulator holds the angle and wavelength fixed. Watch the observed width as I increase the domain size from twenty to one hundred nanometers. The peak narrows. I’ll leave the size alone and increase microstrain, which represents variation in the lattice spacing. The peak broadens. It widens again when I increase the instrument contribution. One measured width can therefore have several explanations. The angular dependence can help separate size from strain when several well-resolved peaks are available. It needs a matching instrument correction and a model suited to the peak shapes. A single-peak Scherrer estimate works best when the sample broadening comes mainly from finite size.

## 04:15–06:00 · Compare measured ceria on two Cu instruments

**畫面操作**　點 **Analyze My XRD**。必要時在上一個結果往下找到 **Change data**。回到 **Data source**，選 **Measured ceria · Compare two Cu instruments** → **Analyze**。在 **2 · Confirm conditions** 指平板 Bragg–Brentano 幾何及 **1.5406 Å / 1.5444 Å**，再指 **0.48** 和 **0.016**。勾選 **I reviewed the published conditions and the matched reference scans** → **Confirm and compare**。在 **3 · Compare Cu ceria sizes** 停在 **Recorded refinement**、**27.21 nm**、**27.81 nm**，捲至 **Absolute size difference 0.60 nm**。

**English narration**

Let’s move to a measured sample. Le Mans and Birmingham both scanned the same broadened ceria powder. Both used copper radiation and each measured its own annealed ceria reference. At Le Mans the second copper K-alpha line was almost half as intense as the first. At Birmingham it was about two percent. A strong second line can make a reflection appear wider or produce a shoulder. The fits account for that difference before comparing sample and reference widths.

The main Scherrer results use a shape factor of 0.900. Le Mans gives 27.21 nanometers and Birmingham gives 27.81 nanometers. Each uses sixteen fitted reflections. The app displays the saved fits for these published scans, as indicated by Recorded refinement. The two reported sizes differ by 0.60 nanometers. This is a check of agreement between instruments on one powder. Establishing absolute size accuracy would require an independent reference for the same coherent-domain quantity.

## 06:00–06:55 · Check what the measured fit supports

**畫面操作**　展開 **Fit and calibration details**。在 **Instrument** 選 **Le Mans**，在 **Reflection** 選 **111**。指圖上的 **S1 · Broadened sample**、**S2 · Annealed reference** 和下方殘差線，再指 **16 usable reflections**、樣品 **Rwp 3.46%** 以及微應變未解析的說明。

**English narration**

These plots show one matched reflection. The broadened sample is on the left and the annealed reference is on the right. The traces below show what remains after subtracting the fits from the observations. They help us judge whether the model reproduces the data. They also show why the reference matters. When a sample peak is nearly as narrow as its reference, a small width error can cause a large change in the inferred size. These fitted widths did not resolve microstrain on either instrument. That leaves strain as a limit on how confidently we interpret the apparent size.

## 06:55–08:20 · Compare published XRD and STEM numbers

**畫面操作**　在頁首點 **Validation**。於 **Validation dataset** 選 **Measured · Pt/C XRD and STEM**。指向 **Seven measured Pt/C samples** 和 **0.14 W**。指表格 **0.22 m/s** 那列的 **XRD domain 4.2 nm** 和 **STEM particle 5.5 nm**，接著指表下 **0.64 nm on average** 和 **Published comparison** 的配對限制。

**English narration**

This section compares two kinds of size measurement. The authors reported both XRD and microscopy for seven platinum-on-carbon samples. Look at the row for a laser speed of 0.22 meters per second. XRD gives a coherent-domain length of 4.2 nanometers, and STEM gives a Sauter mean particle diameter of 5.5 nanometers. Across the seven published pairs, the STEM value is larger every time, by 0.64 nanometers on average. Particles can contain multiple coherent domains, so the two techniques can report different sizes for the same sample.

The publication pairs the measurements, but the public archive lacks a specimen-to-file mapping for the microscopy samples. A file-level comparison would need that mapping. An accuracy test for Scherrer would also need a reference that measures coherent domains. These seven rows show how the published methods compare.

## 08:20–09:25 · Read the saved LPA-NN benchmark

**畫面操作**　保持 **Validation**，將 **Validation dataset** 改為 **Simulated · SVQART zirconia**。停在 **LPA-NN Size · Official SVQART V1 test set**，依序指 **7,997 held-out patterns**、**MAE 1.284 nm**、**RMSE 1.977 nm** 和 **Simulation results only**。展開 **Plots, training and error details**，指預測值和模擬參考值的對照圖。

**English narration**

This is the saved validation for the retrained LPA-NN Size model. It used 7,997 held-out simulated patterns of monoclinic zirconia. The simulator assigned a known size to every pattern. The mean absolute error was 1.284 nanometers, and the root mean square error was 1.977 nanometers. The second metric gives large errors more weight. The plot compares the predicted size with the simulated size for each pattern. These are results on simulated zirconia. Assessing experimental accuracy needs compatible measured scans with documented conditions and independent coherent-domain size references.

## 09:25–10:00 · Close on the upload workflow

**畫面操作**　點 **Analyze My XRD** → **Change data**，在 **Data source** 選 **Upload your own pattern**。停在 **1 · Choose an XRD pattern**，最後用游標依序指上方 **1、2、3** 步驟。

**English narration**

The next step for your own scan starts here. Load the pattern, confirm how it was measured, and review what the fit supports. When you report a size, include the method, how you treated the instrument width, and the main limitation. Those three details let another researcher interpret and check the number. Thank you.

## Recording references / 錄影核對資料

- Project methods and files. [README](../README.md) · [Teaching example settings](../examples/synthetic_40nm_gaussian.json)
- Cu sample and instrument references. [Cu ceria comparison](../docs/ceria_cu_comparison.md) · [Round-robin source data](https://mysite.du.edu/~balzar/s-s_rr.htm)
- Published Pt/C measurements. [Paper and Figure 3](https://doi.org/10.1002/smll.202511035) · [Supporting Table S1](https://pmc-oa-opendata.s3.amazonaws.com/PMC12910419.1/SMLL-22-e11035-s001.docx)
- Held-out LPA-NN metrics. [Benchmark JSON](../validation/results/lpa_nn_size_benchmark.json) · [Prediction CSV](../validation/results/lpa_nn_size_predictions.csv) · [Official SVQART data](https://doi.org/10.57745/SVQART)
