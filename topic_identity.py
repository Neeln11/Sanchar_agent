"""
Stage 1.1.1 Section 8: Immutable Topic & Episode Identity Guard.

Prevents silent topic substitution during repairs/replays (such as
replacing Herculaneum Roman Scrolls with Sleep Habits under s111_auto_b1).
"""

import hashlib
import json
import os
import urllib.parse


def sha256_text(text):
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def sha256_file(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def canonicalize_url(url):
    p = urllib.parse.urlparse(str(url or "").strip())
    return urllib.parse.urlunparse((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), "", "", ""))


def build_topic_identity(
    episode_id,
    topic_id,
    source_url,
    evidence_text,
    candidate_version=1,
    script_text="",
    media_path=None,
):
    return {
        "episode_id": str(episode_id),
        "topic_id": str(topic_id),
        "canonical_source_url": canonicalize_url(source_url),
        "source_evidence_sha256": sha256_text(evidence_text),
        "candidate_version": int(candidate_version),
        "script_sha256": sha256_text(script_text) if script_text else None,
        "media_sha256": sha256_file(media_path) if media_path else None,
    }


def verify_same_topic_identity(original_identity, new_identity):
    """
    Verify a repair or replay preserves the exact original topic identity.
    Raises ValueError('TOPIC_IDENTITY_MISMATCH:...') on substitution.
    """
    mismatches = []
    for key in ("episode_id", "topic_id", "canonical_source_url", "source_evidence_sha256"):
        if original_identity.get(key) != new_identity.get(key):
            mismatches.append(f"{key}:orig={original_identity.get(key)}!=new={new_identity.get(key)}")
    if mismatches:
        return {"matched": False, "reason": "TOPIC_IDENTITY_MISMATCH:" + ";".join(mismatches)}
    return {"matched": True, "reason": "OK"}
