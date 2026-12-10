"""
V2.3.4.1 Schedule Manager & Shared Slot Execution State.
Handles configuration-driven multi-slot schedules in Asia/Kolkata (stored internally as UTC),
minimum spacing enforcement, missed-deadline grace periods, atomic slot reservations,
stale execution recovery, and dynamic schedule updates with rollback.
"""

import copy
import datetime
import json
import os
import re
import tempfile
import uuid
from zoneinfo import ZoneInfo

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEDULE_PATH = os.path.join(BASE_DIR, "publication_schedule.json")
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
SLOT_STATE_PATH = os.path.join(META_DIR, "slot_execution_state.json")

IST_TZ = ZoneInfo("Asia/Kolkata")
UTC_TZ = datetime.timezone.utc
VALID_SLOT_IDS = ("INTL_TOP5", "INDIA_TOP5_1", "INDIA_TOP5_2", "FREE_AI_TOOL")
STALE_EXECUTION_MINUTES = 45


class ScheduleValidationError(ValueError):
    pass


def atomic_write_json(path, data):
    """Write JSON atomically via temp file + os.replace to prevent partial writes."""
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise


def load_json_safe(path, default=None):
    if not os.path.exists(path):
        return copy.deepcopy(default) if default is not None else {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return copy.deepcopy(default) if default is not None else {}


def _parse_hhmm(val):
    if not isinstance(val, str) or not re.match(r"^\d{2}:\d{2}$", val.strip()):
        raise ScheduleValidationError(f"Invalid HH:MM time format: {val!r}")
    hh, mm = [int(x) for x in val.strip().split(":")]
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise ScheduleValidationError(f"Out-of-range HH:MM time: {val!r}")
    return hh, mm


def _minutes_of_day(hhmm):
    hh, mm = _parse_hhmm(hhmm)
    return hh * 60 + mm


def validate_schedule(cfg):
    """Validate schedule structure, HH:MM times, slot IDs, and minimum publication spacing."""
    if not isinstance(cfg, dict):
        raise ScheduleValidationError("Schedule config must be a JSON object")
    if cfg.get("timezone") != "Asia/Kolkata":
        raise ScheduleValidationError(f"Canonical timezone must be Asia/Kolkata, got {cfg.get('timezone')!r}")
    min_spacing = int(cfg.get("min_spacing_minutes", 0))
    if min_spacing < 30:
        raise ScheduleValidationError(f"min_spacing_minutes too small: {min_spacing}")
    grace = int(cfg.get("grace_period_minutes", 0))
    if grace < 0 or grace > 120:
        raise ScheduleValidationError(f"grace_period_minutes out of range [0,120]: {grace}")
    slots = cfg.get("slots")
    if not isinstance(slots, list) or not slots:
        raise ScheduleValidationError("Schedule must define non-empty slots list")

    seen_ids = set()
    pub_mins = []
    for s in slots:
        sid = s.get("slot_id")
        if sid not in VALID_SLOT_IDS:
            raise ScheduleValidationError(f"Invalid slot_id: {sid!r}")
        if sid in seen_ids:
            raise ScheduleValidationError(f"Duplicate slot_id in schedule: {sid!r}")
        seen_ids.add(sid)
        trig_m = _minutes_of_day(s.get("trigger_time_ist"))
        pub_m = _minutes_of_day(s.get("publish_time_ist"))
        if pub_m <= trig_m:
            raise ScheduleValidationError(f"Slot {sid}: publish_time_ist must be after trigger_time_ist")
        if s.get("enabled", True):
            pub_mins.append((pub_m, sid))

    pub_mins.sort()
    for i in range(1, len(pub_mins)):
        gap = pub_mins[i][0] - pub_mins[i - 1][0]
        if gap < min_spacing:
            raise ScheduleValidationError(
                f"Spacing violation between {pub_mins[i-1][1]} and {pub_mins[i][1]}: {gap}m < {min_spacing}m"
            )
    return True


def load_schedule(path=DEFAULT_SCHEDULE_PATH, expected_version=None):
    cfg = load_json_safe(path)
    validate_schedule(cfg)
    if expected_version and cfg.get("schedule_version") != expected_version:
        raise ScheduleValidationError(
            f"Requested schedule_version={expected_version} does not match active {cfg.get('schedule_version')}"
        )
    return cfg


def get_effective_slots_for_date(cfg, target_date_ist):
    """Apply weekday/weekend overrides cleanly while preserving minimum spacing."""
    if isinstance(target_date_ist, datetime.datetime):
        d_ist = target_date_ist.date()
    elif isinstance(target_date_ist, str):
        d_ist = datetime.date.fromisoformat(target_date_ist)
    else:
        d_ist = target_date_ist

    is_weekend = d_ist.weekday() >= 5
    overrides = cfg.get("weekend_overrides" if is_weekend else "weekday_overrides") or {}
    out = []
    for s in cfg["slots"]:
        sc = copy.deepcopy(s)
        if sc["slot_id"] in overrides and isinstance(overrides[sc["slot_id"]], dict):
            sc.update(overrides[sc["slot_id"]])
        out.append(sc)
    test_cfg = copy.deepcopy(cfg)
    test_cfg["slots"] = out
    validate_schedule(test_cfg)
    return out


def ist_hhmm_to_utc_iso(target_date_ist, hhmm):
    """Convert Asia/Kolkata date + HH:MM to canonical UTC ISO-8601 Z string (handles day/month boundaries)."""
    if isinstance(target_date_ist, str):
        d_ist = datetime.date.fromisoformat(target_date_ist)
    elif isinstance(target_date_ist, datetime.datetime):
        d_ist = target_date_ist.date()
    else:
        d_ist = target_date_ist
    hh, mm = _parse_hhmm(hhmm)
    dt_ist = datetime.datetime(d_ist.year, d_ist.month, d_ist.day, hh, mm, 0, tzinfo=IST_TZ)
    dt_utc = dt_ist.astimezone(UTC_TZ)
    return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), dt_ist.isoformat()


def resolve_slot_publish_policy(slot_id, cfg=None, publish_time_ist_override=None, now_ist=None, target_date_ist=None):
    """
    Resolve publication mode for a slot with strict spacing and grace-period safety:
      - scheduled: before target_ist - 2 min -> publishAt UTC
      - late_immediate: past target_ist - 2 min, within grace_period_minutes, and >= min_spacing from next slot
      - SKIPPED_MISSED_WINDOW: past grace_period_minutes or would crowd next slot
    """
    cfg = cfg or load_schedule()
    cur_ist = now_ist or datetime.datetime.now(IST_TZ)
    if cur_ist.tzinfo is None:
        cur_ist = cur_ist.replace(tzinfo=IST_TZ)
    else:
        cur_ist = cur_ist.astimezone(IST_TZ)

    d_ist = datetime.date.fromisoformat(target_date_ist) if isinstance(target_date_ist, str) else (target_date_ist or cur_ist.date())
    eff_slots = get_effective_slots_for_date(cfg, d_ist)
    slot_map = {s["slot_id"]: s for s in eff_slots}
    if slot_id not in slot_map:
        raise ScheduleValidationError(f"Unknown slot_id: {slot_id!r}")

    slot = slot_map[slot_id]
    pub_hhmm = publish_time_ist_override or slot["publish_time_ist"]
    pub_utc_iso, target_ist_iso = ist_hhmm_to_utc_iso(d_ist, pub_hhmm)
    target_ist = datetime.datetime.fromisoformat(target_ist_iso)

    grace_min = int(cfg.get("grace_period_minutes", 20))
    min_spacing = int(cfg.get("min_spacing_minutes", 180))

    if cur_ist < target_ist - datetime.timedelta(minutes=2):
        return {
            "slot_id": slot_id,
            "mode": "scheduled",
            "publish_at_utc": pub_utc_iso,
            "target_ist": target_ist_iso,
            "late_delay_sec": 0.0,
            "skip_reason": None,
        }

    delay_sec = round(max(0.0, (cur_ist - target_ist).total_seconds()), 1)
    if delay_sec > grace_min * 60:
        return {
            "slot_id": slot_id,
            "mode": "SKIPPED_MISSED_WINDOW",
            "publish_at_utc": None,
            "target_ist": target_ist_iso,
            "late_delay_sec": delay_sec,
            "skip_reason": f"Missed publication window by {delay_sec/60.0:.1f}m > grace {grace_min}m",
        }

    # Check minimum spacing against subsequent enabled slots on the same day
    for other in eff_slots:
        if not other.get("enabled", True) or other["slot_id"] == slot_id:
            continue
        _, other_ist_iso = ist_hhmm_to_utc_iso(d_ist, other["publish_time_ist"])
        other_ist = datetime.datetime.fromisoformat(other_ist_iso)
        if other_ist > target_ist:
            gap_min = (other_ist - cur_ist).total_seconds() / 60.0
            if gap_min < min_spacing:
                return {
                    "slot_id": slot_id,
                    "mode": "SKIPPED_MISSED_WINDOW",
                    "publish_at_utc": None,
                    "target_ist": target_ist_iso,
                    "late_delay_sec": delay_sec,
                    "skip_reason": f"Immediate publish would leave only {gap_min:.1f}m before {other['slot_id']} (< {min_spacing}m)",
                }

    return {
        "slot_id": slot_id,
        "mode": "late_immediate",
        "publish_at_utc": None,
        "target_ist": target_ist_iso,
        "late_delay_sec": delay_sec,
        "skip_reason": None,
    }


def apply_schedule_update(new_slots_or_overrides, reason, path=DEFAULT_SCHEDULE_PATH):
    """Validate and apply a new schedule version while storing prior version in rollback_history."""
    cfg = load_schedule(path)
    snapshot = copy.deepcopy(cfg)
    snapshot.pop("rollback_history", None)

    updated = copy.deepcopy(cfg)
    if "slots" in new_slots_or_overrides:
        updated["slots"] = new_slots_or_overrides["slots"]
    if "weekday_overrides" in new_slots_or_overrides:
        updated["weekday_overrides"] = new_slots_or_overrides["weekday_overrides"]
    if "weekend_overrides" in new_slots_or_overrides:
        updated["weekend_overrides"] = new_slots_or_overrides["weekend_overrides"]
    updated["schedule_version"] = new_slots_or_overrides.get(
        "schedule_version",
        f"v2.3.4.1-auto-{datetime.datetime.now(UTC_TZ).strftime('%Y%m%d%H%M')}",
    )
    validate_schedule(updated)
    updated.setdefault("rollback_history", []).append({
        "archived_at_utc": datetime.datetime.now(UTC_TZ).isoformat(),
        "reason": reason,
        "previous_config": snapshot,
    })
    updated["rollback_history"] = updated["rollback_history"][-10:]
    atomic_write_json(path, updated)
    return updated


def rollback_schedule(path=DEFAULT_SCHEDULE_PATH):
    """Restore the most recent prior schedule configuration from rollback_history."""
    cfg = load_schedule(path)
    hist = cfg.get("rollback_history") or []
    if not hist:
        raise ScheduleValidationError("No previous schedule version in rollback_history")
    prev = copy.deepcopy(hist[-1]["previous_config"])
    prev["rollback_history"] = hist[:-1]
    validate_schedule(prev)
    atomic_write_json(path, prev)
    return prev


def acquire_slot_reservation(date_compact, slot_id, execution_id=None, state_path=SLOT_STATE_PATH, dry_run=False, now_utc=None):
    """
    Idempotent slot reservation with stale-execution recovery.
    Dry-runs inspect state without mutating disk.
    """
    cur_utc = now_utc or datetime.datetime.now(UTC_TZ)
    exec_id = execution_id or f"{date_compact}_{slot_id}_{uuid.uuid4().hex[:8]}"
    state = load_json_safe(state_path, {"executions": {}})
    execs = state.setdefault("executions", {})
    key = f"{date_compact}_{slot_id}"
    existing = execs.get(key)

    if existing:
        st = existing.get("status")
        if st in ("UPLOADED", "SKIPPED_MISSED_WINDOW"):
            return False, f"Already finalized with status={st}", existing.get("execution_id")
        if st == "RUNNING":
            started_str = existing.get("started_at_utc")
            is_stale = False
            if started_str:
                try:
                    started_dt = datetime.datetime.fromisoformat(started_str)
                    if (cur_utc - started_dt).total_seconds() > STALE_EXECUTION_MINUTES * 60:
                        is_stale = True
                except Exception:
                    is_stale = True
            if not is_stale:
                return False, f"Concurrent execution active ({existing.get('execution_id')})", existing.get("execution_id")

    if dry_run:
        return True, "DRY_RUN_READ_ONLY", exec_id

    execs[key] = {
        "execution_id": exec_id,
        "date_compact": date_compact,
        "slot_id": slot_id,
        "status": "RUNNING",
        "started_at_utc": cur_utc.isoformat(),
        "updated_at_utc": cur_utc.isoformat(),
    }
    atomic_write_json(state_path, state)
    return True, "RESERVED", exec_id


def update_slot_reservation(date_compact, slot_id, execution_id, status, detail=None, state_path=SLOT_STATE_PATH, dry_run=False):
    if dry_run:
        return
    state = load_json_safe(state_path, {"executions": {}})
    execs = state.setdefault("executions", {})
    key = f"{date_compact}_{slot_id}"
    rec = execs.get(key, {"date_compact": date_compact, "slot_id": slot_id})
    rec["execution_id"] = execution_id
    rec["status"] = status
    rec["updated_at_utc"] = datetime.datetime.now(UTC_TZ).isoformat()
    if detail is not None:
        rec["detail"] = detail
    execs[key] = rec
    atomic_write_json(state_path, state)


def check_due_slots(cfg=None, now_ist=None, state_path=SLOT_STATE_PATH):
    """Periodic dispatcher helper: returns slots currently inside [trigger_ist, publish_ist + grace]."""
    cfg = cfg or load_schedule()
    if cfg.get("paused"):
        return []
    cur_ist = now_ist or datetime.datetime.now(IST_TZ)
    if cur_ist.tzinfo is None:
        cur_ist = cur_ist.replace(tzinfo=IST_TZ)
    else:
        cur_ist = cur_ist.astimezone(IST_TZ)

    date_compact = cur_ist.strftime("%Y%m%d")
    state = load_json_safe(state_path, {"executions": {}})
    execs = state.get("executions", {})
    grace_min = int(cfg.get("grace_period_minutes", 20))
    due = []

    for s in get_effective_slots_for_date(cfg, cur_ist.date()):
        if not s.get("enabled", True):
            continue
        sid = s["slot_id"]
        key = f"{date_compact}_{sid}"
        if execs.get(key, {}).get("status") in ("UPLOADED", "RUNNING", "SKIPPED_MISSED_WINDOW"):
            continue
        _, trig_iso = ist_hhmm_to_utc_iso(cur_ist.date(), s["trigger_time_ist"])
        _, pub_iso = ist_hhmm_to_utc_iso(cur_ist.date(), s["publish_time_ist"])
        trig_dt = datetime.datetime.fromisoformat(trig_iso)
        pub_dt = datetime.datetime.fromisoformat(pub_iso)
        if trig_dt <= cur_ist <= pub_dt + datetime.timedelta(minutes=grace_min):
            due.append(s)
    return due
