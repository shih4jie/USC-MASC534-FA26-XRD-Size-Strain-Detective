"""Explain the quantities already computed by the peak-analysis engine."""
import streamlit as st


RESULT_PHYSICS_LABEL = "How this result was calculated"
SCHERRER_EQUATION = r"D=\frac{K\lambda}{\beta_{\mathrm{sample}}\cos\theta}"
WIDTH_CORRECTION = {
    "Gaussian": r"\beta_{\mathrm{sample}}=\sqrt{\beta_{\mathrm{obs}}^2-\beta_{\mathrm{inst}}^2}",
    "Lorentzian": r"\beta_{\mathrm{sample}}=\beta_{\mathrm{obs}}-\beta_{\mathrm{inst}}",
}


def render_bragg_and_scherrer():
    st.markdown("**Peak position — Bragg’s law**")
    st.latex(r"2d\sin\theta=n\lambda")
    st.caption("The peak position gives the lattice-plane spacing d for a known wavelength λ and order n. "
               "θ is half the measured angle 2θ.")
    st.markdown("**Peak width — Scherrer size**")
    st.latex(SCHERRER_EQUATION)
    st.caption("D is the coherent-domain size, K is the shape factor, and β is the sample FWHM "
               "on the 2θ axis in radians for the equation. The readout below shows widths in degrees.")


def render_size_summary(*, profile, observed_deg, instrument_deg, sample_deg, size_nm, median=False):
    st.markdown("**Peak width to size**")
    if instrument_deg is not None:
        st.caption(f"Observed {observed_deg:.5f}° · Instrument {instrument_deg:.5f}° · Corrected {sample_deg:.5f}°")
        st.latex(WIDTH_CORRECTION[profile])
        size_equation = SCHERRER_EQUATION
    else:
        st.caption(f"Observed {observed_deg:.5f}° · Instrument width unknown")
        size_equation = SCHERRER_EQUATION.replace(r"\mathrm{sample}", r"\mathrm{obs}")
    st.latex(size_equation + rf"={size_nm:.2f}\ \mathrm{{nm}}")
    st.caption("The size equation uses the peak width in radians.")
    if median:
        st.caption("Worked example for one reflection. The reported size is the median of the accepted peaks.")


def render_peak_result_physics(*, profile, wavelength_nm, shape_factor, center_deg,
                               observed_deg, instrument_deg, sample_deg, size_nm,
                               median=False, williamson_hall=False):
    with st.expander(RESULT_PHYSICS_LABEL):
        render_bragg_and_scherrer()
        st.markdown("**Instrument broadening**")
        if instrument_deg is None:
            st.caption("Instrument width is unknown. Any size shown here uses the observed width "
                       "and is an uncorrected apparent estimate.")
        else:
            st.latex(WIDTH_CORRECTION[profile])

        st.markdown("**One reflection from this fit**" if median else "**Values for this reflection**")
        values = [
            f"2θ = {center_deg:.4f}°", f"λ = {wavelength_nm:g} nm", f"K = {shape_factor:g}",
            f"Observed FWHM = {observed_deg:.5f}°",
        ]
        if instrument_deg is not None:
            values.append(f"Instrument FWHM = {instrument_deg:.5f}°")
            if sample_deg is not None:
                values.append(f"Corrected FWHM = {sample_deg:.5f}°")
        if size_nm is not None:
            values.append(f"Scherrer size = {size_nm:.2f} nm")
        st.write(" · ".join(values))
        if median:
            st.caption("The headline size is the median over the accepted reflections.")

        if williamson_hall:
            st.markdown("**Size and microstrain — Williamson–Hall**")
            st.latex(r"\beta_{\mathrm{sample}}\cos\theta=\frac{K\lambda}{D}+4\epsilon\sin\theta")
            st.caption("The intercept gives size and the slope against 4 sin θ gives effective microstrain ε. "
                       "This fit uses additive Lorentzian widths and isolated, corrected reflections from one phase.")

        st.markdown("**Physical resolution and assumptions**")
        st.write("The sample broadening is unresolved when the observed width is at or below the instrument "
                 "width. Near that limit, a small change in calibration can cause a large change in size.")
        st.caption("The fit screens out peaks with fewer than five median sampling steps per FWHM. "
                   "Peak overlap, microstrain and defects can also change the width. Scherrer size requires "
                   "an isolated reflection, a justified K, and size-dominated broadening.")
