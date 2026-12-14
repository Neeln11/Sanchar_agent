"""
Stage 0 Task 4: CPU-Only Long-Form Hindi TTS + ASR Benchmark.
Generates four original Hindi compositions using authorized IndicF5 narrator voice:
  1. sci_60s   (~60s Hindi science explanation)
  2. facts_60s (~60s Hindi amazing-facts story)
  3. moral_180s (~180s original Hindi children's moral story)
  4. adv_180s   (~180s original Hindi educational adventure)
Supports --cases sci_60s,facts_60s,moral_180s,adv_180s for local or cloud matrix execution.
Outputs JSON metrics to reports/v3_stage0_final_acceptance/LONGFORM_BENCHMARK_<tag>.json
and private WAVs to reports/v3_stage0_final_acceptance/private_audio/ (gitignored).
"""

import argparse
import json
import os
import platform
import sys
import time
import wave
import numpy as np

os.environ.setdefault("TFE_FORCE_CPU", "1")
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"), override=True)

import acoustic_validator as av
import content_brain as cb
import indic_audio_models as iam

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "reports", "v3_stage0_final_acceptance")
PRIV_DIR = os.path.join(OUT_DIR, "private_audio")

COMPOSITIONS = {
    "sci_60s": {
        "title": "समुद्र के नीचे इंटरनेट कैसे काम करता है?",
        "target_sec": 60,
        "segments": [
            "क्या आपने कभी सोचा है कि दूसरे देश की वेबसाइट आपके फोन पर एक सेकंड में कैसे खुल जाती है?",
            "दुनिया का लगभग सारा इंटरनेट डेटा अंतरिक्ष के उपग्रहों से नहीं बल्कि समुद्र के नीचे बिछी केबल से जाता है।",
            "इन खास तारों को सबमरीन फाइबर ऑप्टिक केबल कहा जाता है जो हजारों किलोमीटर लंबी होती हैं।",
            "तांबे के तारों के बजाय इनके अंदर बाल जितने पतले कांच के रेशे होते हैं जो रोशनी से डेटा भेजते हैं।",
            "प्रकाश की किरणें इन रेशों के भीतर बिना रुके लाखों संकेतों को एक महाद्वीप से दूसरे महाद्वीप तक ले जाती हैं।",
            "समुद्र की गहराई में आठ किलोमीटर नीचे इन केबलों को कई सुरक्षा परतों और स्टील के तारों से ढका जाता है।",
            "खास जहाज महीनों तक समुद्र में रहकर इन केबलों को बिछाते हैं और खराब होने पर उनकी मरम्मत करते हैं।",
            "हर कुछ किलोमीटर पर लगे रिपीटर प्रकाश के संकेतों को फिर से मजबूत बनाते हैं ताकि गति कम न हो।",
            "इसी अद्भुत तकनीक की वजह से हम घर बैठे दुनिया भर के वीडियो, खबरें और ज्ञान तुरंत देख पाते हैं।",
        ],
    },
    "facts_60s": {
        "title": "प्रकृति के तीन अद्भुत वैज्ञानिक रहस्य",
        "target_sec": 60,
        "segments": [
            "हमारी पृथ्वी और अंतरिक्ष में ऐसी कई अद्भुत बातें छिपी हैं जिन पर पहली बार में विश्वास करना कठिन लगता है।",
            "सबसे पहले बात करते हैं शुक्र ग्रह की, जहां एक दिन उसके अपने एक साल से भी बड़ा होता है।",
            "शुक्र ग्रह सूर्य की परिक्रमा करने में कम समय लेता है, लेकिन अपनी धुरी पर बहुत धीरे घूमता है।",
            "दूसरा रोचक तथ्य समुद्र में रहने वाले ऑक्टोपस के बारे में है जिसके शरीर में एक नहीं बल्कि तीन दिल होते हैं।",
            "इनमें से दो दिल उसके गलफड़ों तक खून पहुंचाते हैं और तीसरा दिल पूरे शरीर में रक्त का प्रवाह संभालता है।",
            "इतना ही नहीं, ऑक्टोपस के खून का रंग भी लाल नहीं बल्कि तांबे आधारित प्रोटीन के कारण नीला होता है।",
            "तीसरा आश्चर्य पेड़ों की दुनिया से जुड़ा है जहां जंगल के पेड़ जमीन के नीचे जड़ों से जुड़े रहते हैं।",
            "सूक्ष्म कवक के इस जाल के जरिए बड़े पेड़ कमजोर पौधों को पोषक तत्व और पानी भेजकर उनकी मदद करते हैं।",
            "विज्ञान हमें हर दिन सिखाता है कि प्रकृति की हर रचना के पीछे एक गहरा और सुंदर नियम काम करता है।",
        ],
    },
    "moral_180s": {
        "title": "मिट्टी का घड़ा और दो नन्हे बीज (मूल हिंदी बाल कथा)",
        "target_sec": 180,
        "segments": [
            "सुंदरपुर गांव के किनारे एक शांत बगीचे में बूढ़े माली काका अपने दो नन्हे पोतों के साथ रहते थे।",
            "एक सुबह काका ने दोनों बच्चों को मिट्टी के दो छोटे घड़े और आम के दो ताजे बीज दिए।",
            "बड़े भाई का नाम आरव था जो हर काम में बहुत जल्दबाजी करता था और तुरंत फल देखना चाहता था।",
            "छोटी बहन मीरा शांत स्वभाव की थी और हर बात को ध्यान से सुनकर धैर्य के साथ काम करती थी।",
            "काका ने कहा कि जो बच्चा अपने बीज की सही देखभाल करेगा, उसके आंगन में सबसे मीठे आम लगेंगे।",
            "दोनों बच्चों ने अपने घड़ों में नरम मिट्टी भरी और बड़े उत्साह से आम के बीज अंदर दबा दिए।",
            "अगले ही दिन आरव ने देखा कि मिट्टी के ऊपर कोई पौधा नहीं निकला है तो वह बहुत निराश हो गया।",
            "उसने सोचा कि शायद बीज को और ज्यादा पानी और धूप की जरूरत है, इसलिए उसने पूरा लोटा पानी उड़ेल दिया।",
            "तीसरे दिन भी जब अंकुर नहीं फूटा तो आरव ने गुस्से में आकर उंगली से मिट्टी खोदकर बीज बाहर निकाल दिया।",
            "बार-बार मिट्टी खोदने और ज्यादा पानी डालने से बेचारे बीज की नन्ही जड़ टूट गई और वह मुरझा गया।",
            "दूसरी तरफ मीरा हर सुबह केवल दो चम्मच ताजा पानी देती और घड़े को हल्की सुबह की धूप में रखती थी।",
            "एक सप्ताह बीतने के बाद मीरा ने देखा कि मिट्टी को चीरकर एक छोटा सा हरा अंकुर बाहर झांक रहा है।",
            "मीरा खुशी से उछल पड़ी और उसने दादाजी को बुलाकर वह नन्हा सा चमकदार पत्ता दिखाया।",
            "काका मुस्कुराए और बोले कि प्रकृति कभी जल्दबाजी नहीं करती, वह समय आने पर ही अपना जादू दिखाती है।",
            "आरव को अपनी गलती का अहसास हुआ और उसने बहन से पूछा कि वह अब दोबारा शुरुआत कैसे कर सकता है।",
            "मीरा ने प्यार से अपना दूसरा सुरक्षित रखा हुआ बीज भाई को दिया और उसे धैर्य रखने की सलाह दी।",
            "इस बार आरव ने कोई जल्दबाजी नहीं की और रोज नियमित रूप से सीमित पानी और देखभाल करता रहा।",
            "कुछ महीनों बाद दोनों बच्चों के आंगन में दो मजबूत और हरे-भरे आम के पौधे लहलहाने लगे।",
            "गर्मियों के मौसम में जब उन पेड़ों पर पहली बार पीले मीठे आम लगे तो पूरा परिवार खुशी से झूम उठा।",
            "दादाजी ने समझाया कि जीवन में सफलता भी बीज की तरह होती है जिसे रोज थोड़ी मेहनत और धैर्य चाहिए।",
            "अगर हम बिना रुके ईमानदारी से काम करते रहें तो एक दिन बड़े से बड़ा सपना भी सच हो सकता है।",
            "तब से गांव के सभी बच्चे मीरा और आरव की तरह धैर्य और लगन से अपने काम करने लगे।",
            "इस प्यारी कहानी से हमें सीख मिलती है कि धैर्य और निरंतर प्रयास ही किसी भी बड़े लक्ष्य की सच्ची कुंजी हैं।",
        ],
    },
    "adv_180s": {
        "title": "तारा और नीले जंगल की सौर नाव (मूल शैक्षिक साहसिक कथा)",
        "target_sec": 180,
        "segments": [
            "हिमालय की तलहटी में बसे नीलपुर गांव की ग्यारह साल की तारा को विज्ञान के नए प्रयोग करने का बहुत शौक था।",
            "उसके गांव के पास एक चौड़ी नीली नदी बहती थी जिसके उस पार पुराने औषधीय पौधों का जंगल था।",
            "बरसात के दिनों में लकड़ी का छोटा पुल टूट जाने से गांव के लोगों का उस पार जाना मुश्किल हो गया था।",
            "तारा ने अपने स्कूल के विज्ञान शिक्षक की मदद से एक छोटी सौर ऊर्जा चालित नाव बनाने का फैसला किया।",
            "उसने सबसे पहले पुराने डिब्बों और हल्की लकड़ी को जोड़कर नाव का मजबूत ढांचा तैयार किया।",
            "इसके बाद उसने छत पर रखे एक छोटे सौर पैनल को पुरानी मोटर और छोटे पंखे से सावधानीपूर्वक जोड़ा।",
            "पहले परीक्षण में जब तारा ने नाव को तालाब में उतारा तो वह सीधी चलने के बजाय गोल-गोल घूमने लगी।",
            "तारा घबराई नहीं, उसने ध्यान से देखा कि नाव के पीछे संतुलन रखने वाली पतवार सही कोण पर नहीं लगी थी।",
            "उसने गणित के कोण मापकर पतवार को बिल्कुल बीच में लगाया और मोटर के तारों की दिशा भी ठीक की।",
            "अगली सुबह जब सूरज की तेज किरणें सौर पैनल पर पड़ीं तो नाव बिना किसी ईंधन या शोर के आगे बढ़ चली।",
            "नदी के बीच में तेज बहाव आया, लेकिन तारा ने पहले से ही संतुलन के लिए नीचे वजन लगा रखा था।",
            "यह देखकर नदी किनारे खड़े सभी गांव वाले और बच्चे तालियां बजाकर तारा का उत्साह बढ़ाने लगे।",
            "नदी के उस पार पहुंचकर तारा और उसके मित्रों ने दुर्लभ जड़ी-बूटियों के नमूने और सूखी पत्तियां इकट्ठी कीं।",
            "वापसी में अचानक काले बादल छा गए और धूप कम होने से नाव की गति धीरे-धीरे कम होने लगी।",
            "तभी तारा ने अपनी पहले से चार्ज की हुई छोटी बैकअप बैटरी का स्विच चालू कर दिया जो उसने आपात स्थिति के लिए लगाई थी।",
            "बैटरी की मदद से नाव सुरक्षित रूप से वापस गांव के किनारे आ गई और सभी ने राहत की सांस ली।",
            "शाम को स्कूल में तारा ने समझाया कि सौर ऊर्जा और बैटरी भंडारण मिलकर बिना प्रदूषण के काम कर सकते हैं।",
            "गांव के मुखिया ने तारा की सूझबूझ की सराहना की और बच्चों के लिए एक नई विज्ञान प्रयोगशाला बनवाने की घोषणा की।",
            "तारा ने सीखा कि असफलता केवल एक संकेत है जो हमें अपनी गलती सुधारकर बेहतर डिजाइन बनाने का रास्ता दिखाती है।",
            "सही प्रश्न पूछने, नाप-तौल करने और बार-बार प्रयोग करने से कठिन से कठिन समस्या का समाधान निकल सकता है।",
            "आज नीलपुर गांव के बच्चे कचरे से नई मशीनें बनाते हैं और अपने आसपास की समस्याओं को विज्ञान से हल करते हैं।",
            "तारा की यह सौर नाव हमें याद दिलाती है कि जिज्ञासा और वैज्ञानिक सोच से हर चुनौती एक नया अवसर बन सकती है।",
        ],
    },
}


def _get_peak_rss_mb():
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        return None


def _analyze_wav(wav_path):
    with wave.open(wav_path, "rb") as w:
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16)
    dur = len(arr) / float(sr)
    clipped = int(np.sum(np.abs(arr) >= 32700))
    # Detect silence runs > 1.5s (RMS < 150 in 100ms windows)
    win = max(1, int(0.1 * sr))
    max_sil_run = 0.0
    cur_run = 0.0
    for i in range(0, len(arr) - win, win):
        rms = float(np.sqrt(np.mean(arr[i:i + win].astype(np.float64) ** 2)))
        if rms < 150.0:
            cur_run += 0.1
            max_sil_run = max(max_sil_run, cur_run)
        else:
            cur_run = 0.0
    return {"duration_sec": round(dur, 2), "clipped_samples": clipped, "max_silence_sec": round(max_sil_run, 2)}


def _concat_wavs(seg_wavs, out_wav):
    sr = 24000
    chunks = []
    timings = []
    cur = 0.0
    for idx, wp in enumerate(seg_wavs):
        with wave.open(wp, "rb") as w:
            sr = w.getframerate()
            arr = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        dur = len(arr) / float(sr)
        chunks.append(arr)
        timings.append({"sentence_id": idx, "start": round(cur, 3), "end": round(cur + dur, 3)})
        cur += dur
        if idx < len(seg_wavs) - 1:
            chunks.append(np.zeros(int(0.15 * sr), dtype=np.int16))
            cur += 0.15
    chunks.append(np.zeros(int(0.35 * sr), dtype=np.int16))
    full = np.concatenate(chunks)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(full.tobytes())
    return timings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default="sci_60s,facts_60s,moral_180s,adv_180s")
    parser.add_argument("--tag", default="local")
    parser.add_argument("--save-wavs", action="store_true")
    parser.add_argument("--allow-failures", action="store_true")
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    if args.save_wavs:
        os.makedirs(PRIV_DIR, exist_ok=True)
    work_dir = PRIV_DIR if args.save_wavs else os.path.join(BASE_DIR, ".cache", "longform_tmp")
    os.makedirs(work_dir, exist_ok=True)

    case_ids = [c.strip() for c in args.cases.split(",") if c.strip() in COMPOSITIONS]
    nfe_step = int(os.environ.get("TFE_INDICF5_NFE", "8"))

    t_cold0 = time.time()
    iam.get_indicf5_tts()
    tts_load_sec = round(time.time() - t_cold0, 2)
    peak_ram_mb = _get_peak_rss_mb() or 0.0

    results = []
    synth_artifacts = []
    for cid in case_ids:
        cfg = COMPOSITIONS[cid]
        clean_segs = [cb.sanitize_tts_hindi(s) for s in cfg["segments"]]
        seg_wavs = []
        t_syn0 = time.time()
        for idx, s in enumerate(clean_segs):
            sw = os.path.join(work_dir, f"{cid}_seg{idx:02d}.wav")
            iam.synthesize_hindi_wav(s, sw, nfe_step=nfe_step, require_commercial=True)
            seg_wavs.append(sw)
            peak_ram_mb = max(peak_ram_mb, _get_peak_rss_mb() or 0.0)
        synth_sec = round(time.time() - t_syn0, 2)
        full_wav = os.path.join(work_dir, f"{cid}_full.wav")
        timings = _concat_wavs(seg_wavs, full_wav)
        for idx, tt in enumerate(timings):
            tt["tts_hi"] = clean_segs[idx]
        with open(os.path.join(work_dir, f"{cid}_full_clean_segments.json"), "w", encoding="utf-8") as f:
            json.dump(timings, f, ensure_ascii=False, indent=2)
        import shutil
        shutil.copy2(full_wav, os.path.join(work_dir, f"{cid}_full_clean_voice.wav"))
        wstats = _analyze_wav(full_wav)
        synth_artifacts.append((cid, cfg["title"], clean_segs, full_wav, synth_sec, wstats))
        print(f"[TTS] {cid}: dur={wstats['duration_sec']}s synth={synth_sec}s rtf={round(synth_sec / max(0.1, wstats['duration_sec']), 2)}", flush=True)

    iam.unload_indicf5_tts()

    t_asr_cold0 = time.time()
    iam.get_indic_conformer_asr()
    asr_load_sec = round(time.time() - t_asr_cold0, 2)

    for cid, title, clean_segs, full_wav, synth_sec, wstats in synth_artifacts:
        t_asr0 = time.time()
        exp_script = " ".join(clean_segs)
        res = av.validate_rendered_audio(full_wav, exp_script, numerical_manifest=[])
        asr_sec = round(time.time() - t_asr0, 2)
        peak_ram_mb = max(peak_ram_mb, _get_peak_rss_mb() or 0.0)
        dur = wstats["duration_sec"]
        seg_results = res.get("segment_results") or []
        nm = av.compute_narration_metrics(exp_script, res.get("transcript", "")) if not seg_results else None
        row = {
            "case_id": cid,
            "title": title,
            "segment_count": len(clean_segs),
            "actual_duration_sec": dur,
            "tts_load_sec": tts_load_sec,
            "asr_load_sec": asr_load_sec,
            "synthesis_sec": synth_sec,
            "asr_validation_sec": asr_sec,
            "total_case_sec": round(synth_sec + asr_sec, 2),
            "synthesis_rtf": round(synth_sec / max(0.1, dur), 2),
            "peak_ram_mb": peak_ram_mb,
            "verdict": res.get("verdict"),
            "full_script_similarity": res.get("full_script_similarity"),
            "full_script_wer": res.get("full_script_wer"),
            "full_script_cer": res.get("full_script_cer"),
            "similarity": res.get("full_script_similarity"),
            "wer": res.get("full_script_wer"),
            "cer": res.get("full_script_cer"),
            "duplication_detected": res.get("duplication_detected"),
            "unintelligible_segments": res.get("unintelligible_segments"),
            "missing_numbers": res.get("missing_numbers"),
            "unexpected_numbers": res.get("unexpected_numbers"),
            "negation_mismatches": res.get("negation_mismatches"),
            "unexpected_trailing_speech": res.get("unexpected_trailing_speech"),
            "segment_results": seg_results,
            "clipped_samples": wstats["clipped_samples"],
            "max_silence_sec": wstats["max_silence_sec"],
            "wav_path": full_wav if args.save_wavs else None,
            "expected_script": exp_script,
            "raw_transcript": res.get("transcript"),
        }
        results.append(row)
        print(f"[ASR] {cid}: verdict={row['verdict']} wer={row['wer']} cer={row['cer']} sim={row['similarity']} asr={asr_sec}s", flush=True)

    iam.unload_indic_conformer_asr()
    out_json = os.path.join(OUT_DIR, f"LONGFORM_BENCHMARK_{args.tag}.json")
    all_passed = all(r.get("verdict") == "PASSED" for r in results)
    payload = {
        "tag": args.tag,
        "cpu_count": os.cpu_count(),
        "platform": platform.platform(),
        "nfe_step": nfe_step,
        "tts_load_sec": tts_load_sec,
        "asr_load_sec": asr_load_sec,
        "peak_ram_mb": peak_ram_mb,
        "all_passed": all_passed,
        "cases": results,
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("Saved", out_json, "all_passed=", all_passed, flush=True)
    if not all_passed and not args.allow_failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
