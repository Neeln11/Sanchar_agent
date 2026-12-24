"""
Stage 1 Modular 13-Agent Pipeline for Universal Hindi Shorts:
Pillar A (Amazing Facts & Science) & Pillar B (Psychology & Mysteries).
Reuses existing Hindi validation, IndicF5/IndicConformer recovery, renderer, and quality gates.
"""

import json
import os
import re

import content_brain as cb
import contextual_bandit as bandit
import hindi_language_gate as hlg
import reward_engine as re_mod
import rl_data_store as rlds

CHANNEL_NAME = "The Fact Engine"
CHANNEL_TAGLINE_HI = "हर दिन कुछ नया, कुछ मजेदार, कुछ अनोखा।"
POLICY_VERSION = "stage1_shadow_v1.0.0"

PILLARS = {
    "amazing_facts_science": {
        "label_hi": "अद्भुत तथ्य और विज्ञान",
        "subtopics": ["space_astronomy", "animals_nature", "everyday_science", "human_inventions", "geography", "scientific_discoveries"],
    },
    "psychology_mysteries": {
        "label_hi": "मनोविज्ञान और रहस्य",
        "subtopics": ["human_behaviour", "memory_perception", "optical_illusions", "historical_mysteries", "unusual_places", "strange_phenomena"],
    },
}

_SAFETY_BLOCK_PATTERNS = (
    r"medical diagnosis|cure cancer|diagnose depression|self-harm|suicide|dangerous challenge",
    r"buy this stock|guaranteed financial return|invest now",
)


def score_topic_candidate(cand):
    """
    Section 5: Rank candidate topics on a 100-point rubric without fabricating search volumes.
    Weights: relevance(20) + curiosity(20) + evidence_reliability(20) + visual(15) + originality(15) + timeliness(10)
    """
    scores = {
        "audience_relevance": min(20, max(0, int(cand.get("audience_relevance", 0)))),
        "curiosity_potential": min(20, max(0, int(cand.get("curiosity_potential", 0)))),
        "evidence_reliability": min(20, max(0, int(cand.get("evidence_reliability", 0)))),
        "visual_storytelling": min(15, max(0, int(cand.get("visual_storytelling", 0)))),
        "originality": min(15, max(0, int(cand.get("originality", 0)))),
        "timeliness_or_evergreen": min(10, max(0, int(cand.get("timeliness_or_evergreen", 0)))),
    }
    total = sum(scores.values())
    gate_ok = scores["evidence_reliability"] >= 15 and bool(cand.get("evidence_text")) and bool(cand.get("source_url"))
    return {"total_score": total, "breakdown": scores, "evidence_gate_passed": gate_ok}


def check_semantic_originality(candidate_topic, history_records, cooldown_days=30):
    """Section 6: Prevent identical, reworded, or repeated-angle topics."""
    cand_toks = set(re.findall(r"[\w\u0900-\u097F]{2,}", str(candidate_topic.get("topic_summary", "")).lower()))
    cand_subj = str(candidate_topic.get("subject_key", "")).lower()
    cand_angle = str(candidate_topic.get("angle_key", "")).lower()
    for h in (history_records or []):
        if cand_subj and h.get("subject_key", "").lower() == cand_subj:
            if cand_angle == h.get("angle_key", "").lower():
                return False, f"DUPLICATE_SUBJECT_ANGLE:{cand_subj}"
        h_toks = set(re.findall(r"[\w\u0900-\u097F]{2,}", str(h.get("topic_summary", "")).lower()))
        if cand_toks and h_toks:
            jacc = len(cand_toks & h_toks) / float(len(cand_toks | h_toks))
            if jacc >= 0.65:
                return False, f"REWORDED_DUPLICATE_TOPIC:jaccard={round(jacc, 2)}"
    return True, "ORIGINAL"


def generate_candidate_hooks(topic_title, hooks_list):
    """Section 7: Require at least 5 evidence-grounded candidate hooks and pick strongest."""
    if len(hooks_list) < 5:
        raise ValueError(f"Expected >=5 candidate hooks, got {len(hooks_list)}")
    scored = []
    for h in hooks_list:
        txt = h["hi"].strip()
        lang_ok = hlg.evaluate_hindi_script_quality(txt, allow_llm_eval=False)["passed"]
        no_clickbait = not any(b in txt for b in ("क्या आप जानते हैं", "आज की बड़ी खबर", "जरूर देखें"))
        pts = (50 if lang_ok else 0) + (30 if no_clickbait else 0) + min(20, len(txt.split()))
        scored.append({"hook_type": h["hook_type"], "hi": txt, "score": pts, "passed": lang_ok and no_clickbait})
    valid = [s for s in scored if s["passed"]]
    if not valid:
        raise ValueError("No candidate hook passed Hindi language & anti-clickbait checks")
    best = max(valid, key=lambda x: x["score"])
    return best, scored


def build_renderer_independent_scene_plan(episode_id, beats, timings, title_hi, evidence_url):
    """Section 14: Renderer-independent ScenePlan JSON with actual audio timestamps."""
    scenes = []
    for idx, beat in enumerate(beats):
        t_info = timings[idx] if idx < len(timings) else {"start": round(idx * 6.0, 2), "end": round((idx + 1) * 6.0, 2)}
        disp_txt = beat.get("display_hi") or beat.get("hi", "")
        cap_txt = beat.get("captions_hi") or disp_txt
        scenes.append({
            "scene_id": f"{episode_id}_scene_{idx+1:02d}",
            "narration_segment": disp_txt,
            "audio_start_sec": t_info.get("start"),
            "audio_end_sec": t_info.get("end"),
            "visual_purpose": ["curiosity_hook", "surprising_context", "core_mechanism", "payoff_takeaway"][min(idx, 3)],
            "on_screen_hi": disp_txt[:72],
            "visual_asset_requirements": beat.get("visual_asset", "procedural_vector_card"),
            "animation_intent": beat.get("animation_intent", "smooth_reveal"),
            "transition_intent": "crossfade" if idx > 0 else "fade_in",
            "evidence_ref": evidence_url,
            "caption_timing": {"start_sec": t_info.get("start"), "end_sec": t_info.get("end"), "text": cap_txt},
        })
    return scenes


def generate_hindi_metadata(episode_id, title_hi, category_label_hi, source_url, hashtags):
    """Section 16: Curiosity-driven Hindi metadata with no internal IDs in public description."""
    clean_title = re.sub(r"\s+", " ", title_hi).strip()
    if len(clean_title) > 85:
        clean_title = cb.smart_trim(clean_title, 85)
    tags = " ".join(hashtags[:5])
    desc = (
        f"{clean_title}\n\n"
        f"{CHANNEL_TAGLINE_HI}\n"
        f"श्रेणी: {category_label_hi}\n"
        f"स्रोत: {source_url}\n\n"
        f"{tags}"
    )
    return {
        "yt_title": f"{clean_title} #Shorts",
        "yt_description": desc,
        "default_audio_language": "hi",
        "category_label_hi": category_label_hi,
        "internal_episode_id": episode_id,
    }


def run_stage1_episode_pipeline(candidate, history_records, shadow_bandit=None, seed=42):
    """
    Execute Stage 1 modular agent flow (Topic -> Evidence -> Strategy -> Hooks -> Script ->
    Boundary Validation -> ScenePlan -> Metadata -> Shadow RL Decision & Pending Reward).
    """
    eid = candidate["episode_id"]
    rank = score_topic_candidate(candidate)
    if not rank["evidence_gate_passed"]:
        raise RuntimeError(f"{eid}: Evidence gate failed")

    orig_ok, orig_reason = check_semantic_originality(candidate, history_records)
    if not orig_ok:
        raise RuntimeError(f"{eid}: Originality gate failed: {orig_reason}")

    raw_en = f"{candidate.get('topic_summary', '')} {candidate.get('evidence_text', '')}".lower()
    if any(re.search(pat, raw_en) for pat in _SAFETY_BLOCK_PATTERNS):
        raise RuntimeError(f"{eid}: Content safety block triggered")

    best_hook, all_hooks = generate_candidate_hooks(candidate["title_hi"], candidate["candidate_hooks"])

    # Validate full script through Stage 0.2.1/1.1 transformation boundaries + title coverage + claim semantics
    full_script = " ".join([best_hook["hi"]] + candidate["body_beats"])
    title_check = hlg.evaluate_hindi_script_quality(
        full_script,
        evidence_text=candidate["evidence_text"],
        required_entities=candidate.get("required_entities", []),
        claim_records=candidate.get("claim_records", []),
        title=candidate["title_hi"],
        allow_llm_eval=False,
    )
    if not title_check["passed"]:
        raise RuntimeError(f"{eid}: Stage 1.1 Hindi/title/editorial gate failed: {title_check['defects']}")
    b_res = hlg.validate_all_transformation_boundaries(
        full_script,
        factual_script=candidate["evidence_text"],
        evidence_text=full_script,
        required_entities=candidate.get("required_entities", []),
        claim_records=candidate.get("claim_records", []),
        simplify=True,
    )
    if not b_res["passed"]:
        raise RuntimeError(f"{eid}: Post-transformation Hindi gate failed: {b_res['boundaries']}")

    beat_reps = []
    for raw_b in ([best_hook["hi"]] + candidate["body_beats"]):
        br = hlg.validate_all_transformation_boundaries(raw_b, factual_script=candidate["evidence_text"], simplify=True)
        r = br["representations"]
        beat_reps.append({
            "factual_script": r["factual_script"],
            "display_hi": r["display_hi"],
            "narration_hi": r["narration_hi"],
            "tts_hi": r["tts_hi"],
            "captions_hi": r["captions_hi"],
            "visual_asset": candidate.get("visual_asset", "editorial_infographic"),
        })

    # Shadow/Simulation Contextual Bandit decision logging (NO live adaptive override)
    cold_meta = bandit.build_cold_start_context_meta(observed_history_count=len(history_records), prior_value=0.5)
    ctx_features = {
        "category": candidate["pillar"],
        "subtopic": candidate["subtopic"],
        "evergreen_or_trending": "evergreen",
        "evidence_reliability": round(rank["breakdown"]["evidence_reliability"] / 20.0, 2),
        "historical_category_avg_reward": cold_meta["cold_start_prior"],
        "cold_start_prior": cold_meta["cold_start_prior"],
        "observed_history_count": cold_meta["observed_history_count"],
        "is_cold_start": cold_meta["is_cold_start"],
        "pub_window_ist": candidate.get("pub_window_ist", "18:00"),
    }
    canon_hook = bandit.canonicalize_hook_type(best_hook["hook_type"])
    eligible_actions = []
    seen_canon = set()
    for h in all_hooks:
        if not h["passed"]:
            continue
        ch = bandit.canonicalize_hook_type(h["hook_type"])
        aid = f"{candidate['pillar']}::{ch}"
        if aid not in seen_canon:
            seen_canon.add(aid)
            eligible_actions.append({"action_id": aid, "hook_type": ch, "gates_passed": True})
    policy = shadow_bandit or bandit.LinUCBContextualBandit(mode="SHADOW_MODE")
    sel = policy.select_action(ctx_features, eligible_actions, seed=seed)

    meta = generate_hindi_metadata(
        eid,
        candidate["title_hi"],
        PILLARS[candidate["pillar"]]["label_hi"],
        candidate["source_url"],
        candidate.get("hashtags", ["#TheFactEngine", "#HindiFacts", "#Shorts"]),
    )
    dec_record = rlds.log_decision({
        "episode_id": eid,
        "policy_version": sel["policy_version"],
        "policy_mode": "SHADOW_MODE",
        "executed_policy": "fixed_quality_ranked_hook",
        "shadow_recommendation": sel["action"]["action_id"],
        "selection_policy": sel["selection_policy"],
        "exploration_status": sel["exploration_status"],
        "action_probability": sel["action_probability"],
        "random_seed": seed,
        "context_features": ctx_features,
        "selected_actions": {
            "topic_id": candidate["subject_key"],
            "hook_type": canon_hook,
            "raw_hook_type": best_hook["hook_type"],
            "story_structure": "hook_situation_mechanism_payoff",
            "target_duration_sec": candidate.get("target_duration_sec", 40),
            "visual_style": candidate.get("theme", "science"),
            "caption_style": "kinetic_hindi",
            "cta_strategy": "topic_question",
            "pub_window_ist": ctx_features["pub_window_ist"],
        },
        "eligible_alternatives": [a["action_id"] for a in eligible_actions],
        "content_hash": rlds.stable_hash(full_script),
        "execution_hash": rlds.stable_hash({"seed": seed, "rank": rank["total_score"]}),
        "model_version": "indicf5_fb652a96+indicconformer_2a77d305",
        "prompt_version": POLICY_VERSION,
    })

    pending_reward = rlds.log_outcome({
        "episode_id": eid,
        "format_type": "shorts",
        "status": "PENDING",
        "reward_completeness": 0.0,
        "computed_reward": None,
        "missing_metrics": list(re_mod.SHORTS_PROVISIONAL_WEIGHTS.keys()),
        "snapshots": {},
    })

    return {
        "episode_id": eid,
        "rank": rank,
        "best_hook": best_hook,
        "all_hooks": all_hooks,
        "beats": beat_reps,
        "metadata": meta,
        "decision_record": dec_record,
        "pending_reward": pending_reward,
        "boundary_validation": b_res["boundaries"],
    }
