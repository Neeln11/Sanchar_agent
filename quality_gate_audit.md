# Line-by-Line Audit of `quality_gate.py` (V2 → V2.1)

## 1. Line-by-Line Findings (`quality_gate.py`, lines 1–107)

| Lines | What V2 Actually Did | Classification | Why It Failed to Catch Real Bugs |
|---|---|---|---|
| **11–58** (`check_video_streams_and_frames`) | Runs `ffmpeg -i` for dimensions/fps/codecs/sample rate, `ebur128` for LUFS/true peak, and OpenCV on 3 frames (`5%`, `50%`, `90%`) for `std < 8.0` and frame delta `< 1.5`. | **Deterministic Technical Validation** (Genuine, but incomplete) | Only sampled 3 frames (missed `0s` / `1s` / `end`), did not check `duration <= 0` or missing audio stream explicitly if `sr == 0`, and did not validate `48000 Hz` or audio/video duration sync delta. |
| **65–68** | Checks `tech["ok"]`, LUFS `[-19, -11]`, peak `<= -0.2`. | **Deterministic Technical Validation** | Valid check, though `-19` to `-11` is too wide for consistent Shorts loudness. |
| **70–72** | `if not sources: critical_failures.append(...)` | **Field Existence Check Only** | Never verified claim-to-source alignment, publication age (`>72h`), or whether `FREE_AI_TOOL` pricing/limits were verified from official docs. |
| **74–76** | Checks `any("..." in p["en"] or len(p["hi"]) < 10)` | **Naive String Check** | Missed incomplete sentences without `"..."` (e.g., `"Astronomers discover a triple-star system that should"`, `"New navigation sat NVS-03 now operational, restores"`). |
| **78–79** | `os.path.getsize(srt_path) < 20` | **File Existence Check Only** | Never parsed `.srt` cues to check cue duration (`> 5.5s`), timestamp overlaps, empty cues, or word count per cue. |
| **82** (`s_factual`) | `25 if sources else 0` | **Hardcoded Default / Existence** | Awarded 25/25 solely because `source_urls` was non-empty. |
| **83** (`s_hook`) | `20 if len(phrases[0]["hi"]) >= 20 else 10` | **Hardcoded Default / Length** | Awarded 20/20 even for generic boilerplate intros (`"दुनिया से बड़ी खबर..."`). |
| **84** (`s_visual`) | `20 if template.startswith("SIG_") else 15` | **Hardcoded Default / Prefix** | Awarded 20/20 without checking text bounding-box overflow, mid-word breaks, or frame visual layout. |
| **85** (`s_audio`) | `15 if (-16.5 <= lufs <= -12.5 and peak <= -0.3) else 10` | **Deterministic Audio Measurement** | Genuine measurement, but didn't check excessive silence or A/V duration mismatch. |
| **86** (`s_captions`) | `10 if srt_exists and all(len(en_segments) >= 1) else 5` | **Existence Check Only** | Awarded 10/10 even when cues lasted `8–19s` or broke mid-clause. |
| **87** (`s_tech`) | `10 if tech["ok"] and sr >= 44100 else 0` | **Deterministic Measurement** | Valid, though missed explicit audio-video sync tolerance check. |

---

## 2. V2.1 Quality Gate Redesign
In V2.1, `quality_gate.py` separates evaluation into **5 explicit pillars**, each reporting `status` (`PASSED` | `FAILED` | `NOT_EVALUATED`), `method`, `measurement`, `evidence`, and `weaknesses`:
1. **Deterministic Technical Validation:** `1080×1920`, `30 fps`, `h264`, `aac`, `48 kHz`, LUFS `[-16.5, -12.5]`, True Peak `<= -0.3 dBFS`, A/V duration sync, `0` black/frozen frames across 6 sampled timestamps (`0s`, `1s`, `25%`, `50%`, `75%`, `end-0.5s`).
2. **Factual Verification:** Requires `claim_verifications` records for every claim (`source_url`, `source_name`, `pub_timestamp`, `verified_at`, `evidence`, `status`), rejects outdated (`>72h`) news, duplicate events, and unverified AI free-plan claims.
3. **Semantic Content & Hook Evaluation:** Rejects incomplete/dangling sentences (`should`, `restores`, `as India Inc`, missing verb/predicate, or truncated words), rejects generic boilerplate intros (`"India News Live Updates"`, `"Major global update"`), and runs optional LLM semantic scoring (marking **`NOT_EVALUATED`** instead of full marks if no LLM key is configured).
4. **Visual Layout Validation:** Measures every scene's text fields against font bounding boxes (`ImageDraw.textlength`) and safe zones (`W=1080, H=1920`), blocking any overflow, clipping, or unsupported quantitative chart without verified numbers.
5. **Audio & Caption Alignment Validation:** Parses the actual exported `.srt` file cue-by-cue to block overlapping timestamps, cues exceeding `5.5s`, cues exceeding `9` words or `2` lines, and A/V sync drift `> 1.0s`.
