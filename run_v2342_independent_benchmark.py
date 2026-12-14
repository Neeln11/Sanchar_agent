"""
V2.3.4.2 Fresh Independent Audio Benchmark (Frozen Implementation Validation).
Evaluates >= 20 positive and >= 30 negative real-audio cases using IndicF5 + IndicConformer
without tuning thresholds against this benchmark.
Saves results to reports/v2342_production_quality/INDEPENDENT_AUDIO_BENCHMARK.json.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import numpy as np

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"), override=True)

import acoustic_validator as av
import content_brain as cb
import hindi_numbers as hn
import indic_audio_models as iam

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(BASE_DIR, "reports", "v2342_production_quality", "DEV_REGRESSION_AUDIO_BENCHMARK.json")
TTS_CACHE_DIR = os.path.join(BASE_DIR, ".cache", "tts_bench")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _tts_cache_key(text, ref_sha256, nfe_step):
    payload = json.dumps({
        "text": text,
        "ref_sha256": ref_sha256,
        "provider": os.environ.get("TFE_TTS_PROVIDER", "indicf5"),
        "revision": iam.INDICF5_REVISION,
        "nfe_step": int(nfe_step),
    }, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def _wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _concat_wavs(wav_paths, out_path, pad_tail_sec=0.35):
    sr = 24000
    chunks = []
    timings = []
    cur = 0.0
    for idx, wp in enumerate(wav_paths):
        with wave.open(wp, "rb") as w:
            sr = w.getframerate()
            raw = w.readframes(w.getnframes())
            arr = np.frombuffer(raw, dtype=np.int16)
        dur = len(arr) / float(sr)
        chunks.append(arr)
        timings.append({"sentence_id": idx, "start": round(cur, 3), "end": round(cur + dur, 3)})
        cur += dur
        if idx < len(wav_paths) - 1:
            gap = np.zeros(int(0.15 * sr), dtype=np.int16)
            chunks.append(gap)
            cur += 0.15
    if pad_tail_sec > 0:
        chunks.append(np.zeros(int(pad_tail_sec * sr), dtype=np.int16))
    full = np.concatenate(chunks) if chunks else np.zeros(int(0.5 * sr), dtype=np.int16)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(full.tobytes())
    return timings


def _slice_wav(in_wav, out_wav, start_sec=0.0, end_sec=None):
    with wave.open(in_wav, "rb") as w:
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16)
    s_idx = max(0, int(start_sec * sr))
    e_idx = len(arr) if end_sec is None else min(len(arr), int(end_sec * sr))
    sliced = arr[s_idx:e_idx]
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(sliced.tobytes())


def _make_manifest(sentences):
    manifest = []
    cid = 1
    for sid, sent in enumerate(sentences):
        for p in hn.extract_numbers_with_units(sent):
            manifest.append({
                "claim_id": f"c_{cid:02d}",
                "sentence_id": sid,
                "source_value": p["value"],
                "unit": p["unit"],
                "context": sent[:80],
            })
            cid += 1
    return manifest


def main():
    t_start = time.time()
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="v2342_bench_")

    os.makedirs(TTS_CACHE_DIR, exist_ok=True)
    ref_wav = os.environ.get("TFE_REFERENCE_VOICE_WAV", os.path.join(BASE_DIR, "assets", "reference_voice_hi.wav"))
    ref_sha256 = _file_sha256(ref_wav) if os.path.exists(ref_wav) else "none"
    nfe_step = int(os.environ.get("TFE_INDICF5_NFE", "8"))
    tts_loaded = False

    # 20 fresh independent positive multi-sentence cases (Hindi/Hinglish news, tech, finance, dates, numbers)
    positive_specs = [
        ("pos_01_world_summit", ["आज जिनेवा में पंद्रह देशों के प्रतिनिधि एक महत्वपूर्ण बैठक में शामिल हुए।", "इस सम्मेलन में जलवायु सुरक्षा पर तीन नए समझौते किए गए।"]),
        ("pos_02_india_rail", ["भारतीय रेलवे ने इस साल अड़तीस नए रूट पर तेज ट्रेनें शुरू की हैं।", "इससे रोजाना दो लाख यात्रियों का समय बचेगा।"]),
        ("pos_03_ai_tool", ["नया ए आई मॉडल अब एक सौ अट्ठाईस हजार टोकन तक का टेक्स्ट पढ़ सकता है।", "डेवलपर्स इसे बिना किसी मासिक शुल्क के इस्तेमाल कर सकते हैं।"]),
        ("pos_04_market_rbi", ["भारतीय रिजर्व बैंक ने रेपो रेट को छह दशमलव पांच प्रतिशत पर स्थिर रखा है।", "बैंकिंग सेक्टर के शेयरों में आज दो प्रतिशत की तेजी देखी गई।"]),
        ("pos_05_space_isro", ["इसरो ने श्रीहरिकोटा से तीन सौ साठ किलोग्राम का नया उपग्रह लॉन्च किया।", "यह मिशन अगले पांच वर्षों तक मौसम की सटीक जानकारी देगा।"]),
        ("pos_06_history_year", ["साल उन्नीस सौ सैंतालीस में भारत को आजादी मिली थी।", "देशभर में हर साल पंद्रह अगस्त को स्वतंत्रता दिवस मनाया जाता है।"]),
        ("pos_07_tech_chip", ["नई सेमीकंडक्टर फैक्ट्री में पैंतालीस हजार करोड़ रुपये का निवेश किया जाएगा।", "इससे दस हजार इंजीनियरों को सीधा रोजगार मिलेगा।"]),
        ("pos_08_sports_cricket", ["भारतीय टीम ने दूसरे मैच में दो सौ बयासी रन बनाए।", "कप्तान ने सिर्फ छियासठ गेंदों में शानदार शतक पूरा किया।"]),
        ("pos_09_health_survey", ["ताजा रिपोर्ट के अनुसार भारत में डिजिटल स्वास्थ्य सेवाएं चालीस प्रतिशत बढ़ी हैं।", "अट्ठासी जिलों में नए टेलीमेडिसिन केंद्र खोले गए हैं।"]),
        ("pos_10_energy_solar", ["राजस्थान में पांच सौ मेगावाट का नया सौर ऊर्जा संयंत्र शुरू हो गया है।", "इससे तीन लाख घरों को स्वच्छ बिजली मिल सकेगी।"]),
        ("pos_11_edu_scholarship", ["सरकार ने विज्ञान के छात्रों के लिए पच्चीस हजार नई छात्रवृत्तियों की घोषणा की है।", "ऑनलाइन आवेदन की अंतिम तारीख तीस नवंबर रखी गई है।"]),
        ("pos_12_cyber_alert", ["पिछले महीने ऑनलाइन धोखाधड़ी के उनतीस नए मामले दर्ज किए गए।", "विशेषज्ञों ने सभी यूजर्स को टू फैक्टर सुरक्षा चालू करने की सलाह दी है।"]),
        ("pos_13_auto_ev", ["इलेक्ट्रिक वाहनों की बिक्री इस तिमाही में चौंतीस प्रतिशत बढ़ गई है।", "शहरों में एक हजार दो सौ नए चार्जिंग स्टेशन लगाए गए हैं।"]),
        ("pos_14_ai_voice", ["ओपन सोर्स ए आई टूल की मदद से अब चौबीस भाषाओं में आवाज बनाई जा सकती है।", "इसे चलाने के लिए आठ जीबी रैम वाला कंप्यूटर काफी है।"]),
        ("pos_15_agri_export", ["इस वर्ष भारत का मसाला निर्यात अठारह प्रतिशत बढ़कर नए स्तर पर पहुंच गया।", "यूरोप और एशिया के बाईस देशों में भारतीय उत्पादों की मांग बढ़ी है।"]),
        ("pos_16_telecom_5g", ["देश के सात सौ चालीस जिलों में अब तेज फाइव जी नेटवर्क उपलब्ध है।", "औसत डाउनलोड स्पीड दो सौ पचास एमबीपीएस तक पहुंच चुकी है।"]),
        ("pos_17_metro_expand", ["दिल्ली मेट्रो के नए कॉरिडोर की लंबाई बाईस किलोमीटर होगी।", "इस रूट पर कुल सत्रह नए स्टेशन बनाए जाएंगे।"]),
        ("pos_18_fintech_upi", ["पिछले महीने यूपीआई के जरिए सोलह अरब से अधिक लेनदेन दर्ज किए गए।", "यह डिजिटल भुगतान का अब तक का सबसे बड़ा रिकॉर्ड है।"]),
        ("pos_19_climate_forest", ["नए अभियान के तहत हिमालयी क्षेत्र में पचपन लाख पौधे लगाए गए हैं।", "स्थानीय समुदायों के बारह सौ स्वयंसेवक इसमें शामिल हुए।"]),
        ("pos_20_aviation_fleet", ["घरेलू विमानन कंपनियों ने अगले चार वर्षों में दो सौ चालीस नए विमान खरीदने का फैसला किया है।", "इससे छोटे शहरों के लिए उड़ानें सस्ती और आसान होंगी।"]),
    ]

    pos_results = []
    cached_wavs = {}  # case_id -> (full_wav, seg_wavs, timings, clean_sents)

    print("=== SYNTHESIZING / LOADING CACHED 20 POSITIVE CASES ===", flush=True)
    synthesized_items = []
    for cid, raw_sents in positive_specs:
        clean_sents = [cb.sanitize_tts_hindi(s) for s in raw_sents]
        seg_wavs = []
        for idx, s in enumerate(clean_sents):
            sw = os.path.join(tmpdir, f"{cid}_seg{idx}.wav")
            ck = _tts_cache_key(s, ref_sha256, nfe_step)
            cached_wav = os.path.join(TTS_CACHE_DIR, f"{ck}.wav")
            if os.path.exists(cached_wav) and os.path.getsize(cached_wav) > 1000:
                shutil.copy2(cached_wav, sw)
            else:
                if not tts_loaded:
                    print("STEP 1: loading IndicF5 TTS...", flush=True)
                    iam.get_indicf5_tts()
                    print("STEP 2: IndicF5 TTS loaded.", flush=True)
                    tts_loaded = True
                iam.synthesize_hindi_wav(s, sw, nfe_step=nfe_step, require_commercial=True)
                shutil.copy2(sw, cached_wav)
            seg_wavs.append(sw)
        full_wav = os.path.join(tmpdir, f"{cid}_audio.wav")
        timings = _concat_wavs(seg_wavs, full_wav, pad_tail_sec=0.35)
        for idx, t in enumerate(timings):
            t["tts_hi"] = clean_sents[idx]
        shutil.copy2(full_wav, os.path.join(tmpdir, f"{cid}_audio_clean_voice.wav"))
        with open(os.path.join(tmpdir, f"{cid}_audio_clean_segments.json"), "w", encoding="utf-8") as f:
            json.dump(timings, f, ensure_ascii=False, indent=2)
        cached_wavs[cid] = (full_wav, seg_wavs, timings, clean_sents)
        synthesized_items.append((cid, full_wav, clean_sents))
        print(f"[TTS] {cid} ready", flush=True)

    if tts_loaded:
        iam.unload_indicf5_tts()

    print("=== EVALUATING 20 INDEPENDENT POSITIVE CASES ===", flush=True)
    for cid, full_wav, clean_sents in synthesized_items:
        manifest = _make_manifest(clean_sents)
        expected_script = " ".join(clean_sents)
        res = av.validate_rendered_audio(full_wav, expected_script, numerical_manifest=manifest)
        ok = (res.get("verdict") == "PASSED")
        pos_results.append({
            "case_id": cid,
            "expected": "PASSED",
            "actual_verdict": res.get("verdict"),
            "passed": ok,
            "raw_transcript": res.get("transcript", ""),
            "failure_reasons": {
                "reason": res.get("reason"),
                "missing_numbers": res.get("missing_numbers"),
                "unit_mismatches": res.get("unit_mismatches"),
                "negation_mismatches": res.get("negation_mismatches"),
                "unexpected_numbers": res.get("unexpected_numbers"),
                "unintelligible_segments": res.get("unintelligible_segments"),
                "entity_role_mismatches": (res.get("narration_metrics") or {}).get("entity_role_mismatches"),
                "dup_detected": res.get("dup_detected"),
                "unexpected_trailing_speech": res.get("unexpected_trailing_speech"),
            },
            "full_script_similarity": res.get("full_script_similarity"),
            "full_script_wer": res.get("full_script_wer"),
            "full_script_cer": res.get("full_script_cer"),
            "duplication_detected": res.get("duplication_detected"),
            "segment_results": res.get("segment_results"),
            "runtime_sec": res.get("runtime_sec"),
        })
        print(f"[POS] {cid}: {res.get('verdict')} ({res.get('reason')})", flush=True)

    # 30 fresh independent negative cases
    negative_cases = []

    def _run_neg(nid, category, wav_path, exp_sents, timings_override=None, manifest_override=None):
        base_stem = os.path.splitext(wav_path)[0]
        shutil.copy2(wav_path, f"{base_stem}_clean_voice.wav")
        if timings_override is not None:
            with open(f"{base_stem}_clean_segments.json", "w", encoding="utf-8") as f:
                json.dump(timings_override, f, ensure_ascii=False, indent=2)
        manifest = manifest_override if manifest_override is not None else _make_manifest(exp_sents)
        res = av.validate_rendered_audio(wav_path, " ".join(exp_sents), numerical_manifest=manifest)
        rejected = (res.get("verdict") != "PASSED")
        negative_cases.append({
            "case_id": nid,
            "category": category,
            "expected": "FAILED",
            "actual_verdict": res.get("verdict"),
            "rejected_correctly": rejected,
            "raw_transcript": res.get("transcript", ""),
            "failure_reasons": {
                "reason": res.get("reason"),
                "missing_numbers": res.get("missing_numbers"),
                "unit_mismatches": res.get("unit_mismatches"),
                "negation_mismatches": res.get("negation_mismatches"),
                "unexpected_numbers": res.get("unexpected_numbers"),
                "unintelligible_segments": res.get("unintelligible_segments"),
                "entity_role_mismatches": (res.get("narration_metrics") or {}).get("entity_role_mismatches"),
                "dup_detected": res.get("dup_detected"),
                "unexpected_trailing_speech": res.get("unexpected_trailing_speech"),
            },
            "full_script_similarity": res.get("full_script_similarity"),
            "full_script_wer": res.get("full_script_wer"),
            "full_script_cer": res.get("full_script_cer"),
            "duplication_detected": res.get("duplication_detected"),
            "segment_results": res.get("segment_results"),
        })
        print(f"[NEG:{category}] {nid}: {res.get('verdict')} (rejected={rejected}) -> {res.get('reason')}", flush=True)

    print("\n=== RUNNING 30 INDEPENDENT NEGATIVE CASES ===", flush=True)

    # Group A (6): Swapped number / wrong unit / wrong year / decimal mismatch / negation
    _, _, t01, s01 = cached_wavs["pos_01_world_summit"]
    neg_a1 = os.path.join(tmpdir, "neg_a1_wrong_number.wav")
    shutil.copy2(cached_wavs["pos_01_world_summit"][0], neg_a1)
    _run_neg("neg_a1_wrong_number", "number_mismatch", neg_a1, ["आज जिनेवा में पच्चीस देशों के प्रतिनिधि एक महत्वपूर्ण बैठक में शामिल हुए।", s01[1]], t01)

    _, _, t04, s04 = cached_wavs["pos_04_market_rbi"]
    neg_a2 = os.path.join(tmpdir, "neg_a2_decimal_mismatch.wav")
    shutil.copy2(cached_wavs["pos_04_market_rbi"][0], neg_a2)
    _run_neg("neg_a2_decimal_mismatch", "decimal_mismatch", neg_a2, ["भारतीय रिजर्व बैंक ने रेपो रेट को सात दशमलव पांच प्रतिशत पर स्थिर रखा है।", s04[1]], t04)

    _, _, t06, s06 = cached_wavs["pos_06_history_year"]
    neg_a3 = os.path.join(tmpdir, "neg_a3_wrong_year.wav")
    shutil.copy2(cached_wavs["pos_06_history_year"][0], neg_a3)
    _run_neg("neg_a3_wrong_year", "year_mismatch", neg_a3, ["साल उन्नीस सौ सतहत्तर में भारत को आजादी मिली थी।", s06[1]], t06)

    _, _, t07, s07 = cached_wavs["pos_07_tech_chip"]
    neg_a4 = os.path.join(tmpdir, "neg_a4_wrong_unit.wav")
    shutil.copy2(cached_wavs["pos_07_tech_chip"][0], neg_a4)
    m_unit = _make_manifest(s07)
    m_unit[0]["unit"] = "INR_LAKH"  # audio speaks करोड़ (INR_CRORE)
    _run_neg("neg_a4_wrong_unit", "unit_mismatch", neg_a4, s07, t07, manifest_override=m_unit)

    _, _, t17, s17 = cached_wavs["pos_17_metro_expand"]
    neg_a5 = os.path.join(tmpdir, "neg_a5_wrong_km.wav")
    shutil.copy2(cached_wavs["pos_17_metro_expand"][0], neg_a5)
    _run_neg("neg_a5_wrong_km", "unit_scale_mismatch", neg_a5, ["दिल्ली मेट्रो के नए कॉरिडोर की लंबाई बावन किलोमीटर होगी।", s17[1]], t17)

    _, _, t03, s03 = cached_wavs["pos_03_ai_tool"]
    neg_a6 = os.path.join(tmpdir, "neg_a6_negation_flip.wav")
    shutil.copy2(cached_wavs["pos_03_ai_tool"][0], neg_a6)
    _run_neg("neg_a6_negation_flip", "negation_mismatch", neg_a6, [s03[0], "डेवलपर्स इसे बिना किसी मासिक शुल्क के इस्तेमाल नहीं कर सकते हैं।"], t03)

    # Group B (6): Wrong entity / role / swapped sentences / unexpected content
    for idx, (cid, wrong_sents) in enumerate([
        ("pos_02_india_rail", ["भारतीय विमान सेवा ने इस साल अड़तीस नए रूट पर तेज उड़ानें शुरू की हैं।", "इससे रोजाना दो लाख यात्रियों का समय बचेगा।"]),
        ("pos_05_space_isro", ["नासा ने कैलिफोर्निया से तीन सौ साठ किलोग्राम का नया उपग्रह लॉन्च किया।", "यह मिशन अगले पांच वर्षों तक मौसम की सटीक जानकारी देगा।"]),
        ("pos_08_sports_cricket", ["ऑस्ट्रेलियाई टीम ने दूसरे मैच में दो सौ बयासी रन बनाए।", "गेंदबाज ने सिर्फ छियासठ गेंदों में शानदार शतक पूरा किया।"]),
        ("pos_10_energy_solar", ["गुजरात में पांच सौ मेगावाट का नया पवन ऊर्जा संयंत्र शुरू हो गया है।", "इससे तीन लाख घरों को स्वच्छ बिजली मिल सकेगी।"]),
        ("pos_12_cyber_alert", ["पिछले महीने ऑनलाइन धोखाधड़ी के उनतीस नए मामले दर्ज किए गए।", "पुलिस ने सभी यूजर्स को इंटरनेट बंद करने की सलाह दी है।"]),
        ("pos_19_climate_forest", ["नए अभियान के तहत रेगिस्तानी क्षेत्र में पचपन लाख पौधे लगाए गए हैं।", "स्थानीय समुदायों के बारह सौ स्वयंसेवक इसमें शामिल हुए।"]),
    ], start=1):
        w0, _, t0, _ = cached_wavs[cid]
        np_path = os.path.join(tmpdir, f"neg_b{idx}_entity.wav")
        shutil.copy2(w0, np_path)
        _run_neg(f"neg_b{idx}_entity_role", "entity_role_mismatch", np_path, wrong_sents, t0)

    # Group C (6): Corrupted / gibberish / silence-replaced / noise-replaced segment
    # C1: Actual Dec 10 Ollama segment 2 gibberish check (synthesized raw English mixed vs clean expected)
    for idx, cid in enumerate(["pos_09_health_survey", "pos_11_edu_scholarship", "pos_13_auto_ev", "pos_14_ai_voice", "pos_15_agri_export", "pos_16_telecom_5g"], start=1):
        _, segs, t0, sents = cached_wavs[cid]
        corrupt_seg = os.path.join(tmpdir, f"neg_c{idx}_corrupt.wav")
        sr = 24000
        if idx % 2 == 1:
            # Silence out segment 1 completely (unintelligible/missing segment)
            arr = np.zeros(int(2.0 * sr), dtype=np.int16)
        else:
            # Replace segment 1 with low-level white noise (corrupted TTS)
            rng = np.random.default_rng(42 + idx)
            arr = (rng.normal(0, 0.03, int(2.0 * sr)) * 32767).astype(np.int16)
        with wave.open(corrupt_seg, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(arr.tobytes())
        out_wav = os.path.join(tmpdir, f"neg_c{idx}_full.wav")
        new_t = _concat_wavs([segs[0], corrupt_seg], out_wav)
        for i, tt in enumerate(new_t):
            tt["tts_hi"] = sents[i]
        _run_neg(f"neg_c{idx}_corrupt_seg", "corrupted_unintelligible_segment", out_wav, sents, new_t)

    # Group D (6): Repeated ending / unexpected trailing speech after final sentence
    for idx, cid in enumerate(["pos_01_world_summit", "pos_03_ai_tool", "pos_04_market_rbi", "pos_07_tech_chip", "pos_18_fintech_upi", "pos_20_aviation_fleet"], start=1):
        _, segs, _, sents = cached_wavs[cid]
        out_wav = os.path.join(tmpdir, f"neg_d{idx}_repeat_trail.wav")
        if idx <= 3:
            # Repeat segment 0 at the end (unexpected repeated ending)
            new_t = _concat_wavs([segs[0], segs[1], segs[0]], out_wav)
            # Only pass original 2-sentence timings so trailing speech after final sentence is caught
            orig_t = new_t[:2]
            for i, tt in enumerate(orig_t):
                tt["tts_hi"] = sents[i]
            _run_neg(f"neg_d{idx}_trailing_speech", "unexpected_trailing_speech", out_wav, sents, orig_t)
        else:
            # Duplicate sentence 0 twice in audio AND expected timings have repeated phrase
            new_t = _concat_wavs([segs[0], segs[0]], out_wav)
            for tt in new_t:
                tt["tts_hi"] = sents[0]
            _run_neg(f"neg_d{idx}_repeated_sentence", "repeated_phrase", out_wav, [sents[0], sents[0]], new_t)

    # Group E (6): Truncated opening / truncated ending / missing word slice
    for idx, cid in enumerate(["pos_02_india_rail", "pos_05_space_isro", "pos_06_history_year", "pos_08_sports_cricket", "pos_10_energy_solar", "pos_17_metro_expand"], start=1):
        w0, _, t0, sents = cached_wavs[cid]
        dur = _wav_duration(w0)
        out_wav = os.path.join(tmpdir, f"neg_e{idx}_trunc.wav")
        if idx <= 3:
            # Truncate first 35% of audio (missing opening)
            _slice_wav(w0, out_wav, start_sec=dur * 0.35, end_sec=dur)
            _run_neg(f"neg_e{idx}_truncated_opening", "truncated_opening", out_wav, sents, t0)
        else:
            # Truncate last 40% of audio (incomplete ending)
            _slice_wav(w0, out_wav, start_sec=0.0, end_sec=dur * 0.60)
            _run_neg(f"neg_e{idx}_truncated_ending", "truncated_ending", out_wav, sents, t0)

    pos_pass = sum(1 for r in pos_results if r["passed"])
    neg_rej = sum(1 for r in negative_cases if r["rejected_correctly"])
    neg_fa = len(negative_cases) - neg_rej
    pos_rate = round(100.0 * pos_pass / len(pos_results), 2)
    neg_fa_rate = round(100.0 * neg_fa / len(negative_cases), 2)

    summary = {
        "benchmark_version": "V2.3.4.2_INDEPENDENT",
        "positive_total": len(pos_results),
        "positive_passed": pos_pass,
        "positive_acceptance_pct": pos_rate,
        "negative_total": len(negative_cases),
        "negative_rejected": neg_rej,
        "negative_false_acceptance": neg_fa,
        "negative_false_acceptance_pct": neg_fa_rate,
        "acceptance_criteria_met": (pos_rate >= 95.0 and neg_fa == 0),
        "runtime_sec": round(time.time() - t_start, 2),
        "positive_results": pos_results,
        "negative_results": negative_cases,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\nSUMMARY: POS={pos_pass}/{len(pos_results)} ({pos_rate}%) | NEG_REJ={neg_rej}/{len(negative_cases)} | NEG_FA={neg_fa} ({neg_fa_rate}%) | MET={summary['acceptance_criteria_met']}", flush=True)
    shutil.rmtree(tmpdir, ignore_errors=True)
    if not summary["acceptance_criteria_met"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
