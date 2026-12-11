"""The recorded comparison of two laboratory Cu measurements of ceria."""

from io import BytesIO

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from xrd import ceria_cu
from .method_availability import GSAS_II, SCHERRER, WILLIAMSON_HALL, MethodOutcome, render_method_results


TRIAL_LABEL = "Measured ceria · Compare two Cu instruments"


def render_conditions(back_to_data, compare):
    st.subheader("2 · Confirm conditions")
    st.button("Back to data", on_click=back_to_data)
    st.write("Le Mans and Birmingham measured the same cubic CeO₂ powder. Each measurement has its own annealed ceria reference scan.")
    st.caption("Flat-plate Bragg–Brentano · Cu Kα₁ 1.5406 Å and Kα₂ 1.5444 Å · 20–150° 2θ")
    for column, instrument_id in zip(st.columns(2), ceria_cu.INSTRUMENTS):
        column.markdown(f"**{ceria_cu.INSTRUMENTS[instrument_id]}**")
        column.caption(f"Kα₂/Kα₁ intensity ratio {ceria_cu.DOUBLET_RATIOS[instrument_id]:g}")
    st.caption(f"[Published measurement and reference scans]({ceria_cu.DATASET_URL})")
    confirmed = st.checkbox("I reviewed the published conditions and the matched reference scans", key="cu_ceria_reviewed")
    if st.button("Confirm and compare", type="primary", disabled=not confirmed):
        with st.status("Opening the verified refinements…", expanded=False) as status:
            compare()
            status.update(label="Refinements ready", state="complete")
        st.rerun()


def _plot_refinement(record):
    profiles = pd.read_csv(BytesIO(record.artifacts["fit_profiles.csv"]), dtype={"reflection": str})
    instrument, reflection_column = st.columns(2)
    dataset_id = instrument.selectbox("Instrument", list(ceria_cu.INSTRUMENTS),
                                      format_func=ceria_cu.INSTRUMENTS.get, key="cu_ceria_plot_instrument")
    instrument_profiles = profiles.loc[profiles["dataset_id"] == dataset_id]
    reflection = reflection_column.selectbox("Reflection", instrument_profiles["reflection"].unique(),
                                             key=f"cu_ceria_plot_peak_{dataset_id}")
    peak = instrument_profiles.loc[instrument_profiles["reflection"] == reflection]
    fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), sharex="col", layout="constrained")
    for position, (series, title) in enumerate((("sample", "S1 · Broadened sample"), ("reference", "S2 · Annealed reference"))):
        native = peak.loc[peak["series"] == series].sort_values("two_theta_deg")
        x = native["two_theta_deg"]
        axes[0, position].plot(x, native["observed_counts"], ".", ms=2.5, label="Observed")
        axes[0, position].plot(x, native["fitted_counts"], linewidth=1.1, label="Fit")
        axes[0, position].set_title(title, fontsize=10)
        axes[1, position].plot(x, native["residual_counts"], linewidth=.9)
        axes[1, position].axhline(0, color="gray", linewidth=.7)
        axes[1, position].set_xlabel("2θ (degrees)")
    axes[0, 0].set_ylabel("Intensity (counts)")
    axes[1, 0].set_ylabel("Observed − fit (counts)")
    axes[0, 0].legend(fontsize=8)
    st.pyplot(fig)
    plt.close(fig)


def _details(record):
    with st.expander("Fit and calibration details"):
        report = record.report
        st.markdown("**Method**")
        st.write(report["method"])
        st.caption(report["size_definition"])
        for data in report["datasets"]:
            st.markdown(f"**{ceria_cu.INSTRUMENTS[data['id']]}**")
            counts = data["n_reflections"]
            metrics = data["fit_metrics"]
            st.caption(f"{counts} usable reflections · Sample Rwp {metrics['sample_rwp_percent']:.2f}% · "
                       f"Reference Rwp {metrics['reference_rwp_percent']:.2f}%")
            if interval := data.get("size_interval_nm"):
                st.caption(f"95% reflection-resampling interval {interval[0]:.2f}–{interval[1]:.2f} nm. "
                           "This describes across-peak variation. Calibration and shape-factor uncertainties need separate evaluation.")
            st.write(data["strain"]["reason"])
            for item in data["source_files"]:
                lo, hi = item["range_deg"]
                st.caption(f"[{item['filename']}]({item['url']}) · {item['series'].capitalize()} · {lo:g}–{hi:g}° 2θ · "
                           f"{item['points']:,} points · {item['step_deg']:g}° median step")
        _plot_refinement(record)
        for note in report["limitations"]:
            st.caption(note)
        st.markdown(f"The publication reports volume-weighted sizes of 22.9 nm (Le Mans) and 22.3 nm (Birmingham). "
                    f"Those values use a different size definition. [Published Table 2]({ceria_cu.PAPER_URL})")
        st.download_button("Download refinement record (JSON)", record.json_bytes, "ceria_cu_refinement.json",
                           "application/json", on_click="ignore")
        for name, label in (("peak_diagnostics.csv", "Download reflection diagnostics (CSV)"),
                            ("fit_profiles.csv", "Download observed, fitted and residual profiles (CSV)")):
            st.download_button(label, record.artifacts[name], f"ceria_cu_{name}", "text/csv", on_click="ignore")


def render_comparison(record, back_to_conditions, change_data):
    st.subheader("3 · Compare Cu ceria sizes", anchor="cu-ceria-results")
    st.caption("Recorded refinement · Same CeO₂ powder measured on two Cu instruments")
    datasets = record.report["datasets"]
    measurements = tuple((ceria_cu.INSTRUMENTS[data["id"]], data["size_nm"]) for data in datasets)
    scherrer = MethodOutcome(
        SCHERRER, detail="Apparent coherent-domain sizes from recorded paired Voigt fits.",
        measurements=measurements,
    )
    williamson_hall = MethodOutcome(
        WILLIAMSON_HALL, detail="The two Cu scans were corrected with mixed Voigt profiles. "
                                "The linear fit requires additive Lorentzian widths.",
        next_step="Use a validated mixed-profile size–strain fit for these peaks.",
    )
    rietveld = MethodOutcome(
        GSAS_II, detail="Neither Cu scan has a verified GSAS-II full-pattern result.",
        next_step="Calibrate a full-pattern recipe for each instrument. The measured BM16 example shows a verified refinement.",
    )
    render_method_results(scherrer, williamson_hall, rietveld, scherrer_k=ceria_cu.RECORDED_SCHERRER_SHAPE_FACTOR)
    for data in datasets:
        instrument = ceria_cu.INSTRUMENTS[data["id"]]
        st.caption(f"{instrument} · {data['n_reflections']} fitted reflections · Microstrain {data['strain']['status']}")
    sizes = [data["size_nm"] for data in datasets]
    if all(size is not None for size in sizes):
        st.markdown(f"**Absolute size difference {abs(sizes[0] - sizes[1]):.2f} nm**")
    else:
        st.info("A size difference needs a resolved estimate on both instruments. Review the fit and calibration details for the limiting conditions.")
    st.warning("**Preliminary estimates.** Microstrain and residual instrument effects can affect these sizes. "
               "The difference checks instrument-to-instrument agreement on one powder.")
    st.caption("Each scan uses the annealed reference from its own instrument. An independent size reference is needed to assess accuracy.")
    st.button("Back to conditions", on_click=back_to_conditions)
    st.button("Change data", on_click=change_data)
    _details(record)
