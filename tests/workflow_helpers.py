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


def load_trial(app, label):
    app.selectbox(key="workflow_source").select(label).run()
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
