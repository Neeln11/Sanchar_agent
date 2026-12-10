"""
V2.3.4.1 Publication Performance Scoring, Statistical Peak-Time Discovery Engine,
and Controlled 30-Day Learning Strategy (Phases 6, 7, 8).

Strictly separates Content Quality Score from Publication Performance Score.
Never fabricates missing metrics or treats small samples as verified peak times.
"""

import datetime
import json
import math
import os
import statistics
from zoneinfo import ZoneInfo

IST_TZ = ZoneInfo("Asia/Kolkata")

DEFAULT_WEIGHTS = {
    "engaged_views": 0.35,
    "audience_retention": 0.25,
    "likes": 0.15,
    "comments": 0.10,
    "subscribers_gained": 0.10,
    "shares": 0.05,
}

MIN_VIEWS_FOR_RATE = 10
MIN_SAMPLES_PER_WINDOW = 10


def _winsorized_bounds(values):
    """Compute robust [p05, p95] style bounds so viral outliers don't crush normal videos."""
    if not values:
        return 0.0, 1.0
    s = sorted(values)
    n = len(s)
    if n < 4:
        lo, hi = s[0], s[-1]
        return lo, (hi if hi > lo else lo + 1.0)
    lo_idx = max(0, int(0.05 * (n - 1)))
    hi_idx = min(n - 1, math.ceil(0.95 * (n - 1)))
    lo, hi = s[lo_idx], s[hi_idx]
    if hi <= lo:
        hi = s[-1] if s[-1] > lo else lo + 1.0
    return lo, hi


def _norm_value(val, lo, hi):
    if val is None:
        return None
    clamped = min(max(float(val), lo), hi)
    return (clamped - lo) / (hi - lo) if hi > lo else 0.0


def score_publication_cohort(records, weights=None):
    """
    Score a cohort of videos at equivalent age using outlier-resistant normalization.
    Records with missing metrics are scored using available weights, with explicit
    coverage_pct and confidence reported. Tiny view counts (<10) zero out rate inflation.
    """
    w = weights or DEFAULT_WEIGHTS
    if not records:
        return []

    def _extract_raw(r):
        views = r.get("analytics_views")
        if views is None:
            views = r.get("data_api_views")
        v_num = float(views) if views is not None else 0.0

        eng = r.get("engaged_views")
        ret = r.get("avg_percentage_viewed")
        likes = r.get("likes") if r.get("likes") is not None else r.get("data_api_likes")
        comments = r.get("comments") if r.get("comments") is not None else r.get("data_api_comments")
        subs = r.get("subscribers_gained")
        shares = r.get("shares")

        # Prevent tiny view counts from producing misleadingly high engagement rates
        if v_num < MIN_VIEWS_FOR_RATE:
            like_val = float(likes) * 0.1 if likes is not None else None
            comm_val = float(comments) * 0.1 if comments is not None else None
        else:
            like_val = (0.5 * float(likes) + 0.5 * (float(likes) / v_num * 100.0)) if likes is not None else None
            comm_val = (0.5 * float(comments) + 0.5 * (float(comments) / v_num * 100.0)) if comments is not None else None

        return {
            "engaged_views": float(eng) if eng is not None else None,
            "audience_retention": float(ret) if ret is not None else None,
            "likes": like_val,
            "comments": comm_val,
            "subscribers_gained": float(subs) if subs is not None else None,
            "shares": float(shares) if shares is not None else None,
            "views": v_num,
        }

    raws = [_extract_raw(r) for r in records]
    bounds = {}
    for metric in w:
        vals = [x[metric] for x in raws if x[metric] is not None]
        bounds[metric] = _winsorized_bounds(vals)

    scored = []
    for rec, raw in zip(records, raws):
        total_w = 0.0
        weighted_sum = 0.0
        used_metrics = []
        missing_metrics = []
        for metric, weight in w.items():
            val = raw[metric]
            if val is None:
                missing_metrics.append(metric)
                continue
            lo, hi = bounds[metric]
            weighted_sum += weight * _norm_value(val, lo, hi)
            total_w += weight
            used_metrics.append(metric)

        coverage_pct = round(total_w * 100.0, 1)
        score = round((weighted_sum / total_w) * 100.0, 2) if total_w > 0 else None

        if raw["views"] < MIN_VIEWS_FOR_RATE or coverage_pct < 50.0:
            confidence = "LOW"
        elif coverage_pct >= 85.0 and raw["views"] >= 50:
            confidence = "HIGH"
        else:
            confidence = "MEDIUM"

        scored.append({
            "video_id": rec.get("video_id"),
            "category": rec.get("category"),
            "published_hour_ist": rec.get("published_hour_ist"),
            "published_day_ist": rec.get("published_day_ist"),
            "publication_performance_score": score,
            "score_coverage_pct": coverage_pct,
            "confidence": confidence,
            "used_metrics": used_metrics,
            "missing_metrics": missing_metrics,
            "views": raw["views"],
        })
    return scored


def _robust_center(vals):
    """Trimmed mean / median to resist viral outliers."""
    if not vals:
        return None
    s = sorted(vals)
    if len(s) >= 5:
        s = s[1:-1]
    return round(statistics.mean(s), 2)


def discover_peak_times(
    records,
    manual_heatmap=None,
    min_samples_per_window=MIN_SAMPLES_PER_WINDOW,
    min_lift_points=5.0,
):
    """
    Statistical Peak-Time Discovery Engine.
    Distinguishes:
      1. VERIFIED_AUDIENCE_ACTIVITY (only if manual YouTube Studio heatmap supplied)
      2. OBSERVED_HISTORICAL_PERFORMANCE
      3. EXPERIMENTAL_RECOMMENDATION
      4. INSUFFICIENT_EVIDENCE
    Checks category confounding and weekday/weekend splits.
    """
    scored = score_publication_cohort(records)
    by_hour = {}
    by_day_type_hour = {"weekday": {}, "weekend": {}}
    cats_per_hour = {}

    for row in scored:
        hr = row.get("published_hour_ist")
        sc = row.get("publication_performance_score")
        if hr is None or sc is None:
            continue
        by_hour.setdefault(hr, []).append(sc)
        cats_per_hour.setdefault(hr, set()).add(row.get("category") or "UNKNOWN")
        day_name = row.get("published_day_ist") or ""
        dt_key = "weekend" if day_name in ("Saturday", "Sunday") else "weekday"
        by_day_type_hour[dt_key].setdefault(hr, []).append(sc)

    window_stats = []
    for hr, vals in sorted(by_hour.items()):
        n = len(vals)
        robust = _robust_center(vals)
        stdev = round(statistics.stdev(vals), 2) if n >= 2 else None
        se = round(stdev / math.sqrt(n), 2) if (stdev is not None and n > 0) else None
        cats = sorted(cats_per_hour.get(hr, set()))
        confounded = len(cats) <= 1 and n >= 3
        window_stats.append({
            "hour_ist": hr,
            "sample_count": n,
            "robust_score": robust,
            "median_score": round(statistics.median(vals), 2),
            "stdev": stdev,
            "std_error": se,
            "categories_observed": cats,
            "category_confounded": confounded,
            "meets_min_samples": n >= min_samples_per_window,
        })

    mature_windows = [w for w in window_stats if w["meets_min_samples"] and not w["category_confounded"]]
    heatmap_available = bool(manual_heatmap and manual_heatmap.get("available"))

    if not window_stats:
        evidence_class = "INSUFFICIENT_EVIDENCE"
        recommended_hours = []
        recommendation_reason = "No scored observations available."
    elif len(mature_windows) < 2:
        evidence_class = "VERIFIED_AUDIENCE_ACTIVITY" if heatmap_available else "INSUFFICIENT_EVIDENCE"
        recommended_hours = []
        recommendation_reason = (
            f"Need >= {min_samples_per_window} non-confounded observations in >= 2 candidate windows; "
            f"found {len(mature_windows)} mature windows."
        )
    else:
        ranked = sorted(mature_windows, key=lambda x: x["robust_score"], reverse=True)
        best, second_or_worst = ranked[0], ranked[-1]
        lift = best["robust_score"] - second_or_worst["robust_score"]
        uncertainty = (best["std_error"] or 0.0) + (second_or_worst["std_error"] or 0.0)
        if lift >= min_lift_points and lift > 1.5 * uncertainty:
            evidence_class = "OBSERVED_HISTORICAL_PERFORMANCE"
            recommended_hours = [w["hour_ist"] for w in ranked[:4]]
            recommendation_reason = (
                f"Hour {best['hour_ist']:02d}:00 IST outperformed by +{lift:.1f} pts "
                f"(combined SE={uncertainty:.1f}, n={best['sample_count']})."
            )
        else:
            evidence_class = "EXPERIMENTAL_RECOMMENDATION"
            recommended_hours = [w["hour_ist"] for w in ranked[:4]]
            recommendation_reason = (
                f"Lift +{lift:.1f} pts is within statistical noise (SE={uncertainty:.1f}) or below {min_lift_points} pts; "
                "retain controlled exploration."
            )

    weekday_best = sorted(
        [(hr, _robust_center(vs), len(vs)) for hr, vs in by_day_type_hour["weekday"].items() if len(vs) >= 3],
        key=lambda x: x[1], reverse=True,
    )
    weekend_best = sorted(
        [(hr, _robust_center(vs), len(vs)) for hr, vs in by_day_type_hour["weekend"].items() if len(vs) >= 3],
        key=lambda x: x[1], reverse=True,
    )

    return {
        "evidence_classification": evidence_class,
        "manual_heatmap_used": heatmap_available,
        "total_scored_videos": len(scored),
        "window_stats": window_stats,
        "weekday_top_hours": weekday_best,
        "weekend_top_hours": weekend_best,
        "recommended_hours_ist": recommended_hours,
        "reason": recommendation_reason,
        "safe_to_adapt_schedule": evidence_class == "OBSERVED_HISTORICAL_PERFORMANCE",
    }


def get_experiment_phase(experiment_start_date_ist, current_date_ist=None):
    """Determine 30-day learning phase (Days 1-7, 8-14, 15-30, 31+)."""
    start_d = datetime.date.fromisoformat(str(experiment_start_date_ist))
    cur_d = datetime.date.fromisoformat(str(current_date_ist)) if current_date_ist else datetime.datetime.now(IST_TZ).date()
    day_num = max(1, (cur_d - start_d).days + 1)
    if day_num <= 7:
        return {"day": day_num, "phase": "DAYS_1_7_BASELINE", "rotate_categories": False}
    if day_num <= 14:
        return {"day": day_num, "phase": "DAYS_8_14_CONTROLLED_EXPLORATION", "rotate_categories": True}
    if day_num <= 30:
        return {"day": day_num, "phase": "DAYS_15_30_EVALUATION", "rotate_categories": False}
    return {"day": day_num, "phase": "DAY_31_PLUS_ADAPTIVE", "rotate_categories": False}
