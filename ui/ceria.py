"""Streamlit workflow for the verified ESRF BM16 sample."""
from http.client import HTTPException
import json
import logging
import os
from pathlib import Path
import ssl
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.request import urlopen

import certifi
import pandas as pd
import streamlit as st

from physics.units import wavelength_nm
from xrd import ceria
from .method_availability import GSAS_II, SCHERRER, WILLIAMSON_HALL, MethodOutcome, render_method_results
from .pattern_chart import render_pattern_chart
from .result_physics import RESULT_PHYSICS_LABEL, render_bragg_and_scherrer

LOG = logging.getLogger(__name__)
_GEOMETRIES = ["Unknown / not declared", ceria.GEOMETRY, "Other geometry"]


def _sample_path():
    default_folder = ceria.ASSETS.parent.parent / "data" / "ceria_bm16"
    return Path(os.environ.get("XRD_CERIA_DATA_DIR", default_folder)) / ceria.SAMPLE_NAME


def _cached_ceria_example(path):
    try:
        with path.open("rb") as stream:
            content = stream.read(250_001)
    except OSError:
        return None
    return content if ceria.is_sample(content) else None


def load_ceria_example():
    """Retrieve and verify the exact published pattern used for the recorded fit."""
    path = _sample_path()
    cached = _cached_ceria_example(path)
    if cached is not None:
        return cached

    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    try:
        with urlopen(ceria.SOURCE + ceria.SAMPLE_NAME, timeout=8, context=context) as response:
            content = response.read(250_001)
    except HTTPException as exc:
        raise OSError("The archive returned an incomplete response.") from exc
    if not ceria.is_sample(content):
        raise ValueError("The published ceria pattern no longer matches the recorded sample.")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent, prefix=".download-") as folder:
            staged = Path(folder) / ceria.SAMPLE_NAME
            staged.write_bytes(content)
            staged.replace(path)
    except OSError as exc:
        LOG.warning("The verified ceria sample could not be cached: %s", exc)
    return content


def render_reference_download():
    cached = _cached_ceria_example(_sample_path())
    if cached is None:
        st.link_button("Download original measured ceria (.xy)", ceria.SOURCE + ceria.SAMPLE_NAME)
    else:
        st.download_button("Download original measured ceria (.xy)", cached,
                           ceria.SAMPLE_NAME, "text/plain", on_click="ignore")
    if st.session_state.get("show_research_tools", False):
        st.markdown(f"[Measured annealed reference]({ceria.SOURCE + ceria.REFERENCE_NAME}) · "
                    f"[IUCr dataset]({ceria.SOURCE}s-s_rr.htm)")
        for filename, label in (("9009008.cif", "Phase structure (CIF)"),
                                ("bm16.instprm", "Derived instrument profile (.instprm)")):
            st.download_button(label, (ceria.ASSETS / filename).read_bytes(), filename)


def _guided_conditions(data):
    st.markdown("**Review the published conditions for this example**")
    st.markdown(f"**Wavelength** {ceria.WAVELENGTH_ANGSTROM:g} Å · **Geometry** {ceria.GEOMETRY}")
    st.caption(f"ESRF BM16 · cubic CeO₂ · degrees 2θ · [Published record]({ceria.SOURCE}s-s_rr.htm)")
    st.write("Both methods use an annealed reference scan to correct instrument broadening and assume zero microstrain.")
    conditions = data.setdefault("ceria_conditions", {})
    confirmed = st.checkbox("I confirm the published conditions and the zero-microstrain fitting assumption",
                            value=conditions.get("guided_confirmed", False))
    conditions["guided_confirmed"] = confirmed
    if st.button("Confirm and analyze", type="primary", disabled=not confirmed):
        st.session_state["ceria_run_requested"] = True
        st.session_state["workflow_stage"] = 3
        st.rerun()


def render_conditions(data, *, back_to_data):
    st.subheader("2 · Confirm conditions")
    st.button("Back to data", on_click=back_to_data)
    if data.get("guided_ceria"):
        _guided_conditions(data)
        return
    st.caption(f"{data['name']} · original IUCr round-robin measurement matched by file contents.")
    st.markdown("**Required for the ceria comparison**")
    st.info("The published record gives cubic ceria (CeO₂), ESRF BM16, "
            "λ = 0.39982 Å, 2θ in degrees and powder capillary geometry with an analyzer detector.")
    a, b = st.columns([2, 1])
    conditions = data.setdefault("ceria_conditions", {})
    units = ["angstrom", "nm", "pm"]
    value = a.number_input("Wavelength", value=conditions.get("wavelength", ceria.WAVELENGTH_ANGSTROM),
                           min_value=.00001, format="%.6f", key="bm16_wavelength")
    unit = b.selectbox("Wavelength unit", units, index=units.index(conditions.get("unit", units[0])),
                       key="bm16_unit")
    geometry = st.selectbox("Measurement geometry", _GEOMETRIES,
                            index=_GEOMETRIES.index(conditions.get("geometry", _GEOMETRIES[0])),
                            key="bm16_geometry")
    if geometry == _GEOMETRIES[0]:
        st.caption("If you are unsure of the geometry, verify it in the published record before continuing.")
    verified = st.checkbox("I verified these conditions and the CeO₂ phase against the published record.",
                           value=conditions.get("verified", False), key="bm16_verified")
    calibration = st.checkbox(
        "I accept the annealed reference as the instrument baseline and a size-only comparison "
        "with strain fixed to zero.", value=conditions.get("calibration", False), key="bm16_calibration")
    conditions.update(wavelength=value, unit=unit, geometry=geometry, verified=verified, calibration=calibration)
    if st.button("Continue to analysis", type="primary"):
        if geometry != ceria.GEOMETRY:
            st.error("Select the recorded powder capillary geometry with an analyzer detector. "
                     "For a different measurement, use the standard Physics workflow.")
        elif not verified or abs(wavelength_nm(value, unit) - ceria.WAVELENGTH_ANGSTROM / 10) > 5e-8:
            st.error("Verify the published wavelength of 0.39982 Å (0.039982 nm) and confirm the record above.")
        elif not calibration:
            st.error("Review and accept the matched annealed reference and size-only assumption before comparing the fits.")
        else:
            st.session_state["workflow_stage"] = 3
            st.rerun()


def _refine(content, evidence, *, guided=False):
    executable = os.environ.get("XRD_GSAS_PYTHON")
    source = "this trial pattern" if guided else "this exact upload"
    if not executable:
        return evidence["gsas"], f"Recorded GSAS-II refinement for {source}"
    with TemporaryDirectory(prefix="xrd-upload-") as scratch:
        folder = Path(scratch)
        sample = folder / ceria.SAMPLE_NAME
        sample.write_bytes(content)
        output = folder / "result.json"
        run = subprocess.run(
            [executable, "-m", "validation.refine_ceria_bm16", "--sample", str(sample), "--out", str(output)],
            cwd=ceria.ASSETS.parent.parent, capture_output=True, text=True, timeout=90, check=False,
        )
        if run.returncode != 0:
            LOG.error("GSAS-II process exited with status %d: %s", run.returncode, run.stderr[-3000:])
            raise RuntimeError("GSAS-II could not complete the refinement.")
        return json.loads(output.read_text())["gsas"], f"Live GSAS-II refinement of {source}"


def render_analysis(data, *, change_data, back_to_conditions):
    st.subheader("3 · Compare ceria sizes", anchor="ceria-comparison")
    st.button("Back to conditions", on_click=back_to_conditions)
    st.caption(f"Measured ceria · ESRF BM16 · {ceria.WAVELENGTH_ANGSTROM:g} Å · analyzer capillary scan")
    content = data["ceria_content"]
    guided = data.get("guided_ceria", False)
    requested = st.session_state.pop("ceria_run_requested", False)
    saved = st.session_state.get("ceria_result") or {}
    compare_button = not requested and not (guided and "gsas" in saved)
    if compare_button and not saved:
        st.caption("The four ceria peaks are selected from the comparison protocol. Select Compare Physics and GSAS-II to run the analysis.")
    run_comparison = requested or (compare_button and st.button("Compare Physics and GSAS-II", type="primary"))
    if run_comparison:
        started = perf_counter()
        st.session_state.pop("ceria_result", None)
        progress = st.empty()
        with progress.status("Analyzing the pattern and checking the matched calibration…", expanded=True) as status:
            try:
                evidence = ceria.load_evidence()
                physics = ceria.physics_comparison(content, evidence["local_reference_fits"])
            except (ValueError, RuntimeError, OSError, KeyError, FloatingPointError):
                LOG.exception("Matched ceria Physics analysis failed")
                st.session_state.pop("ceria_result", None)
                status.update(label="Physics fit needs attention", state="error", expanded=False)
                st.error("The matched calibration or peak fit could not be verified. Download the original measured "
                         "file again or use the standard Physics workflow and review your inputs.")
            else:
                result = {"physics": physics}
                st.session_state["ceria_result"] = result
                try:
                    gsas, label = _refine(content, evidence, guided=guided)
                    diff, percent = ceria.comparison_difference(physics["size_nm"], gsas["size_nm"])
                except (ValueError, OSError, KeyError, RuntimeError, subprocess.TimeoutExpired):
                    LOG.exception("Live GSAS-II refinement failed")
                    status.update(label="Physics complete · GSAS-II needs attention", state="error", expanded=False)
                else:
                    result.update(gsas=gsas, label=label, difference=diff, percent=percent,
                                  elapsed_s=perf_counter() - started)
                    status.update(label="Comparison complete", state="complete", expanded=False)
        if "gsas" in st.session_state.get("ceria_result", {}):
            progress.empty()

    result = st.session_state.get("ceria_result")
    if result:
        physics = result["physics"]
        reflections = physics["reflections"]
        scherrer = MethodOutcome(
            SCHERRER, physics["size_nm"],
            "Median of four peaks corrected for instrument broadening with the annealed reference.",
            metric_label="Physics · Scherrer",
        )
        williamson_hall = MethodOutcome(
            WILLIAMSON_HALL, detail="These reference-corrected peaks use mixed Voigt widths. "
                                    "The linear fit requires additive Lorentzian widths.",
            next_step="Use a validated mixed-profile size–strain fit for these peaks.",
        )
        gsas = result.get("gsas")
        if gsas is not None:
            low, high = ceria.FIT_LIMITS_DEG
            rietveld = MethodOutcome(
                GSAS_II, gsas["size_nm"],
                f"Full-pattern isotropic size from the fitted range {low:.1f}–{high:.1f}° 2θ.",
                metric_label="GSAS-II · Rietveld",
            )
        else:
            rietveld = MethodOutcome(
                GSAS_II, detail="The configured GSAS-II solver could not complete a verified refinement.",
                next_step="Check its installation or retry the refinement.",
            )
        render_method_results(scherrer, williamson_hall, rietveld, scherrer_k=ceria.SCHERRER_SHAPE_FACTOR)
        if gsas is not None:
            st.markdown(f"**Absolute difference {result['difference']:.2f} nm** · "
                        f"**Percent difference {result['percent']:.2f}%**")
            st.caption(f"{result['label']} · Rwp {gsas['rwp_percent']:.2f}%")
            st.warning("GSAS-II fixed microstrain at zero as a fitting assumption. "
                       "Scherrer assumes negligible strain.")
        else:
            st.warning("The Scherrer size assumes negligible strain.")
        render_pattern_chart(data["pattern"], [row["observed"]["center_deg"] for row in reflections],
                             labels=[f"({row['reflection']})" for row in reflections])
        with st.expander(RESULT_PHYSICS_LABEL):
            render_bragg_and_scherrer()
            st.markdown("**Four corrected peaks**")
            st.markdown("**Matched instrument reference — Voigt correction**")
            st.latex(r"\sigma_{\mathrm{sample}}^2=\sigma_{\mathrm{obs}}^2-\sigma_{\mathrm{ref}}^2,"
                     r"\qquad\gamma_{\mathrm{sample}}=\gamma_{\mathrm{obs}}-\gamma_{\mathrm{ref}}")
            st.caption("Subtract the Gaussian variances and the Lorentzian half-widths separately, "
                       "then calculate the FWHM of the corrected Voigt profile.")
            first = reflections[0]
            st.write(f"Reflection ({first['reflection']}) · λ = {ceria.WAVELENGTH_ANGSTROM / 10:g} nm · "
                     f"K = {ceria.SCHERRER_SHAPE_FACTOR:g} · "
                     f"Corrected FWHM = {first['corrected_fwhm_deg']:.5f}° · "
                     f"Scherrer size = {first['size_nm']:.2f} nm")
            st.caption("The reported Scherrer size is the median of the four Scherrer size estimates.")
            if gsas is not None:
                st.markdown("**Full-pattern fit**")
                st.caption(f"GSAS-II fits the measured profile from {low:.1f}–{high:.1f}° 2θ. "
                           "The reported coherent-domain size is one fitted value for all directions.")
            st.markdown("**Physical resolution and assumptions**")
            st.write("If an observed component is at or below its matched reference, that component is unresolved. "
                     "Near this limit, small errors in the reference width strongly affect the size.")
            st.write("Coherent-domain size describes the length over which the crystal diffracts coherently. "
                     "Grain size requires a separate measurement.")
            st.write("The annealed reference can retain broadening. Residual strain, anisotropy, and width "
                     "conventions can affect agreement between the fits.")
            st.caption("The percentage uses the mean of the two sizes and describes method disagreement.")
        if st.session_state.get("show_research_tools", False):
            with st.expander("Fit diagnostics and reproducibility"):
                rows = [{"Reflection": row["reflection"], "Corrected FWHM (°)": row["corrected_fwhm_deg"],
                         "Physics size (nm)": row["size_nm"],
                         "Sample weighted residual RMS": row["observed"]["weighted_residual_rms"],
                         "Reference weighted residual RMS": row["reference"]["weighted_residual_rms"]}
                        for row in physics["reflections"]]
                st.dataframe(pd.DataFrame(rows), hide_index=True)
                if "gsas" in result:
                    st.caption(f"Server computation took {result['elapsed_s']:.2f} s.")
                    st.json(result["gsas"])
                st.markdown("[IUCr round-robin paper](https://doi.org/10.1107/S0021889804022551) · "
                            "[Phase structure, COD 9009008](https://www.crystallography.net/cod/9009008.html)")
    st.button("Change data", on_click=change_data)
    if run_comparison and result:
        token = str(int(perf_counter() * 1e9))
        # As in the standard analyzer, position a newly rendered result below
        # Streamlit's fixed header. The script contains no upload data.
        st.html("""<script>/* RUN_TOKEN */
        requestAnimationFrame(() => requestAnimationFrame(() => {
          const heading = document.getElementById('ceria-comparison');
          const main = document.querySelector('[data-testid="stMain"]');
          if (heading && main) main.scrollBy({top: heading.getBoundingClientRect().top - 70, behavior: 'instant'});
        }));
        </script>""".replace("RUN_TOKEN", token), unsafe_allow_javascript=True)
