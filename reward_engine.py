"""
Stage 1 Configurable, Versioned Reward Engine:
- Provisional Shorts weights (30/20/15/15/10/10) kept separate from future Cartoon weights.
- Explicit missing/delayed analytics handling (missing metrics are NEVER treated as zero).
- Retention vs. average watch duration correlation analysis to avoid double-counting.
- Refuses to fabricate rewards for unpublished episodes; synthetic tests marked is_synthetic=True.
"""

import math

REWARD_VERSION_V1 = "1.0.0"
REWARD_VERSION = "1.1.0"

# V1.0.0 retained for traceability (had r=0.9978 redundancy between retention and avg_watch_duration)
SHORTS_PROVISIONAL_WEIGHTS = {
    "audience_retention": 0.30,
    "viewed_vs_swiped": 0.20,
    "engaged_views_rate": 0.15,
    "avg_watch_duration_norm": 0.15,
    "engagement_lcs": 0.10,
    "subscriber_growth": 0.10,
}

# V1.1.0 removes redundant avg_watch_duration_norm for Shorts
SHORTS_WEIGHTS_V1_1 = {
    "audience_retention": 0.35,
    "viewed_vs_swiped": 0.20,
    "engaged_views_rate": 0.15,
    "engagement_lcs": 0.15,
    "subscriber_growth": 0.15,
}

YOUTUBE_ANALYTICS_API_AVAILABILITY = {
    "audience_retention": "AVAILABLE (averageViewPercentage)",
    "avg_watch_duration_sec": "AVAILABLE (averageViewDuration)",
    "engaged_views": "CONDITIONALLY_AVAILABLE (engagedViews with fallback)",
    "likes_comments_shares": "AVAILABLE (likes, comments, shares)",
    "subscribers_gained_lost": "AVAILABLE (subscribersGained, subscribersLost)",
    "viewed_vs_swiped": "UNAVAILABLE (not exposed in standard YouTube Analytics v2 ya_base query)",
}

CARTOON_PROVISIONAL_WEIGHTS = {
    "audience_retention": 0.35,
    "avg_watch_duration_norm": 0.25,
    "engaged_views_rate": 0.15,
    "engagement_lcs": 0.15,
    "subscriber_growth": 0.10,
}

SNAPSHOT_WINDOWS_HOURS = (1, 6, 24, 72, 168)


def pearson_correlation(xs, ys):
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return 0.0
    return round(num / (dx * dy), 4)


def compute_reward(
    metrics,
    format_type="shorts",
    published=False,
    snapshot_age_hours=0,
    is_synthetic=False,
    category_baseline=None,
):
    """
    Compute normalized reward in [0.0, 1.0] ONLY from available metrics.
    Unpublished episodes always return status='PENDING', computed_reward=None.
    """
    if not published and not is_synthetic:
        return {
            "reward_version": REWARD_VERSION,
            "format_type": format_type,
            "status": "PENDING",
            "is_synthetic": False,
            "snapshot_age_hours": snapshot_age_hours,
            "computed_reward": None,
            "reward_completeness": 0.0,
            "available_metrics": [],
            "missing_metrics": list(SHORTS_PROVISIONAL_WEIGHTS.keys()),
        }

    weights = CARTOON_PROVISIONAL_WEIGHTS if format_type == "cartoon" else SHORTS_WEIGHTS_V1_1
    base = category_baseline or {}
    m = metrics or {}

    # Normalize each component into [0, 1] relative to comparable category/duration baselines
    norm_vals = {}
    if m.get("audience_retention") is not None:
        norm_vals["audience_retention"] = min(1.0, max(0.0, float(m["audience_retention"]) / max(1.0, float(base.get("audience_retention", 100.0)))))
    if m.get("viewed_vs_swiped") is not None:
        norm_vals["viewed_vs_swiped"] = min(1.0, max(0.0, float(m["viewed_vs_swiped"]) / max(1.0, float(base.get("viewed_vs_swiped", 100.0)))))
    if m.get("engaged_views") is not None and m.get("views") not in (None, 0):
        norm_vals["engaged_views_rate"] = min(1.0, max(0.0, float(m["engaged_views"]) / float(m["views"])))
    elif m.get("engaged_views_rate") is not None:
        norm_vals["engaged_views_rate"] = min(1.0, max(0.0, float(m["engaged_views_rate"])))
    if m.get("avg_watch_duration_sec") is not None and m.get("target_duration_sec") not in (None, 0):
        norm_vals["avg_watch_duration_norm"] = min(1.0, max(0.0, float(m["avg_watch_duration_sec"]) / float(m["target_duration_sec"])))
    if m.get("views") not in (None, 0) and any(m.get(k) is not None for k in ("likes", "comments", "shares")):
        lcs = sum(float(m.get(k) or 0.0) for k in ("likes", "comments", "shares"))
        norm_vals["engagement_lcs"] = min(1.0, max(0.0, (lcs / float(m["views"])) / float(base.get("engagement_rate", 0.08))))
    if m.get("subscribers_gained") is not None and m.get("views") not in (None, 0):
        sub_net = float(m["subscribers_gained"]) - float(m.get("subscribers_lost") or 0.0)
        norm_vals["subscriber_growth"] = min(1.0, max(0.0, (sub_net / float(m["views"])) / float(base.get("sub_rate", 0.01))))

    available = [k for k in weights if k in norm_vals]
    missing = [k for k in weights if k not in norm_vals]
    avail_weight = sum(weights[k] for k in available)
    completeness = round(avail_weight / sum(weights.values()), 3)

    if avail_weight == 0.0:
        return {
            "reward_version": REWARD_VERSION,
            "format_type": format_type,
            "status": "DELAYED_MISSING_METRICS",
            "is_synthetic": is_synthetic,
            "snapshot_age_hours": snapshot_age_hours,
            "computed_reward": None,
            "reward_completeness": 0.0,
            "available_metrics": available,
            "missing_metrics": missing,
        }

    # Renormalize strictly across observed metrics (missing != zero)
    raw_score = sum(weights[k] * norm_vals[k] for k in available) / avail_weight
    status = "COMPLETE" if not missing else "PARTIAL"
    views_n = int(m.get("views") or 0)
    # Binomial Wald CI is ONLY valid for bounded Bernoulli proportions in [0, 1]
    # (e.g., engaged_views_rate). Do NOT apply it blindly to continuous composite rewards,
    # avg_watch_percentage (>100% possible on looped Shorts), or subscriber counts.
    rate_uncertainty = None
    if views_n > 0 and "engaged_views_rate" in norm_vals:
        p_hat = min(1.0, max(0.0, float(norm_vals["engaged_views_rate"])))
        rate_uncertainty = round(1.96 * math.sqrt(max(0.0, p_hat * (1.0 - p_hat)) / float(views_n)), 4)
    # For composite reward, use conservative sample-size-based uncertainty flag (not binomial CI)
    if views_n <= 0:
        sample_confidence_tier = "NO_VIEWS"
    elif views_n < 100:
        sample_confidence_tier = "LOW_SAMPLE"
    elif views_n < 1000:
        sample_confidence_tier = "MODERATE_SAMPLE"
    else:
        sample_confidence_tier = "ADEQUATE_SAMPLE"
    return {
        "reward_version": REWARD_VERSION,
        "format_type": format_type,
        "status": status,
        "is_synthetic": is_synthetic,
        "snapshot_age_hours": snapshot_age_hours,
        "computed_reward": round(raw_score, 4),
        "reward_completeness": completeness,
        "uncertainty_method": "rate_binomial_only_plus_sample_tier",
        "engaged_rate_binomial_ci_halfwidth": rate_uncertainty,
        "low_sample_uncertainty": rate_uncertainty if rate_uncertainty is not None else (1.0 if views_n == 0 else None),
        "sample_confidence_tier": sample_confidence_tier,
        "available_metrics": available,
        "missing_metrics": missing,
    }
