# MASC 534 submission checklist

The course requirements below follow the repository’s November 16, 2026 notes
from the three-page course PDF and the supplied project brief. The original
temporary PDF attachment is currently unavailable for a fresh review. Dates,
grading weights and submission instructions are carried forward from those
records.

| Course requirement | Evidence and status |
| --- | --- |
| Interactive quantitative scientific product | [Streamlit application](../app.py) and [working instructions](../README.md#3-methods-product-description-and-instructions). Analyze an uploaded pattern or explore a supplied example. |
| Physical principles, interpretable units and parameter exploration | [Physics background and equations](../README.md#2-introduction-physical-background) and [derivations](physics.md). The physics simulator in ML Demo varies size, strain and experimental parameters. |
| Quantitative model validation | [Analytical checks](../validation/results/analytical.json), [sensitivity study](../validation/results/sensitivity.json) and [published SVQART split results](../validation/results/lpa_nn_size_benchmark.json). The Size model achieved 1.284 nm MAE, 1.977 nm RMSE and 2.965% mean absolute relative error on 7,997 **simulated** held-out monoclinic ZrO₂ patterns. |
| Measured workflow and interpretation | [ESRF BM16 ceria](ceria_bm16_refinement.md) demonstrates analysis of a measured sample with a matched instrument reference. The coherent-domain estimates are 30.25 nm by Scherrer and 24.63 nm by GSAS-II. Experimental LPA-NN accuracy is still open. |
| Assumptions, limitations, competing techniques and literature | [README discussion](../README.md#5-discussion-limitations-and-future-improvements) compares XRD with TEM, SEM and EBSD and explains the size definitions. [References](../README.md#6-references) and [model audit](lpa_nn_model_audit.md) provide provenance and applicability limits. |
| Scientific documentation in six sections | [README](../README.md) covers overview, physics, methods, validated results, discussion and references. |
| Source, dependencies, setup and example data | [Install and run](../README.md#install-and-run), [requirements](../requirements.txt), [test dependencies](../requirements-dev.txt), [sample inputs](../examples/README.md) and [validation outputs](../validation/results/). A source-only copy ran the bundled example and displayed the saved SVQART benchmark without network access, model files or TensorFlow imports. Optional ML reproduction uses separate dependencies and archives. |
| Proposal with topic, plan, references and team information by November 30, 2026 | [Word proposal draft](XRD_Size_Strain_Detective_Proposal.docx) and [Markdown planning draft](project_proposal.md) exist. See the [current team roster](../README.md#team-members). Proposal submission status requires team confirmation. |
| Team names, GitHub usernames and actual contributions | The [README](../README.md#team-members) links to all four team members’ GitHub profiles. The [contribution record](team_contributions.md) documents [Shih-Chieh Lin’s development, validation and video work](team_contributions.md#shih-chieh-lin), Qingshuang Kou’s proposal review, Yijia Wang’s [synthetic FCC aluminum tests](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/pull/3) and submission review, and Van Phong Dong’s [QA work](Testing_QA_Report_XRD_Size_Strain_Detective_VPDong.pdf). |
| AI-use acknowledgment | Included in the [README](../README.md#team-ownership-and-submission-status) and [contribution record](team_contributions.md). |
| 10-minute recorded walkthrough | [Download the walkthrough video](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective/releases/download/walkthrough-2026-12-11/2026-12-11.22-21-24.mov.zip) and [open the live app](https://xrd-size-strain-detective.streamlit.app/). The [walkthrough plan](video_script.md) covers the measured and simulated results. |
| GitHub repository named `USC-MASC534-FA26-XRD-Size-Strain-Detective` | [Public GitHub repository](https://github.com/shih4jie/USC-MASC534-FA26-XRD-Size-Strain-Detective) |
| Instructor access for a private repository | Confirm access for `ys755` if the team uses a private repository, per the prior course PDF review. |
| Final repository URL and commit identifier by December 14, 2026 | Pending submission through the course channel. Include the repository URL and the exact submitted commit. |

Recorded grading weights are physics and accuracy (35%), quantitative validation
(20%), walkthrough (20%), documentation and literature (15%), and functionality,
usability and reproducibility (10%). The prior review records a 20% per day late
penalty and strongly encourages instructor consultation.

The requested five-person usability study remains pending. The
[automated and browser checks](ui_acceptance.md) document software and layout
evidence. Independently characterized measured ZrO₂ would support further
scientific validation. The simulated benchmark and ceria demonstration can be
reported now with their stated scope.
