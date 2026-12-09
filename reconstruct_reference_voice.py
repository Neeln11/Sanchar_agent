"""
Fail-closed reconstruction of the authorized Hindi reference WAV from chunked GitHub Secrets.

Never prints secret values or Base64 strings. Writes output with restrictive permissions (0600).
"""

import argparse
import base64
import binascii
import hashlib
import os
import sys
import wave

EXPECTED_SHA256 = "e1bf7a4e58fc86b3fe2ef6150c049543aa48bcaee9f31a3ac71f94dec4f003be"
EXPECTED_CHUNKS = 6


def reconstruct_from_env(out_path, expected_sha256=EXPECTED_SHA256, chunk_count=EXPECTED_CHUNKS, env=None):
    environ = os.environ if env is None else env

    if environ.get("TFE_REFERENCE_VOICE_LICENSED", "").strip() != "1":
        raise PermissionError("TFE_REFERENCE_VOICE_LICENSED must be '1' for commercial synthesis.")

    ref_text = environ.get("TFE_REFERENCE_VOICE_TEXT", "").strip()
    if not ref_text:
        raise ValueError("TFE_REFERENCE_VOICE_TEXT is missing or empty.")

    parts = []
    for idx in range(1, chunk_count + 1):
        key = f"TFE_REFERENCE_VOICE_B64_{idx:02d}"
        val = environ.get(key, "").strip()
        if not val:
            raise ValueError(f"Missing or empty required chunk secret: {key}")
        parts.append(val)

    joined_b64 = "".join(parts)
    try:
        raw_bytes = base64.b64decode(joined_b64.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError) as exc:
        raise ValueError(f"Invalid Base64 in reconstructed reference voice chunks: {exc}") from exc

    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest().lower()
    if actual_sha256 != expected_sha256.lower():
        raise ValueError(f"Reconstructed WAV SHA-256 mismatch (expected {expected_sha256}, got {actual_sha256}).")

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    if os.path.exists(out_path):
        os.remove(out_path)

    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, raw_bytes)
    finally:
        os.close(fd)
    try:
        os.chmod(out_path, 0o600)
    except OSError:
        pass

    try:
        with wave.open(out_path, "rb") as wf:
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            nf = wf.getnframes()
        if nch != 1 or sw != 2 or sr != 24000 or nf <= 0:
            raise ValueError(f"Unexpected WAV parameters: channels={nch}, sampwidth={sw}, rate={sr}, frames={nf}")
    except Exception:
        if os.path.exists(out_path):
            os.remove(out_path)
        raise

    return {
        "out_path": out_path,
        "bytes": len(raw_bytes),
        "sha256": actual_sha256,
        "chunks": chunk_count,
        "sample_rate": sr,
        "channels": nch,
        "duration_sec": round(nf / float(sr), 3),
    }


def main():
    parser = argparse.ArgumentParser(description="Reconstruct authorized reference WAV from chunked secrets.")
    parser.add_argument("--out", required=True, help="Output WAV path outside the repository (e.g. /tmp/tfe_ref_voice.wav)")
    args = parser.parse_args()
    info = reconstruct_from_env(args.out)
    print(f"Reference voice reconstructed cleanly: bytes={info['bytes']} sha256={info['sha256']} dur={info['duration_sec']}s")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL_CLOSED_REF_VOICE: {exc}", file=sys.stderr)
        raise SystemExit(1)
