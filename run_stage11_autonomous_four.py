"""
Stage 1.1 Section 5: Genuine End-to-End Autonomous 4-Episode Generation (2 Pillar A + 2 Pillar B)
via live RSS discovery -> ranking -> originality -> free-tier LLM Hindi script generation ->
Stage 1.1 gates -> IndicF5 + segment recovery -> 1080x1920 MP4 (30-60s) -> acoustic validation -> RL logs.
"""

import asyncio
import hashlib
import json
import os
import shutil
import sys
import time

os.environ.setdefault("TFE_FORCE_CPU", "1")
os.environ.setdefault("TFE_TTS_PROVIDER", "indicf5")
os.environ.setdefault("TFE_SEGMENT_RECOVERY", "1")
os.environ.setdefault("TFE_REFERENCE_VOICE_LICENSED", "1")

import acoustic_validator as av
import auto_news_engine as ane
import autonomous_discovery as ad
import contextual_bandit as cb_mod
import hindi_language_gate as hlg
import reward_engine as re_mod
import rl_data_store as rlds
import stage1_agents as s1

PRIV_AUDIO = os.path.join("reports", "v3_stage11_final_validation", "private_audio")
PRIV_VIDEOS = os.path.join("reports", "v3_stage11_final_validation", "private_videos")
OUT_JSON = os.path.join(PRIV_AUDIO, "stage11_autonomous_four_results.json")
DISCOVERY_JSON = os.path.join(PRIV_AUDIO, "stage11_discovered_candidates.json")


def main(discover_and_script_only=False, selected_cases=None):
    os.makedirs(PRIV_AUDIO, exist_ok=True)
    os.makedirs(PRIV_VIDEOS, exist_ok=True)

    # Seed history with original Stage 1 subjects so fresh episodes never duplicate them
    history = []
    try:
        import run_stage1_pilot as s1p
        for c in s1p.PILOT_CANDIDATES:
            history.append({"subject_key": c["subject_key"], "angle_key": c["angle_key"], "topic_summary": c["topic_summary"]})
    except Exception:
        pass

    discovered = ad.discover_and_rank_candidates(history_records=history, min_per_pillar=3)
    with open(DISCOVERY_JSON, "w", encoding="utf-8") as f:
        json.dump(discovered, f, ensure_ascii=False, indent=2)

    shadow_bandit = cb_mod.LinUCBContextualBandit(mode="SHADOW_MODE")
    targets = [
        ("auto_a1_science", "amazing_facts_science"),
        ("auto_a2_science", "amazing_facts_science"),
        ("auto_b1_psych", "psychology_mysteries"),
        ("auto_b2_psych", "psychology_mysteries"),
    ]
    used_idx = {"amazing_facts_science": 0, "psychology_mysteries": 0}
    results = []
    if not discover_and_script_only and os.path.exists(OUT_JSON):
        try:
            results = [r for r in json.load(open(OUT_JSON, encoding="utf-8")) if r.get("acoustic_verdict") == "PASSED" and r.get("duration_valid")]
        except Exception:
            results = []
    done_ids = {r["episode_id"] for r in results}

    for ep_id, pillar in targets:
        if selected_cases and ep_id not in selected_cases:
            continue
        if not discover_and_script_only and ep_id in done_ids:
            print(f"Skipping passed {ep_id}", flush=True)
            continue
        t0 = time.time()
        pool = discovered[pillar]
        ep_data = None
        last_err = None
        while used_idx[pillar] < len(pool):
            cand = pool[used_idx[pillar]]
            used_idx[pillar] += 1
            try:
                ep_data = ad.generate_autonomous_hindi_episode(cand, ep_id)
                break
            except Exception as e:
                last_err = str(e)
                print(f"[AUTO SKIP] {cand['title_en'][:45]} -> {last_err}", flush=True)
        if ep_data is None:
            raise RuntimeError(f"AUTONOMOUS_PIPELINE_BLOCKED for {ep_id}: {last_err}")

        print(f"[SCRIPT OK] {ep_id}: est_dur={ep_data['estimated_duration_sec']}s title={ep_data['title_hi']}", flush=True)
        if discover_and_script_only:
            results.append(ep_data)
            continue

        phrases = []
        scenes_render = []
        for bi, raw_b in enumerate(ep_data["all_beats"]):
            br = hlg.validate_all_transformation_boundaries(raw_b, factual_script=ep_data["evidence_text"], simplify=True)
            r = br["representations"]
            chunks = [" ".join(r["captions_hi"].split()[i:i+5]) for i in range(0, len(r["captions_hi"].split()), 5) if r["captions_hi"].split()[i:i+5]]
            phrases.append({
                "factual_script": r["factual_script"],
                "hi": r["display_hi"],
                "narration_hi": r["narration_hi"],
                "tts_hi": r["tts_hi"],
                "captions_hi": r["captions_hi"],
                "en": r["captions_hi"],
                "en_segments": chunks,
                "scene": bi,
            })
            scenes_render.append({
                "type": "CONCEPT_CARD" if bi % 2 == 0 else "DATA_CHART",
                "heading": ep_data["title_hi"],
                "pill": s1.PILLARS[pillar]["label_hi"],
                "watermark": f"0{bi+1}",
                "line1": chunks[0] if chunks else r["display_hi"][:36],
                "line2": chunks[1] if len(chunks) > 1 else "",
            })

        spec_path = os.path.join(PRIV_AUDIO, f"{ep_id}_spec.json")
        spec = {
            "id": ep_id,
            "category": s1.PILLARS[pillar]["label_hi"],
            "theme": "world" if pillar == "amazing_facts_science" else "india",
            "yt_title": f"{ep_data['title_hi']} #Shorts",
            "default_audio_language": "hi",
            "kinetic_captions": True,
            "hide_hook_banner": False,
            "hook_banner": ep_data["title_hi"],
            "show_mascot": False,
            "phrases": phrases,
            "scenes": scenes_render,
        }
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)

        asyncio.run(ane.build_episode(spec_path))

        src_dir = os.path.join("Viral_Clips", "Auto_Daily_Shorts")
        out_mp4 = os.path.join(PRIV_VIDEOS, f"{ep_id}.mp4")
        out_wav = os.path.join(PRIV_AUDIO, f"{ep_id}_clean_voice.wav")
        out_segs = os.path.join(src_dir, f"{ep_id}_clean_segments.json")
        if os.path.exists(os.path.join(src_dir, f"{ep_id}.mp4")):
            shutil.copy2(os.path.join(src_dir, f"{ep_id}.mp4"), out_mp4)
        if os.path.exists(os.path.join(src_dir, f"{ep_id}_clean_voice.wav")):
            shutil.copy2(os.path.join(src_dir, f"{ep_id}_clean_voice.wav"), out_wav)
        timings = json.load(open(out_segs, encoding="utf-8")) if os.path.exists(out_segs) else []
        scene_plan = s1.build_renderer_independent_scene_plan(ep_id, phrases, timings, ep_data["title_hi"], ep_data["source_url"])

        expected_tts_full = " ".join(p["tts_hi"] for p in phrases)
        ac_res = av.validate_rendered_audio(out_mp4, expected_tts_full, numerical_manifest=[])
        actual_dur = ac_res.get("audio_duration_sec") or 0.0
        dur_ok, dur_msg = hlg.validate_duration_30_60s(actual_dur)
        mp4_hash = hashlib.sha256(open(out_mp4, "rb").read()).hexdigest() if os.path.exists(out_mp4) else None

        # Log RL decision + pending reward
        cold_meta = cb_mod.build_cold_start_context_meta(observed_history_count=0, prior_value=0.5)
        ctx = {
            "category": pillar,
            "subtopic": ep_data["subtopic"],
            "evergreen_or_trending": "trending_rss",
            "evidence_reliability": round(ep_data["rank"]["breakdown"]["evidence_reliability"] / 20.0, 2),
            "historical_category_avg_reward": cold_meta["cold_start_prior"],
            "cold_start_prior": cold_meta["cold_start_prior"],
            "observed_history_count": 0,
            "is_cold_start": True,
            "pub_window_ist": "18:00",
        }
        canon_hook = cb_mod.canonicalize_hook_type(ep_data["best_hook"]["hook_type"])
        elig = [{"action_id": f"{pillar}::{h}", "hook_type": h, "gates_passed": True} for h in cb_mod.CANONICAL_HOOK_TYPES]
        sel = shadow_bandit.select_action(ctx, elig, seed=42)
        dec = rlds.log_decision({
            "episode_id": ep_id,
            "policy_version": sel["policy_version"],
            "policy_mode": "SHADOW_MODE",
            "executed_policy": "autonomous_rss_llm_rank",
            "shadow_recommendation": sel["action"]["action_id"],
            "selection_policy": sel["selection_policy"],
            "exploration_status": sel["exploration_status"],
            "action_probability": sel["action_probability"],
            "random_seed": 42,
            "context_features": ctx,
            "selected_actions": {"topic_id": ep_data["subject_key"], "hook_type": canon_hook},
            "eligible_alternatives": [a["action_id"] for a in elig],
            "content_hash": rlds.stable_hash(expected_tts_full),
            "execution_hash": rlds.stable_hash({"dur": actual_dur}),
            "model_version": "indicf5_fb652a96+indicconformer_2a77d305",
            "prompt_version": "stage11_autonomous_v1",
        })
        rew = rlds.log_outcome({
            "episode_id": ep_id,
            "format_type": "shorts",
            "status": "PENDING",
            "reward_completeness": 0.0,
            "computed_reward": None,
            "missing_metrics": list(re_mod.SHORTS_WEIGHTS_V1_1.keys()),
        })

        results.append({
            "episode_id": ep_id,
            "pillar": pillar,
            "subtopic": ep_data["subtopic"],
            "title_hi": ep_data["title_hi"],
            "title_en": ep_data["title_en"],
            "source_url": ep_data["source_url"],
            "evidence_text": ep_data["evidence_text"],
            "display_hi": " ".join(p["hi"] for p in phrases),
            "tts_hi": expected_tts_full,
            "estimated_duration_sec": ep_data["estimated_duration_sec"],
            "actual_duration_sec": actual_dur,
            "duration_valid": dur_ok,
            "duration_msg": dur_msg,
            "acoustic_verdict": ac_res.get("verdict"),
            "acoustic_similarity": ac_res.get("full_script_similarity"),
            "acoustic_wer": ac_res.get("full_script_wer"),
            "critical_term_failures": ac_res.get("critical_term_failures", []),
            "asr_transcript": ac_res.get("asr_transcript") or ac_res.get("transcript"),
            "scene_plan": scene_plan,
            "decision_record": dec,
            "pending_reward": rew,
            "mp4_path": out_mp4,
            "wav_path": out_wav,
            "mp4_sha256": mp4_hash,
            "elapsed_sec": round(time.time() - t0, 2),
        })
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"DONE AUTO {ep_id}: dur={actual_dur}s ({dur_msg}) ac={ac_res.get('verdict')} sim={ac_res.get('full_script_similarity')}", flush=True)

    print("AUTONOMOUS_FOUR_COMPLETE", flush=True)


if __name__ == "__main__":
    cases_arg = None
    if "--cases" in sys.argv:
        ci = sys.argv.index("--cases")
        if ci + 1 < len(sys.argv) and sys.argv[ci + 1].strip():
            cases_arg = {x.strip() for x in sys.argv[ci + 1].split(",") if x.strip()}
    main(discover_and_script_only=("--scripts-only" in sys.argv), selected_cases=cases_arg)
