"""ML-focused presentation; original physics remains available independently."""
import json
import numpy as np
import pandas as pd
import streamlit as st
from ml.predictor import predict_lpa_nn, reproduce_original_measurement
from ml.compatibility import model_requirements
from ml.size_checkpoint import SIZE_TEST_COUNT, predict_published_size, size_demo_available
from xrd.io import read_pattern


SIZE_MODEL = 'Size — monoclinic ZrO₂ · retrained on SVQART V1'
SPINEL_MODEL = 'Spinel — original trained checkpoint'
SIZE_STRAIN_MODEL = 'Size_strain — monoclinic ZrO₂ · weights unavailable'


def _render_size_upload_requirements():
    with st.expander('What is needed for experimental uploads?'):
        st.markdown(
            "**Measurement information**\n\n"
            "- Confirm monoclinic ZrO₂ and report other identified phases, texture and any evidence of microstrain. "
            "The Size model was tested on size-only simulations with reference sizes of 5.01–99.98 nm.\n"
            "- Provide the instrument, geometry, exact X-ray wavelength and spectral components "
            "(for example Cu Kα₁ versus Cu Kα₁/Kα₂), optics and detector. "
            "The paper illustrates Cu Kα₁ and Bragg–Brentano geometry for its laboratory simulations.\n"
            "- Provide the full raw 2θ–intensity scan and export settings. The Size notebook uses "
            "15.00–120.00° 2θ, 0.01° steps and 10,501 points. The model expects positive linear intensities "
            "and applies its own logarithm. Record counting time, intensity units and any processing.\n"
            "- Supply an instrument-profile calibration measured with the same setup, such as a LaB₆ "
            "standard scan and its fitted profile parameters.\n\n"
            "**Validation before enabling experimental predictions**\n\n"
            "The exact instrument-profile coefficients for the SVQART archive have not been confirmed. "
            "Establish the checkpoint's instrument and intensity domain before accepting scans or resampling. Evaluate the frozen model on "
            "independently characterized monoclinic ZrO₂ specimens spanning the intended size range, "
            "with scans from the intended setup and reference coherent-domain sizes. Set acceptable "
            "bias and error limits before testing, then measure bias, MAE and RMSE on the held-out specimens. "
            "Repeated scans of the same specimen quantify repeatability. A per-prediction uncertainty interval "
            "requires additional calibration and coverage checks on independent experimental data."
        )
        st.caption('Matching the angular grid or using a Cu source alone is insufficient. Experimental upload prediction remains unavailable.')
        st.markdown('[LPA-NN paper](https://doi.org/10.1088/2632-2153/ae55f9) · '
                    '[SVQART dataset](https://doi.org/10.57745/SVQART) · '
                    '[NIST powder diffraction standards](https://www.nist.gov/programs-projects/powder-diffraction-srms)')


def _render_size_demo(root, line_plot, example_number, available):
    st.write(f'**Example {example_number:,}** · Simulated zirconia (monoclinic ZrO₂)')
    st.caption('Source: SVQART V1 test set. Each pattern was simulated with a known crystallite size.')
    if not available:
        st.info('Live predictions need model and test files on this server. You can view the saved results in Validation.')
    if st.button('Predict size for this example', type='primary', disabled=not available, key='ml_run_size'):
        status = st.status('Running the model on the example…', expanded=False)
        try:
            result = predict_published_size(example_number - 1, root)
        except (ImportError, ValueError, OSError, RuntimeError, TypeError):
            status.update(label='Size inference unavailable', state='error')
            st.error('The local checkpoint, normalization or test archive could not be verified or executed. Check the Size assets and ML dependencies. The saved results remain in Validation.')
            return
        status.update(label=f'Prediction complete · simulated example {example_number:,}', state='complete')
        prediction = result['prediction_nm']
        reference = result['reference_nm']
        predicted_col, reference_col, error_col = st.columns(3)
        predicted_col.metric('ML estimate', f'{prediction:.3f} nm')
        reference_col.metric('Size set in simulation', f'{reference:.3f} nm')
        error_col.metric('Absolute error', f'{abs(prediction - reference):.3f} nm')
        st.caption('Absolute error is the difference between the two sizes, calculated before rounding.')
        with st.expander('View this example’s XRD pattern'):
            line_plot(result['two_theta_deg'], {'Simulated intensity': result['intensity']},
                      f'SVQART V1 · held-out pattern {example_number:,} · notebook display grid')
    st.caption('See **Validation** for results across all 7,997 simulations. ML predictions for experimental uploads are unavailable.')


def render_ml_explorer(root, line_plot):
    st.subheader('Try the model on example XRD data')
    st.write('This demo uses its own example patterns. Use **Analyze My XRD** to estimate size from the peak widths in your uploaded scan.')
    demo = st.container()
    with st.expander('Change example or model'):
        model = st.selectbox('LPA-NN model', [SIZE_MODEL, SPINEL_MODEL, SIZE_STRAIN_MODEL], key='ml_model')
        if model == SIZE_MODEL:
            available = size_demo_available(root)
            example_number = int(st.number_input('Simulated example number', min_value=1, max_value=SIZE_TEST_COUNT, value=1,
                                                 step=1, key='ml_size_index', disabled=not available))
    if model == SIZE_MODEL:
        with demo:
            _render_size_demo(root, line_plot, example_number, available)
        _render_size_upload_requirements()
        return
    if model == SIZE_STRAIN_MODEL:
        st.info('Size_strain requires a separately trained checkpoint. Use Size for the published ZrO₂ size benchmark or Analyze My XRD for experimental measurements.')
        return
    source = st.radio('ML input source', ['Upload XRD', 'Original Spinel reproduction'], key='ml_source')
    # Display only results of the explicit current action. Any edit clears them.
    if source == 'Upload XRD':
        st.warning('No new experimental upload domain has passed held-out accuracy validation. Compatibility checks are available; new-upload predictions remain withheld.')
        uploaded = st.file_uploader('ML pattern (two columns: 2theta degrees, intensity)',type=['csv','txt','xy','dat'],key='ml_upload')
        wl = st.number_input('ML measurement wavelength (nm)',min_value=.000001,value=.154,format='%.6f',key='ml_wavelength')
        verified = st.checkbox('I verified this wavelength and degree angular units',key='ml_verified')
        geometry = st.selectbox('ML measurement geometry',['Unknown / not declared','Powder θ–2θ scan','Capillary powder measurement','Other'],key='ml_geometry')
        phases = st.text_input('ML independently identified phases (comma separated)',key='explorer_phases')
        instrument = st.text_input('ML instrument / beamline',key='explorer_instrument')
        if uploaded is not None:
            try:
                pattern = read_pattern(uploaded.getvalue(),source=uploaded.name)
                result = predict_lpa_nn(pattern, {'wavelength_nm':wl if verified else None,'geometry':geometry,
                    'phases':[v.strip() for v in phases.split(',') if v.strip()], 'instrument':instrument})
                st.write(result['input_compatibility_status'])
                st.dataframe(pd.DataFrame(result['compatibility_checks']),hide_index=True,width='stretch')
                line_plot(pattern.two_theta_deg,{'Uploaded intensity':pattern.intensity},uploaded.name)
            except (ValueError,UnicodeError,TypeError,OverflowError):
                st.error('Cannot read this pattern. Export two numeric columns with increasing 2theta in degrees and finite intensities. Use Analyze My XRD for explicit extra-column selection.')
        st.button('Run ML prediction',disabled=True,key='ml_run_upload')
        st.caption('Use Analyze My XRD for physics analysis under its own calibration and broadening assumptions.')
    else:
        st.warning('Research reproduction, not validated prediction for a new sample. These original experimental rows have no independent size labels.')
        index = int(st.slider('Original Spinel measurement index',0,125,0,key='ml_original_index'))
        folder=root/'third_party/LPA-NN/Spinel'
        available=all((folder/name).is_file() for name in ['CNN.hdf5','normL.class','data.npz'])
        if not available:
            st.info('Original assets are missing. Follow third_party/README.md to obtain the pinned upstream checkout; no substitute weights are used.')
        if st.button('Run original trained model',type='primary',disabled=not available,key='ml_reproduce'):
            with st.status('Loading verified checkpoint and running original inference…',expanded=True) as status:
                try:
                    result=reproduce_original_measurement(index)
                    status.update(label='Original inference complete — accuracy unvalidated',state='complete',expanded=False)
                    st.warning('Unvalidated research outputs. Do not interpret these values as independent size or microstrain measurements.')
                    st.metric('Original model size output',f"{result['predicted_size_nm']:.4f} nm")
                    st.metric('Original model microstrain output',f"{result['predicted_microstrain_percent']:.5f} %")
                    with np.load(folder/'data.npz',allow_pickle=False) as archive:
                        row=archive['exp_data'][index]
                    line_plot(result.pop('plotting_axis_deg'),{'Original experimental intensity':row},'LPA-NN Spinel/data.npz; plotting grid only')
                    st.json(result)
                except (ImportError,ValueError,OSError,RuntimeError,TypeError):
                    status.update(label='Inference unavailable',state='error',expanded=False)
                    st.error('Original checkpoint could not be verified or executed. Check pinned asset hashes and requirements-ml.txt; physics analysis remains available.')
    with st.expander('Spinel model requirements and validation evidence'):
        st.json(model_requirements())
        st.write('Held-out Spinel sample count: 0. MAE, RMSE, relative errors and size-range accuracy are unavailable. The 126 original rows establish numerical execution only.')
        for name in ['spinel_reproduction.json','spinel_benchmark_status.json']:
            p=root/'validation/results'/name
            if p.exists():
                # Cloud-evicted evidence must not block independent physics UI.
                if getattr(p.stat(),'st_flags',0) & 0x40000000:
                    st.warning(f'Saved evidence {name} is cloud-only. Download it to inspect this record; physics analysis remains available.')
                else:
                    st.json(json.loads(p.read_text()))
    st.info('Synthetic exploration below is a single-peak physics demonstration. A compatible full-pattern generator and instrument configuration are absent, so these simulated peaks cannot be sent to the Spinel CNN.')
