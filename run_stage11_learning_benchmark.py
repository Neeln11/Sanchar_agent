"""
Stage 1.1 Independent Learning Benchmark (Section 7 — SYNTHETIC SIMULATION ONLY):
10 random seeds x 300 decisions per seed comparing FixedBaseline, UCB1, and LinUCB
across stable & non-stationary preferences, delayed/missing/noisy/sparse/unequal-arm conditions,
duplicate reward rejection, and persistence/rollback.
"""

import json
import math
import os
import random
import tempfile

import contextual_bandit as cb_mod

OUT_JSON = os.path.join("reports", "v3_stage11_final_validation", "INDEPENDENT_LEARNING_BENCHMARK.json")


def _mean_std_ci(vals):
    n = len(vals)
    m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / max(1, n - 1))
    ci = 1.96 * sd / math.sqrt(n)
    return round(m, 3), round(sd, 3), [round(m - ci, 3), round(m + ci, 3)]


def true_reward_fn(ctx, action_id, step, rng):
    cat = ctx["category"]
    regime_shifted = step >= 150
    table = {
        "amazing_facts_science": {
            "curiosity_question": 0.78 if not regime_shifted else 0.52,
            "surprising_fact": 0.64 if not regime_shifted else 0.85,
            "contrast_lead": 0.58,
            "mystery_lead": 0.49,
            "metric_lead": 0.61,
        },
        "psychology_mysteries": {
            "curiosity_question": 0.56,
            "surprising_fact": 0.60,
            "contrast_lead": 0.52,
            "mystery_lead": 0.83 if not regime_shifted else 0.68,
            "metric_lead": 0.47 if not regime_shifted else 0.81,
        },
    }
    base = table[cat][action_id]
    noisy = max(0.0, min(1.0, base + rng.gauss(0.0, 0.06)))
    return noisy, table[cat]


def run_seed(seed, steps=300):
    rng = random.Random(seed)
    policies = {
        "fixed_baseline": cb_mod.FixedBaselinePolicy(),
        "mab_ucb1": cb_mod.MultiArmedBanditBaseline(c=0.4),
        "linucb_contextual": cb_mod.LinUCBContextualBandit(alpha=0.35, dim=6, mode="SIMULATION_MODE"),
    }
    stats = {k: {"cum_reward": 0.0, "cum_regret": 0.0, "actions": {}, "policy_failures": 0} for k in policies}
    delayed_buf = []

    for step in range(steps):
        cat = "amazing_facts_science" if step % 2 == 0 else "psychology_mysteries"
        ctx = {
            "category": cat,
            "subtopic": "space_astronomy" if cat == "amazing_facts_science" else "optical_illusions",
            "evergreen_or_trending": "evergreen",
            "evidence_reliability": 0.95,
            "historical_category_avg_reward": 0.5,
        }
        # Unequal eligible action sets (e.g., metric_lead unavailable on qualitative topics)
        arms = list(cb_mod.CANONICAL_HOOK_TYPES)
        if step % 5 == 0:
            arms = arms[:3]
        eligible = [{"action_id": a, "gates_passed": True} for a in arms]

        for name, pol in policies.items():
            sel = pol.select_action(ctx, eligible, seed=seed + step)
            aid = sel["action"]["action_id"]
            rew, rew_map = true_reward_fn(ctx, aid, step, rng)
            oracle = max(rew_map[a] for a in arms)
            stats[name]["cum_reward"] += rew
            stats[name]["cum_regret"] += max(0.0, oracle - rew)
            stats[name]["actions"][aid] = stats[name]["actions"].get(aid, 0) + 1
            ep_id = f"s11_{seed}_{step}_{name}"
            # Simulate 12% missing metrics + 4-step delayed feedback
            obs = None if (step % 8 == 7) else rew
            delayed_buf.append((name, ep_id, aid, ctx, obs))
            if len(delayed_buf) > 12:
                pn, peid, paid, pctx, prew = delayed_buf.pop(0)
                policies[pn].update(peid, paid, pctx, prew)

    for pn, peid, paid, pctx, prew in delayed_buf:
        policies[pn].update(peid, paid, pctx, prew)

    # Repeated reward prevention + persistence/rollback check
    lin = policies["linucb_contextual"]
    if lin.update(f"s11_{seed}_0_linucb_contextual", "curiosity_question", {"category": "amazing_facts_science"}, 0.99):
        stats["linucb_contextual"]["policy_failures"] += 1
    with tempfile.TemporaryDirectory() as td:
        p = lin.save(os.path.join(td, "v1.json"))
        rest = cb_mod.LinUCBContextualBandit.load(p)
        if rest.version != lin.version:
            stats["linucb_contextual"]["policy_failures"] += 1

    for k in stats:
        stats[k]["cum_reward"] = round(stats[k]["cum_reward"], 3)
        stats[k]["cum_regret"] = round(stats[k]["cum_regret"], 3)
    return stats


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    seeds = [11, 22, 33, 42, 55, 77, 88, 101, 202, 303]
    per_seed = {str(s): run_seed(s) for s in seeds}
    summary = {}
    for pol in ("fixed_baseline", "mab_ucb1", "linucb_contextual"):
        rews = [per_seed[str(s)][pol]["cum_reward"] for s in seeds]
        regs = [per_seed[str(s)][pol]["cum_regret"] for s in seeds]
        rm, rsd, rci = _mean_std_ci(rews)
        gm, gsd, gci = _mean_std_ci(regs)
        total_fails = sum(per_seed[str(s)][pol]["policy_failures"] for s in seeds)
        summary[pol] = {
            "reward_mean": rm, "reward_std": rsd, "reward_ci95": rci,
            "regret_mean": gm, "regret_std": gsd, "regret_ci95": gci,
            "policy_failures": total_fails,
        }
    payload = {
        "mode": "SYNTHETIC_SIMULATION_ONLY",
        "disclaimer": "Synthetic multi-seed benchmark validates bandit mechanics only; NOT proof of real YouTube channel growth.",
        "seeds": seeds,
        "steps_per_seed": 300,
        "summary": summary,
        "per_seed": per_seed,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print("BENCHMARK_10_SEEDS:", json.dumps(summary))


if __name__ == "__main__":
    main()
