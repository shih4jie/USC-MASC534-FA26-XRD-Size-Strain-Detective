"""Validation views over saved evidence, with no model inference at render time."""
import json

import pandas as pd
import streamlit as st


SVQART_SIZE = "Simulated · SVQART zirconia"
GSAS_SIZE = "Simulated · GSAS-II zirconia"
LORENTZIAN = "Simulated · Lorentzian peak fits"
GAUSSIAN = "Simulated · Gaussian peak fits"
NIST = "Measured · NIST zinc oxide"
SPINEL = "Measured · Original Spinel patterns"


def _explain_size_errors():
    st.caption("MAE is the average size error, ignoring direction. RMSE gives more weight to large errors. "
               "Lower is better on the same test set.")


def _render_size_metrics(report, decimals=2):
    st.write(
        f"**MAE {report['mae']:.{decimals}f} nm** · **RMSE {report['rmse']:.{decimals}f} nm**"
    )
    _explain_size_errors()


def _render_other_size_errors(report, decimals):
    low, high = report["truth_range_nm"]
    st.caption(f"Reference sizes {low:.2f}–{high:.2f} nm. Mean signed error (prediction − reference) {report['bias_nm']:+.2f} nm.")
    st.write(f"**Mean absolute relative error {report['mean_absolute_relative_error_percent']:.{decimals}f}%**")
    residual_std = report.get("residual_sample_std_nm")
    if residual_std is not None:
        st.write(f"**Residual sample standard deviation {residual_std:.3f} nm**")
        st.caption("This describes the spread of signed simulation errors. Experimental accuracy, "
                   "measurement repeatability, and uncertainty for a single prediction require separate validation.")


def _render_size_ranges(report):
    rows = [
        {
            "Size range (nm)": (
                f"{row['lower_nm']:g}–<{row['upper_nm']:g}"
                if row["upper_nm"] is not None else f"≥{row['lower_nm']:g}"
            ),
            "Test patterns": row["sample_count"],
            "MAE (nm)": round(row["mae"], 3),
            "RMSE (nm)": round(row["rmse"], 3),
            "Mean absolute relative error (%)": round(100 * row["mean_absolute_relative_error"], 2),
        }
        for row in report["size_bins"] if row["sample_count"]
    ]
    st.dataframe(rows, hide_index=True)


def _render_published_size_benchmark(results):
    report_path = results / "lpa_nn_size_benchmark.json"
    plot_path = results / "lpa_nn_size_benchmark.png"
    trials_path = results / "lpa_nn_size_predictions.csv"
    if not all(path.is_file() for path in (report_path, plot_path, trials_path)):
        st.warning("The SVQART benchmark files are missing. See the README for reproduction steps.")
        return

    report = json.loads(report_path.read_text())
    provenance = report["provenance"]
    st.markdown("#### LPA-NN Size · Official SVQART V1 test set")
    st.write(f"**{report['sample_count']:,} held-out patterns** · Simulated monoclinic zirconia (ZrO₂). "
             "The simulator set each reference size.")
    _render_size_metrics(report, decimals=3)
    st.info("**Simulation results only.** Experimental accuracy still needs testing on compatible measured "
            "zirconia scans with independent coherent-domain size references.")
    with st.expander("Plots, training and error details"):
        st.markdown(f"[{report['dataset_citation']}]({report['dataset_doi']})")
        st.image(str(plot_path), caption="Predicted sizes and errors relative to the sizes set in the simulations.")
        _render_other_size_errors(report, decimals=3)
        st.write(
            f"The original Size architecture was retrained with {provenance['optimization_count']:,} training patterns and "
            f"{provenance['validation_count']:,} internal validation patterns. "
            f"Epoch {provenance['best_epoch']} of {provenance['epochs']} had the lowest validation loss. "
            f"The {report['sample_count']:,} test patterns were evaluated after this selection."
        )
        st.caption("Residuals are prediction minus reference size. Sample standard deviation uses n − 1 in the denominator.")
        st.caption(f"Checkpoint SHA-256 {provenance['checkpoint_sha256']}")
        _render_size_ranges(report)
    st.download_button("Download official test predictions", trials_path.read_bytes(),
                       file_name=trials_path.name, mime="text/csv")


def _render_zirconia_benchmark(results):
    report_path = results / "zro2_gsas_size_benchmark.json"
    trials_path = results / "zro2_gsas_size_predictions.csv"
    plot_path = results / "zro2_gsas_size_benchmark.png"
    if not all(path.is_file() for path in (report_path, trials_path, plot_path)):
        st.warning("The saved ZrO₂ benchmark files are missing. See the README for reproduction steps.")
        return

    report = json.loads(report_path.read_text())
    st.markdown("#### LPA-NN Size · Separate COD + GSAS-II test set")
    st.write(f"**{report['sample_count']:,} held-out patterns** · Simulated monoclinic zirconia (ZrO₂). "
             "The simulator set each reference size.")
    _render_size_metrics(report)
    st.info("**Simulation results only.** These tests used zero microstrain and a simulated Cu Kα₁ instrument profile. "
            "Experimental accuracy still needs independent measured size references.")
    with st.expander("Plots, simulation settings and error details"):
        st.image(str(plot_path), caption="Predicted sizes and errors relative to the sizes set in the simulations.")
        _render_other_size_errors(report, decimals=2)
        dataset = report["dataset"]
        grid = dataset["angular_grid"]
        counts = dataset["split_counts"]
        st.write(
            f"Cu Kα₁ at {dataset['wavelength_angstrom']} Å, {dataset['geometry']} geometry, "
            f"{grid['min_deg']:g}–{grid['max_deg']:g}° 2θ at {grid['step_deg']:g}° intervals. "
            f"Training used {counts['train']['patterns']:,} patterns. "
            f"Checkpoint selection used {counts['validation']['patterns']:,} validation patterns."
        )
        _render_size_ranges(report)
    st.download_button("Download ZrO₂ test predictions", trials_path.read_bytes(),
                       file_name=trials_path.name, mime="text/csv")
    sensitivity_path = results / "zro2_robustness.json"
    sensitivity_plot = results / "zro2_robustness.png"
    sensitivity_trials = results / "zro2_robustness_trials.csv"
    if all(path.is_file() for path in (sensitivity_path, sensitivity_plot, sensitivity_trials)):
        sensitivity = json.loads(sensitivity_path.read_text())
        if sensitivity["checkpoint_sha256"] == report["checkpoint_sha256"]:
            with st.expander("CNN sensitivity to noise and angular sampling"):
                st.caption("Paired synthetic stress tests use the frozen checkpoint on the same held-out patterns. Coarser synthetic traces were reconstructed on the model grid solely for this test.")
                st.image(str(sensitivity_plot))
                st.dataframe(sensitivity["summary"], hide_index=True)
            st.download_button("Download ZrO₂ sensitivity trials", sensitivity_trials.read_bytes(),
                               file_name=sensitivity_trials.name, mime="text/csv")


def render_validation(root, line_plot):
    results = root / "validation/results"
    st.subheader("What has been tested?")
    dataset = st.selectbox("Validation dataset", [SVQART_SIZE, GSAS_SIZE, LORENTZIAN, GAUSSIAN, NIST, SPINEL],
                           index=0 if (results / "lpa_nn_size_benchmark.json").is_file() else 1,
                           key="validation_dataset")
    if dataset == LORENTZIAN:
        if not (results / "method_comparison.json").exists():
            st.warning("Generate results with python -m validation.method_comparison.")
            return
        report = json.loads((results / "method_comparison.json").read_text())
        trials = pd.read_csv(results / "method_trials.csv")
        st.write("**Simulated Lorentzian peaks** · Scherrer and Williamson–Hall were checked against sizes set in the simulation.")
        st.info("**Simulation results only.** The errors describe these peak shapes and test conditions.")
        factor = st.selectbox("Study factor", ["analytical", *report["config"]["levels"]])
        summary = pd.DataFrame(report["summary"])
        st.dataframe(summary[summary.factor == factor], hide_index=True)
        _explain_size_errors()
        st.caption("MAE, RMSE and bias use accepted predictions. Failure and rejection rates use all attempts. Rates are fractions.")
        with st.expander("Matched cases accepted by both physics methods"):
            paired = pd.DataFrame(report.get("paired_summary", []))
            selected = paired[paired.factor == factor] if not paired.empty else paired
            if selected.empty:
                st.info("There are no matched successful predictions for this factor.")
            else:
                st.caption("Error metrics for shared accepted trials. Use the main table for failure and rejection rates.")
                st.dataframe(selected.drop(columns=["failure_rate", "input_rejection_rate", "attempts"]),
                             hide_index=True)
        with st.expander("Accuracy and sensitivity plots"):
            st.image(str(results / "method_accuracy.png"))
            st.image(str(results / "method_robustness.png"))
        example = st.selectbox("Inspect a synthetic example", list(report["examples"]))
        record = report["examples"][example]
        traces = {"Synthetic observations": record["observed"]}
        if record["fit"] is not None:
            traces["Fitted profile"] = record["fit"]
        line_plot(record["x"], traces, "Synthetic Lorentzian benchmark")
        if record["reason"]:
            st.warning(record["reason"])
        with st.expander("Trial details"):
            st.dataframe(trials[trials.factor == factor], hide_index=True)
        st.download_button("Download synthetic trials", (results / "method_trials.csv").read_bytes(),
                           file_name="method_trials.csv", mime="text/csv")
        st.caption("Reproduce the comparison with python -m validation.method_comparison.")
    elif dataset == GSAS_SIZE:
        _render_zirconia_benchmark(results)
    elif dataset == GAUSSIAN:
        st.write("**Simulated peak fits** · Formula checks use ideal Gaussian and Lorentzian peaks. "
                 "The Gaussian sensitivity study varies noise and instrument width.")
        sensitivity_path = results / "sensitivity.json"
        if sensitivity_path.is_file():
            sensitivity = json.loads(sensitivity_path.read_text())
            st.write(f"**{sensitivity['trials']} Gaussian trials** · "
                     f"{sensitivity['trials'] - sensitivity['fit_failures']} accepted · "
                     f"{sensitivity['fit_failures']} without a usable fit")
        st.info("**Simulation results only.** The studies check how well the peak fits recover the size used in the simulation.")
        with st.expander("Plots and physics test details"):
            for stem in ("analytical", "sensitivity"):
                if (results / f"{stem}.json").exists():
                    st.json(json.loads((results / f"{stem}.json").read_text()))
                    st.image(str(results / f"{stem}.png"), caption=f"Simulated physics study · {stem}")
        archived_trials = results / "sensitivity_trials.csv"
        if archived_trials.exists():
            st.download_button("Download Gaussian sensitivity trials", archived_trials.read_bytes(),
                               file_name=archived_trials.name, mime="text/csv")
    elif dataset == NIST:
        if (results / "nist_experimental.json").exists():
            record = json.loads((results / "nist_experimental.json").read_text())
            st.write("**One measured zinc oxide scan** · NIST SRM1979. This example demonstrates peak fitting on measured data.")
            st.info("**Size MAE and RMSE unavailable.** The study lacks a reference size equivalent to the estimate this fit would produce.")
            st.warning(record["primary_conclusion"])
            with st.expander("Measurement and fit diagnostics"):
                st.image(str(results / "nist_experimental_fit.png"), caption="Measured · NIST SRM1979 ZnO")
                st.json(record)
        else:
            st.warning("The saved NIST zinc oxide analysis is unavailable.")
        st.caption("Scherrer and Williamson–Hall need supported broadening assumptions and calibration. Spinel LPA-NN targets a different phase and instrument.")
    elif dataset == SVQART_SIZE:
        _render_published_size_benchmark(results)
    else:
        st.write("**126 measured Spinel patterns** · From the original LPA-NN experiment. "
                 "These scans were used to check that the released model reproduces its outputs.")
        st.warning("**Size MAE and RMSE unavailable.** These scans have no independent size labels for checking prediction accuracy.")
        original = root / "third_party/LPA-NN/Spinel/data.npz"
        with st.expander("Model and dataset evidence"):
            if original.exists():
                import numpy as np

                index = st.slider("Original experimental measurement index", 0, 125, 0)
                with np.load(original, allow_pickle=False) as archive:
                    signal = archive["exp_data"][index]
                line_plot(np.linspace(5.8438, 27.0799, 10501, endpoint=False),
                          {"Measured intensity": signal}, "Measured Spinel · notebook plotting grid")
            for stem in ("spinel_benchmark_status", "spinel_reproduction", "spinel_upload_reproduction"):
                if (results / f"{stem}.json").exists():
                    st.json(json.loads((results / f"{stem}.json").read_text()))
