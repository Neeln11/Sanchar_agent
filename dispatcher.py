"""
V2.3.4.1 Autonomous Periodic Dispatcher (Phase 7).
Reads publication_schedule.json + slot_execution_state.json and dispatches
only due, unreserved slots via GitHub Actions workflow_dispatch (or dry-run preview).
"""

import argparse
import datetime
import json
import os
import urllib.request
from zoneinfo import ZoneInfo

from schedule_manager import check_due_slots, load_schedule

IST_TZ = ZoneInfo("Asia/Kolkata")


def run_dispatcher(repo="Neeln11/Sanchar_agent", branch="main", dry_run=True, live_slots=False, now_ist=None):
    cfg = load_schedule()
    cur_ist = now_ist or datetime.datetime.now(IST_TZ)
    if cur_ist.tzinfo is None:
        cur_ist = cur_ist.replace(tzinfo=IST_TZ)

    if cfg.get("paused"):
        return {"status": "PAUSED", "schedule_version": cfg.get("schedule_version"), "dispatched": []}

    due = check_due_slots(cfg, now_ist=cur_ist)
    dispatched = []
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    for slot in due:
        sid = slot["slot_id"]
        ptime = slot["publish_time_ist"]
        target_date = cur_ist.strftime("%Y-%m-%d")
        entry = {
            "slot_id": sid,
            "publish_time_ist": ptime,
            "target_date": target_date,
            "schedule_version": cfg.get("schedule_version"),
            "dry_run_dispatch": dry_run,
        }
        if not dry_run:
            if not token:
                raise RuntimeError("GITHUB_TOKEN missing for workflow_dispatch")
            payload = json.dumps({
                "ref": branch,
                "inputs": {
                    "dry_run": not live_slots,
                    "strict_eval": True,
                    "execution_mode": "single_slot",
                    "slot_id": sid,
                    "publish_time_ist": ptime,
                    "schedule_version": cfg.get("schedule_version"),
                    "target_date": target_date,
                },
            }).encode()
            req = urllib.request.Request(
                f"https://api.github.com/repos/{repo}/actions/workflows/daily_fact_engine.yml/dispatches",
                data=payload, method="POST",
            )
            req.add_header("Authorization", f"Bearer {token}")
            req.add_header("Accept", "application/vnd.github+json")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=20) as resp:
                entry["http_status"] = resp.status
        dispatched.append(entry)

    return {
        "status": "OK",
        "checked_at_ist": cur_ist.isoformat(),
        "schedule_version": cfg.get("schedule_version"),
        "due_count": len(due),
        "dispatched": dispatched,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Autonomous V2.3.4.1 Periodic Dispatcher")
    parser.add_argument("--repo", default="Neeln11/Sanchar_agent")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--dry-run", action="store_true", help="Inspect due slots without dispatching workflows")
    parser.add_argument("--live-slots", action="store_true", help="When dispatching, run slots with dry_run=false")
    args = parser.parse_args()
    print(json.dumps(run_dispatcher(repo=args.repo, branch=args.branch, dry_run=args.dry_run, live_slots=args.live_slots), indent=2))
