"""
V2.3.4.2 Genuinely Unseen Independent Audio Benchmark (Frozen Validator).
Evaluates 20 unseen positive + 30 unseen negative real-audio cases using IndicF5 + IndicConformer
with hash-based TTS caching. Validator code and thresholds are frozen before running.
Saves results to reports/v2342_production_quality/INDEPENDENT_AUDIO_BENCHMARK.json.
"""

import hashlib
import json
import os
import shutil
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
REPORT_PATH = os.path.join(BASE_DIR, "reports", "v2342_production_quality", "INDEPENDENT_AUDIO_BENCHMARK.json")
TTS_CACHE_DIR = os.path.join(BASE_DIR, ".cache", "tts_bench")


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
            chunks.append(np.zeros(int(0.15 * sr), dtype=np.int16))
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
                "claim_id": f"u_{cid:02d}",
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
    os.makedirs(TTS_CACHE_DIR, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="v2342_unseen_")

    ref_wav = os.environ.get("TFE_REFERENCE_VOICE_WAV", os.path.join(BASE_DIR, "assets", "reference_voice_hi.wav"))
    ref_sha256 = _file_sha256(ref_wav) if os.path.exists(ref_wav) else "none"
    nfe_step = int(os.environ.get("TFE_INDICF5_NFE", "8"))
    tts_loaded = False

    # 20 completely unseen positive multi-sentence Hindi/Hinglish test cases
    positive_specs = [
        ("unseen_pos_01_ocean_cable", ["समुद्र के नीचे बारह हजार किलोमीटर लंबी नई इंटरनेट केबल बिछाई जा रही है।", "इससे एशिया और यूरोप के बीच डेटा की रफ्तार दोगुनी हो जाएगी।"]),
        ("unseen_pos_02_ai_coding", ["नया कोडिंग असिस्टेंट अब बिना इंटरनेट के भी चौंसठ भाषाओं में कोड लिख सकता है।", "छात्रों के लिए इसका बेसिक संस्करण पूरी तरह मुफ्त रखा गया है।"]),
        ("unseen_pos_03_port_trade", ["पश्चिमी बंदरगाह पर इस तिमाही में चौवन लाख टन माल की ढुलाई दर्ज की गई।", "नए कंटेनर टर्मिनल से निर्यात में सत्रह प्रतिशत की बढ़ोतरी हुई है।"]),
        ("unseen_pos_04_battery_tech", ["वैज्ञानिकों ने ऐसी नई बैटरी बनाई है जो सिर्फ बारह मिनट में अस्सी प्रतिशत चार्ज हो जाती है।", "इसकी क्षमता पांच हजार चार्जिंग साइकिल तक बनी रहती है।"]),
        ("unseen_pos_05_history_1969", ["साल उन्नीस सौ उनहत्तर में अपोलो ग्यारह मिशन ने पहली बार इंसान को चांद पर पहुंचाया।", "इस ऐतिहासिक उड़ान को दुनिया के साठ करोड़ लोगों ने लाइव देखा था।"]),
        ("unseen_pos_06_rupee_gdp", ["ताजा आर्थिक समीक्षा में भारत की विकास दर सात दशमलव दो प्रतिशत रहने का अनुमान है।", "विदेशी मुद्रा भंडार छह सौ पचास अरब डॉलर के पार पहुंच गया है।"]),
        ("unseen_pos_07_wind_power", ["तमिलनाडु के तटीय इलाके में तीन सौ पचास मेगावाट की पवन ऊर्जा परियोजना को मंजूरी मिली।", "इस प्रोजेक्ट पर अठारह सौ करोड़ रुपये खर्च किए जाएंगे।"]),
        ("unseen_pos_08_chess_win", ["चेन्नई में आयोजित अंतरराष्ट्रीय शतरंज प्रतियोगिता में भारतीय खिलाड़ी ने नौवां दौर जीत लिया।", "सिर्फ उन्नीस साल की उम्र में उन्होंने यह बड़ा खिताब हासिल किया।"]),
        ("unseen_pos_09_water_dam", ["मानसून की अच्छी बारिश के बाद प्रमुख जलाशयों में जल स्तर पचहत्तर प्रतिशत तक पहुंच गया है।", "इससे अगले आठ महीनों तक सिंचाई के लिए पर्याप्त पानी उपलब्ध रहेगा।"]),
        ("unseen_pos_10_ai_translate", ["मुफ्त अनुवाद टूल अब एक सौ बीस क्षेत्रीय बोलियों को सीधे टेक्स्ट में बदल सकता है।", "सरकारी अस्पतालों में मरीजों की मदद के लिए इसका उपयोग शुरू हो गया है।"]),
        ("unseen_pos_11_road_highway", ["नए एक्सप्रेसवे के बनने से दो प्रमुख शहरों की दूरी नब्बे किलोमीटर कम हो जाएगी।", "यात्रियों को अब सफर पूरा करने में केवल तीन घंटे लगेंगे।"]),
        ("unseen_pos_12_gold_silver", ["सर्राफा बाजार में आज सोने की कीमतों में एक दशमलव चार प्रतिशत की गिरावट आई।", "अंतरराष्ट्रीय बाजार में डॉलर की मजबूती को इसका मुख्य कारण माना जा रहा है।"]),
        ("unseen_pos_13_school_lab", ["देश के पंद्रह सौ सरकारी स्कूलों में आधुनिक रोबोटिक्स लैब तैयार की जा रही हैं।", "हर लैब में चालीस छात्रों के एक साथ सीखने की व्यवस्था होगी।"]),
        ("unseen_pos_14_satellite_nav", ["नए नेविगेशन उपग्रह से समुद्री जहाजों को दस मीटर से भी कम त्रुटि के साथ रास्ता मिलेगा।", "तटरक्षक बल के लिए यह तकनीक बेहद उपयोगी साबित होगी।"]),
        ("unseen_pos_15_startup_fund", ["बेंगलुरु के एक स्वास्थ्य स्टार्टअप ने तीन सौ बीस करोड़ रुपये का नया निवेश जुटाया है।", "कंपनी अगले साल छब्बीस छोटे शहरों में अपनी सेवाएं शुरू करेगी।"]),
        ("unseen_pos_16_wildlife_tiger", ["ताजा गणना के अनुसार राष्ट्रीय उद्यान में बाघों की संख्या बढ़कर एक सौ बयालीस हो गई है।", "वन विभाग ने सुरक्षा के लिए अस्सी नए कैमरे लगाए हैं।"]),
        ("unseen_pos_17_book_fair", ["राजधानी में आयोजित पुस्तक मेले में इस सप्ताह चार लाख से अधिक पाठक पहुंचे।", "दो सौ साठ प्रकाशकों ने अपनी नई किताबें प्रदर्शित कीं।"]),
        ("unseen_pos_18_drone_agri", ["खेती में कीटनाशक छिड़काव के लिए पांच सौ नए ड्रोन किसानों को दिए गए हैं।", "इससे पानी की खपत में पचास प्रतिशत तक की बचत हो रही है।"]),
        ("unseen_pos_19_bridge_rail", ["पहाड़ी क्षेत्र में तीन सौ अस्सी मीटर ऊंचा नया रेलवे पुल परीक्षण के लिए तैयार है।", "इस मार्ग पर पहली यात्री ट्रेन अगले महीने से चलेगी।"]),
        ("unseen_pos_20_cloud_free", ["ओपन सोर्स डेटाबेस टूल अब सोलह जीबी तक का मुफ्त क्लाउड बैकअप देता है।", "छोटी टीमें इसे बिना किसी क्रेडिट कार्ड के तुरंत शुरू कर सकती हैं।"]),
    ]

    pos_results = []
    cached_wavs = {}
    synthesized_items = []

    print("=== SYNTHESIZING / LOADING CACHED 20 UNSEEN POSITIVE CASES ===", flush=True)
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

    print("=== EVALUATING 20 UNSEEN POSITIVE CASES ===", flush=True)
    for cid, full_wav, clean_sents in synthesized_items:
        manifest = _make_manifest(clean_sents)
        res = av.validate_rendered_audio(full_wav, " ".join(clean_sents), numerical_manifest=manifest)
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
        print(f"[POS] {cid}: {res.get('verdict')}", flush=True)

    negative_cases = []

    def _run_neg(nid, category, wav_path, exp_sents, timings_override=None, manifest_override=None):
        base_stem = os.path.splitext(wav_path)[0]
        shutil.copy2(wav_path, f"{base_stem}_clean_voice.wav")
        if timings_override is not None:
            patched_t = []
            for i, tt in enumerate(timings_override):
                row = dict(tt)
                if i < len(exp_sents):
                    row["tts_hi"] = exp_sents[i]
                patched_t.append(row)
            with open(f"{base_stem}_clean_segments.json", "w", encoding="utf-8") as f:
                json.dump(patched_t, f, ensure_ascii=False, indent=2)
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
        print(f"[NEG:{category}] {nid}: {res.get('verdict')} (rejected={rejected})", flush=True)

    print("\n=== RUNNING 30 UNSEEN NEGATIVE CASES ===", flush=True)

    # Group A (6): number / decimal / year / unit / scale / negation mismatches
    w01, _, t01, s01 = cached_wavs["unseen_pos_01_ocean_cable"]
    shutil.copy2(w01, p := os.path.join(tmpdir, "uneg_a1.wav"))
    _run_neg("uneg_a1_wrong_number", "number_mismatch", p, ["समुद्र के नीचे अठारह हजार किलोमीटर लंबी नई इंटरनेट केबल बिछाई जा रही है।", s01[1]], t01)

    w06, _, t06, s06 = cached_wavs["unseen_pos_06_rupee_gdp"]
    shutil.copy2(w06, p := os.path.join(tmpdir, "uneg_a2.wav"))
    _run_neg("uneg_a2_decimal_mismatch", "decimal_mismatch", p, ["ताजा आर्थिक समीक्षा में भारत की विकास दर आठ दशमलव दो प्रतिशत रहने का अनुमान है।", s06[1]], t06)

    w05, _, t05, s05 = cached_wavs["unseen_pos_05_history_1969"]
    shutil.copy2(w05, p := os.path.join(tmpdir, "uneg_a3.wav"))
    _run_neg("uneg_a3_wrong_year", "year_mismatch", p, ["साल उन्नीस सौ अठहत्तर में अपोलो ग्यारह मिशन ने पहली बार इंसान को चांद पर पहुंचाया।", s05[1]], t05)

    w07, _, t07, s07 = cached_wavs["unseen_pos_07_wind_power"]
    shutil.copy2(w07, p := os.path.join(tmpdir, "uneg_a4.wav"))
    m_unit = _make_manifest(s07)
    m_unit[-1]["unit"] = "INR_LAKH"
    _run_neg("uneg_a4_wrong_unit", "unit_mismatch", p, s07, t07, manifest_override=m_unit)

    w11, _, t11, s11 = cached_wavs["unseen_pos_11_road_highway"]
    shutil.copy2(w11, p := os.path.join(tmpdir, "uneg_a5.wav"))
    _run_neg("uneg_a5_wrong_km", "unit_scale_mismatch", p, ["नए एक्सप्रेसवे के बनने से दो प्रमुख शहरों की दूरी चालीस किलोमीटर कम हो जाएगी।", s11[1]], t11)

    w02, _, t02, s02 = cached_wavs["unseen_pos_02_ai_coding"]
    shutil.copy2(w02, p := os.path.join(tmpdir, "uneg_a6.wav"))
    _run_neg("uneg_a6_negation_flip", "negation_mismatch", p, [s02[0], "छात्रों के लिए इसका बेसिक संस्करण पूरी तरह मुफ्त नहीं रखा गया है।"], t02)

    # Group B (6): entity / role / location / topic swaps
    for idx, (cid, wrong_sents) in enumerate([
        ("unseen_pos_03_port_trade", ["पूर्वी हवाई अड्डे पर इस तिमाही में चौवन लाख टन माल की ढुलाई दर्ज की गई।", "नए कंटेनर टर्मिनल से निर्यात में सत्रह प्रतिशत की बढ़ोतरी हुई है।"]),
        ("unseen_pos_07_wind_power", ["गुजरात के पहाड़ी इलाके में तीन सौ पचास मेगावाट की परमाणु ऊर्जा परियोजना को मंजूरी मिली।", "इस प्रोजेक्ट पर अठारह सौ करोड़ रुपये खर्च किए जाएंगे।"]),
        ("unseen_pos_08_chess_win", ["मास्को में आयोजित अंतरराष्ट्रीय बैडमिंटन प्रतियोगिता में रूसी खिलाड़ी ने नौवां दौर जीत लिया।", "सिर्फ उन्नीस साल की उम्र में उन्होंने यह बड़ा खिताब हासिल किया।"]),
        ("unseen_pos_15_startup_fund", ["हैदराबाद के एक रक्षा स्टार्टअप ने तीन सौ बीस करोड़ रुपये का नया निवेश जुटाया है।", "कंपनी अगले साल छब्बीस छोटे शहरों में अपनी सेवाएं शुरू करेगी।"]),
        ("unseen_pos_16_wildlife_tiger", ["ताजा गणना के अनुसार चिड़ियाघर में हाथियों की संख्या बढ़कर एक सौ बयालीस हो गई है।", "वन विभाग ने सुरक्षा के लिए अस्सी नए कैमरे लगाए हैं।"]),
        ("unseen_pos_18_drone_agri", ["सड़कों पर यातायात निगरानी के लिए पांच सौ नए हेलीकॉप्टर पुलिस को दिए गए हैं।", "इससे पानी की खपत में पचास प्रतिशत तक की बचत हो रही है।"]),
    ], start=1):
        w0, _, t0, _ = cached_wavs[cid]
        shutil.copy2(w0, np_path := os.path.join(tmpdir, f"uneg_b{idx}.wav"))
        _run_neg(f"uneg_b{idx}_entity_role", "entity_role_mismatch", np_path, wrong_sents, t0)

    # Group C (6): corrupted / silence / white noise segments
    for idx, cid in enumerate(["unseen_pos_04_battery_tech", "unseen_pos_09_water_dam", "unseen_pos_10_ai_translate", "unseen_pos_12_gold_silver", "unseen_pos_13_school_lab", "unseen_pos_14_satellite_nav"], start=1):
        _, segs, _, sents = cached_wavs[cid]
        corrupt_seg = os.path.join(tmpdir, f"uneg_c{idx}_corrupt.wav")
        sr = 24000
        if idx % 2 == 1:
            arr = np.zeros(int(2.0 * sr), dtype=np.int16)
        else:
            rng = np.random.default_rng(100 + idx)
            arr = (rng.normal(0, 0.03, int(2.0 * sr)) * 32767).astype(np.int16)
        with wave.open(corrupt_seg, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(arr.tobytes())
        out_wav = os.path.join(tmpdir, f"uneg_c{idx}_full.wav")
        new_t = _concat_wavs([segs[0], corrupt_seg], out_wav)
        for i, tt in enumerate(new_t):
            tt["tts_hi"] = sents[i]
        _run_neg(f"uneg_c{idx}_corrupt_seg", "corrupted_unintelligible_segment", out_wav, sents, new_t)

    # Group D (6): trailing speech & repeated sentence
    for idx, cid in enumerate(["unseen_pos_01_ocean_cable", "unseen_pos_05_history_1969", "unseen_pos_11_road_highway", "unseen_pos_17_book_fair", "unseen_pos_19_bridge_rail", "unseen_pos_20_cloud_free"], start=1):
        _, segs, _, sents = cached_wavs[cid]
        out_wav = os.path.join(tmpdir, f"uneg_d{idx}.wav")
        if idx <= 3:
            new_t = _concat_wavs([segs[0], segs[1], segs[0]], out_wav)
            orig_t = new_t[:2]
            for i, tt in enumerate(orig_t):
                tt["tts_hi"] = sents[i]
            _run_neg(f"uneg_d{idx}_trailing_speech", "unexpected_trailing_speech", out_wav, sents, orig_t)
        else:
            new_t = _concat_wavs([segs[0], segs[0]], out_wav)
            for tt in new_t:
                tt["tts_hi"] = sents[0]
            _run_neg(f"uneg_d{idx}_repeated_sentence", "repeated_phrase", out_wav, [sents[0], sents[0]], new_t)

    # Group E (6): truncated opening & truncated ending
    for idx, cid in enumerate(["unseen_pos_02_ai_coding", "unseen_pos_03_port_trade", "unseen_pos_06_rupee_gdp", "unseen_pos_08_chess_win", "unseen_pos_15_startup_fund", "unseen_pos_16_wildlife_tiger"], start=1):
        w0, _, t0, sents = cached_wavs[cid]
        dur = _wav_duration(w0)
        out_wav = os.path.join(tmpdir, f"uneg_e{idx}.wav")
        if idx <= 3:
            _slice_wav(w0, out_wav, start_sec=dur * 0.35, end_sec=dur)
            _run_neg(f"uneg_e{idx}_truncated_opening", "truncated_opening", out_wav, sents, t0)
        else:
            _slice_wav(w0, out_wav, start_sec=0.0, end_sec=dur * 0.60)
            _run_neg(f"uneg_e{idx}_truncated_ending", "truncated_ending", out_wav, sents, t0)

    pos_pass = sum(1 for r in pos_results if r["passed"])
    neg_rej = sum(1 for r in negative_cases if r["rejected_correctly"])
    neg_fa = len(negative_cases) - neg_rej
    pos_rate = round(100.0 * pos_pass / len(pos_results), 2)
    neg_fa_rate = round(100.0 * neg_fa / len(negative_cases), 2)

    summary = {
        "benchmark_version": "V2.3.4.2_GENUINELY_UNSEEN_FROZEN_VALIDATOR",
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

    print(f"\nUNSEEN SUMMARY: POS={pos_pass}/{len(pos_results)} ({pos_rate}%) | NEG_REJ={neg_rej}/{len(negative_cases)} | NEG_FA={neg_fa} ({neg_fa_rate}%) | MET={summary['acceptance_criteria_met']}", flush=True)
    shutil.rmtree(tmpdir, ignore_errors=True)
    if not summary["acceptance_criteria_met"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
