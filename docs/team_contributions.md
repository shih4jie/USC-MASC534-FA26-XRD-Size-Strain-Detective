# Team contributions

The [project README](../README.md#team-members) lists all four members.
The table summarizes each member’s work on the proposal, software, validation and final submission.

| Team member | GitHub username | Completed work and evidence |
| --- | --- | --- |
| Shih-Chieh Lin | [shih4jie](https://github.com/shih4jie) | Developed and deployed the web app, implemented the XRD analysis algorithms, reproduced and validated LPA-NN Size on simulated patterns, and produced the final walkthrough video. [Work and evidence](#shih-chieh-lin) |
| Qingshuang Kou | [cocokou0306-coder](https://github.com/cocokou0306-coder) | Reviewed the project proposal, formatted the text and team responsibilities table, and recommended spelling out LPA-NN when introducing the research question. |
| Yijia Wang | [yijiaw-maker](https://github.com/yijiaw-maker) | Generated [synthetic FCC aluminum scans](../validation/fcc_aluminum/) and tested Scherrer sensitivity to instrument width and Williamson–Hall size and strain recovery. Prepared [tables and plots for 15 analyses](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/3). Reviewed the README, app and video links and Gradescope PDF requirements. In her [contribution update](https://github.com/yijiaw-maker/USC-MASC534-FA26-XRD-Size-Strain-Detective/commit/6ff8f4b03a4341de877fe84a6fda512f8bc48756), Wang also reported preparing the software overview slides and editing the walkthrough copy shared on Drive. |
| Van Phong Dong | [phongdongusc](https://github.com/phongdongusc) | Planned and ran live-app tests using his measured EICP calcite scan and synthetic case C. Contributed six simulated patterns, documented the effect of an unresolved Cu doublet on Scherrer size, checked error metrics from 7,997 saved LPA-NN predictions, reported interface issues and improved README equation formatting. [QA report](Testing_QA_Report_XRD_Size_Strain_Detective_VPDong.pdf) · [Test data](../validation/independent_qa/) · [PR #1](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/1) |

All members should contribute to scientific interpretation, literature review,
final verification and the walkthrough. No member is assigned only administration.

## Shih-Chieh Lin

- **Website development and deployment.** Built and deployed the [Streamlit app](https://xrd-size-strain-detective.streamlit.app/). Developed the [analysis workflow](../ui/analyze.py) for uploading an XRD scan or choosing an example, confirming measurement conditions, reviewing peaks and comparing results.
- **XRD physics and algorithms.** Implemented [peak fitting](../xrd/peak_fitting.py), [instrumental broadening corrections](../physics/broadening.py), [Scherrer size estimates](../physics/scherrer.py) and [Williamson–Hall size and microstrain analysis](../physics/williamson_hall.py). Added [checks](../xrd/batch_analysis.py) that explain when the data cannot support a size estimate.
- **Machine learning validation.** [Reproduced the published LPA-NN Size model](../validation/reproduce_size.py) and evaluated it on 7,997 held-out simulated monoclinic ZrO₂ patterns from SVQART. The [benchmark](../validation/results/lpa_nn_size_benchmark.json) yielded a mean absolute error of 1.284 nm and a root mean square error of 1.977 nm. These metrics apply to the simulated test set.
- **Final walkthrough video.** Wrote the [screen-by-screen script](../output/XRD_Size_Strain_Detective_Demo_Script.md), recorded the app demonstration and English narration, and published the [final walkthrough on GitHub Releases](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/releases/tag/walkthrough-2026-12-11).

## AI assistance

Van Phong Dong disclosed help from Claude (Anthropic) with the walkthrough,
code review, peak analysis, metric checks and drafting his QA report. The
team used OpenAI Codex to rerun the synthetic cases and revise the error
statements during integration.

OpenAI Codex also inspected upstream source/metadata, wrote
implementation/documentation, executed tests and synthetic experiments, and
debugged numerical/input issues. Student review and scientific understanding
remain required; these artifacts do not certify that review occurred.
