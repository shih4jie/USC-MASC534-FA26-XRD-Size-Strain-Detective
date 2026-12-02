"""Measured warm application timings, control inventory and provenance.

AppTest measures the full Streamlit script round trip, not browser paint latency.
Browser measurements and real-person usability are recorded separately.
"""
import json
import platform
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
import numpy as np
import scipy
import streamlit as st
from streamlit.testing.v1 import AppTest
from tests.workflow_helpers import button, load_example, confirm_example


def main():
    root=Path(__file__).resolve().parents[1]
    app=AppTest.from_file(str(root/"app.py"),default_timeout=40).run()
    kinds=["button","file_uploader","selectbox","checkbox","number_input","text_input","radio","slider"]
    controls={kind:len(app.tabs[0].get(kind)) for kind in kinds}
    primary=sum(b.proto.type=="primary" for b in app.tabs[0].get("button"))
    load_example(app)
    confirm_example(app)
    button(app,"Analyze").click().run()  # Warm-up, excluded.
    runs=[]
    for index in range(5):
        button(app,"Analyze again").click().run()
        start=perf_counter()
        button(app,"Analyze").click().run()
        elapsed=perf_counter()-start
        if app.exception:
            raise AssertionError(app.exception)
        saved=app.session_state["workflow_result"]
        runs.append({"run":index+1,"script_round_trip_s":elapsed,
                     "analysis_with_status_s":saved["elapsed_s"],
                     "backend_status_requested_ms":saved["status_requested_ms"],
                     "size_nm":saved["result"]["size_nm"]})
    report={"date":"2026-11-16","environment":{"python":sys.version,
        "os":platform.platform(),"machine":platform.machine(),
        "processor":platform.processor(),"streamlit":st.__version__,
        "numpy":np.__version__,"scipy":scipy.__version__},
        "protocol":"Same computer/process; one warm-up excluded; five full Analyze event -> Streamlit script completion runs; other tabs remain part of each rerun",
        "source":"examples/synthetic_40nm_gaussian.csv; explicit Gaussian/.1 degree instrument/size-dominance assumptions",
        "initial_main_controls_including_collapsed_optional_controls":controls,
        "initial_main_control_count":sum(controls.values()),"initial_primary_button_count":primary,
        "runs":runs,"median_script_round_trip_s":median(r["script_round_trip_s"] for r in runs),
        "median_limit_s":10,"passes_median_limit":median(r["script_round_trip_s"] for r in runs)<=10,
        "browser_feedback":"Measured separately; backend status-call time is not browser paint latency",
        "human_first_time_usability":{"status":"pending validation / 待驗證","participants":0,
            "target":"At least 4 of 5 first-time users finish example in <=180 s and identify method plus one limitation"}}
    output=root/"validation/results/ui_acceptance.json"
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()
