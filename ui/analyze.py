"""Three-step workflow for uploaded and example XRD patterns."""
from contextlib import nullcontext
import hashlib
import json
import logging
from math import isfinite
from pathlib import Path
from statistics import mean, stdev
from time import perf_counter
import numpy as np
import pandas as pd
import streamlit as st
from xrd.io import read_pattern
from xrd.peak_detection import detect_peaks
from xrd.analysis import analyze_window
from ml.inference import predict_crystallite_size
from .measurement import UNKNOWN_GEOMETRY, SUPPORTED_POWDER_GEOMETRIES, measurement_metadata, require_physics_metadata
from .feedback import show_problem, error_kind
from .method_availability import (
    SCHERRER, MethodOutcome, lpa_nn_outcome, render_method_results, rietveld_outcome,
    williamson_hall_outcome,
)
from .pattern_chart import render_fit_window, render_pattern_chart
from .result_physics import render_peak_result_physics, render_size_summary
from xrd.instrument_io import read_width_calibration
from xrd import ceria, ceria_cu
from xrd.phase_identification import identify_phases
from . import ceria as ceria_ui
from . import ceria_cu as ceria_cu_ui
from . import ceria_x3b1 as x3b1_ui

LOG = logging.getLogger(__name__)
UPLOAD_SOURCE = "Upload your own pattern"
DEMO_SOURCE = "DEMO file.csv · Built-in 40 nm example"
CERIA_TRIAL = "Measured ceria · ESRF BM16 · Physics + GSAS-II"
SINGLE_PEAK_TRIAL = "Synthetic Gaussian single peak · 40 nm"
COHERENT_DOMAIN_NOTE = ("A coherent domain is a region of the lattice that diffracts together. "
                        "Grain size is defined by grain boundaries. One grain can contain several coherent domains.")
TRIAL_FILES = {
    SINGLE_PEAK_TRIAL: "synthetic_40nm_gaussian",
    "Synthetic Gaussian six peaks · 80 nm": "multi_peak_gaussian_synthetic",
    "Synthetic Lorentzian six peaks · 80 nm": "multi_peak_lorentzian_synthetic",
}


@st.cache_data(show_spinner=False)
def prepare_pattern(content, angle_unit, columns, source):
    pattern = read_pattern(content, angle_unit, columns, source=source)
    candidates, baseline = detect_peaks(pattern.two_theta_deg, pattern.intensity)
    if not len(candidates):
        candidates = np.array([pattern.two_theta_deg[np.argmax(pattern.intensity)]])
    return pattern, candidates, baseline


def _stage(number):
    if st.session_state.get("workflow_stage", 1) != number:
        st.session_state["workflow_step_scroll"] = int(perf_counter() * 1_000_000_000)
    st.session_state["workflow_stage"] = number
    st.session_state.pop("workflow_problem", None)


def clear_result():
    st.session_state.pop("workflow_result", None)
    st.session_state.pop("multi_result", None)
    st.session_state.pop("multi_scroll_result", None)
    st.session_state.pop("comparison_result", None)
    st.session_state.pop("workflow_scroll_result", None)
    st.session_state.pop("analysis", None)  # Remove pre-wizard cached results too.
    st.session_state.pop("ceria_result", None)
    st.session_state.pop("ceria_run_requested", None)
    st.session_state.pop("cu_ceria_result_identity", None)
    st.session_state.pop("x3b1_result", None)


def change_data():
    clear_result()
    st.session_state.pop("workflow_data", None)
    st.session_state.pop("workflow_conditions", None)
    st.session_state.pop("workflow_peak", None)
    _stage(1)


def back_to_conditions():
    clear_result()
    _stage(2)


def _defaults(example=None):
    conditions = {"material":"", "wl_value":1.5406,
            "wl_unit":"angstrom", "verified":False, "geometry":UNKNOWN_GEOMETRY,
            "profile":"Gaussian", "instrument_mode":"Unknown", "instrument":.1,
            "reference":"", "calibration_confirmed":False, "k":.9,
            "size_dominated":False,"instrument_reviewed":False,"calibration_table":None}
    if example is not None:
        conditions.update(wl_value=example["wavelength_nm"], wl_unit="nm",
                          geometry="Synthetic powder-like isolated peak", profile=example["profile"],
                          instrument_mode="Declared simplified constant width",
                          instrument=example["instrument_fwhm_deg"], k=example["shape_factor"],
                          size_dominated=example["microstrain"] == 0, instrument_reviewed=True)
    return conditions


def _load(content, name, angle_unit, columns, *, example=None, guided_ceria=False, source_label=UPLOAD_SOURCE):
    clear_result()
    teaching = example is not None
    try:
        matched_ceria = not teaching and ceria.is_sample(content)
        if guided_ceria and not matched_ceria:
            raise ValueError("The downloaded pattern differs from the recorded BM16 data.")
        if matched_ceria:
            if angle_unit != "degrees" or columns not in (None, (0, 1)):
                raise ValueError("The published BM16 .xy uses degrees 2theta in column 0 and counts in column 1. "
                                 "Select degrees and use automatic column selection for this file.")
            columns = (0, 1)
        fingerprint = hashlib.sha256(content + repr((name, angle_unit, columns, teaching, guided_ceria)).encode()).hexdigest()
        if fingerprint == st.session_state.get("workflow_data", {}).get("identity"):
            _stage(2)
            st.rerun()
        with st.status("Loading pattern and finding candidate reflections…", expanded=True) as status:
            pattern, candidates, baseline = prepare_pattern(content, angle_unit, columns, name)
            if example and "centers_deg" in example:
                candidates = np.asarray(example["centers_deg"], dtype=float)
            elif example and "two_theta_center_deg" in example:
                candidates = np.array([example["two_theta_center_deg"]])
            status.update(label="Data loaded", state="complete", expanded=False)
        st.session_state["workflow_data"] = {"pattern":pattern, "candidates":candidates,
            "baseline":baseline, "identity":fingerprint, "teaching":teaching,
            "angle_unit":angle_unit, "name":name, "example":example, "guided_ceria":guided_ceria,
            "source_label": source_label}
        if matched_ceria:
            st.session_state["workflow_data"]["ceria_content"] = content
        conditions = _defaults(example)
        if source_label == DEMO_SOURCE:
            conditions.update(geometry="Powder θ–2θ scan",
                              instrument_mode="Declared simplified constant width")
        st.session_state["workflow_conditions"] = conditions
        st.session_state.pop("workflow_peak", None)
        st.session_state.pop("analysis_mode", None)
        _stage(2)
        st.rerun()
    except (ValueError, UnicodeError, TypeError, OverflowError) as exc:
        st.session_state["workflow_problem"] = ("file", str(exc))
    except Exception:
        LOG.exception("Pattern loading failed")
        st.session_state["workflow_problem"] = ("file", "The plain-text reader could not interpret this file. Try a two-column text export.")


def _load_trial(root, source):
    if source == ceria_cu_ui.TRIAL_LABEL:
        clear_result()
        try:
            record = ceria_cu.load_recorded_comparison(root / "examples" / "ceria_cu")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            LOG.warning("Could not verify the recorded Cu ceria comparison: %s", exc)
            st.error("The recorded Cu comparison could not be verified. Try another example or "
                     f"[open the original round-robin data]({ceria_cu.DATASET_URL}).")
            return
        st.session_state["workflow_data"] = {
            "name": source, "angle_unit": "degrees", "teaching": False, "cu_ceria": record,
            "source_label": source,
        }
        st.session_state.pop("workflow_conditions", None)
        st.session_state.pop("workflow_peak", None)
        _stage(2)
        st.rerun()

    if source == CERIA_TRIAL:
        try:
            with st.spinner("Loading the original measured ceria pattern…"):
                content = ceria_ui.load_ceria_example()
        except (OSError, ValueError) as exc:
            LOG.warning("Could not load the public ceria example: %s", exc)
            st.error("The original ceria file is temporarily unavailable or could not be verified. "
                     f"Retry, or [download the original XY]({ceria.SOURCE + ceria.SAMPLE_NAME}) and choose Upload your own pattern.")
            return
        _load(content, CERIA_TRIAL, "degrees", None, guided_ceria=True, source_label=source)
        return

    stem = TRIAL_FILES[source]
    sample = root / "examples" / f"{stem}.csv"
    try:
        content = sample.read_bytes()
        example = json.loads(sample.with_suffix(".json").read_text())
    except (OSError, ValueError):
        LOG.exception("Could not load the bundled example %s", stem)
        st.error("This bundled sample could not be loaded. Try another sample.")
        return
    name = "Synthetic 40 nm teaching example · seed 534" if stem == "synthetic_40nm_gaussian" else source
    _load(content, name, "degrees", None, example=example, source_label=source)


def _sample_downloads(root):
    with st.expander("Download sample XRD data"):
        st.caption("Patterns use degrees 2θ. For manual uploads, see the matching conditions JSON.")
        ceria_ui.render_reference_download()
        for label, stem in TRIAL_FILES.items():
            csv_path = root / "examples" / f"{stem}.csv"
            metadata_path = csv_path.with_suffix(".json")
            if csv_path.is_file() and metadata_path.is_file():
                data_col, conditions_col = st.columns([3, 1])
                data_col.download_button(label, csv_path.read_bytes(), csv_path.name, "text/csv",
                                         key=f"sample_csv_{stem}")
                conditions_col.download_button("Conditions (JSON)", metadata_path.read_bytes(),
                                               metadata_path.name, "application/json", key=f"sample_json_{stem}")


def _render_file_upload():
    st.caption("One scan can give peak widths and, when the conditions support it, a coherent-domain size estimate.")
    file = st.file_uploader("XRD file · diffraction angle (2θ) and intensity", type=["csv", "txt", "xy", "dat"])
    angle_unit = st.selectbox("Angle unit in your file (2θ)", ["degrees", "radians"],
                             help="Use the unit from your export so peak positions and widths are read correctly.")
    columns = None
    if file is not None:
        with st.expander("Choose file columns (optional)"):
            st.caption("Use this if your file has ambiguous headers or extra numeric columns.")
            if st.checkbox("Choose columns explicitly"):
                a, b = st.columns(2)
                columns = (int(a.number_input("Angle column (zero based)", 0, 20, 0)),
                           int(b.number_input("Intensity column (zero based)", 0, 20, 1)))
    if st.button("Analyze", type="primary"):
        if file is None:
            st.session_state["workflow_problem"] = ("missing_file", "")
        elif Path(file.name).suffix.lower() not in {".csv", ".txt", ".xy", ".dat"}:
            st.session_state["workflow_problem"] = ("file", "Use a CSV, TXT, XY or DAT export.")
        else:
            _load(file.getvalue(), file.name, angle_unit, columns)
    if st.session_state.get("workflow_problem"):
        show_problem(*st.session_state["workflow_problem"])


def _load_step(root):
    st.subheader("1 · Choose an XRD pattern")
    st.caption("Upload your own file or choose an example from Data source.")
    sources = (UPLOAD_SOURCE, DEMO_SOURCE, CERIA_TRIAL, ceria_cu_ui.TRIAL_LABEL, *TRIAL_FILES)
    if st.session_state.get("show_research_tools", False):
        sources += (x3b1_ui.EXAMPLE_LABEL,)
    loaded_source = (st.session_state.get("workflow_data") or {}).get("source_label")
    if st.session_state.get("workflow_source") not in sources:
        st.session_state.pop("workflow_source", None)
    source = st.selectbox(
        "Data source", sources, index=sources.index(loaded_source) if loaded_source in sources else 0,
        key="workflow_source", on_change=change_data,
    )
    if source == x3b1_ui.EXAMPLE_LABEL:
        x3b1_ui.render_entry(_load_x3b1_pair)
    elif source == UPLOAD_SOURCE:
        _render_file_upload()
    elif source == DEMO_SOURCE:
        demo_path = root / "examples" / f"{TRIAL_FILES[SINGLE_PEAK_TRIAL]}.csv"
        try:
            demo = demo_path.read_bytes()
        except OSError:
            LOG.exception("Could not read the built-in demo scan")
            st.warning("The demo scan is unavailable. Choose another data source.")
            return
        st.caption("Built-in synthetic scan with a 40 nm reference size.")
        if st.button("Analyze", type="primary"):
            _load(demo, "DEMO file.csv", "degrees", None, source_label=source)
        if problem := st.session_state.get("workflow_problem"):
            show_problem(*problem)
        st.download_button("Download DEMO file.csv", demo, "DEMO file.csv", "text/csv",
                           on_click="ignore", help="Optional copy of the built-in scan.")
    else:
        if st.button("Analyze", type="primary"):
            _load_trial(root, source)
        if problem := st.session_state.get("workflow_problem"):
            show_problem(*problem)


def _load_x3b1_pair(pair, *, manual):
    change_data()
    st.session_state["workflow_data"] = {
        "name": x3b1_ui.EXAMPLE_LABEL, "angle_unit": "degrees", "teaching": False,
        "x3b1_pair": pair, "x3b1_manual": manual, "source_label": x3b1_ui.EXAMPLE_LABEL,
    }
    _stage(2)


def _measurement_fields(conditions, teaching, verified):
    if not teaching:
        st.markdown("**Required to continue**  \nAnalysis needs a verified wavelength and known scan geometry. "
                    "Use your instrument record, then review the peak shape and instrument broadening.")
        st.caption("Instrument calibration is optional. Sample description, instrument name and phase names can stay blank.")
    a, b = st.columns([2,1])
    prefix = "demo" if teaching else "upload"
    wl_value = a.number_input("Wavelength", min_value=.0001, value=conditions["wl_value"], format="%.6f", key=prefix+"_wavelength")
    units = ["nm","angstrom","pm"]
    wl_unit = b.selectbox("Wavelength unit", units, index=units.index(conditions["wl_unit"]), key=prefix+"_wavelength_unit")
    if teaching:
        geometry = "Synthetic powder-like isolated peak"
        st.caption("Geometry · Synthetic powder-like isolated reflection")
    else:
        if not conditions["verified"]:
            st.caption("The starting wavelength is an example. Use the wavelength and unit in your scan record.")
        verified = st.checkbox("I verified the wavelength and angular units for this measurement",
                               value=conditions["verified"], key="upload_wavelength_verified")
        geometries = [UNKNOWN_GEOMETRY, "Powder θ–2θ scan", "Integrated powder Debye–Scherrer rings",
                      "Powder capillary scan (analyzer detector)", "Other (requires method review)"]
        geometry = st.selectbox("Measurement geometry", geometries, index=geometries.index(conditions["geometry"]), key="upload_geometry")
        if geometry == UNKNOWN_GEOMETRY:
            st.info("**Unknown geometry stops analysis.** Keep Unknown if you are unsure. Check the scan record "
                    "or ask the instrument operator for the geometry before continuing.")
        elif geometry not in SUPPORTED_POWDER_GEOMETRIES:
            st.info("This geometry needs method review. Ask the instrument operator whether the powder analysis applies.")
    st.markdown("**Review the peak shape and instrument broadening**")
    a, b = st.columns(2)
    profile = a.selectbox("Pure peak profile", ["Gaussian","Lorentzian"],
                          index=["Gaussian","Lorentzian"].index(conditions["profile"]),
                          help="Choose the profile supported by your reflection and reference. Mixed profiles require separate analysis.")
    modes = ["Unknown", "Declared simplified constant width"]
    if not teaching:
        modes.extend(["Calibrated local reference width", "Calibrated width vs angle"])
    reuse = conditions.pop("reused_calibration", False)
    if reuse:
        conditions.update(instrument_mode="Unknown", reference="", calibration_confirmed=False, calibration_table=None)
    prior_mode = conditions["instrument_mode"]
    instrument_mode = b.selectbox("Instrument broadening information", modes,
                                   index=modes.index(prior_mode) if prior_mode in modes else 0,
                                   help="Unknown uses a matching saved calibration when available. Otherwise, use the observed peak widths for a preliminary size.")
    instrument, reference, confirmed = conditions["instrument"], conditions["reference"], conditions["calibration_confirmed"]
    calibration_table = conditions.get("calibration_table")
    calibration_error = None
    if instrument_mode in {"Declared simplified constant width","Calibrated local reference width"}:
        instrument = st.number_input("Instrument FWHM at this reflection (2theta degrees)",min_value=0.,value=instrument,step=.01,format="%.4f")
        if instrument_mode == "Declared simplified constant width":
            st.caption("An assumed instrument width gives a preliminary size estimate. A calibrated correction needs a matching reference measurement.")
        st.caption("For multiple peaks, justify a constant width across their angular range. Use a width-versus-angle table if the response varies with angle.")
    elif instrument_mode == "Calibrated width vs angle":
        def clear_removed_calibration():
            if st.session_state.get("width_calibration_file") is None:
                conditions["calibration_table"] = None

        calibration = st.file_uploader("Instrument width calibration: 2theta degrees, FWHM degrees",
                                       type=["csv","txt","xy","dat"],key="width_calibration_file",
                                       on_change=clear_removed_calibration)
        st.caption("Upload fitted instrumental widths after removing intrinsic reference broadening, not a raw intensity pattern. Width interpolation is bounded; there is no extrapolation.")
        if calibration is not None:
            try:
                calibration_table = read_width_calibration(calibration.getvalue())
                st.caption(f"{len(calibration_table['angles_deg'])} calibration points, covering {calibration_table['angles_deg'][0]:g}–{calibration_table['angles_deg'][-1]:g}°")
            except (ValueError,UnicodeError) as exc:
                calibration_error = str(exc)
                calibration_table = None
                st.error(calibration_error)
        elif calibration_table is not None:
            st.caption("Using the calibration table previously loaded for this pattern.")
            if st.button("Remove retained calibration"):
                calibration_table = None
    calibrated = instrument_mode in {"Calibrated local reference width","Calibrated width vs angle"}
    confirmation_slot = None
    if calibrated:
        reference = st.text_input("Reference identifier / calibration measurement",value=reference)
        confirmation_slot = st.empty()
    reviewed = st.checkbox("I reviewed the peak shape and instrument broadening above", value=conditions.get("instrument_reviewed", False),
                           key="instrument_reviewed")
    size_dominated = st.checkbox("Assume size is the main cause of sample peak broadening", value=conditions["size_dominated"])
    st.caption("Leave this unchecked if strain or defects may broaden the peaks. Detailed mode can report peak width only. "
               "Automatic mode may give a preliminary apparent size by attributing the remaining broadening to size.")
    with st.expander("Optional · Sample details and advanced settings"):
        material = st.text_input("Material / sample description", value=conditions["material"],
                                placeholder="Optional; leave blank if unknown", key="sample_material")
        instrument_name = st.text_input("Instrument / beamline", value=conditions.get("instrument_name", ""),
                                        placeholder="Optional", key="measurement_instrument")
        setup_id = "" if teaching else st.text_input(
            "Calibration setup ID", value=conditions.get("calibration_setup_id", ""),
            key="calibration_setup_id",
            placeholder="Optional · your lab's ID for this exact setup",
            help="Use the same ID only for the same instrument, optics, radiation settings and scan configuration. "
                 "A confirmed width-versus-angle table is reused for that setup during this session.",
        ).strip()
        phases = st.text_input("Crystalline phases (comma separated)", value=conditions.get("phases", ""),
                               placeholder="Only if independently identified", key="measurement_phases")
        k = st.number_input("FWHM Scherrer shape factor K", min_value=.1, max_value=2., value=conditions["k"], step=.01,
                            help="Keep the default of 0.9 unless you have a justified value for your peak and size model.")
    if calibrated:
        applicable_widths = calibration_table if instrument_mode == "Calibrated width vs angle" else instrument
        signature = (instrument_mode, reference, applicable_widths, profile, geometry, wl_value, wl_unit,
                     verified, instrument_name, setup_id)
        previous_signature = conditions.get("calibration_signature")
        if previous_signature is not None and previous_signature != signature:
            st.session_state["calibration_matches_conditions"] = False
            confirmed = False
        confirmed = confirmation_slot.checkbox(
            "Calibration uses matching geometry, wavelength, selected angular range and the same pure profile; reference intrinsic width is negligible or removed",
            value=confirmed, key="calibration_matches_conditions",
        )
        conditions["calibration_signature"] = signature if confirmed else None
    else:
        confirmed = False
        conditions.pop("calibration_signature", None)
    conditions.update(material=material,wl_value=wl_value,wl_unit=wl_unit,verified=verified,
                      geometry=geometry,profile=profile,instrument_mode=instrument_mode,
                      instrument=instrument,reference=reference,calibration_confirmed=confirmed,
                      k=k,size_dominated=size_dominated,instrument_name=instrument_name,phases=phases,
                      instrument_reviewed=reviewed,calibration_table=calibration_table,
                      calibration_setup_id=setup_id)
    return calibration_error


def _conditions_step(data):
    st.subheader("2 · Confirm conditions")
    st.button("Back to data", on_click=_stage, args=(1,))
    st.caption(f"{data['name']} · 2θ in {data['angle_unit']}")
    conditions = st.session_state["workflow_conditions"]
    teaching = data["teaching"]
    example = data.get("example")
    single_sample = example is not None and "two_theta_center_deg" in example
    if single_sample:
        defaults = _defaults(example)
        st.markdown(f"**Wavelength** {defaults['wl_value']:g} nm · **Geometry** {defaults['geometry']}")
        st.caption(f"Gaussian peak · simulated instrument FWHM {defaults['instrument']:g}° · zero microstrain")
        if st.button("Confirm and analyze sample", type="primary"):
            defaults["verified"] = True
            window = _nominal_window(data, float(data["candidates"][0]))
            _run_single(data, defaults, (*window, True, 0))
        controls = st.expander("Optional · change sample settings")
    else:
        controls = nullcontext()
    with controls:
        return _review_conditions(data, conditions, teaching, example, single_sample)


@st.cache_data(show_spinner=False)
def _identify_uploaded_phase(pattern, wavelength_nm):
    return identify_phases(pattern, wavelength_nm)


def _review_phase_match(data, conditions, metadata):
    data.pop("phase_match", None)
    prior_key = data.pop("phase_match_key", None)
    prior_confirmation = conditions.pop("phase_match_confirmed", False)
    if not conditions["verified"] or conditions["geometry"] not in SUPPORTED_POWDER_GEOMETRIES:
        st.caption("Phase matching runs after you confirm the wavelength and powder scan geometry.")
        return
    wavelength = metadata["wavelength_nm"]
    identification = _identify_uploaded_phase(data["pattern"], wavelength)
    if identification.status != "candidate":
        st.caption(f"**Phase match** · {identification.reason} You can still fit isolated peaks.")
        return

    candidate = identification.candidates[0]
    data["phase_match"] = candidate
    st.info(f"**Possible phase · {candidate.phase}**. "
            f"{candidate.matched_count} of {candidate.expected_count} reference peaks in the scan matched. "
            "Check this against your sample record or a phase reference.")
    key = analysis_identity(data, {}, (wavelength, conditions["geometry"], candidate.phase))
    data["phase_match_key"] = key
    conditions["phase_match_confirmed"] = st.checkbox(
        "I verified this phase independently",
        key=f"phase_match_{key}", value=prior_key == key and prior_confirmation,
        help="Check the sample record or a phase reference. Leave this unchecked if you are unsure. "
             "Peak positions alone can match other phases or a mixture.",
    )
    with st.expander("Phase match details"):
        st.write(f"Reference · {candidate.reference}")
        st.caption("Matching peaks (° 2θ) · " + ", ".join(f"{center:.3f}" for center in candidate.matched_centers_deg))
        st.caption(f"Largest peak-position difference {candidate.maximum_mismatch_deg:.3f}° 2θ.")


def _review_conditions(data, conditions, teaching, example, single_sample):
    calibration_error = None
    if single_sample:
        verified = st.checkbox("I reviewed the synthetic example settings",
                               value=conditions["verified"], key="demo_wavelength_verified")
        calibration_error = _measurement_fields(conditions, teaching, verified)
    elif example:
        st.markdown(f"**Wavelength** {conditions['wl_value']:g} nm · **Geometry** {conditions['geometry']}")
        st.caption(f"Simulated {example['profile'].lower()} peaks · instrument FWHM "
                   f"{example['instrument_fwhm_deg']:g}° · microstrain {example['microstrain']*100:g}%")
        conditions["verified"] = st.checkbox("I reviewed the synthetic example settings",
                                              value=conditions["verified"], key="demo_wavelength_verified")
    else:
        calibration_error = _measurement_fields(conditions, teaching, None)
    metadata = workflow_metadata(conditions)
    setup_id = conditions.get("calibration_setup_id")
    setup_key = None
    if not teaching and setup_id and metadata["wavelength_nm"] and conditions["geometry"] in SUPPORTED_POWDER_GEOMETRIES:
        setup_key = (setup_id, conditions["geometry"], round(metadata["wavelength_nm"], 10), conditions["profile"])
    calibrations = st.session_state.get("confirmed_instrument_calibrations", {})
    matching = calibrations.get(setup_key) if conditions["instrument_mode"] == "Unknown" else None
    if matching:
        angles = matching["calibration_table"]["angles_deg"]
        x = data["pattern"].two_theta_deg
        if x[-1] < angles[0] or x[0] > angles[-1]:
            matching = None
    if matching:
        st.caption(f"Saved instrument calibration · {matching['reference']} · {angles[0]:g}–{angles[-1]:g}° 2θ. "
                   "Applies to peaks in this range.")
    elif conditions["instrument_mode"] == "Unknown":
        st.info("**Unknown instrument width is allowed.** Without a matching calibration, "
                "the default uses the observed peak width. Any size is preliminary and uncorrected.")
    if not teaching:
        _review_phase_match(data, conditions, metadata)
    problem = None
    try:
        require_physics_metadata(metadata)
    except ValueError as exc:
        problem = (error_kind(exc), str(exc))
    if problem is None:
        mode = conditions["instrument_mode"]
        if not conditions["instrument_reviewed"]:
            problem = ("instrument_review", "")
        elif mode in {"Calibrated local reference width", "Calibrated width vs angle"} and not (
            conditions["reference"].strip() and conditions["calibration_confirmed"]
        ):
            problem = ("calibration", "")
        elif mode == "Calibrated width vs angle" and (not conditions["calibration_table"] or calibration_error):
            problem = ("calibration_table", "")
    if problem:
        next_action = {
            "wavelength": "Confirm the wavelength and angle units.",
            "geometry": "Choose the scan geometry from your measurement record.",
            "instrument_review": "Tick the peak shape and instrument review box.",
            "calibration": "Enter the calibration reference and confirm the conditions match.",
            "calibration_table": "Provide a valid instrument-width table or select Unknown to continue.",
        }[problem[0]]
        st.caption(f"Before continuing · {next_action}")
    else:
        st.caption("Ready to continue. Next you will review the peaks to analyze.")
    if st.button("Continue to analysis", type="secondary" if single_sample else "primary"):
        clear_result()
        if problem:
            show_problem(*problem)
        else:
            if matching:
                conditions.update(matching, instrument_mode="Calibrated width vs angle", reused_calibration=True)
            elif setup_key and conditions["instrument_mode"] == "Calibrated width vs angle":
                calibrations[setup_key] = {
                    "reference": conditions["reference"].strip(), "calibration_confirmed": True,
                    "calibration_table": conditions["calibration_table"],
                }
                st.session_state["confirmed_instrument_calibrations"] = calibrations
            _stage(3)
            st.rerun()
    return metadata


def workflow_metadata(conditions):
    metadata = measurement_metadata(material=conditions["material"],wavelength_value=conditions["wl_value"],
        wavelength_unit=conditions["wl_unit"],geometry=conditions["geometry"],wavelength_verified=conditions["verified"])
    mode = conditions["instrument_mode"]
    return {
        **metadata,
        "instrument": conditions.get("instrument_name", "").strip(),
        "phases": [phase.strip() for phase in conditions.get("phases", "").split(",") if phase.strip()],
        "scherrer_profile": conditions["profile"],
        "scherrer_instrument_mode": mode,
        "scherrer_instrument_fwhm_deg": conditions["instrument"] if mode in {
            "Declared simplified constant width", "Calibrated local reference width"
        } else None,
        "scherrer_reference": conditions["reference"] if mode.startswith("Calibrated") else "",
        "scherrer_calibration_table": conditions.get("calibration_table") if mode == "Calibrated width vs angle" else None,
        "scherrer_calibrated": mode.startswith("Calibrated") and conditions["calibration_confirmed"],
    }


def analysis_identity(data, conditions, peak):
    return hashlib.sha256((data["identity"]+json.dumps(conditions,sort_keys=True)+repr(peak)).encode()).hexdigest()


def execute_analysis(data, conditions, lower, upper, isolated, *, metadata=None):
    """Thin, timed wrapper around the unchanged analysis engine."""
    if metadata is None:
        metadata = workflow_metadata(conditions)
    require_physics_metadata(metadata)
    if conditions["instrument_mode"]=="Calibrated width vs angle":
        raise ValueError("Use Automatic multi-peak mode to apply a width-versus-angle table. Detailed single-reflection analysis accepts a verified local constant width.")
    calibrated = conditions["instrument_mode"]=="Calibrated local reference width"
    if calibrated and not (conditions["reference"].strip() and conditions["calibration_confirmed"]):
        raise ValueError("Instrument calibration reference and matching-condition confirmation are required.")
    return analyze_window(data["pattern"], lower, upper, metadata["wavelength_nm"],
        conditions["profile"], None if conditions["instrument_mode"]=="Unknown" else conditions["instrument"],
        conditions["k"], conditions["size_dominated"], isolated, calibrated)


def _ml_details(pattern, metadata):
    if not st.session_state.get("show_research_tools", False):
        return
    result = predict_crystallite_size(pattern, metadata)
    with st.expander("ML applicability and complete diagnostics"):
        st.caption("Experimental ML size estimates require independent reference sizes and a validated measurement setup. "
                   "These compatibility checks are for the original Spinel checkpoint. "
                   "The zirconia model has its own simulated examples in ML Demo.")
        st.caption("Edit the instrument identity and identified phases in Confirm conditions.")
        st.write(result.input_compatibility_status)
        st.dataframe(pd.DataFrame(result.compatibility_checks),hide_index=True,width="stretch")
        st.button("Predict with original LPA-NN",disabled=True)
        with st.expander("Structured ML result"):
            st.json(result.to_dict())


def _result(data, conditions, saved, line_plot):
    result = saved["result"]
    fit = result["fit"]
    instrument_deg = conditions["instrument"] if result["instrument_corrected"] else None
    st.subheader("3 · Result")
    st.button("Back to conditions", on_click=back_to_conditions)
    size = result["size_nm"]
    st.caption("Data source: " + data["name"])
    if size is not None:
        scherrer = MethodOutcome(SCHERRER, size, detail=f"{result['category']} · {conditions['profile']} FWHM · one fitted reflection",
                                 metric_label="Coherent-domain size")
    elif fit.usable:
        scherrer = MethodOutcome(SCHERRER, detail="The fitted width can include strain and defects. "
                                 "Size-dominated broadening was not confirmed.",
                                 next_step="Report the peak width or justify size dominance in Confirm conditions.")
    else:
        scherrer = MethodOutcome(SCHERRER, detail="The peak fit could not resolve a defensible width. "
                                 + " ".join(fit.warnings),
                                 next_step="Review the fit window and select a well-separated peak.")
    _single_method_results(data, scherrer, conditions["k"])
    summary, chart = st.columns([2, 3])
    with summary:
        if size is None and fit.usable:
            st.markdown(f"**Observed peak width {fit.fwhm_deg:.5f}° (2θ FWHM)**")
        st.subheader(result["category"])
        if size is not None:
            if conditions["instrument_mode"]=="Unknown":
                st.warning("Important limit: instrumental broadening is unknown. This is an apparent, uncorrected size.")
            elif conditions["instrument_mode"]=="Declared simplified constant width":
                st.warning("Important limit: instrument width is an assumed constant, not a measured calibration.")
            st.caption(COHERENT_DOMAIN_NOTE)
            st.caption("Size assumes negligible strain/defect broadening, an isolated reflection, and the selected profile/K convention.")
        elif fit.usable:
            st.warning("**Peak width only · Size withheld.** The size assumption is unchecked. "
                       "The fitted width can include broadening from strain or defects as well as size.")
            st.info("**Next** · Report the width, or return to **Confirm conditions** to review the calibration "
                    "and size assumption. Confirm size dominance only if your evidence supports it.")
        else:
            show_problem("fit", "; ".join(result["warnings"]))
        for note in result["warnings"]:
            if "Instrument-dominated" in note or "Negative intensities" in note or "Uneven sampling" in note:
                st.warning(note)
    with chart:
        render_pattern_chart(data["pattern"], [fit.center_deg] if size is not None else [])
        if size is not None:
            render_size_summary(
                profile=conditions["profile"], observed_deg=fit.fwhm_deg, instrument_deg=instrument_deg,
                sample_deg=result["sample_fwhm_deg"], size_nm=size,
            )
    if fit.usable:
        render_peak_result_physics(
            profile=conditions["profile"], wavelength_nm=workflow_metadata(conditions)["wavelength_nm"],
            shape_factor=conditions["k"], center_deg=fit.center_deg, observed_deg=fit.fwhm_deg,
            instrument_deg=instrument_deg,
            sample_deg=result["sample_fwhm_deg"], size_nm=size,
        )
    if st.button("Analyze again",type="primary"):
        clear_result()
        st.rerun()
    st.button("Change data",on_click=change_data)
    with st.expander("Peak fit, residuals and numerical details"):
        st.caption(f"Fit R² {fit.r_squared:.5f} · Observed FWHM {fit.fwhm_deg:.5f}° on 2θ · {saved['elapsed_s']:.3f} s computation")
        line_plot(fit.x,{"Observed":fit.observed,"Joint peak + linear baseline fit":fit.fitted},data["name"])
        line_plot(fit.x,{"Observed − fitted":fit.residual},data["name"],ylabel="Residual (a.u.)")
        st.write("All scientific warnings:")
        for warning in result["warnings"]: st.write("• "+warning)
        st.json({"fit":fit.summary(),"measurement_metadata":workflow_metadata(conditions),
                 "instrument_corrected":result["instrument_corrected"],
                 "sample_fwhm_deg":result["sample_fwhm_deg"],"K":conditions["k"]})
    _ml_details(data["pattern"],workflow_metadata(conditions))
    if st.session_state.pop("workflow_scroll_result",False):
        # Native reruns preserve the old plot/button scroll position. This
        # constant-only script positions the new result below the fixed header.
        # Never interpolate uploaded text or measurement values into this HTML.
        st.html("""<script>/* result RUN_TOKEN */
        requestAnimationFrame(() => requestAnimationFrame(() => {
          const heading = document.getElementById('3-result');
          const main = document.querySelector('[data-testid="stMain"]');
          if (heading && main) main.scrollBy({top: heading.getBoundingClientRect().top - 80, behavior: 'instant'});
        }));
        </script>""".replace("RUN_TOKEN",str(saved["render_token"])),unsafe_allow_javascript=True)
    return result


def _single_method_results(data, scherrer, shape_factor):
    render_method_results(
        scherrer, williamson_hall_outcome(single_reflection=True, teaching=data["teaching"]),
        rietveld_outcome(synthetic=data["teaching"], few_candidates=len(data["candidates"]) < 2),
        scherrer_k=shape_factor, lpa_nn=lpa_nn_outcome(teaching=data["teaching"]),
    )


def _nominal_window(data, center):
    x = data["pattern"].two_theta_deg
    bounds = (float(max(x[0], center - 1.2)), float(min(x[-1], center + 1.2)))
    return tuple((data.get("example") or {}).get("fit_window_deg", bounds))


def _reflection_controls(data, peak):
    x = data["pattern"].two_theta_deg
    candidates = data["candidates"]
    labels = [f"{position:.4f}°" for position in candidates]
    index = st.selectbox("Reflection to analyze",range(len(labels)),format_func=lambda i:labels[i],index=peak[3] if peak else 0)
    center = float(candidates[index])
    example = data.get("example") or {}
    nominal_window = _nominal_window(data, center)
    defaults = nominal_window
    if peak and peak[3]==index:
        defaults = peak[:2]
    lower, upper = st.slider("Fit window (2theta degrees)",float(x[0]),float(x[-1]),defaults,step=float(max(.0001,np.median(np.diff(x)))))
    with st.expander("Advanced: exact fit window"):
        exact = st.checkbox("Enter exact fit bounds",key=f"exact_window_{data['identity']}_{index}")
        if exact:
            st.caption("These numeric bounds override the slider. Keep one isolated reflection and enough background on both sides.")
            a, b = st.columns(2)
            lower = a.number_input("Lower fit bound (2theta degrees)",min_value=float(x[0]),max_value=float(x[-1]),
                value=float(lower),format="%.4f",key=f"exact_lower_{data['identity']}_{index}")
            upper = b.number_input("Upper fit bound (2theta degrees)",min_value=float(x[0]),max_value=float(x[-1]),
                value=float(upper),format="%.4f",key=f"exact_upper_{data['identity']}_{index}")
            if lower >= upper:
                st.error("Lower fit bound must be below the upper bound. Enter an increasing interval around one reflection.")
    valid_window = lower < center < upper
    if valid_window:
        render_fit_window(data["pattern"], center, (lower, upper))
    example_window = example and np.allclose((lower, upper), nominal_window, atol=1e-8, rtol=0)
    same_window = peak and peak[3] == index and np.allclose((lower, upper), peak[:2], atol=1e-8, rtol=0)
    isolation_key = f"isolated_{data['identity']}_{index}_{lower:.10g}_{upper:.10g}"
    isolated = st.checkbox("Selected window contains one isolated reflection and no unresolved spectral doublet",
                           value=bool(peak[2] if same_window else example_window),
                           key=isolation_key)
    return (lower, upper, isolated, index), valid_window


def _run_single(data, conditions, peak):
    clear_result()
    lower, upper, isolated, _ = peak
    started = perf_counter()
    with st.status("Analyzing peak — fitting and checking physical assumptions…", expanded=True) as status:
        feedback_ms = (perf_counter() - started) * 1000
        try:
            result = execute_analysis(data, conditions, lower, upper, isolated)
        except (ValueError, TypeError, RuntimeError, FloatingPointError) as exc:
            status.update(label="Analysis needs your attention", state="error", expanded=False)
            problem = (error_kind(exc), str(exc))
        except Exception:
            LOG.exception("Peak analysis stopped unexpectedly")
            status.update(label="Analysis needs your attention", state="error", expanded=False)
            problem = ("fit", "The numerical solver stopped before a defensible result was available.")
        else:
            st.session_state["workflow_conditions"] = conditions
            st.session_state["workflow_peak"] = peak
            st.session_state["workflow_result"] = {"identity": analysis_identity(data, conditions, peak),
                "result": result, "elapsed_s": perf_counter() - started, "status_requested_ms": feedback_ms,
                "render_token": int(perf_counter() * 1_000_000_000)}
            st.session_state["workflow_scroll_result"] = True
            _stage(3)
            status.update(label="Analysis complete", state="complete", expanded=False)
            st.rerun()
            return
    show_problem(*problem)
    if problem[0] == "instrument":
        scherrer = MethodOutcome(SCHERRER, detail="The observed peak width could not be separated from "
                                 "the instrument reference width.",
                                 next_step="Check the reference width, its units and the peak profile.")
    else:
        scherrer = MethodOutcome(SCHERRER, detail="The selected reflection did not produce a usable size.",
                                 next_step="Review the error above and inspect the selected reflection.")
    _single_method_results(data, scherrer, conditions["k"])


def _analysis_step(data, line_plot):
    conditions = st.session_state["workflow_conditions"]
    saved = st.session_state.get("workflow_result")
    peak = st.session_state.get("workflow_peak")
    if saved and saved["identity"]==analysis_identity(data,conditions,peak):
        return _result(data,conditions,saved,line_plot)
    if saved:
        clear_result()
        st.info("Previous results cleared because data or analysis conditions changed.")
    example = data.get("example")
    heading = "3 · Select a reflection and analyze"
    if example:
        heading = "3 · Analyze the synthetic example"
    st.subheader(heading)
    st.button("Back to conditions", on_click=back_to_conditions)
    if example:
        st.caption("The reference reflection and fit window are ready.")
    else:
        st.write("Choose a peak that is clearly separated from its neighbors. Keep the peak and some background "
                 "on both sides inside the fit window.")
    if not len(data["candidates"]):
        st.warning("No candidate reflection detected. Use Automatic multi-peak mode to adjust detection settings, or load a pattern with resolved peaks.")
        st.button("Change data",on_click=change_data)
        return None
    with st.expander("Review the reflection and fit window") if example else nullcontext():
        peak, valid_window = _reflection_controls(data, peak)
    st.session_state["workflow_peak"] = peak
    local_width_supported = conditions["instrument_mode"] != "Calibrated width vs angle"
    if not local_width_supported:
        st.info("Switch to **Automatic multi-peak** to use the width-versus-angle calibration table. "
                "For one peak, choose a matching local reference width in **Confirm conditions**.")
    elif not valid_window:
        st.info("Keep the selected peak strictly between the two fit bounds before analyzing.")
    elif not peak[2]:
        st.info("Review the shaded fit window and confirm the isolation checkbox to enable **Analyze**.")
    elif not conditions["size_dominated"]:
        st.caption("Ready to fit the peak width. A size estimate needs a justified size-dominance assumption.")
    else:
        st.caption("Ready to analyze. The fit will check whether this peak supports a size estimate.")
    if st.button("Analyze", type="primary", disabled=not (local_width_supported and valid_window and peak[2])):
        _run_single(data, conditions, peak)
    st.button("Change data",on_click=change_data)
    pattern = data["pattern"]
    x, y = pattern.two_theta_deg, pattern.intensity
    with st.expander("Input details and detected baseline"):
        st.write(f"{len(x):,} points; {x[0]:.4f}–{x[-1]:.4f}°; median step {np.median(np.diff(x)):.5f}°; no interpolation")
        for warning in pattern.warnings: st.warning(warning)
        line_plot(x,{"Supplied intensity":y,"Detection baseline":data["baseline"]},data["name"])
    _ml_details(pattern,workflow_metadata(conditions))
    return None


def _render_analysis_workflow(root, line_plot):
    loaded = st.session_state.get("workflow_data") or {}
    if (loaded.get("example") or {}).get("data_kind") == "experimental":
        change_data()
        st.session_state.pop("workflow_source", None)
    stage = st.session_state.setdefault("workflow_stage",1)
    steps = ["1 Choose data", "2 Confirm conditions", "3 Analyze"]
    steps[stage - 1] = f"**{steps[stage - 1]}**"
    st.caption(" → ".join(steps))
    if stage == 1 or "workflow_data" not in st.session_state:
        _load_step(root)
        return None
    data = st.session_state["workflow_data"]
    if "x3b1_pair" in data:
        pair = data["x3b1_pair"]
        if stage == 2:
            x3b1_ui.render_conditions(pair, change_data, _stage)
        else:
            x3b1_ui.render_results(pair, back_to_conditions, change_data)
        return None
    if record := data.get("cu_ceria"):
        def confirm_cu_comparison():
            st.session_state["cu_ceria_result_identity"] = record.identity
            _stage(3)

        if stage == 2 or st.session_state.get("cu_ceria_result_identity") != record.identity:
            ceria_cu_ui.render_conditions(lambda: _stage(1), confirm_cu_comparison)
        else:
            ceria_cu_ui.render_comparison(record, back_to_conditions, change_data)
        return None
    if "ceria_content" in data:
        if stage == 2:
            ceria_ui.render_conditions(data, back_to_data=lambda: _stage(1))
            if not data.get("guided_ceria") and st.button("Use standard Physics workflow"):
                data.pop("ceria_content")
                st.rerun()
            return None
        return ceria_ui.render_analysis(data, change_data=change_data, back_to_conditions=back_to_conditions)
    if stage == 2:
        _conditions_step(data)
        return None
    modes = ["Automatic multi-peak", "Single reflection (detailed)"]
    if example := data.get("example"):
        mode = modes[0] if "centers_deg" in example else modes[1]
    else:
        mode = st.radio("Analysis mode", modes, index=modes.index(data.get("analysis_mode", modes[0])),
                        horizontal=True, key="analysis_mode",
                        help="Automatic mode finds candidate peaks. Choose detailed mode to inspect and fit one peak.")
    data["analysis_mode"] = mode
    if mode == "Automatic multi-peak":
        from .multi_peak import render_multi_peak
        return render_multi_peak(data,st.session_state["workflow_conditions"],line_plot)
    return _analysis_step(data,line_plot)


def _render_repeatability():
    def save_entries():
        st.session_state["repeat_scan_entries"] = st.session_state["repeat_scan_sizes_nm"]

    with st.expander("Repeat measurement standard deviation"):
        st.caption("This calculator uses the values entered here. "
                   "Use independent XRD scans of the same specimen, analyzed with the same method and settings. "
                   "Enter one size per scan, separated by spaces, commas or line breaks. Use a decimal point.")
        entries = st.text_area("Repeat-scan size estimates (nm)",
                               value=st.session_state.get("repeat_scan_entries", ""),
                               key="repeat_scan_sizes_nm", on_change=save_entries)
        st.caption("The sample standard deviation describes repeatability under those conditions. "
                   "Across-peak variation describes one acquisition. "
                   "Calibration and other sources of systematic uncertainty require separate evaluation.")
        try:
            sizes = [float(value) for value in entries.replace(",", " ").split()]
            if any(not isfinite(size) or size <= 0 for size in sizes):
                raise ValueError
        except ValueError:
            st.error("Enter finite, positive size values in nm, using numbers only.")
            return
        if len(sizes) < 2:
            st.info(f"Sample standard deviation is unavailable (n = {len(sizes)}). Enter at least two scans.")
            return
        st.metric("Mean ± sample SD", f"{mean(sizes):.4g} ± {stdev(sizes):.4g} nm")
        st.caption(f"Independent scans entered · n = {len(sizes)} · sample SD uses n − 1")


def render_analysis(root, line_plot):
    with st.container(key="xrd_workflow"):
        result = _render_analysis_workflow(root, line_plot)
    step_scroll = st.session_state.pop("workflow_step_scroll", None)
    if step_scroll is not None and result is None:
        # Let the new step render before restoring its beginning below the header.
        # The script contains only a server-generated token and constant selectors.
        st.html("""<script>/* step TOKEN */
        requestAnimationFrame(() => requestAnimationFrame(() => {
          const step = document.querySelector('.st-key-xrd_workflow');
          const main = document.querySelector('[data-testid="stMain"]');
          if (step && main) main.scrollBy({top: step.getBoundingClientRect().top - 80, behavior: 'instant'});
        }));</script>""".replace("TOKEN", str(step_scroll)), unsafe_allow_javascript=True)
    data = st.session_state.get("workflow_data")
    if st.session_state["workflow_stage"] >= 2 and data and (data["teaching"] or data.get("guided_ceria")):
        _sample_downloads(root)
    if st.session_state["workflow_stage"] == 3:
        _render_repeatability()
    return result
