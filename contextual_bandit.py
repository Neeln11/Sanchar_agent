"""
Stage 1 Contextual Bandit Learning Engine (SHADOW_MODE / SIMULATION_MODE only):
- FixedBaselinePolicy
- MultiArmedBanditBaseline (UCB1)
- LinUCBContextualBandit (lightweight CPU NumPy ridge regression, persisted, versioned, rollback-capable)
Hard quality gates ALWAYS filter eligible actions before selection.
Live adaptive learning remains DISABLED in Stage 1 until activation requirements pass.
"""

import json
import math
import os
import random
import numpy as np

POLICY_DIR = os.path.join(os.path.dirname(__file__), "state", "stage1_rl", "policies")

CANONICAL_HOOK_TYPES = (
    "curiosity_question",
    "surprising_fact",
    "contrast_lead",
    "mystery_lead",
    "metric_lead",
)

_HOOK_TAXONOMY_MAP = {
    "curiosity_question": "curiosity_question",
    "surprising_fact": "surprising_fact",
    "surprising_comparison": "surprising_fact",
    "nature_hook": "surprising_fact",
    "relatable_hook": "surprising_fact",
    "insight_hook": "surprising_fact",
    "illusion_hook": "surprising_fact",
    "brain_hook": "surprising_fact",
    "observation_lead": "surprising_fact",
    "science_lead": "surprising_fact",
    "psychology_lead": "surprising_fact",
    "perception_lead": "surprising_fact",
    "discovery_lead": "surprising_fact",
    "phenomenon_lead": "surprising_fact",
    "everyday_mystery": "mystery_lead",
    "mystery_lead": "mystery_lead",
    "mystery_hook": "mystery_lead",
    "contrast_lead": "contrast_lead",
    "metric_lead": "metric_lead",
    "surprising_metric": "metric_lead",
}


def canonicalize_hook_type(raw_hook):
    key = str(raw_hook or "").strip().lower()
    return _HOOK_TAXONOMY_MAP.get(key, "curiosity_question")


def build_cold_start_context_meta(observed_history_count=0, prior_value=0.5):
    return {
        "observed_history_count": int(observed_history_count),
        "cold_start_prior": float(prior_value),
        "is_cold_start": int(observed_history_count) == 0,
    }


def featurize_context(ctx, dim=6):
    """Deterministic pre-decision numeric context vector in R^dim."""
    cat_map = {"amazing_facts_science": 1.0, "psychology_mysteries": -1.0}
    sub_hash = (sum(ord(c) for c in str(ctx.get("subtopic", ""))) % 100) / 100.0
    return np.array([
        1.0,
        cat_map.get(ctx.get("category", ""), 0.0),
        1.0 if ctx.get("evergreen_or_trending") == "evergreen" else 0.0,
        float(ctx.get("evidence_reliability", 0.9)),
        float(ctx.get("historical_category_avg_reward", 0.5)),
        sub_hash,
    ], dtype=np.float64)[:dim]


class FixedBaselinePolicy:
    name = "fixed_baseline"
    version = "baseline_v1"

    def select_action(self, ctx, eligible_actions, seed=42):
        if not eligible_actions:
            raise ValueError("No quality-gate-eligible actions available")
        chosen = eligible_actions[0]
        return {
            "action": chosen,
            "action_probability": 1.0,
            "exploration_status": "BASELINE",
            "policy_version": self.version,
            "selection_policy": self.name,
        }

    def update(self, episode_id, action_id, ctx, reward):
        return False


class MultiArmedBanditBaseline:
    name = "mab_ucb1"
    version = "mab_v1"

    def __init__(self, c=0.5):
        self.c = float(c)
        self.counts = {}
        self.values = {}
        self.total = 0
        self.rewarded_episodes = set()

    def select_action(self, ctx, eligible_actions, seed=42):
        if not eligible_actions:
            raise ValueError("No quality-gate-eligible actions available")
        for a in eligible_actions:
            aid = a["action_id"]
            if self.counts.get(aid, 0) == 0:
                return {
                    "action": a,
                    "action_probability": round(1.0 / len(eligible_actions), 4),
                    "exploration_status": "EXPLORE",
                    "policy_version": self.version,
                    "selection_policy": self.name,
                }
        best = max(
            eligible_actions,
            key=lambda a: self.values[a["action_id"]] + self.c * math.sqrt(math.log(max(2, self.total)) / self.counts[a["action_id"]]),
        )
        return {
            "action": best,
            "action_probability": 0.9,
            "exploration_status": "EXPLOIT",
            "policy_version": self.version,
            "selection_policy": self.name,
        }

    def update(self, episode_id, action_id, ctx, reward):
        if reward is None or episode_id in self.rewarded_episodes:
            return False
        self.rewarded_episodes.add(episode_id)
        n = self.counts.get(action_id, 0) + 1
        self.counts[action_id] = n
        self.total += 1
        old = self.values.get(action_id, 0.0)
        self.values[action_id] = old + (float(reward) - old) / n
        return True


class LinUCBContextualBandit:
    name = "linucb_contextual_bandit"

    def __init__(self, alpha=0.35, dim=6, version="linucb_v1.0.0", mode="SHADOW_MODE"):
        self.alpha = float(alpha)
        self.dim = int(dim)
        self.version = version
        self.mode = mode  # SHADOW_MODE or SIMULATION_MODE only in Stage 1
        self.A = {}
        self.b = {}
        self.rewarded_episodes = set()

    def _ensure_arm(self, aid):
        if aid not in self.A:
            self.A[aid] = np.eye(self.dim, dtype=np.float64)
            self.b[aid] = np.zeros(self.dim, dtype=np.float64)

    def select_action(self, ctx, eligible_actions, seed=42):
        # Hard constraint: only actions that passed all mandatory quality gates may enter
        valid_actions = [a for a in eligible_actions if a.get("gates_passed", True)]
        if not valid_actions:
            raise ValueError("HARD_CONSTRAINT: Zero actions passed mandatory quality gates")

        x = featurize_context(ctx, self.dim)
        rng = random.Random(seed)
        scores = []
        for a in valid_actions:
            aid = a["action_id"]
            self._ensure_arm(aid)
            A_inv = np.linalg.inv(self.A[aid])
            theta = A_inv @ self.b[aid]
            mean_est = float(theta @ x)
            ucb = float(self.alpha * math.sqrt(max(0.0, float(x @ A_inv @ x))))
            scores.append((mean_est + ucb, mean_est, ucb, a))

        best_score = max(s[0] for s in scores)
        tied = [s for s in scores if abs(s[0] - best_score) < 1e-9]
        chosen_tuple = rng.choice(tied)
        is_explore = chosen_tuple[2] > abs(chosen_tuple[1]) * 0.5
        # Deterministic LinUCB with uniform tie-breaking: exact selection probability = 1 / len(tied)
        exact_prob = round(1.0 / len(tied), 4)
        return {
            "action": chosen_tuple[3],
            "action_probability": exact_prob,
            "exploration_status": "EXPLORE" if is_explore else "EXPLOIT",
            "policy_version": self.version,
            "selection_policy": self.name,
            "ucb_score": round(chosen_tuple[0], 4),
        }

    def update(self, episode_id, action_id, ctx, reward):
        # Delayed reward update with duplicate-reward prevention and missing-reward protection
        if reward is None or episode_id in self.rewarded_episodes:
            return False
        self.rewarded_episodes.add(episode_id)
        self._ensure_arm(action_id)
        x = featurize_context(ctx, self.dim)
        self.A[action_id] = self.A[action_id] + np.outer(x, x)
        self.b[action_id] = self.b[action_id] + float(reward) * x
        return True

    def save(self, path=None):
        os.makedirs(POLICY_DIR, exist_ok=True)
        out = path or os.path.join(POLICY_DIR, f"{self.version}.json")
        payload = {
            "version": self.version,
            "mode": self.mode,
            "alpha": self.alpha,
            "dim": self.dim,
            "rewarded_episodes": sorted(self.rewarded_episodes),
            "A": {k: v.tolist() for k, v in self.A.items()},
            "b": {k: v.tolist() for k, v in self.b.items()},
        }
        with open(out, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return out

    @classmethod
    def load(cls, path):
        d = json.load(open(path, encoding="utf-8"))
        obj = cls(alpha=d["alpha"], dim=d["dim"], version=d["version"], mode=d.get("mode", "SHADOW_MODE"))
        obj.rewarded_episodes = set(d.get("rewarded_episodes", []))
        obj.A = {k: np.array(v, dtype=np.float64) for k, v in d.get("A", {}).items()}
        obj.b = {k: np.array(v, dtype=np.float64) for k, v in d.get("b", {}).items()}
        return obj


def check_learning_activation_readiness(outcomes, action_counts, baseline_ci_high, bandit_ci_low, owner_approved=False):
    """Section 12: Never auto-activate live learning solely from elapsed days."""
    mature = [o for o in outcomes if o.get("status") == "COMPLETE" and (o.get("snapshot_age_hours") or 0) >= 72]
    min_arm_cov = min(action_counts.values()) if action_counts else 0
    blockers = []
    if len(mature) < 60:
        blockers.append(f"INSUFFICIENT_MATURE_SAMPLES:{len(mature)}<60")
    if min_arm_cov < 10:
        blockers.append(f"INSUFFICIENT_ACTION_COVERAGE:{min_arm_cov}<10")
    if bandit_ci_low <= baseline_ci_high:
        blockers.append("NO_CONFIDENT_LIFT_OVER_BASELINE")
    if not owner_approved:
        blockers.append("OWNER_APPROVAL_REQUIRED")
    return {"ready_for_live_activation": len(blockers) == 0, "blockers": blockers, "mature_samples": len(mature)}
