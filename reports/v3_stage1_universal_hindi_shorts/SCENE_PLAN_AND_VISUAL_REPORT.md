# Stage 1 — Renderer-Independent Scene Plan & Visual Report

Implemented in `stage1_agents.build_renderer_independent_scene_plan()`:
- Generates structured `ScenePlan` JSON per episode with `scene_id`, `narration_segment`, actual `audio_start_sec` / `audio_end_sec` from `*_clean_segments.json`, `visual_purpose` (`curiosity_hook`, `surprising_context`, `core_mechanism`, `payoff_takeaway`), `on_screen_hi`, `visual_asset_requirements`, `animation_intent`, `transition_intent`, `evidence_ref`, and `caption_timing`.
- Uses the existing `auto_news_engine.py` `1080×1920` renderer (no Remotion migration in Stage 1) with synchronized Hindi captions and safe-area typography.
