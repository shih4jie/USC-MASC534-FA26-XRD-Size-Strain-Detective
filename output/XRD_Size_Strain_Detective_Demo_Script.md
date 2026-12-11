# XRD Size–Strain Detective

## 10-minute browser demo · English narration and Traditional Chinese screen cues

**Before recording / 錄影前**

- Start on the updated app in **Analyze My XRD**, with **Show research tools** off. Before recording from the [public app](https://xrd-size-strain-detective.streamlit.app/), verify the phase suggestion in the standard upload workflow and the **Measured ceria · Compare two Cu instruments** example. 關閉個人分頁及通知，只錄專案畫面。
- Check that **Download illustrated guide (EN / 繁體中文)** downloads the guide. 預先下載 [`massonbr.xy`](https://mysite.du.edu/~balzar/massonbr.xy) 作為晶相辨識示範，並試跑兩台 Cu 儀器比較和六峰合成範例。試跑時保留 **3 · Compare Cu ceria sizes** 的結果畫面作為錄影備援。
- Read the English paragraphs aloud. Use the Chinese cues silently to operate the app. The timestamps allow short pauses for clicks, chart changes, and loading. 各段切換時停一拍，讓觀眾看清楚按鈕與數值。

## 0:00–0:45 · Open the app and show the guide

**畫面操作**　停在首頁，指向 **Analyze My XRD** 及 **Download illustrated guide (EN / 繁體中文)**。點擊下載按鈕，讓瀏覽器顯示下載提示，隨即回到分析畫面。

**English narration**

Welcome to XRD Size–Strain Detective, a browser application for interpreting powder X-ray diffraction developed for USC MASC 534. When a diffraction peak looks broad, what can its width tell us about the material? The app guides us through choosing data, confirming measurement conditions, and analyzing peaks. The illustrated guide gives English and Traditional Chinese instructions with screenshots. I’ll start with a simulation where we know the size, then compare measured scans of ceria from two copper-source instruments.

## 0:45–1:55 · Run the 40 nm teaching example

**畫面操作**　點 **Try 40 nm example** → **Confirm and analyze sample**。停在 **40.05 nm**、**Scherrer** 和 **Preliminary estimate**。移到 XRD 圖下方的 **Peak width to size**，依序指向高斯校正式、觀測峰寬與校正峰寬，再指向 Scherrer 公式及尺寸。只念約 40 nm，讓觀眾自行看畫面上的小數。最後展開 **How this result was calculated**，指一下 Bragg 定律。

**English narration**

This simulated Gaussian peak represents a forty-nanometer coherent domain. Below the chart, **Peak width to size** shows two steps. First, the app subtracts the squared instrument width from the squared observed width and takes the square root. That gives the corrected sample width. Second, it converts that width to radians on the two-theta axis and uses it in the Scherrer equation. With the other inputs fixed, a narrower sample peak gives a larger coherent-domain size. Here we get about forty nanometers. The estimate is preliminary because the instrument width is assumed. A grain can contain several coherent domains. In the details, Bragg’s law relates the peak position to the spacing between lattice planes.

## 1:55–3:10 · Upload a pattern and check the suggested phase

**畫面操作**　點 **Change data** → **Upload your own pattern**，以 **degrees** 上傳原始 `massonbr.xy`。點 **Load uploaded data** → **Use standard Physics workflow**。輸入 **0.39982 angstrom**，選 **Powder capillary scan (analyzer detector)**，確認波長和角度單位。指向 **Possible phase · Cubic CeO₂** 及 **4 of 4 reference peaks**。在儀器展寬保留 **Unknown**，勾選已檢視峰形與儀器條件。依照原論文勾選 **I verified this phase independently**，點 **Continue to analysis**，指向預選的四個峰。保留隔離峰確認為空，再點 **Analyze** 示範只有峰寬。

**English narration**

I’ll upload the measured ceria scan through the standard workflow. First I confirm the angle unit, the measured wavelength and the capillary geometry from the scan record. The app then compares the observed peak positions with a small reference library. All four reference peaks for cubic ceria match. The sample record confirms that assignment, so I can review those four peaks together. A peak-position match alone does not establish phase purity or give us an instrument correction. Here I’ll leave the instrument width unknown and peak isolation unconfirmed. The app reports the widths it can fit and explains that I need to verify peak isolation before using them for a size estimate.

## 3:10–4:20 · Explore why peaks broaden

**畫面操作**　開啟 **Show research tools** → **ML Demo** → **Physics simulator and synthetic parameter exploration**。在 **Size dominated** 下依序調整 **Coherent domain size (nm)** 20 → 100、**Microstrain (dimensionless)** 0.0001 → 0.0030、**Instrument FWHM (2theta degrees)** 0.03 → 0.30。每次只動一項，指向 **FWHM on 2theta (degrees)** 表格的 **Observed** 列。

**English narration**

Here is a simulator for one reflection. I’ll hold the angle and wavelength fixed. Before moving the first slider, predict what happens when the coherent domains get larger. The size contribution gets smaller. Now I increase microstrain, which represents variation in lattice spacing, and the modeled peak broadens. I’ll also increase the instrument width. The observed width increases again. The contribution table lets us track each effect even as the plot rescales. For these idealized profiles, independent Gaussian contributions combine in quadrature and Lorentzian widths add directly. Several effects can produce broad peaks, so a one-peak size estimate depends on a defensible instrument correction and a size-dominance assumption. When the instrument accounts for most of the width, small calibration errors can greatly affect the inferred size.

## 4:20–6:10 · Compare measured ceria from two copper-source instruments

**畫面操作**　回 **Analyze My XRD** → **Change data**。在 **Data source** 選 **Measured ceria · Compare two Cu instruments**。檢視兩套量測條件，勾選 **I reviewed the published conditions and the matched reference scans**，按 **Confirm and compare**。停在 **3 · Compare Cu ceria sizes**，指向 **Apparent Scherrer coherent-domain size**、兩組尺寸 **27.21 nm** 和 **27.81 nm**，最後指向 **0.60 nm** 的差距與 **Recorded refinement** 標示。

**English narration**

For this comparison, I’ll load two copper-source measurements of the same round-robin ceria material. Le Mans recorded both copper K-alpha lines. The second line was about half as intense as the first. At Birmingham, an incident-beam monochromator reduced the second line to about two percent of the first. A strong second line can widen a peak or add a shoulder. If we attributed all that width to the sample, the size estimate could change. Here each scan uses an annealed reference measured on its own instrument.

Here are the apparent coherent-domain sizes. Le Mans gives 27.21 nanometers and Birmingham gives 27.81. We fit sixteen sample and reference peak pairs on each instrument. We remove the reference broadening before converting the corrected width to size with the Scherrer equation. **Recorded refinement** means these fits were calculated before opening this page. The estimates differ by 0.60 nanometers. The difference describes agreement between instruments on this material. To establish accuracy, we would need an independent size reference.

## 6:10–6:35 · Explain the resolution limit

**畫面操作**　展開 **Fit and calibration details**，指出各自對應的校正參考，再指回尺寸差距。

**English narration**

Near the resolution limit, a small error in the instrument width can cause a large change in the size. We checked how the corrected widths changed with angle. This fit could not resolve strain on either instrument.

## 6:35–7:45 · Compare size and strain on one scan

**畫面操作**　回 **Analyze My XRD** → **Change data** → **Synthetic Lorentzian six peaks · 80 nm**。確認範例條件後按 **Continue to analysis** → **Analyze**。指向 **Scherrer · 56.48 nm**、**Williamson–Hall · 80.00 nm** 和 **Microstrain**，再用 **How this result was calculated** 中的 Williamson–Hall 圖解或公式說明。

**English narration**

Now I’ll use the same simulated scan for both methods. It has six reflections, an assigned coherent-domain size of eighty nanometers, and simulated microstrain. Scherrer attributes the corrected widths to size and gives a median of 56.48 nanometers. The Williamson–Hall model compares how the corrected widths vary with angle. Here the intercept gives a size of about eighty nanometers, and the slope estimates microstrain of about 0.04 percent. That explains why the size-only estimate is lower in this example. For a measured scan, this simple Williamson–Hall model needs isolated reflections from one phase, compatible Lorentzian widths, and a matching instrument correction. An unresolved peak or an uncertain instrument width limits what we can learn from the fit.

## 7:45–9:10 · Read the held-out LPA-NN validation results

**畫面操作**　開啟 **Show research tools**。若 **ML Demo** 的 **Predict size for this example** 可點，先用第 1 筆模擬氧化鋯展示 **91.754 nm** 預測和 **91.378 nm** 參考值，念下方選用句。接著點 **Validation** → **Simulated · SVQART zirconia**，指向 **7,997 held-out patterns**、**MAE 1.284 nm**、**RMSE 1.977 nm** 與 **Simulation results only**。展開 **Plots, training and error details**，指向預測和參考尺寸圖。若按鈕停用，直接從 **Validation** 開始。

**English narration**

**Optional live example**

> Here I’ll run LPA-NN on one held-out simulated zirconia pattern. It estimates 91.754 nanometers. The size set in the simulation was 91.378 nanometers.

Validation shows how the model performed across all 7,997 published test patterns. We selected the checkpoint using a separate subset of the training data. Each point in this plot compares a predicted size with the simulator’s assigned size. The mean absolute error was 1.284 nanometers, the average distance from the reference. The root mean square error was 1.977 nanometers. It gives larger errors more weight. The test covers simulated monoclinic zirconia from about five to one hundred nanometers. These statistics describe the simulated test set. Measured scans require their own validation.

## 9:10–10:00 · Close with the scope and next validation step

**畫面操作**　先停在 **Simulation results only**，再回首頁或展示 README 的驗證結果與操作說明。最後停在 **Analyze My XRD** 與圖解手冊下載按鈕。

**English narration**

We used a simulated peak to check the size calculation, measured ceria to compare two instruments, and the six-peak example to see how microstrain changes a size estimate. The held-out zirconia results quantify the neural network’s performance on simulations. To establish accuracy on measured zirconia, we still need compatible scans with documented wavelength, geometry and instrument response, plus independent coherent-domain size references. For your own data, start in Analyze My XRD. Confirm how the scan was collected, review the fitted peaks, and report the size together with its method and limitations. Thank you.

## Ceria fallback / Ceria 備援

第 1:55 段用事先下載的原始 `massonbr.xy` 作為一般上傳與晶相辨識範例。第 4:20 段使用獨立的 Cu 儀器比較範例。若無法即時開啟比較頁，改播放錄影前從同一範例擷取的結果畫面，並說明畫面來源。

> I’ll show a saved view of the comparison for these two published copper-source scans.

## Recording references / 錄影核對資料

- App workflow and scientific limits. [Project README](../README.md)
- Phase-screening data for the upload and acquisition metadata for the Cu comparison. [BM16 measured ceria](../docs/ceria_bm16_refinement.md) · [Cu ceria comparison](../docs/ceria_cu_comparison.md)
- Held-out model metrics and predictions. [Benchmark JSON](../validation/results/lpa_nn_size_benchmark.json) · [Prediction CSV](../validation/results/lpa_nn_size_predictions.csv) · [Official SVQART data](https://doi.org/10.57745/SVQART)
