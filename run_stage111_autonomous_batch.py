"""
Stage 1.1.1 Autonomous End-to-End Batch Runner.
Supports:
  --mode replay  (4 fresh autonomous episodes: 2 Pillar A + 2 Pillar B)
  --mode unseen  (2 additional unseen autonomous episodes: 1 Pillar A + 1 Pillar B)
  --ids id1,id2  (optional subset)
Never substitutes hardcoded scripts. Checkpoints after every episode.
"""

import argparse
import asyncio
import datetime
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

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import acoustic_validator as av
import auto_news_engine as ane
import autonomous_discovery as ad
import contextual_bandit as cb_mod
import hindi_language_gate as hlg
import hindi_numeric_normalizer as hnn
import reward_engine as re_mod
import rl_data_store as rlds
import stage1_agents as s1

OUT_DIR = os.path.join(ROOT, "reports", "v3_stage111_autonomous_reliability")
PRIV_AUDIO = os.path.join(OUT_DIR, "private_audio")
PRIV_VIDEOS = os.path.join(OUT_DIR, "private_videos")


def _build_targets(mode):
    if mode == "unseen":
        return [
            ("s111_unseen_a1", "amazing_facts_science"),
            ("s111_unseen_b1", "psychology_mysteries"),
        ]
    return [
        ("s111_auto_a1", "amazing_facts_science"),
        ("s111_auto_a2", "amazing_facts_science"),
        ("s111_auto_b1", "psychology_mysteries"),
        ("s111_auto_b2", "psychology_mysteries"),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["replay", "unseen"], default="replay")
    ap.add_argument("--ids", default="")
    args = ap.parse_args()

    os.makedirs(PRIV_AUDIO, exist_ok=True)
    os.makedirs(PRIV_VIDEOS, exist_ok=True)
    out_json = os.path.join(PRIV_AUDIO, f"stage111_{args.mode}_results.json")
    disc_json = os.path.join(PRIV_AUDIO, f"stage111_{args.mode}_discovered.json")

    selected = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None

    history = []
    # Seed with prior Stage 1 subjects to avoid repeats
    try:
        import run_stage1_pilot as s1p
        for c in s1p.PILOT_CANDIDATES:
            history.append({"subject_key": c["subject_key"], "angle_key": c["angle_key"], "topic_summary": c["topic_summary"]})
    except Exception:
        pass
    # Also seed with replay subjects when running unseen
    if args.mode == "unseen":
        rep_p = os.path.join(PRIV_AUDIO, "stage111_replay_results.json")
        if os.path.exists(rep_p):
            for r in json.load(open(rep_p, encoding="utf-8")):
                if r.get("subject_key"):
                    history.append({
                        "subject_key": r["subject_key"],
                        "angle_key": r.get("angle_key", "rss_research_finding"),
                        "topic_summary": r.get("title_en", ""),
                    })

    discovered = ad.discover_and_rank_candidates(history_records=history, min_per_pillar=3)
    with open(disc_json, "w", encoding="utf-8") as f:
        json.dump(discovered, f, ensure_ascii=False, indent=2)

    results = []
    if os.path.exists(out_json):
        try:
            results = json.load(open(out_json, encoding="utf-8"))
        except Exception:
            results = []
    passed_ids = {r["episode_id"] for r in results if r.get("acoustic_verdict") == "PASSED" and r.get("duration_valid")}

    targets = _build_targets(args.mode)
    used_idx = {"amazing_facts_science": 0, "psychology_mysteries": 0}
    shadow_bandit = cb_mod.LinUCBContextualBandit(mode="SHADOW_MODE")

    for ep_id, pillar in targets:
        if selected and ep_id not in selected:
            continue
        if ep_id in passed_ids:
            print(f"[SKIP PASSED] {ep_id}", flush=True)
            continue

        t0 = time.time()
        pool = discovered[pillar]
        ep_data = None
        skip_reasons = []
        chosen_cand = None
        while used_idx[pillar] < len(pool):
            cand = pool[used_idx[pillar]]
            used_idx[pillar] += 1
            try:
                ep_data = ad.generate_autonomous_hindi_episode(cand, ep_id, max_attempts=2)
                chosen_cand = cand
                break
            except Exception as e:
                skip_reasons.append({"title_en": cand.get("title_en", "")[:80], "reason": str(e)[:200]})
                print(f"[AUTO SKIP] {cand.get('title_en', '')[:50]} -> {str(e)[:120]}", flush=True)

        if ep_data is None:
            rec = {
                "episode_id": ep_id,
                "pillar": pillar,
                "status": "GENERATION_FAILED",
                "skip_reasons": skip_reasons,
                "acoustic_verdict": "NOT_RENDERED",
                "duration_valid": False,
                "elapsed_sec": round(time.time() - t0, 2),
                "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            results = [r for r in results if r["episode_id"] != ep_id] + [rec]
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"[FAIL] {ep_id}: script generation exhausted", flush=True)
            continue

        print(f"[SCRIPT OK] {ep_id}: est={ep_data['estimated_duration_sec']}s title={ep_data['title_hi']}", flush=True)

        phrases = []
        scenes_render = []
        for bi, raw_b in enumerate(ep_data["all_beats"]):
            br = hlg.validate_all_transformation_boundaries(raw_b, factual_script=ep_data["evidence_text"], simplify=True)
            r = br["representations"]
            # Ensure zero unnormalized digits in tts_hi
            tts_clean = hnn.normalize_hindi_numbers_for_tts(r["tts_hi"], preserve_display_shaping=False)
            chunks = [" ".join(r["captions_hi"].split()[i:i + 5]) for i in range(0, len(r["captions_hi"].split()), 5) if r["captions_hi"].split()[i:i + 5]]
            phrases.append({
                "factual_script": r["factual_script"],
                "hi": r["display_hi"],
                "narration_hi": r["narration_hi"],
                "tts_hi": tts_clean,
                "captions_hi": r["captions_hi"],
                "en": r["captions_hi"],
                "en_segments": chunks,
                "scene": bi,
            })
            scenes_render.append({
                "type": "CONCEPT_CARD" if bi % 2 == 0 else "DATA_CHART",
                "heading": ep_data["title_hi"],
                "pill": s1.PILLARS[pillar]["label_hi"],
                "watermark": f"0{bi + 1}",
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

        build_err = None
        try:
            asyncio.run(ane.build_episode(spec_path))
        except Exception as e:
            build_err = str(e)
            print(f"[BUILD ERROR] {ep_id}: {build_err}", flush=True)

        src_dir = os.path.join(ROOT, "Viral_Clips", "Auto_Daily_Shorts")
        out_mp4 = os.path.join(PRIV_VIDEOS, f"{ep_id}.mp4")
        out_wav = os.path.join(PRIV_AUDIO, f"{ep_id}_clean_voice.wav")
        src_mp4 = os.path.join(src_dir, f"{ep_id}.mp4")
        src_wav = os.path.join(src_dir, f"{ep_id}_clean_voice.wav")
        if os.path.exists(src_mp4):
            shutil.copy2(src_mp4, out_mp4)
        if os.path.exists(src_wav):
            shutil.copy2(src_wav, out_wav)

        expected_tts_full = " ".join(p["tts_hi"] for p in phrases)
        digits_in_tts = hnn.has_unnormalized_digits(expected_tts_full)
        ac_res = {}
        actual_dur = 0.0
        dur_ok = False
        dur_msg = "NOT_RENDERED"
        mp4_hash = None
        if os.path.exists(out_mp4):
            mp4_hash = hashlib.sha256(open(out_mp4, "rb").read()).hexdigest()
            ac_res = av.validate_rendered_audio(out_mp4, expected_tts_full, numerical_manifest=[])
            actual_dur = ac_res.get("audio_duration_sec") or 0.0
            dur_ok, dur_msg = hlg.validate_duration_30_60s(actual_dur)

        # Log RL decision record in SHADOW_MODE
        cold_meta = cb_mod.build_cold_start_context_meta(observed_history_count=0, prior_value=0.5)
        ctx = {
            "category": pillar,
            "subtopic": ep_data["subtopic"],
            "format_type": "shorts",
            "duration_sec": actual_dur,
            "slot_ist": "08:30" if pillar == "amazing_facts_science" else "18:00",
        }
        action_objs = [
            {"action_id": f"{pillar}_{hk}", "hook_type": hk, "gates_passed": True}
            for hk in ("curiosity_question", "surprising_fact", "contrast_lead", "mystery_lead", "metric_lead")
        ]
        decision = shadow_bandit.select_action(ctx, action_objs)
        try:
            rlds.log_decision({
                "episode_id": ep_id,
                "mode": "SHADOW_MODE",
                "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "category": pillar,
                "subtopic": ep_data["subtopic"],
                "format_type": "shorts",
                "duration_sec": actual_dur,
                "action_id": decision.get("action_id") if isinstance(decision, dict) else str(decision),
                "selection_probability": decision.get("selection_probability", 1.0) if isinstance(decision, dict) else 1.0,
                "policy_name": decision.get("policy_name", "shadow_linucb") if isinstance(decision, dict) else "shadow_linucb",
                "context": ctx,
                "cold_start_meta": cold_meta,
            })
        except Exception as _rl_err:
            print(f"[RL LOG WARN] {ep_id}: {_rl_err}", flush=True)

        rec = {
            "episode_id": ep_id,
            "pillar": pillar,
            "subtopic": ep_data["subtopic"],
            "subject_key": ep_data["subject_key"],
            "angle_key": ep_data["angle_key"],
            "title_hi": ep_data["title_hi"],
            "title_en": ep_data["title_en"],
            "source_url": ep_data["source_url"],
            "discovery_source": chosen_cand.get("discovery_source") if chosen_cand else "",
            "institutional_source": chosen_cand.get("institutional_source") if chosen_cand else "",
            "retrieval_timestamp": chosen_cand.get("retrieval_timestamp") if chosen_cand else "",
            "skip_reasons": skip_reasons,
            "tts_hi": expected_tts_full,
            "digits_in_tts": digits_in_tts,
            "transcript": ac_res.get("transcript", ""),
            "transcript_len": len(ac_res.get("transcript", "")),
            "tts_len": len(expected_tts_full),
            "acoustic_verdict": ac_res.get("verdict", "FAILED"),
            "acoustic_failures": ac_res.get("failures", []),
            "narration_metrics": ac_res.get("narration_metrics"),
            "actual_duration_sec": actual_dur,
            "duration_valid": dur_ok,
            "duration_msg": dur_msg,
            "mp4_path": os.path.relpath(out_mp4, ROOT) if os.path.exists(out_mp4) else None,
            "mp4_sha256": mp4_hash,
            "build_error": build_err,
            "elapsed_sec": round(time.time() - t0, 2),
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        results = [r for r in results if r["episode_id"] != ep_id] + [rec]
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(
            f"[DONE] {ep_id}: verdict={rec['acoustic_verdict']} dur={actual_dur}s "
            f"t_len={rec['transcript_len']}/{rec['tts_len']} elapsed={rec['elapsed_sec']}s",
            flush=True,
        )

    passed = sum(1 for r in results if r.get("acoustic_verdict") == "PASSED" and r.get("duration_valid"))
    print(f"SUMMARY ({args.mode}): {passed}/{len(results)} PASSED", flush=True)


if __name__ == "__main__":
    main()
