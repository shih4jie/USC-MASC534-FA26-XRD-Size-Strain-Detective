"""Compare line-broadening methods for the verified X3B1 scan pair."""

import json
import logging
from time import perf_counter

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from physics.paired_profile import analyze_paired_profiles
from xrd import ceria_x3b1
from .method_availability import GSAS_II, SCHERRER, WILLIAMSON_HALL, MethodOutcome, render_method_results


LOG = logging.getLogger(__name__)
EXAMPLE_LABEL = "Measured ceria · Brookhaven"


def render_entry(load_pair):
    st.caption("See how a matching reference helps account for peak broadening from the instrument. "
               "Both published scans load automatically.")
    with st.expander("Original data and manual upload"):
        st.caption(f"[Sample ({ceria_x3b1.SAMPLE_NAME})]({ceria_x3b1.SAMPLE_URL}) · "
                   f"[Reference ({ceria_x3b1.REFERENCE_NAME})]({ceria_x3b1.REFERENCE_URL})")
        manual = st.checkbox("Use local Brookhaven files", key="x3b1_manual_upload")
        if manual:
            sample = st.file_uploader("Sample scan (stephbr.xy)", type=["xy"], key="x3b1_sample")
            reference = st.file_uploader("Reference scan (stephsh.xy)", type=["xy"], key="x3b1_reference")
    if not st.button("Analyze", type="primary"):
        return
    try:
        if manual and (sample is None or reference is None):
            st.error("Both files are required. Upload stephbr.xy as the sample and stephsh.xy as the reference.")
            return
        if manual:
            pair = ceria_x3b1.read_pair(sample.getvalue(), reference.getvalue())
        else:
            with st.spinner("Loading the published Brookhaven scans…"):
                pair = ceria_x3b1.load_example_pair()
    except (OSError, ValueError) as exc:
        if manual:
            st.error(str(exc))
        else:
            LOG.warning("Could not load the verified Brookhaven example: %s", exc)
            st.error("The original Brookhaven scans could not be loaded or verified. Retry, choose another example, "
                     "or open Original data and manual upload to use your local copies.")
        return
    load_pair(pair, manual=manual)
    st.rerun()


def render_conditions(pair, change_data, go_to_stage):
    st.subheader("2 · Confirm conditions")
    st.success("Both files match the published Brookhaven X3B1 scans.")
    st.write("Cubic CeO₂ · 0.6998 Å · Flat-plate parallel-beam geometry")
    st.caption(f"Sample: {len(pair.sample):,} points · Reference: {len(pair.reference):,} points. "
               "Only angles covered by both scans can be calibrated.")
    st.caption(f"[Published measurement conditions]({ceria_x3b1.DATASET_URL})")
    reviewed = st.checkbox("I reviewed the published conditions and the matched reference",
                           key="x3b1_conditions_reviewed")
    st.button("Continue to analysis", type="primary", disabled=not reviewed,
              on_click=go_to_stage, args=(3,))
    st.button("Back to data", on_click=change_data)


def _fit_details(result):
    with st.expander("Peak fits and calibration details"):
        overlap = result["overlap_deg"]
        if overlap is not None:
            st.caption(f"Shared angle range {overlap[0]:.3f}–{overlap[1]:.3f}° 2θ. "
                       "Each scan is fitted on its own angular grid using its reported counting errors.")
        rows = result["reflections"]
        table = pd.DataFrame([
            {
                "Reflection": row["reflection"],
                "Nominal 2θ (°)": row["nominal_deg"],
                "Sample FWHM (°)": (row["sample"] or {}).get("fwhm_deg"),
                "Reference FWHM (°)": (row["reference"] or {}).get("fwhm_deg"),
                "Sample weighted RMS": (row["sample"] or {}).get("weighted_residual_rms"),
                "Reference weighted RMS": (row["reference"] or {}).get("weighted_residual_rms"),
                "Corrected FWHM (°)": row["corrected_fwhm_deg"],
                "Size (nm)": row["size_nm"],
                "Status": row["status"],
                "Reason": row["reason"],
            }
            for row in rows
        ])
        st.dataframe(table, hide_index=True)
        st.download_button("Download peak diagnostics (CSV)", table.to_csv(index=False),
                           "brookhaven_peak_diagnostics.csv", "text/csv", on_click="ignore")
        available = sorted((row for row in rows if row["sample"] and row["reference"]),
                           key=lambda row: row["status"] != "Used")
        if available:
            selection = st.selectbox("Reflection to inspect", range(len(available)),
                                     format_func=lambda index: available[index]["reflection"])
            _plot_peak(available[selection])
        st.json(result["fit_settings"], expanded=False)


def _plot_peak(row):
    fig, axes = plt.subplots(2, 2, sharex="col", figsize=(8, 4), layout="constrained")
    for i, (key, label) in enumerate((("sample", "Sample"), ("reference", "Reference"))):
        fit = row[key]
        weights = fit["weighted_residual_rms"]
        axes[0, i].plot(fit["angle_deg"], fit["observed"], ".", ms=2, label="Observed")
        axes[0, i].plot(fit["angle_deg"], fit["fitted"], linewidth=1, label="Voigt fit")
        axes[0, i].set_title(f"{label} · weighted RMS {weights:.2f}", fontsize=10)
        axes[1, i].plot(fit["angle_deg"], fit["residual"], linewidth=1)
        axes[1, i].axhline(0, color="gray", linewidth=.7)
        axes[1, i].set_xlabel("2θ (degrees)")
    axes[0, 0].set_ylabel("Intensity (counts)")
    axes[1, 0].set_ylabel("Observed − fit (counts)")
    axes[0, 0].legend(fontsize=8)
    st.pyplot(fig)
    plt.close(fig)


def _run_fit(pair):
    with st.status("Fitting the Brookhaven sample and reference peaks…", expanded=False) as status:
        start = perf_counter()
        try:
            result = analyze_paired_profiles(pair.sample, pair.reference, ceria_x3b1.WAVELENGTH_ANGSTROM)
        except (ValueError, RuntimeError, ArithmeticError) as exc:
            LOG.warning("Brookhaven paired fit failed: %s", exc)
            status.update(label="Peak fitting stopped", state="error")
            st.error("The fit could not resolve paired peak widths. Try the BM16 ceria example "
                     "for another analysis with an instrument reference.")
            return
        st.session_state["x3b1_result"] = (result, perf_counter() - start)
        status.update(label="Paired peak fits complete", state="complete")


def render_results(pair, back_to_conditions, change_data):
    saved = st.session_state.get("x3b1_result")
    if saved is None:
        st.subheader("3 · Analyze the paired scans")
        st.caption("Fit both scans and compare size estimates for the same Brookhaven ceria sample.")
        if not st.button("Analyze paired scans", type="primary"):
            st.button("Back to conditions", on_click=back_to_conditions)
            return
        _run_fit(pair)
        if "x3b1_result" in st.session_state:
            st.rerun()
        return
    result, elapsed = saved
    st.subheader("3 · Compare coherent-domain sizes", anchor="brookhaven-ceria-results")
    st.caption("Measured CeO₂ · Brookhaven NSLS X3B1 · Live paired peak fits")
    size = result["size_nm"]
    if size is None:
        scherrer = MethodOutcome(
            SCHERRER, detail="No reflection passed the paired calibration checks.",
            next_step="Review the rejected peaks and their fit residuals below.",
        )
    else:
        scherrer = MethodOutcome(
            SCHERRER, size,
            f"Preliminary · {result['reflection_count']} of {len(result['reflections'])} "
            f"reflection pairs passed · shape factor K = {result['shape_factor']:g}",
            metric_label=SCHERRER,
        )
    wh_result = result["wh"]
    williamson_hall = MethodOutcome(
        WILLIAMSON_HALL, wh_result["size_nm"],
        detail="The corrected peaks use mixed Voigt widths. The linear fit requires additive Lorentzian widths.",
        next_step="Use a validated mixed-profile size–strain fit for these peaks.",
    )
    rietveld, gsas_review = _gsas_outcome()
    render_method_results(scherrer, williamson_hall, rietveld, scherrer_k=result["shape_factor"])
    for note in result["warnings"]:
        st.warning(note)
    st.caption("The size describes XRD coherent domains within the grains.")
    st.caption(f"{ceria_x3b1.SAMPLE_NAME} + {ceria_x3b1.REFERENCE_NAME} · {elapsed:.2f} s paired peak fitting")
    st.button("Back to conditions", on_click=back_to_conditions)
    st.button("Change data", on_click=change_data)
    _fit_details(result)
    if gsas_review is not None:
        _gsas_details(gsas_review)


def _gsas_outcome():
    try:
        review = ceria_x3b1.load_gsas_review()
    except (OSError, ValueError) as exc:
        LOG.warning("Could not verify the Brookhaven GSAS-II review: %s", exc)
        return MethodOutcome(
            GSAS_II, detail="The recorded refinement could not be verified.",
            next_step="Choose the BM16 ceria example to see a verified GSAS-II size.",
        ), None
    return MethodOutcome(
        GSAS_II, detail="Recorded refinement · The fit missed parts of the strongest reference peaks, "
                        "so the instrument correction is unreliable.",
        next_step="Verify the instrument peak shape against the reference before using a GSAS-II size.",
    ), review


def _gsas_details(review):
    with st.expander("GSAS-II refinement review"):
        for label, metrics in (("Annealed reference", review["calibration"]),
                               ("Sample", review["sample_fit"])):
            st.caption(f"{label} · Rwp {metrics['rwp_percent']:.2f}% · goodness of fit {metrics['gof']:.2f}")
        st.write(review["review_reason"])
        st.caption(review["next_step"])
        st.caption("Published legacy GSAS result for this scan: 23.6 ± 0.2 nm (volume-weighted). "
                   f"[Paper, Table 4]({ceria_x3b1.PAPER_URL})")
        st.download_button("Download GSAS-II review (JSON)", json.dumps(review, indent=2),
                           "brookhaven_gsas_ii_review.json", "application/json", on_click="ignore")
