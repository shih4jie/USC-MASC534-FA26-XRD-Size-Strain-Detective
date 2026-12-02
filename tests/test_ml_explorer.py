from pathlib import Path
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest
from ml.predictor import predict_lpa_nn, reproduce_original_measurement
from ml.benchmark import benchmark_predictions
from ml.size_checkpoint import SIZE_TEST_COUNT, size_demo_available
from tests.workflow_helpers import button, load_example
from ui.ml_explorer import SIZE_MODEL, SIZE_STRAIN_MODEL, SPINEL_MODEL


def test_new_api_is_fail_closed_for_incompatible_and_unknown_inputs():
    for values in [np.ones(30),np.ones(10501),np.zeros(10501)]:
        result=predict_lpa_nn(values,{'validated':True})
        assert result['predicted_size_nm'] is None
        assert result['predicted_microstrain_percent'] is None
        assert not result['accuracy_validated']


def test_benchmark_relative_errors_ranges_and_zero_rejection():
    r=benchmark_predictions([10,100],[12,90])
    assert r['mae']==pytest.approx(6)
    assert r['rmse']==pytest.approx(np.sqrt(52))
    assert r['bias_nm']==pytest.approx(-4)
    assert r['truth_range_nm']==[10, 100]
    assert r['mean_absolute_relative_error_percent']==pytest.approx(15)
    assert sum(b['sample_count'] for b in r['size_bins'])==2
    assert len(r['prediction_pairs'])==2
    with pytest.raises(ValueError):benchmark_predictions([0],[1])
    with pytest.raises(ValueError):benchmark_predictions([10],[12],size_edges=[0,5])
    with pytest.raises(ValueError):benchmark_predictions([10],[12],size_edges=[0,20,15])


def test_original_index_cannot_be_used_for_arbitrary_data():
    for index in [-1,126,True,1.5,np.ones(10501)]:
        with pytest.raises(ValueError):reproduce_original_measurement(index)


def test_ml_explorer_has_safe_upload_and_preserves_physics():
    app=AppTest.from_file(str(Path('app.py').resolve()),default_timeout=60).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    assert not app.exception
    assert [t.label for t in app.tabs]==['Analyze My XRD','ML Demo','ML vs. Physics','Validation']
    assert any(e.label=='Physics simulator and synthetic parameter exploration' for e in app.expander)
    assert any(s.label=='Coherent domain size (nm)' for s in app.slider)
    assert app.selectbox(key='ml_model').value == SIZE_MODEL
    assert any('own example patterns' in element.value and 'Analyze My XRD' in element.value
               for element in app.tabs[1].markdown)
    options = next(e for e in app.tabs[1].expander if e.label == 'Change example or model')
    assert not options.proto.expanded
    assert options.number_input(key='ml_size_index').value == 1
    assert any('experimental uploads' in caption.value for caption in app.tabs[1].caption)
    requirements = next(e for e in app.tabs[1].expander if e.label == 'What is needed for experimental uploads?')
    checklist = ' '.join(element.value for element in requirements.markdown)
    assert all(text in checklist for text in ('10,501 points', 'LaB₆', 'independently characterized'))
    app.selectbox(key='ml_model').select(SPINEL_MODEL).run()
    assert button(app,'Run ML prediction').disabled
    app.selectbox(key='ml_model').select(SIZE_STRAIN_MODEL).run()
    assert not app.exception
    assert any('separately trained checkpoint' in m.value for m in app.info)


@pytest.mark.ml
def test_published_size_demo_reproduces_held_out_prediction():
    root = Path(__file__).resolve().parents[1]
    pytest.importorskip('tensorflow')
    if not size_demo_available(root):
        pytest.skip('The reproduced Size checkpoint and archive are not present locally')
    app = AppTest.from_file(str(root / 'app.py'), default_timeout=120).run()
    app.toggle(key='show_research_tools').set_value(True).run()
    load_example(app)
    button(app, 'Confirm and analyze sample').click().run()
    assert app.tabs[0].metric[0].value == '40.05 nm'
    app.number_input(key='ml_size_index').set_value(SIZE_TEST_COUNT).run()
    button(app, 'Predict size for this example').click().run()
    assert not app.exception and not app.tabs[1].error
    assert app.tabs[0].metric[0].value == '40.05 nm'
    assert any(f'**Example {SIZE_TEST_COUNT:,}**' in element.value for element in app.tabs[1].markdown)
    values = {m.label: float(m.value.split()[0]) for m in app.tabs[1].metric}
    with np.load(root / 'data/lpa_nn_size/run/test_predictions.npz', allow_pickle=False) as archived:
        prediction = archived['predicted_nm'][-1]
        reference = archived['truth_nm'][-1]
    assert values['ML estimate'] == pytest.approx(prediction, abs=.0006)
    assert values['Size set in simulation'] == pytest.approx(reference, abs=.0006)
    assert values['Absolute error'] == pytest.approx(abs(prediction - reference), abs=.0006)
    app.number_input(key='ml_size_index').set_value(1).run()
    assert not app.tabs[1].metric


@pytest.mark.ml
def test_live_original_inference_in_streamlit_and_public_backend():
    app=AppTest.from_file(str(Path('app.py').resolve()),default_timeout=120).run()
    app.toggle(key="show_research_tools").set_value(True).run()
    app.selectbox(key='ml_model').select(SPINEL_MODEL).run()
    app.radio(key='ml_source').set_value('Original Spinel reproduction').run()
    button(app,'Run original trained model').click().run(timeout=120)
    assert not app.exception
    values={m.label:m.value for m in app.metric}
    direct=reproduce_original_measurement(0)
    assert float(values['Original model size output'].split()[0])==pytest.approx(direct['predicted_size_nm'],abs=.0001)
    assert float(values['Original model microstrain output'].split()[0])==pytest.approx(direct['predicted_microstrain_percent'],abs=.00001)
    assert not direct['accuracy_validated']
    app.slider(key='ml_original_index').set_value(1).run()
    assert not app.metric  # old output disappears on a new input; no stale result
