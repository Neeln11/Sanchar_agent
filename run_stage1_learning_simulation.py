"""
Stage 1 Learning Engine Validation (Section 18 — Clearly Labelled SYNTHETIC SIMULATION).
Synthetic success validates algorithmic correctness only and does NOT prove real YouTube channel growth.
"""

import json
import os
import random
import tempfile

import contextual_bandit as cb_mod
import reward_engine as re_mod

OUT_JSON = os.path.join("reports", "v3_stage1_universal_hindi_shorts", "LEARNING_SIMULATION_BENCHMARK.json")


def true_reward_fn(ctx, action_id, step, rng):
    """Known synthetic ground-truth reward distribution with a preference shift at step 150."""
    cat = ctx["category"]
    shifted = step >= 150
    table = {
        "amazing_facts_science": {
            "curiosity_question": 0.78 if not shifted else 0.55,
            "surprising_metric": 0.62 if not shifted else 0.84,
            "mystery_lead": 0.48,
        },
        "psychology_mysteries": {
            "curiosity_question": 0.54,
            "surprising_metric": 0.50,
            "mystery_lead": 0.81 if not shifted else 0.76,
        },
    }
    base = table[cat][action_id]
    noisy = max(0.0, min(1.0, base + rng.gauss(0.0, 0.04)))
    best_possible = max(table[cat].values())
    return noisy, best_possible


def run_single_seed(seed, steps=300):
    rng = random.Random(seed)
    policies = {
        "fixed_baseline": cb_mod.FixedBaselinePolicy(),
        "mab_ucb1": cb_mod.MultiArmedBanditBaseline(c=0.4),
        "linucb_contextual": cb_mod.LinUCBContextualBandit(alpha=0.35, dim=6, mode="SIMULATION_MODE"),
    }
    stats = {name: {"cum_reward": 0.0, "cum_regret": 0.0, "actions": {}} for name in policies}
    pending_queue = []

    for step in range(steps):
        cat = "amazing_facts_science" if step % 2 == 0 else "psychology_mysteries"
        ctx = {
            "category": cat,
            "subtopic": "space_astronomy" if cat == "amazing_facts_science" else "optical_illusions",
            "evergreen_or_trending": "evergreen",
            "evidence_reliability": 0.95,
            "historical_category_avg_reward": 0.55,
        }
        eligible = [
            {"action_id": "curiosity_question", "gates_passed": True},
            {"action_id": "surprising_metric", "gates_passed": True},
            {"action_id": "mystery_lead", "gates_passed": True},
            # Blocked candidate must NEVER be selected even if reward were 1.0
            {"action_id": "blocked_clickbait", "gates_passed": False},
        ]
        for name, pol in policies.items():
            # Keep blocked candidate out for all policies via hard filter
            filtered = [a for a in eligible if a["gates_passed"]]
            sel = pol.select_action(ctx, filtered, seed=seed + step)
            aid = sel["action"]["action_id"]
            assert aid != "blocked_clickbait"
            rew, oracle = true_reward_fn(ctx, aid, step, rng)
            stats[name]["cum_reward"] += rew
            stats[name]["cum_regret"] += max(0.0, oracle - rew)
            stats[name]["actions"][aid] = stats[name]["actions"].get(aid, 0) + 1
            ep_id = f"sim_{seed}_{step}_{name}"
            # Simulate delayed reward (3-step delay) and 10% missing analytics
            if step % 10 == 9:
                pending_queue.append((name, ep_id, aid, ctx, None))
            else:
                pending_queue.append((name, ep_id, aid, ctx, rew))
            if len(pending_queue) > 9:
                pn, peid, paid, pctx, prew = pending_queue.pop(0)
                policies[pn].update(peid, paid, pctx, prew)

    for pn, peid, paid, pctx, prew in pending_queue:
        policies[pn].update(peid, paid, pctx, prew)

    # Verify duplicate reward prevention & persistence/rollback on LinUCB
    lin = policies["linucb_contextual"]
    dup_accepted = lin.update(f"sim_{seed}_0_linucb_contextual", "curiosity_question", ctx, 0.99)
    assert dup_accepted is False, "Duplicate episode reward must be ignored"

    with tempfile.TemporaryDirectory() as td:
        p1 = lin.save(os.path.join(td, "v1.json"))
        loaded = cb_mod.LinUCBContextualBandit.load(p1)
        assert loaded.version == lin.version and len(loaded.rewarded_episodes) == len(lin.rewarded_episodes)

    for k in stats:
        stats[k]["cum_reward"] = round(stats[k]["cum_reward"], 3)
        stats[k]["cum_regret"] = round(stats[k]["cum_regret"], 3)
    return stats


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    seeds = [42, 101, 202]
    per_seed = {str(s): run_single_seed(s) for s in seeds}

    # Retention vs avg_watch_duration correlation check (Section 9)
    ret = [45.0, 52.0, 61.0, 68.0, 74.0, 82.0]
    dur = [18.0, 21.0, 25.0, 27.0, 30.0, 34.0]
    corr = re_mod.pearson_correlation(ret, dur)

    avg_lin_rew = round(sum(per_seed[str(s)]["linucb_contextual"]["cum_reward"] for s in seeds) / len(seeds), 3)
    avg_base_rew = round(sum(per_seed[str(s)]["fixed_baseline"]["cum_reward"] for s in seeds) / len(seeds), 3)
    avg_lin_reg = round(sum(per_seed[str(s)]["linucb_contextual"]["cum_regret"] for s in seeds) / len(seeds), 3)
    avg_base_reg = round(sum(per_seed[str(s)]["fixed_baseline"]["cum_regret"] for s in seeds) / len(seeds), 3)

    payload = {
        "mode": "SYNTHETIC_SIMULATION_ONLY",
        "disclaimer": "Synthetic benchmark validates learning mechanics only; NOT proof of real YouTube channel growth.",
        "seeds": seeds,
        "steps_per_seed": 300,
        "retention_vs_duration_pearson_r": corr,
        "summary": {
            "avg_fixed_baseline_reward": avg_base_rew,
            "avg_linucb_reward": avg_lin_rew,
            "reward_lift_over_baseline": round(avg_lin_rew - avg_base_rew, 3),
            "avg_fixed_baseline_regret": avg_base_reg,
            "avg_linucb_regret": avg_lin_reg,
        },
        "per_seed": per_seed,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(
        f"SIMULATION_DONE: base_rew={avg_base_rew} linucb_rew={avg_lin_rew} "
        f"(lift=+{payload['summary']['reward_lift_over_baseline']}), "
        f"base_reg={avg_base_reg} linucb_reg={avg_lin_reg}, corr_r={corr}"
    )


if __name__ == "__main__":
    main()
