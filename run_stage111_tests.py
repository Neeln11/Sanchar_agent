"""
Stage 1.1.1 Targeted Regression Test Suite.
Verifies:
1. Deterministic Hindi numeric normalization (146,000 वर्ष, Indian/intl commas, decimals, %, years, currency, negatives, ranges, approx, units).
2. Unicode normalization (U+2011 non-breaking hyphen, NBSP, zero-width spaces, ZWNJ preservation for display).
3. Full transcript preservation (NO [:600] truncation in acoustic_validator.py).
4. Live LLM model IDs (no deprecated llama-3.3-70b-versatile).
5. Scientific pronunciation lexicon context-restricted application & confusables.
6. RL uncertainty handling (binomial CI ONLY for rate metrics, NOT continuous composite rewards).
7. Autonomous discovery provenance fields.
8. Zero-digit invariant in build_script_representations()['tts_hi'].
"""

import inspect
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import acoustic_validator as av
import autonomous_discovery as ad
import hindi_language_gate as hlg
import hindi_numeric_normalizer as hnn
import llm_client as lc
import reward_engine as re_mod


def test_hindi_numeric_normalizer():
    assert hnn.normalize_hindi_numbers_for_tts("146,000 वर्ष") == "एक लाख छियालीस हजार वर्ष"
    assert hnn.normalize_hindi_numbers_for_tts("1,46,000 वर्ष") == "एक लाख छियालीस हजार वर्ष"
    assert "उन्नीस सौ इकहत्तर" in hnn.normalize_hindi_numbers_for_tts("1971 में")
    assert "चौदह दशमलव सात आठ प्रतिशत" in hnn.normalize_hindi_numbers_for_tts("14.78%")
    assert "माइनस पांच डिग्री सेल्सियस" in hnn.normalize_hindi_numbers_for_tts("-5°C")
    assert "दस से बीस प्रतिशत" in hnn.normalize_hindi_numbers_for_tts("10-20%")
    assert "लगभग" in hnn.normalize_hindi_numbers_for_tts("~500")
    assert "पांच सौ रुपये" in hnn.normalize_hindi_numbers_for_tts("₹500")
    assert not hnn.has_unnormalized_digits(hnn.normalize_hindi_numbers_for_tts("2026 में लगभग 146,000 लोगों ने 12.5% वृद्धि देखी।"))
    print("[PASS] test_hindi_numeric_normalizer")


def test_unicode_normalization():
    raw = "गहरा\u2011नीला\u00A0आकाश\u200Bहै।"
    norm = hnn.normalize_unicode_text(raw, preserve_zwnj_for_display=False)
    assert "\u2011" not in norm
    assert "\u00A0" not in norm
    assert "\u200B" not in norm
    assert "गहरा-नीला आकाशहै।" in norm or "गहरा-नीला आकाश" in norm
    # ZWNJ preserved for display shaping when requested
    with_zwnj = "शक्ति\u200Cशाली\u200B"
    disp = hnn.normalize_unicode_text(with_zwnj, preserve_zwnj_for_display=True)
    assert "\u200C" in disp
    assert "\u200B" not in disp
    print("[PASS] test_unicode_normalization")


def test_no_transcript_600_truncation():
    src = inspect.getsource(av)
    assert "transcript[:600]" not in src, "Found remaining transcript[:600] truncation in acoustic_validator.py"
    print("[PASS] test_no_transcript_600_truncation")


def test_live_llm_model_ids():
    assert "llama-3.3-70b-versatile" not in lc.DEFAULT_GROQ_FALLBACKS
    assert "openai/gpt-oss-120b" in lc.DEFAULT_GROQ_FALLBACKS
    assert "gemini-flash-lite-latest" in lc.DEFAULT_GEMINI_FALLBACKS
    assert len(lc.DEFAULT_GROQ_FALLBACKS) >= 2
    assert len(lc.DEFAULT_GEMINI_FALLBACKS) >= 2
    print("[PASS] test_live_llm_model_ids")


def test_scientific_lexicon_and_confusables():
    lex = hlg.load_pronunciation_lexicon()
    ids = {e["id"] for e in lex.get("entries", [])}
    for req_id in ("lex_022_pravah", "lex_023_tardigrades", "lex_024_ultraviolet", "lex_025_kshitij", "lex_026_sushupt_avastha"):
        assert req_id in ids, f"Missing lexicon entry {req_id}"
    # Context restriction: प्रवाह in water context -> बहाव; in electrical/non-matching context unchanged
    assert "बहाव" in hlg.apply_context_aware_lexicon("नदी का तेज प्रवाह", lexicon=lex, mode="tts")
    assert "प्रवाह" in hlg.apply_context_aware_lexicon("विचारों का प्रवाह", lexicon=lex, mode="tts")
    assert "बहाव" not in hlg.apply_context_aware_lexicon("तार में विद्युत आवेश का प्रवाह तेज होता है।", lexicon=lex, mode="tts")
    # Dormancy must NOT become ordinary sleep; tardigrade identity must remain preserved
    dorm = hlg.apply_context_aware_lexicon("प्रतिकूल हालात में यह जीव सुषुप्त अवस्था में जाता है।", lexicon=lex, mode="tts")
    assert "नींद" not in dorm and "निष्क्रिय" in dorm
    tard = hlg.apply_context_aware_lexicon("टार्डिग्रेड्स सूक्ष्म जीव हैं।", lexicon=lex, mode="tts")
    assert "टार्डीग्रेड" in tard and "वॉटर बियर" in tard
    # Zero unnormalized digits in tts_hi
    reps = hlg.build_script_representations("यह खोज लगभग 146,000 वर्ष पुरानी है और 12.5% सटीक है।")
    assert not hnn.has_unnormalized_digits(reps["tts_hi"]), f"Digits remained in tts_hi: {reps['tts_hi']}"
    assert "एक लाख छियालीस हजार" in reps["tts_hi"]
    # Scientific confusables present in acoustic_validator
    conf_pairs = {(row[0], row[1]) for row in av._CONFUSABLE_SUBSTITUTIONS}
    assert ("प्रवाह", "प्रभाव") in conf_pairs
    assert ("टार्डिग्रेड्स", "टार्डिगेट") in conf_pairs
    assert ("पराबैंगनी", "परिरण") in conf_pairs
    print("[PASS] test_scientific_lexicon_and_confusables")


def test_rl_uncertainty_correctness():
    # Without engaged_views_rate, binomial CI must NOT be fabricated for continuous reward
    r_no_rate = re_mod.compute_reward(
        metrics={"views": 50, "audience_retention": 65.0, "likes": 4},
        format_type="shorts",
        published=True,
        snapshot_age_hours=24,
    )
    assert r_no_rate["uncertainty_method"] == "rate_binomial_only_plus_sample_tier"
    assert r_no_rate["engaged_rate_binomial_ci_halfwidth"] is None
    assert r_no_rate["low_sample_uncertainty"] is None
    assert r_no_rate["sample_confidence_tier"] == "LOW_SAMPLE"

    # With engaged_views_rate, bounded Bernoulli CI half-width is computed accurately
    r_with_rate = re_mod.compute_reward(
        metrics={"views": 400, "engaged_views": 200, "audience_retention": 70.0},
        format_type="shorts",
        published=True,
        snapshot_age_hours=24,
    )
    assert r_with_rate["engaged_rate_binomial_ci_halfwidth"] is not None
    assert 0.04 < r_with_rate["engaged_rate_binomial_ci_halfwidth"] < 0.06
    assert r_with_rate["sample_confidence_tier"] == "MODERATE_SAMPLE"

    # Unpublished must remain PENDING with None reward
    r_unpub = re_mod.compute_reward(metrics={"views": 100}, published=False, is_synthetic=False)
    assert r_unpub["status"] == "PENDING"
    assert r_unpub["computed_reward"] is None
    print("[PASS] test_rl_uncertainty_correctness")


def test_autonomous_discovery_provenance():
    src = inspect.getsource(ad.fetch_rss_candidates)
    for field in ("discovery_source", "institutional_source", "retrieval_timestamp"):
        assert field in src, f"Missing provenance field {field} in autonomous_discovery.py"
    print("[PASS] test_autonomous_discovery_provenance")


def main():
    tests = [
        test_hindi_numeric_normalizer,
        test_unicode_normalization,
        test_no_transcript_600_truncation,
        test_live_llm_model_ids,
        test_scientific_lexicon_and_confusables,
        test_rl_uncertainty_correctness,
        test_autonomous_discovery_provenance,
    ]
    for fn in tests:
        fn()
    print(f"ALL {len(tests)}/{len(tests)} STAGE 1.1.1 TESTS PASSED")


if __name__ == "__main__":
    main()
