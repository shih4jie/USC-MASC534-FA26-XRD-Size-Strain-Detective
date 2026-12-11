"""Automatic uploaded-pattern analysis around the existing scientific modules."""
import hashlib
import json
import logging
from time import perf_counter
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from ui.measurement import require_physics_metadata
from ui.method_availability import (
    SCHERRER, MethodOutcome, lpa_nn_outcome, render_method_results, rietveld_outcome,
    williamson_hall_outcome,
)
from ui.pattern_chart import render_pattern_chart
from ui.result_physics import render_peak_result_physics, render_size_summary
from xrd.batch_analysis import analyze_peaks
from xrd.peak_detection import detect_peaks

LOG=logging.getLogger(__name__)


@st.cache_data(show_spinner=False)
def _detect(x,y,prominence,smoothing,window,separation,maximum):
    return detect_peaks(x,y,prominence,smoothing=smoothing,smoothing_window=window,
                        min_separation_deg=separation,max_peaks=maximum)


def instrument_definition(conditions):
    mode=conditions["instrument_mode"]
    if mode=="Unknown":
        return {"mode":"unknown"}
    calibrated=mode in {"Calibrated local reference width","Calibrated width vs angle"}
    if calibrated and not (conditions["reference"].strip() and conditions["calibration_confirmed"]):
        raise ValueError("Complete the calibration reference and matching-condition confirmation before correcting widths.")
    info={"mode":"table" if mode=="Calibrated width vs angle" else "constant",
          "profile":conditions["profile"],"calibrated":calibrated,"reference":conditions["reference"]}
    if info["mode"]=="table":
        if not conditions.get("calibration_table"):
            raise ValueError("Provide an instrumental-width calibration table covering your reflections.")
        info.update(conditions["calibration_table"])
    else:
        info["fwhm_deg"]=conditions["instrument"]
    return info


def peak_table(result):
    rows=[]
    for row in result["peaks"]:
        fit=row["fit"]
        rows.append({"Candidate 2theta (deg)":row["candidate_deg"],
            "Fitted 2theta (deg)":row["center_deg"],"Observed FWHM (deg)":row["observed_fwhm_deg"],
            "Instrument FWHM (deg)":row["instrument_fwhm_deg"],"Sample FWHM (deg)":row["sample_fwhm_deg"],
            "Scherrer size (nm)":row["size_nm"],"Fit R²":None if fit is None else fit.r_squared,
            "Residual RMSE / amplitude":None if fit is None else fit.normalized_rmse,
            "Status":row["status"],"Warnings":"; ".join(row["warnings"])})
    return pd.DataFrame(rows)


def _pattern_plot(data,candidates,chosen,baseline):
    pattern=data["pattern"];x,y=pattern.two_theta_deg,pattern.intensity
    fig,ax=plt.subplots(figsize=(9,3.1))
    ax.plot(x,y,lw=.8,label="Uploaded intensity")
    ax.plot(x,baseline,lw=.8,alpha=.8,label="Detection background")
    if len(candidates):
        positions=np.array([np.argmin(abs(x-c)) for c in candidates])
        ax.scatter(x[positions],y[positions],marker="x",s=30,color="gray",label="Detected candidates")
    if len(chosen):
        positions=np.array([np.argmin(abs(x-c)) for c in chosen])
        ax.scatter(x[positions],y[positions],marker="o",s=32,facecolors="none",edgecolors="red",label="Selected for fitting")
    ax.set(xlabel="2θ (degrees)",ylabel="Intensity (a.u.)")
    ax.legend(fontsize=8);fig.tight_layout();st.pyplot(fig);plt.close(fig)
    st.caption("Data source: "+data["name"]+" · background/smoothing are for detection only; widths are fitted to raw supplied intensities.")
    st.caption(f"{len(x):,} supplied points · {x[0]:.4f}–{x[-1]:.4f}° · median sampling interval {np.median(np.diff(x)):.6g}° · {len(candidates)} detected candidates")


def _details(result,data,conditions,metadata,line_plot):
    with st.expander("Individual peak estimates and complete diagnostics"):
        table=peak_table(result)
        st.dataframe(table,hide_index=True,width="stretch")
        st.download_button("Download peak results",table.to_csv(index=False),file_name="xrd_peak_results.csv",mime="text/csv")
        if result["summary"]["count"]:
            s=result["summary"]
            variation = f"sample standard deviation {s['std_nm']:.3f} nm" if s['count'] > 1 else "across-peak variation unavailable with one reflection"
            st.write(f"Across {s['count']} accepted reflections: mean {s['mean_nm']:.3f} nm; {variation}; range {s['min_nm']:.3f}–{s['max_nm']:.3f} nm.")
            st.caption(s["interpretation"])
        fitted=[row for row in result["peaks"] if row["fit"] is not None]
        if fitted:
            index=st.selectbox("Inspect fitted reflection",range(len(fitted)),format_func=lambda i:f"{fitted[i]['center_deg']:.4f}° · {fitted[i]['status']}")
            row=fitted[index];fit=row["fit"]
            line_plot(fit.x,{"Observed":fit.observed,"Peak + local linear background":fit.fitted},data["name"])
            line_plot(fit.x,{"Observed − fitted":fit.residual},data["name"],ylabel="Residual (a.u.)")
            st.write("Fit interval (2theta degrees):",row["bounds_deg"])
            for warning in row["warnings"]:st.warning(warning)
        for note in result["warnings"]:st.write("• "+note)
        st.json({"measurement":metadata,"profile":conditions["profile"],"K":conditions["k"],
                 "breadth_definition":result["breadth_definition"],"instrument_corrected":result["instrument_corrected"]})
    wh=result["wh"]
    if wh["result"] is not None:
        with st.expander("Williamson–Hall plot and regression diagnostics",expanded=wh["status"]=="available"):
            r=wh["result"]
            fig,axes=plt.subplots(2,1,figsize=(8,4.7),layout="constrained")
            axes[0].scatter(r["x"],r["y"],label="Corrected fitted reflections")
            order=np.argsort(r["x"])
            axes[0].plot(np.asarray(r["x"])[order],np.asarray(r["fitted"])[order],label="Linear regression")
            axes[0].set(xlabel="4 sin θ (dimensionless)",ylabel="βsample cos θ (radians)")
            axes[0].legend(fontsize=8)
            axes[1].scatter(r["x"],r["residuals"]);axes[1].axhline(0,color="black",lw=.7)
            axes[1].set(xlabel="4 sin θ (dimensionless)",ylabel="Regression residual (radians)")
            st.pyplot(fig);plt.close(fig)
            st.caption(f"Data source: {data['name']} · {r['n_reflections']} accepted reflections · R² {r['r_squared']:.5f}")
            st.dataframe(pd.DataFrame({"4 sin theta":r["x"],"beta cos theta (rad)":r["y"],"fitted (rad)":r["fitted"],"residual (rad)":r["residuals"]}),hide_index=True,width="stretch")
            for note in r["warnings"]:st.warning(note)
            st.json(r["diagnostics"])


def render_multi_peak(data,conditions,line_plot):
    # Lazy import preserves the detailed analyzer and its integration metadata.
    from .analyze import (clear_result, back_to_conditions, change_data, workflow_metadata,
                          _ml_details, COHERENT_DOMAIN_NOTE)
    metadata=workflow_metadata(conditions)
    pattern=data["pattern"];x,y=pattern.two_theta_deg,pattern.intensity
    research = st.session_state.get("show_research_tools", False)
    phase = data.get("phase_match") if conditions.get("phase_match_confirmed") else None
    st.subheader("3 · Review peaks and analyze")
    previous_step = st.empty()
    example = data.get("example")
    matched_selection = False
    strain_fit_possible = False
    if example:
        centers = data["candidates"]
        chosen = centers.tolist()
        halfwidth = example["fit_window_half_width_deg"]
        isolated = True
        same_phase = example["profile"] == "Lorentzian"
        settings = {"centers": chosen, "halfwidth": halfwidth, "isolated": isolated, "same_phase": same_phase}
        st.caption(f"{len(chosen)} simulated reflections · {example['profile']} profile · "
                   f"{example['instrument_fwhm_deg']:g}° simulated instrument FWHM")
        if same_phase:
            st.caption("The two methods will use the same six reflections to compare size and the effect of strain.")
        with st.expander("Inspect the pattern and selected reflections"):
            _pattern_plot(data, centers, chosen, data["baseline"])
    else:
        st.caption(f"{len(x):,} uploaded points · {x[0]:.4f}–{x[-1]:.4f}° · median sampling {np.median(np.diff(x)):.6g}°")
        with st.expander("Advanced: peak detection, selection and fit windows"):
            prominence=st.slider("Peak prominence (% of corrected intensity range)",.5,50.,10.,step=.5)/100
            separation=st.number_input("Minimum peak separation (2theta degrees)",min_value=.001,max_value=30.,value=.2,step=.05,format="%.3f")
            smoothing=st.checkbox("Smooth only the detection signal (Savitzky–Golay)")
            window=int(st.number_input("Detection smoothing window (odd sample count)",min_value=5,max_value=101,value=11,step=2)) if smoothing else 11
            maximum=int(st.number_input("Maximum candidate peaks",min_value=1,max_value=100,value=30))
            manual=st.checkbox("Override automatic fit-window half width")
            halfwidth=st.number_input("Fit-window half width (degrees)",min_value=.01,max_value=20.,value=1.2,step=.05) if manual else None
            st.caption("Detection removes an estimated background. A local linear background is fitted jointly with each raw peak. Numerical checks can reject overlap, poor sampling and truncated windows; a local maximum is not phase identification.")
        try:
            centers,baseline=_detect(x,y,prominence,smoothing,window,separation,maximum)
        except (ValueError,RuntimeError) as exc:
            st.error(f"Peak detection needs your attention: {exc}. Review the smoothing window and detection settings.")
            return None
        matched = list(phase.matched_centers_deg) if phase else []
        candidates = list(dict.fromkeys([*matched, *(float(center) for center in centers)]))
        selection_key = "multi_selection_" + hashlib.sha256(np.asarray(centers).tobytes() + data["identity"].encode()).hexdigest()
        if phase:
            selection_key += "_" + hashlib.sha256(repr((phase.phase, matched)).encode()).hexdigest()
            st.caption(f"**{phase.phase}** · {len(matched)} matched peaks selected for review. Keep the ones that are clearly separated.")
        with st.expander("Review and choose peaks", expanded=st.session_state.get("multi_result") is None):
            chosen = st.multiselect("Candidate peaks to include", candidates, default=matched or candidates[:1],
                                    format_func=lambda c: f"{c:.4f}°", key=selection_key)
            if len(candidates) > 1 and not phase:
                st.caption("Selection starts with the most prominent peak candidate. Review the plot before adding other peaks.")
                st.button("Select all candidates", on_click=st.session_state.update,
                          args=({selection_key: candidates},))
            st.caption("Keep clear, separated peaks. Exclude noise, overlaps and unresolved doublets (peaks that are too close to separate).")
            _pattern_plot(data,centers,chosen,baseline)
        confirmation_id=hashlib.sha256((data["identity"]+repr(chosen)+repr(halfwidth)+conditions["profile"]).encode()).hexdigest()
        isolated = st.checkbox("I checked that each selected peak is separate and has no unresolved doublet",
                               key="multi_isolated_" + confirmation_id)
        matched_selection = bool(phase and chosen and all(center in matched for center in chosen))
        same_phase = matched_selection
        strain_fit_possible = (len(chosen) >= 3 and conditions["profile"] == "Lorentzian"
                               and conditions["instrument_mode"] != "Unknown")
        if matched_selection and strain_fit_possible:
            same_phase = st.checkbox("The selected peaks support isotropic Lorentzian size–strain analysis",
                                     key="phase_wh_" + confirmation_id,
                                     help="Confirm the widths can be added as Lorentzian contributions and the sample can be treated as isotropic. Leave unchecked if unsure.")
        elif (research or strain_fit_possible) and not matched_selection:
            same_phase=st.checkbox("Selected reflections are independent, from one identified phase, and suitable for isotropic additive Lorentzian size/strain analysis",key="multi_phase_"+confirmation_id)
        if strain_fit_possible and same_phase and isolated:
            st.caption("Analyze will estimate peak-based size and test whether the corrected peaks can also resolve size and strain together.")
        settings={"centers":chosen,"prominence":prominence,"separation":separation,"smoothing":smoothing,
                  "smoothing_window":window,"maximum":maximum,"halfwidth":halfwidth,"isolated":isolated,"same_phase":same_phase}
    identity=hashlib.sha256((data["identity"]+json.dumps(conditions,sort_keys=True)+json.dumps(settings,sort_keys=True)).encode()).hexdigest()
    saved=st.session_state.get("multi_result")
    if saved and saved["identity"]!=identity:
        clear_result();saved=None
        st.info("Previous results cleared because the input, conditions, selection or detection settings changed.")
    if not len(chosen):
        st.warning("Select at least one clear peak to enable Analyze. If no candidates were found, review the scan and detection settings.")
    elif isolated:
        st.caption(f"Ready to analyze · {len(chosen)} of {len(centers)} candidates selected. The fits will determine which peaks support a size estimate.")
    else:
        st.info("Analyze can fit widths now. To estimate size, check the plot and confirm that the selected peaks are separate.")
    if st.button("Analyze",type="primary",disabled=not len(chosen)):
        clear_result();started=perf_counter()
        with st.status("Analyzing uploaded peaks — fitting and correcting breadths…",expanded=True) as status:
            feedback_ms=(perf_counter()-started)*1000
            try:
                require_physics_metadata(metadata)
                if not conditions.get("instrument_reviewed"):
                    raise ValueError("Confirm the instrument information in Confirm conditions first.")
                result=analyze_peaks(pattern,chosen,metadata["wavelength_nm"],profile=conditions["profile"],
                    shape_factor=conditions["k"],instrument=instrument_definition(conditions),
                    same_phase_confirmed=same_phase,size_dominated=conditions["size_dominated"],
                    isolated_confirmed=isolated,window_half_width=halfwidth)
                saved={"identity":identity,"result":result,"elapsed_s":perf_counter()-started,"status_requested_ms":feedback_ms,
                       "render_token":int(perf_counter()*1_000_000_000)}
                st.session_state["multi_result"]=saved
                st.session_state["multi_scroll_result"]=True
                status.update(label="Peak analysis complete",state="complete",expanded=False)
            except (ValueError,TypeError,RuntimeError,FloatingPointError) as exc:
                status.update(label="Analysis needs your attention",state="error",expanded=False)
                st.error(f"A defensible analysis could not be completed: {exc}. Review the conditions and selected reflections.")
                saved=None
            except Exception:
                LOG.exception("Automatic peak analysis stopped")
                status.update(label="Analysis needs your attention",state="error",expanded=False)
                st.error("The numerical analysis stopped unexpectedly. Review individual windows in the detailed single-reflection mode; no size is reported for this run.")
                saved=None
    result=None
    if saved:
        result=saved["result"];s=result["summary"];wh=result["wh"];r=wh["result"]
        wh_available = wh["status"] == "available" and r is not None and r["size_nm"] is not None
        illustrated_peak = next((row for row in result["peaks"] if row["size_nm"] is not None), None)
        widths = [row["observed_fwhm_deg"] for row in result["peaks"] if row["status"] == "width only"]
        st.subheader("Analysis results", anchor="crystallite-size-results")
        st.button("Back to conditions", on_click=back_to_conditions)
        st.caption(f"Data source: {data['name']} · {saved['elapsed_s']:.3f} s analysis computation")
        if conditions.get("reused_calibration"):
            st.caption(f"Saved instrument calibration · {result['instrument']['reference']}")
        if s["count"]:
            label = "Coherent-domain size" if s["count"] == 1 else "Coherent-domain size (median)"
            method = "one accepted peak" if s["count"] == 1 else f"median of {s['count']} accepted peak estimates"
            scherrer = MethodOutcome(SCHERRER, s["median_nm"],
                                     detail=f"{result['category']} · {method} · {conditions['profile']} FWHM",
                                     metric_label=label)
        elif widths:
            scherrer = MethodOutcome(SCHERRER, detail="A fitted peak may contain overlapping reflections or an "
                                     "unresolved doublet. Peak isolation was not confirmed.",
                                     next_step="Report the fitted widths or verify that the selected peaks are isolated.")
        else:
            scherrer = MethodOutcome(SCHERRER, detail="No selected peak passed the fit and correction checks.",
                                     next_step="Inspect the peak diagnostics. Review the instrument width or select an isolated peak.")
        render_method_results(
            scherrer, williamson_hall_outcome(result),
            rietveld_outcome(synthetic=data["teaching"], few_candidates=not example and len(candidates) < 2),
            scherrer_k=result["shape_factor"], lpa_nn=lpa_nn_outcome(teaching=data["teaching"]),
        )
        summary, chart = st.columns([2, 3])
        with summary:
            if phase and matched_selection:
                st.caption(f"Confirmed phase · {phase.phase} · {len(chosen)} selected reflections")
            if s["count"]:
                st.subheader(result["category"])
                if wh_available:
                    st.metric("Microstrain (dimensionless)", f"{r['microstrain']:.6g}")
                    st.caption(f"The two size estimates differ by {abs(s['median_nm'] - r['size_nm']):.2f} nm on this scan.")
                if result["instrument"]["mode"]=="unknown":
                    st.warning("Instrument width is unknown. Scherrer values are uncorrected apparent sizes, not experimentally calibrated sizes.")
                elif not result["instrument"]["calibrated"]:
                    st.warning("This analysis uses an assumed instrument width. A matching reference measurement is needed for a calibrated correction.")
                if not conditions["size_dominated"]:
                    st.warning("Apparent Scherrer sizes attribute all remaining breadth to finite size. Strain/defects have not been separated and can bias these estimates.")
                if s["count"]>1 and not (same_phase or (phase and matched_selection)):
                    st.warning("The Scherrer median pools selected reflections without a confirmed common phase. It is a descriptive summary, not an established single-phase material size.")
                if example and example["microstrain"] > 0:
                    st.caption(f"The simulated size is {example['known_size_nm']:g} nm, and "
                               f"{example['microstrain']:.2%} microstrain broadens the peaks, "
                               "so Scherrer’s size-only estimate is lower.")
                st.caption(COHERENT_DOMAIN_NOTE)
            else:
                if widths:
                    observed = f"{widths[0]:.5f}°" if len(widths) == 1 else f"{min(widths):.5f}–{max(widths):.5f}°"
                    st.markdown(f"**Observed peak widths {observed} (2θ FWHM)**")
                    st.caption(f"**Method** · {conditions['profile']} fit of {len(widths)} usable peaks")
                    st.warning("**Peak widths only · Size withheld.** Peak isolation was not confirmed.")
                    st.info("**Next** · Report the fitted widths, or review the peak selection and confirm isolation "
                            "only if the remaining peaks are separated and free of unresolved doublets.")
                else:
                    st.error("**No size estimate.** The selected peaks did not pass the fit or instrument-correction checks. "
                             "Open **Individual peak estimates and complete diagnostics** to see why. "
                             "Review the reference width or try a clearer, isolated peak.")
                st.subheader(result["category"])
        with chart:
            render_pattern_chart(pattern, [row["center_deg"] for row in result["peaks"]
                                           if row["size_nm"] is not None])
            if illustrated_peak is not None:
                render_size_summary(
                    profile=conditions["profile"], observed_deg=illustrated_peak["observed_fwhm_deg"],
                    instrument_deg=illustrated_peak["instrument_fwhm_deg"],
                    sample_deg=illustrated_peak["sample_fwhm_deg"], size_nm=illustrated_peak["size_nm"],
                    median=s["count"] > 1,
                )
        if s["count"] > 1:
            variation = f"sample standard deviation {s['std_nm']:.2f} nm"
            st.caption(f"{s['count']} of {len(result['peaks'])} selected candidates accepted · range {s['min_nm']:.2f}–{s['max_nm']:.2f} nm · {variation}")
            st.caption("Across-peak variation is descriptive; it is not a confidence interval or evidence that the domains are isotropic.")
        if wh_available:
            st.caption(f"Williamson–Hall · ε = {r['microstrain']*100:.5g}% · regression R² {r['r_squared']:.5f}.")
            for note in r["warnings"]:st.warning(note)
        if s["count"]<len(result["peaks"]):
            st.warning(f"{len(result['peaks'])-s['count']} selected candidates did not produce a size; their fit/correction reasons are retained below.")
        if illustrated_peak is None:
            illustrated_peak = next((row for row in result["peaks"] if row["status"] == "width only"), None)
        if illustrated_peak is not None:
            render_peak_result_physics(
                profile=conditions["profile"], wavelength_nm=metadata["wavelength_nm"],
                shape_factor=conditions["k"], center_deg=illustrated_peak["center_deg"],
                observed_deg=illustrated_peak["observed_fwhm_deg"],
                instrument_deg=illustrated_peak["instrument_fwhm_deg"],
                sample_deg=illustrated_peak["sample_fwhm_deg"], size_nm=illustrated_peak["size_nm"],
                median=s["count"] > 1, williamson_hall=wh_available,
            )
    else:
        previous_step.button("Back to conditions", on_click=back_to_conditions)
    st.button("Change data",on_click=change_data)
    if saved:
        _details(result,data,conditions,metadata,line_plot)
    _ml_details(pattern,metadata)
    if st.session_state.pop("multi_scroll_result",False):
        st.html("""<script>/* multi result TOKEN */
        requestAnimationFrame(() => requestAnimationFrame(() => {
          const h = document.getElementById('crystallite-size-results');
          const m = document.querySelector('[data-testid="stMain"]');
          if (h && m) m.scrollBy({top: h.getBoundingClientRect().top - 80, behavior:'instant'});
        }));</script>""".replace("TOKEN",str(saved["render_token"])),unsafe_allow_javascript=True)
    if result is not None:
        return {**result,"size_nm":result["summary"]["median_nm"]}
    return None
