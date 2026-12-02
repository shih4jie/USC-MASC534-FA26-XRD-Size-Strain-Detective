# Implementation plan and execution status

2026-11-16. Workspace initially contained no prototype. Original source audit
performed before any physics/UI work. See `lpa_nn_model_audit.md`.

1. Read official instructions (three pages, supplied after initial search): done.
   PDF confirms Nov 30 proposal / Dec 14 final, grading weights and six README
   sections. It also requires team names/usernames, final commit, and instructor
   access for a private repository. No PDF copied into public source tree.
2. Audit pinned original repository and checkpoint, implement conservative API.
   Spinel execution now reproduced on 126 original examples. Keep uploaded-data
   ML disabled until checkpoint execution AND numerical
   validation and experimental compatibility have been established.
3. If ML is blocked, implement independent FWHM physics, fitting and simulator.
4. Verify analytical recovery and fixed-seed sensitivity; build four Streamlit tabs.
5. Run scientific and upload/UI integration tests; document actual outcomes.

## External dependencies / unfinished deliverables

- Original Size/Size_strain checkpoints are absent. Training archives exceed
  the original session's storage. Spinel checkpoint executes in TF2.20; the initial disk
  installation blocker was resolved when space became available. It has no
  independent ground truth and cannot substitute for the general test dataset.
  Follow-up storage increased; the deciding blockers are a matched labeled Spinel
  test set and exact checkpoint-linked training/instrument metadata, not installing
  TensorFlow. See ml_integration_status.md for the completed paper inspection.
- No existing prototype supplied; implementation starts from an empty repository.
- Team member names/usernames and actual human contributions remain unprovided.
- Recorded video, GitHub repository URL, instructor access (if private), and final
  submission commit are pending. Planning documents are not these deliverables.

## Internal targets (not extra course deadlines)

| Date (2026) | Target |
|---|---|
| Nov 20 | Audit, inference feasibility and physics specification |
| Nov 25 | Scherrer, simulator, upload and analytical verification |
| Nov 30 | Official proposal: topic, references, outline, team |
| Dec 5 | Integrated MVP, validated ML only if available |
| Dec 10 | Validation, README, real-data workflow and video storyboard |
| Dec 14 | Official submission: repository, video, URL and final commit |
