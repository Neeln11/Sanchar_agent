# Stage 1 — Modular 13-Agent Architecture

**Channel:** The Fact Engine (`हर दिन कुछ नया, कुछ मजेदार, कुछ अनोखा।`)  
**Branch:** `v2.3-editorial-intelligence`

| Agent Role | Implementation / Reused Module | Responsibility |
|---|---|---|
| 1. Topic Discovery Agent | `stage1_agents.score_topic_candidate()` | Discovers & scores topics (100-pt rubric) from permitted sources without fabricated metrics. |
| 2. Evidence Verification Agent | `content_brain` + `stage1_agents` | Enforces `evidence_reliability >= 15/20`, source URL, and safety guardrails. |
| 3. Content Strategy Agent | `stage1_agents.PILLARS` | Balances Pillar A (Facts/Science) & Pillar B (Psychology/Mysteries). |
| 4. Hook Selection Agent | `stage1_agents.generate_candidate_hooks()` | Requires >=5 candidate hooks per topic; filters generic clickbait & ungrammatical Hindi. |
| 5. Hindi Script Generation Agent | `content_brain` + `hindi_language_gate` | Produces 30–60s conversational Hindi scripts (`display_hi`, `tts_hi`, `captions_hi`). |
| 6. Visual Scene Planning Agent | `stage1_agents.build_renderer_independent_scene_plan()` | Produces renderer-independent `ScenePlan` JSON synced to actual segment timestamps. |
| 7. Narration Production Agent | `indic_audio_models` + `segment_narration_recovery` | Synthesizes IndicF5 narration with bounded segment-level recovery. |
| 8. Video Rendering Agent | `auto_news_engine.build_episode()` | Renders 1080×1920 MP4 with synchronized Hindi captions and safe areas. |
| 9. Quality Assurance Agent | `quality_gate` + `acoustic_validator` + `hindi_language_gate` | Enforces mandatory factual, Hindi grammar, critical-term, mixed-audio & technical gates. |
| 10. Publication Agent | `youtube_uploader.py` + `distributed_state.py` | Disabled in Stage 1 pilot (`dry_run=True`); preserves zero-duplicate distributed locking. |
| 11. Analytics Collection Agent | `analytics_collector.py` | Collects encrypted 1h/6h/24h/72h/7d snapshots when live. |
| 12. Reward Calculation Engine | `reward_engine.py` | Computes versioned normalized rewards without treating missing metrics as zero. |
| 13. Learning & Policy Optimization Agent | `contextual_bandit.py` + `rl_data_store.py` | Runs in `SHADOW_MODE` / `SIMULATION_MODE` only; never overrides mandatory gates. |
