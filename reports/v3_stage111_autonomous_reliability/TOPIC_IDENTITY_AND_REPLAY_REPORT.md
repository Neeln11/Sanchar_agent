# Stage 1.1.1 — Topic Identity & Duration Calibration Report

## Immutable Topic Identity (`topic_identity.py`)
- **Root Cause:** During `s111_auto_b1` duration correction, `run_stage111_autonomous_batch.py` re-queried the live RSS pool instead of locking the original Herculaneum Roman Scrolls candidate, resulting in a **different topic** (3 sleep habits & brain aging).
- **Fix:** Created `topic_identity.py` recording `episode_id`, `topic_id`, `canonical_source_url`, `source_evidence_sha256`, `candidate_version`, `script_sha256`, and `media_sha256`. `verify_same_topic_identity()` fails closed with `TOPIC_IDENTITY_MISMATCH`.
- **Editorial Classification:**
  - `s111_auto_b1` (Sleep Habits & Brain Aging, `40.70s`): Reclassified as **distinct replacement topic / health-adjacent** (ineligible as Roman Scrolls replay; needs owner eligibility review).
  - `s111_auto_b1_over60s_orig.mp4` (Herculaneum Roman Scrolls, `62.63s`): Preserved as the original Roman Scrolls evidence awaiting duration-corrected replay.

## Duration Estimation Calibration
Measured across rendered IndicF5 episodes:
| Episode | Estimated | Actual Audio | Container (`ffmpeg`) | Ratio (Actual/Est) |
|---|---|---|---|---|
| `s111_auto_a1` | `38.92s` | `43.38s` | `43.47s` | `1.115×` |
| `s111_auto_b1` (Roman Scrolls) | `53.04s` | `62.52s` | `62.63s` | `1.179×` |
| `s111_auto_b1` (Sleep Habits) | `36.41s` | `40.70s` | `40.70s` | `1.118×` |
| `orig_replay_sparks` | `41.43s` | `44.22s` | `44.27s` | `1.067×` |

- Measured overhead: `+2.79s` to `+9.48s` (`~1.12×` average).
- Updated `script_revision_controller.evaluate_script_candidate()` `min_dur` from `32.0s` to **`29.5s`** (so `31.39s` estimated `orig_replay_146k_tools` maps to `~35s` actual), while keeping **actual MP4 duration strictly enforced at `30.0–60.0s`**.
- Verified by `test_16_immutable_topic_identity_blocks_substitution` and `test_17_calibrated_duration_accepts_31s_est_keeps_30_60_actual`.
