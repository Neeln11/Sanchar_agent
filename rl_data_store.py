"""
Stage 1 Reinforcement-Learning-Ready Data Architecture:
Versioned, leak-free DecisionRecord and OutcomeRecord persistence.
"""

import datetime
import hashlib
import json
import os

STATE_DIR = os.path.join(os.path.dirname(__file__), "state", "stage1_rl")
DECISIONS_PATH = os.path.join(STATE_DIR, "rl_decisions.jsonl")
OUTCOMES_PATH = os.path.join(STATE_DIR, "rl_outcomes.jsonl")

REQUIRED_PRE_DECISION_KEYS = (
    "category",
    "evergreen_or_trending",
    "evidence_reliability",
    "pub_window_ist",
)

FORBIDDEN_FUTURE_KEYS = (
    "views", "engaged_views", "likes", "comments", "shares",
    "retention", "avg_watch_duration", "subscribers_gained", "computed_reward",
)


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def stable_hash(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def validate_decision_record(rec):
    issues = []
    for k in (
        "episode_id", "policy_version", "policy_mode", "selection_policy",
        "exploration_status", "action_probability", "decision_timestamp_utc",
        "context_features", "selected_actions", "eligible_alternatives",
        "content_hash", "execution_hash", "model_version", "prompt_version",
    ):
        if k not in rec or rec[k] in (None, ""):
            issues.append(f"MISSING_FIELD:{k}")
    ctx = rec.get("context_features") or {}
    for rk in REQUIRED_PRE_DECISION_KEYS:
        if rk not in ctx:
            issues.append(f"MISSING_CONTEXT:{rk}")
    for fk in FORBIDDEN_FUTURE_KEYS:
        if fk in ctx:
            issues.append(f"FUTURE_DATA_LEAKAGE:{fk}")
    prob = rec.get("action_probability")
    if not isinstance(prob, (int, float)) or not (0.0 < float(prob) <= 1.0):
        issues.append(f"INVALID_PROBABILITY:{prob}")
    return len(issues) == 0, issues


def log_decision(rec, path=DECISIONS_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rec.setdefault("decision_timestamp_utc", _utc_now())
    ok, issues = validate_decision_record(rec)
    if not ok:
        raise ValueError(f"Invalid DecisionRecord: {issues}")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def log_outcome(rec, path=OUTCOMES_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for k in ("episode_id", "format_type", "status", "reward_completeness"):
        if k not in rec:
            raise ValueError(f"Missing OutcomeRecord field: {k}")
    if rec.get("status") == "PENDING" and rec.get("computed_reward") is not None:
        raise ValueError("Unpublished/PENDING episode cannot have a non-null real reward")
    rec.setdefault("updated_at_utc", _utc_now())
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows
