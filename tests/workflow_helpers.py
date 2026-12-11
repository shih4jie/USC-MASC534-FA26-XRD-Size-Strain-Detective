def button(app, label):
    return next(b for b in app.button if b.label==label)


def checkbox(app, prefix):
    return next(c for c in app.checkbox if c.label.startswith(prefix))


def detailed_mode(app):
    """Retain original single-reflection assertions on the detailed route."""
    app.radio(key="analysis_mode").set_value("Single reflection (detailed)").run()
    return app


def load_example(app):
    return load_trial(app, "Synthetic Gaussian single peak · 40 nm")


def load_trial(app, label, *, analyze=True):
    app.selectbox(key="workflow_source").select(label).run()
    assert not app.exception
    if analyze:
        button(app, "Analyze").click().run()
        assert not app.exception
    return app


def confirm_example(app):
    app.checkbox(key="demo_wavelength_verified").check()
    app.checkbox(key="instrument_reviewed").check()
    checkbox(app,"Assume size").check()
    next(s for s in app.selectbox if s.label=="Instrument broadening information").select("Declared simplified constant width")
    app.run()
    button(app,"Continue to analysis").click().run()
    assert not app.exception
    checkbox(app,"Selected window").check()
    return app


METHOD_CARDS = {
    "Scherrer": "method_result_scherrer",
    "Williamson–Hall": "method_result_williamson_hall",
    "GSAS-II (Rietveld)": "method_result_gsas_ii",
    "LPA-NN": "method_result_lpa_nn",
}


def assert_method_results(app, expected_sizes):
    """Check each method against the active Analyze My XRD results."""
    tab = app.tabs[0]
    headings = [f"**{method}**" for method in METHOD_CARDS]
    assert [item.value for item in tab.markdown if item.value in headings] == headings
    cards = {name: tab.get_by_key(key) for name, key in METHOD_CARDS.items()}
    for method, card in cards.items():
        expected = expected_sizes.get(method)
        statuses = [item.value for item in card.markdown]
        if expected is not None:
            assert "**Size withheld**" not in statuses, method
            if isinstance(expected, str):
                expected = (expected,)
            assert tuple(metric.value for metric in card.metric if metric.value.endswith(" nm")) == expected, method
        else:
            assert "**Size withheld**" in statuses, method
            assert not card.metric, method
            next_steps = [item.value for item in card.caption if item.value.startswith("Next · ")]
            assert len(next_steps) == 1 and next_steps[0].removeprefix("Next · ").strip(), method
            assert any(item.value.strip() and item.value not in next_steps for item in card.caption), method
    return cards


def assert_no_method_results(app):
    headings = {f"**{method}**" for method in METHOD_CARDS}
    assert all(item.value not in headings for item in app.tabs[0].markdown)
