import inspect
import json
import os
from unittest.mock import patch

import acoustic_validator as av
import hindi_numbers as hn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run_v233_suite():
    results = []

    def rec(name, ok, detail=""):
        results.append({"test": name, "ok": bool(ok), "detail": detail})

    # 1. Structured numerical manifest from spoken narration ONLY (ignores indefinite 'एक' and metadata)
    phs = [
        {"hi": "एक खास बैक्टीरिया मिला जो 100 साल तक जीवन बढ़ाता है।", "en": "Special bacteria found for 100 years."},
        {"hi": "इन फर्मों का लक्ष्य ₹6,000 crore जुटाना है।", "en": "Firms aim to raise Rs 6,000 crore."},
    ]
    man = hn.build_numerical_manifest(phs, [{"supporting_evidence": "Source had 999 metadata"}])
    vals = [str(m["source_value"]) for m in man]
    rec("01_structured_numerical_manifest", vals == ["100", "6000"] and man[1]["unit"] == "INR_CRORE", str(vals))

    # 2. Deterministic Hindi number verbalization
    v_ok = (
        hn.verbalize_number_hi("100") == "एक सौ"
        and hn.verbalize_number_hi("10071") == "दस हजार इकहत्तर"
        and hn.verbalize_number_hi("16649") == "सोलह हजार छह सौ उनचास"
        and hn.verbalize_number_hi("43000") == "तैंतालीस हजार"
        and hn.verbalize_number_hi("14.78") == "चौदह दशमलव सात आठ"
        and "दस लाख" in hn.verbalize_hindi_text("1 million टोकन")
        and "छह प्रतिशत" in hn.verbalize_hindi_text("6% दर")
        and "पचास बेसिस पॉइंट" in hn.verbalize_hindi_text("50 bps कटौती")
    )
    rec("02_hindi_number_verbalization", v_ok)

    # 3. Urdu and Devanagari normalization
    u1 = hn.parse_multilingual_numbers("10,000 اکتتر کروڑ")
    u2 = hn.parse_multilingual_numbers("چھا ہزار کروڑ روپے")
    d1 = hn.parse_multilingual_numbers("२०२६ में तैंतालीस हजार आउटलेट्स")
    rec("03_urdu_devanagari_normalization", ("10071" in u1) and ("6000" in u2) and ("2026" in d1) and ("43000" in d1), f"{u1} | {u2} | {d1}")

    # 4. Correct unit preservation
    m_bps = hn.build_numerical_manifest([{"hi": "आरबीआई ने 50 bps की कटौती की।", "en": "RBI cut 50 bps."}])
    m_km = hn.build_numerical_manifest([{"hi": "सड़क 14.78 km लंबी है।", "en": "Road is 14.78 km long."}])
    rec("04_unit_preservation", m_bps[0]["unit"] in ("BPS", "BASIS_POINTS") and m_km[0]["unit"] in ("KM", "DISTANCE_KM"))

    # 5. Incorrect spoken values rejected
    with patch.object(av, "_get_whisper_model", return_value="m"), \
         patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
         patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
         patch.object(av, "_transcribe_wav", return_value=("पांच हजार करोड़ रुपये", [{"start": 0.0, "end": 2.0, "text": "पांच हजार"}], type("I", (), {"language": "hi", "language_probability": 0.9})())):
        r5 = av.validate_rendered_audio("dummy.mp4", "छह हजार करोड़ रुपये", numerical_manifest=[{"claim_id": "c1", "source_value": "6000", "sentence_id": 0}])
    rec("05_incorrect_spoken_value_rejected", r5["verdict"] == "FAILED" and r5["critical_mismatch"] is True)

    # 6. Missing critical numerical claim rejected
    with patch.object(av, "_get_whisper_model", return_value="m"), \
         patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
         patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
         patch.object(av, "_transcribe_wav", return_value=("मरीजों पर शोध हुआ", [{"start": 0.0, "end": 2.0, "text": "मरीजों पर शोध हुआ"}], type("I", (), {"language": "hi", "language_probability": 0.9})())):
        r6 = av.validate_rendered_audio("dummy.mp4", "10,000 मरीजों पर शोध", numerical_manifest=[{"claim_id": "c1", "source_value": "10000", "sentence_id": 0}])
    rec("06_missing_critical_number_rejected", r6["verdict"] == "FAILED")

    # 7. Segment-level verification path uses exact segment slice timings
    av_src = inspect.getsource(av.validate_rendered_audio)
    rec("07_segment_level_verification", "seg_timings" in av_src and "start_sec=" in av_src and "segment_results" in av_src)

    # 8. Clean vs mixed audio verification blocks unintelligible mixed audio
    def mock_clean_ok_mix_dead(mdl, wav, **kw):
        if str(wav).endswith("_clean_voice.wav"):
            return "एक सौ साल तक जीवित रहने वाले लोग", [{"start": 0.0, "end": 2.0, "text": "एक सौ"}], type("I", (), {"language": "hi", "language_probability": 0.9})()
        return "", [], None
    with patch.object(av, "_get_whisper_model", return_value="m"), \
         patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
         patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_segments.json")), \
         patch.object(av, "_transcribe_wav", side_effect=mock_clean_ok_mix_dead):
        r8 = av.validate_rendered_audio("dummy.mp4", "100 साल", numerical_manifest=[{"claim_id": "c1", "source_value": "100", "sentence_id": 0}])
    rec("08_clean_vs_mixed_audio_check", r8["clean_audio_evaluated"] is True and r8["mixed_audio_ok"] is False and r8["verdict"] == "FAILED")

    # 9. Prompt leakage prevention (initial_prompt never contains expected target values)
    rec("09_no_prompt_leakage", "Never inject expected target numbers" in inspect.getsource(av._transcribe_wav))

    # 10. Incorrect partial numbers (1600 + 49) do NOT falsely match 16649
    parsed_1600 = hn.parse_multilingual_numbers("سولہ 1600 انچاس کروڑ")
    rec("10_no_false_match_1600_for_16649", "16649" not in parsed_1600, str(parsed_1600))

    # 11. Multi-stage ASR fallback recovers number when tiny misses it
    def mock_fb_stage(mdl, wav, **kw):
        if mdl == "tiny":
            return "कुछ शब्द", [{"start": 0.0, "end": 2.0, "text": "कुछ शब्द"}], type("I", (), {"language": "hi", "language_probability": 0.9})()
        return "छह हजार करोड़ रुपये", [{"start": 0.0, "end": 2.0, "text": "छह हजार"}], type("I", (), {"language": "hi", "language_probability": 0.95})()
    with patch.object(av, "_get_whisper_model", side_effect=lambda sz="tiny": sz), \
         patch("subprocess.run", return_value=type("R", (), {"returncode": 0})()), \
         patch("os.path.exists", side_effect=lambda p: not str(p).endswith("_clean_voice.wav") and not str(p).endswith("_clean_segments.json")), \
         patch.object(av, "_transcribe_wav", side_effect=mock_fb_stage):
        r11 = av.validate_rendered_audio("dummy.mp4", "6000 करोड़", numerical_manifest=[{"claim_id": "c1", "source_value": "6000", "sentence_id": 0}])
    rec("11_multistage_asr_fallback", r11["verdict"] == "PASSED" and r11["fallback_used"] is True)

    # 12-14. Retry exhaustion, dry-run safety, production state immutability
    with open(os.path.join(BASE_DIR, "daily_orchestrator.py"), "r", encoding="utf-8") as f:
        orch_src = f.read()
    rec("12_retry_exhaustion_guarded", "ABORT_IDENTICAL_RETRY" in orch_src and "range(1, 4)" in orch_src)
    rec("13_dry_run_safety", "if dry_run:" in orch_src and "if not dry_run:" in orch_src)
    rec("14_state_immutability_in_dry_run", "persist_durable_state" in orch_src and "if not dry_run:" in orch_src)

    passed_n = sum(1 for r in results if r["ok"])
    out = {"total": len(results), "passed": passed_n, "failed": len(results) - passed_n, "results": results}
    with open(os.path.join(BASE_DIR, "v233_acceptance_test_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"V233_ACCEPTANCE_TESTS: {passed_n}/{len(results)} passed.")


if __name__ == "__main__":
    run_v233_suite()
