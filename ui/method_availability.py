"""Show the outcome and limitations of each size method for this analysis."""

from dataclasses import dataclass
from math import isfinite

import streamlit as st


SCHERRER = "Scherrer"
WILLIAMSON_HALL = "Williamson–Hall"
GSAS_II = "GSAS-II (Rietveld)"
LPA_NN = "LPA-NN"

RIETVELD_REQUIREMENTS = (
    "Full-pattern fitting needs multiple phase reflections, a verified crystal "
    "structure (CIF), a matching instrument profile calibrated for the scan, "
    "and a verified refinement setup."
)


@dataclass(frozen=True)
class MethodOutcome:
    method: str
    size_nm: float | None = None
    detail: str = ""
    next_step: str = ""
    status: str = "Size withheld"
    metric_label: str | None = None
    measurements: tuple[tuple[str, float | None], ...] = ()


def williamson_hall_outcome(result=None, *, single_reflection=False, teaching=False):
    select_peaks = "Select at least three separated reflections from the same phase across a wider angular range."
    if single_reflection:
        next_step = ("Choose Synthetic Lorentzian six peaks · 80 nm to try a size–strain fit."
                     if teaching else f"Switch to Automatic multi-peak. {select_peaks}")
        return MethodOutcome(WILLIAMSON_HALL, detail="This analysis fits one reflection. "
                             "Separating size and strain requires several reflection widths at different angles.",
                             next_step=next_step)
    wh = result["wh"]
    fit = wh["result"]
    if wh["status"] == "available" and fit is not None and fit["size_nm"] is not None:
        return MethodOutcome(WILLIAMSON_HALL, fit["size_nm"],
                             detail=f"{wh['category']} · {fit['n_reflections']} corrected reflections.",
                             metric_label="Coherent-domain size · Williamson–Hall")
    if len(result["peaks"]) < 3:
        count = len(result["peaks"])
        selection = "Only 1 reflection was selected." if count == 1 else f"Only {count} reflections were selected."
        return MethodOutcome(WILLIAMSON_HALL, detail=f"{selection} "
                             "The fit needs at least three to estimate size and strain.",
                             next_step=select_peaks)
    if result["profile"] != "Lorentzian":
        return MethodOutcome(WILLIAMSON_HALL, detail=f"The fitted widths use a {result['profile']} profile. "
                             "This linear fit requires additive Lorentzian widths.",
                             next_step="Use Lorentzian fits only if the peak shape and calibration support them.")
    if result["instrument"]["mode"] == "unknown":
        return MethodOutcome(WILLIAMSON_HALL, detail="Instrument broadening is unknown. "
                             "The fitted widths still contain the instrument response.",
                             next_step="Add a matching Lorentzian reference correction in Confirm conditions.")
    return MethodOutcome(WILLIAMSON_HALL, detail=wh["reason"],
                         next_step="Review the selected reflections, their angular spread and the width correction.")


def rietveld_outcome(*, synthetic=False, few_candidates=False):
    example = "Choose the measured ESRF BM16 ceria example to see a verified full-pattern fit."
    if synthetic:
        return MethodOutcome(GSAS_II, detail="This teaching trace simulates peak shapes without a verified crystal structure.",
                             next_step=example)
    if few_candidates:
        return MethodOutcome(GSAS_II, detail="The current peak search found fewer than two candidates. "
                             "A single peak cannot constrain a full-pattern fit.",
                             next_step=f"Check the scan range and peak detection. {example}")
    return MethodOutcome(GSAS_II, detail=RIETVELD_REQUIREMENTS,
                         next_step=f"This upload has no verified refinement setup. {example}")


def lpa_nn_outcome(*, teaching=False):
    if teaching:
        detail = "This teaching trace is outside the model's validated test data. "
    else:
        detail = "Experimental accuracy has yet to be established with independent size references "
        detail += "for a compatible phase and measurement setup."
    return MethodOutcome(LPA_NN, detail=detail,
                         next_step="Use ML Demo under Show research tools to try a validated simulated example.")


def render_fixed_scherrer_comparison(size_nm, current_k, *, measurements=()):
    """Compare K values on the same fit; Scherrer size scales linearly with K."""
    estimates = measurements or (("", size_nm),)
    if not current_k or not isfinite(current_k) or current_k <= 0:
        return
    available = [(label, size / current_k) for label, size in estimates
                 if size is not None and isfinite(size) and size > 0]
    if not available:
        return
    st.markdown("**Scherrer shape factor comparison**")
    for label, size_per_k in available:
        prefix = f"{label} · " if label else ""
        st.markdown(f"{prefix}K = 0.777 · **{size_per_k * 0.777:.2f} nm**  \n"
                    f"{prefix}K = 0.900 · **{size_per_k * 0.900:.2f} nm**")
    st.caption(f"Main result uses K = {current_k:g}. Both estimates use the same fitted peaks and instrument assumptions.")
    st.caption("K = 0.777 was fitted to 20 Pt/C, Pd/C and Ir/C XRD references. "
               "Its accuracy on other materials and instruments is unestablished.")


def _render_outcome(outcome, *, scherrer_k=None):
    key = {
        SCHERRER: "scherrer", WILLIAMSON_HALL: "williamson_hall",
        GSAS_II: "gsas_ii", LPA_NN: "lpa_nn",
    }[outcome.method]
    with st.container(border=True, key=f"method_result_{key}"):
        st.markdown(f"**{outcome.method}**")
        if outcome.measurements:
            for label, size in outcome.measurements:
                if size is None:
                    st.markdown(f"**{label} · Size withheld**")
                else:
                    st.metric(label, f"{size:.2f} nm")
        elif outcome.size_nm is not None:
            st.metric(outcome.metric_label or "Coherent-domain size", f"{outcome.size_nm:.2f} nm",
                      label_visibility="collapsed")
        else:
            st.markdown(f"**{outcome.status}**")
        if outcome.detail:
            st.caption(outcome.detail)
        if outcome.next_step:
            st.caption(f"Next · {outcome.next_step}")
        if outcome.method == SCHERRER:
            render_fixed_scherrer_comparison(outcome.size_nm, scherrer_k, measurements=outcome.measurements)


def render_method_results(scherrer, williamson_hall, gsas_ii, *, scherrer_k, lpa_nn=None, heading=True):
    """In app order, show four comparable cards for the scan just analyzed."""
    if heading:
        st.markdown("**Coherent-domain size by method**")
    for pair in ((scherrer, williamson_hall), (gsas_ii, lpa_nn or lpa_nn_outcome())):
        for column, outcome in zip(st.columns(2), pair):
            with column:
                _render_outcome(outcome, scherrer_k=scherrer_k)
