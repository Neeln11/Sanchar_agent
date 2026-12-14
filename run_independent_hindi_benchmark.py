"""
Stage 0.2 Independent Language & Pronunciation Benchmark (Task 7):
- 20 previously unseen valid natural Hindi script cases
- 30 previously unseen defective script cases (10 defect categories x 3)
- 10 pronunciation-risk sentence cases with real IndicF5 + IndicConformer audio validation
"""

import json
import os
import sys
import tempfile
import time

os.environ.setdefault("TFE_FORCE_CPU", "1")

import hindi_language_gate as hlg
import segment_narration_recovery as snr

OUT_DIR = os.path.join("reports", "v3_stage02_hindi_quality")
OUT_JSON = os.path.join(OUT_DIR, "INDEPENDENT_LANGUAGE_BENCHMARK.json")

# 20 previously unseen valid natural Hindi script cases (none tuned on)
UNSEEN_VALID_CASES = [
    ("v01", "भारतीय अंतरिक्ष एजेंसी ने मौसम की सटीक जानकारी देने वाला नया उपग्रह सफलतापूर्वक कक्षा में स्थापित किया। इससे किसानों और मछुआरों को समय पर चेतावनी मिल सकेगी।", "", []),
    ("v02", "देश के कई शहरों में अब इलेक्ट्रिक बसों की संख्या तेजी से बढ़ाई जा रही है। इसका मुख्य उद्देश्य हवा की गुणवत्ता सुधारना और ईंधन खर्च कम करना है।", "", []),
    ("v03", "समुद्र के अंदर पाई जाने वाली मूंगे की चट्टानें लाखों समुद्री जीवों को सुरक्षित घर देती हैं। बढ़ते तापमान से इन्हें बचाने के लिए वैज्ञानिक लगातार काम कर रहे हैं।", "", []),
    ("v04", "ग्रामीण इलाकों में सौर ऊर्जा से चलने वाले छोटे कोल्ड स्टोरेज किसानों की फसल खराब होने से बचा रहे हैं। इससे उनकी आमदनी में भी सुधार हो रहा है।", "", []),
    ("v05", "पुस्तकालय में बैठकर नियमित किताबें पढ़ने से बच्चों की एकाग्रता और शब्द भंडार दोनों मजबूत होते हैं। स्कूल अब हर सप्ताह पढ़ने के लिए अलग समय दे रहे हैं।", "", []),
    ("v06", "शहर की पुरानी झील की सफाई के बाद अब वहां प्रवासी पक्षी फिर से लौटने लगे हैं। स्थानीय नागरिकों ने भी पानी को साफ रखने का संकल्प लिया है।", "", []),
    ("v07", "नए डिजिटल भुगतान तंत्र से छोटे दुकानदारों को बिना नकदी के तुरंत पैसे मिल जाते हैं। इससे रोज के लेनदेन का हिसाब रखना भी आसान हो गया है।", "", []),
    ("v08", "पहाड़ी क्षेत्रों में भूस्खलन का खतरा कम करने के लिए सड़कों के किनारे मजबूत दीवारें बनाई जा रही हैं। मानसून से पहले सुरक्षा जांच भी पूरी कर ली गई है।", "", []),
    ("v09", "सरकारी अस्पतालों में अब ऑनलाइन पंजीकरण शुरू होने से मरीजों को लंबी कतार में नहीं लगना पड़ता है। बुजुर्गों के लिए अलग सहायता केंद्र भी बनाया गया है।", "", []),
    ("v10", "बारिश के पानी को जमीन के भीतर बचाने के लिए कई आवासीय सोसाइटियों ने नए गड्ढे तैयार किए हैं। इससे गर्मियों में भूजल स्तर बनाए रखने में मदद मिलेगी।", "", []),
    ("v11", "भारतीय रेलवे ने प्रमुख मार्गों पर यात्रियों की सुविधा के लिए अतिरिक्त विशेष गाड़ियां चलाने का फैसला किया है। टिकट बुकिंग के नियम भी पहले से सरल बनाए गए हैं।", "", []),
    ("v12", "विज्ञान प्रदर्शनी में छात्रों ने कचरे से खाद बनाने वाला एक सरल और सस्ता मॉडल पेश किया। निर्णायकों ने इस व्यावहारिक प्रयोग की काफी सराहना की।", "", []),
    ("v13", "नीम और तुलसी जैसे औषधीय पौधों की खेती अब कई जिलों में किसानों के लिए नया विकल्प बन रही है। कम पानी में भी ये फसलें अच्छी पैदावार देती हैं।", "", []),
    ("v14", "मेट्रो स्टेशन के बाहर साइकिल किराए पर देने की सुविधा शुरू होने से दफ्तर जाने वालों का समय बच रहा है। इससे मुख्य सड़कों पर जाम भी कम हुआ है।", "", []),
    ("v15", "समुद्री कछुओं के संरक्षण के लिए तटवर्ती गांवों के युवाओं ने रात में निगरानी दल बनाया है। उनकी मेहनत से इस साल हजारों अंडे सुरक्षित बचाए गए।", "", []),
    ("v16", "छोटे कारीगरों को सीधे ग्राहकों से जोड़ने के लिए शहर में एक साप्ताहिक हस्तशिल्प बाजार लगाया गया है। यहां मिट्टी के बर्तन और हाथ से बुने कपड़े खूब पसंद किए जा रहे हैं।", "", []),
    ("v17", "नदी पर नया पुल बन जाने से दोनों किनारों के बीस गांवों का सीधा संपर्क जुड़ गया है। अब बच्चों को स्कूल पहुंचने में पहले से आधा समय लगता है।", "", []),
    ("v18", "खुली हवा में रोज तीस मिनट पैदल चलने से दिल की सेहत मजबूत रहती है और तनाव भी घटता है। चिकित्सक हर उम्र के लोगों को यह आदत अपनाने की सलाह देते हैं।", "", []),
    ("v19", "स्थानीय पंचायत ने गांव के हर घर तक नल से साफ पानी पहुंचाने का काम पूरा कर लिया है। महिलाओं को अब दूर से पानी लाने की परेशानी नहीं उठानी पड़ती है।", "", []),
    ("v20", "मौसम विभाग ने अगले दो दिनों में तटीय इलाकों में तेज हवाएं चलने का अनुमान जताया है। प्रशासन ने मछुआरों से समुद्र में न जाने की अपील की है।", "", []),
]

# 30 previously unseen defective cases across 10 categories (3 each)
UNSEEN_DEFECTIVE_CASES = [
    # 1. Broken sentences
    ("d01_broken", "और नई सड़क बनने से गांव के लोगों को लाभ।", "", [], "broken_sentence"),
    ("d02_broken", "स्कूल में कंप्यूटर लैब। की स्थापना की गई।", "", [], "broken_sentence"),
    ("d03_broken", "तेज बारिश के कारण निचले इलाकों में पानी। भर गया है।", "", [], "broken_sentence"),
    # 2. Wrong grammar (gender/number mismatch)
    ("d04_grammar", "छोटी लड़की स्कूल से घर जल्दी आया और किताबें मेज पर रख दीं।", "", [], "wrong_grammar"),
    ("d05_grammar", "सभी बच्चे मैदान में खुशी से क्रिकेट खेलता है और शोर मचाता है।", "", [], "wrong_grammar"),
    ("d06_grammar", "नई सरकारी योजनाएं पिछले महीने ग्रामीण इलाकों में शुरू हुआ था।", "", [], "wrong_grammar"),
    # 3. Repeated words and clauses
    ("d07_repeat", "किसानों को समय पर खाद और और बीज उपलब्ध कराने की व्यवस्था की गई है।", "", [], "repeated_words"),
    ("d08_repeat", "नया पुल शुरू हो गया है। नया पुल शुरू हो गया है।", "", [], "repeated_clause"),
    ("d09_repeat", "शहर में यातायात सुधारने के लिए में में नई पहल शुरू हुई है।", "", [], "repeated_words"),
    # 4. Literal translations / calques
    ("d10_calque", "नगर निगम ने सड़कों की मरम्मत सुनिश्चित करने के लिए तेजी से काम शुरू किया है।", "", [], "literal_translation"),
    ("d11_calque", "ग्रामीण क्षेत्रों में विकास कार्यों को सुनिश्चित करने की अपील की गई है।", "", [], "literal_translation"),
    ("d12_calque", "इस विषय के संदर्भ में प्रभावी ढंग से नई नीति लागू की जा रही है।", "", [], "literal_translation"),
    # 5. Incorrect punctuation
    ("d13_punct", "वैज्ञानिकों ने समुद्र के तापमान, चालीस प्रतिशत बढ़ने की चेतावनी दी है।", "", [], "incorrect_punctuation"),
    ("d14_punct", "शहर में नई मेट्रो लाइन शुरू हुई; और यात्रियों का समय बचा।", "", [], "incorrect_punctuation"),
    ("d15_punct", "आज सुबह से ही पूरे इलाके में हल्की बारिश हो रही है", "", [], "incorrect_punctuation"),
    # 6. Wrong names (required entity missing/altered)
    ("d16_name", "तमिलनाडु के मदुरै में नया जल शोधन केंद्र शुरू किया गया है।", "आंध्र प्रदेश के नेल्लोर में नया जल शोधन केंद्र शुरू किया गया है।", ["नेल्लोर"], "wrong_name"),
    ("d17_name", "बड़े भाई का नाम मोहन था जो हर काम जल्दबाजी में करता था।", "बड़े भाई का नाम आरव था जो हर काम जल्दबाजी में करता था।", ["आरव"], "wrong_name"),
    ("d18_name", "ऑक्सफोर्ड विश्वविद्यालय के अध्ययन में बाढ़ का खतरा घटने की बात कही गई है।", "लीड्स विश्वविद्यालय के अध्ययन में बाढ़ का खतरा घटने की बात कही गई है।", ["लीड्स"], "wrong_name"),
    # 7. Changed numbers
    ("d19_num", "नए पुल से बीस गांवों का सीधा संपर्क जुड़ गया है और सफर आसान हुआ है।", "नए पुल से तीस गांवों का सीधा संपर्क जुड़ गया है।", [], "changed_number"),
    ("d20_num", "हवाई किराए में पिछले साल के मुकाबले पचास प्रतिशत की बढ़ोतरी दर्ज की गई है।", "हवाई किराए में पिछले साल के मुकाबले छप्पन प्रतिशत की बढ़ोतरी हुई है।", [], "changed_number"),
    ("d21_num", "जल निकासी परियोजना की कुल लागत छत्तीस लाख रुपये तय की गई है।", "जल निकासी परियोजना की कुल लागत बत्तीस लाख रुपये तय की गई है।", [], "changed_number"),
    # 8. Changed negation
    ("d22_neg", "मरीजों को अस्पताल में पंजीकरण के लिए लंबी कतार में लगना पड़ता है।", "मरीजों को अस्पताल में पंजीकरण के लिए लंबी कतार में नहीं लगना पड़ता है।", [], "changed_negation"),
    ("d23_neg", "प्रशासन ने मछुआरों से तेज हवाओं के बीच समुद्र में जाने की अपील की है।", "प्रशासन ने मछुआरों से तेज हवाओं के बीच समुद्र में न जाने की अपील की है।", [], "changed_negation"),
    ("d24_neg", "अध्ययन के अनुसार जंगल बचाने से बाढ़ का खतरा कम नहीं हो सकता है।", "अध्ययन के अनुसार जंगल बचाने से बाढ़ का खतरा कम हो सकता है।", [], "changed_negation"),
    # 9. Unsupported factual claims / missing required entities
    ("d25_unsup", "इस परियोजना में साठ करोड़ रुपये की अतिरिक्त राशि भी मंजूर की गई है।", "इस परियोजना में बत्तीस लाख रुपये की राशि मंजूर की गई है।", [], "unsupported_claim"),
    ("d26_unsup", "सरकारी स्कूल के छात्रों को मुफ्त लैपटॉप और छात्रवृत्ति भी दी जाएगी।", "सरकारी स्कूल में नया पुस्तकालय और विज्ञान कक्ष खोला गया है।", ["पुस्तकालय"], "unsupported_claim"),
    ("d27_unsup", "यह रिपोर्ट भारतीय मौसम विज्ञान केंद्र द्वारा जारी नहीं की गई है।", "यह रिपोर्ट स्काईमेट मौसम केंद्र द्वारा जारी की गई है।", ["स्काईमेट"], "unsupported_claim"),
    # 10. Excessively formal or unnatural spoken Hindi / broken URL leftover
    ("d28_unnat", "पर मुफ्त कुंजी बनाएं और नए मॉडल को कम समय में जांचें।", "", [], "unnatural_fragment"),
    ("d29_unnat", "आप https://example.com पर जाकर पूरी जानकारी देख सकते हैं।", "", [], "raw_url_in_script"),
    ("d30_unnat", "तेज बारिश के बाद सड़कें जलमग्न हो गईं... और यातायात रुक गया।", "", [], "ellipsis_in_narration"),
]

# 10 pronunciation-risk sentences (separated representations + real IndicF5 + IndicConformer validation)
PRONUNCIATION_AUDIO_CASES = [
    ("p01", "गांव के विकास के लिए स्थानीय जनप्रतिनिधियों से तेजी से काम करने की अपील की गई।"),
    ("p02", "आंध्र प्रदेश के नेल्लोर में बत्तीस लाख रुपये की नई ड्रेनेज परियोजना शुरू हुई।"),
    ("p03", "नेल्लोर अर्बन डेवलपमेंट अथॉरिटी ने कोम्मलापुडी गांव में इस कार्यक्रम का आयोजन किया।"),
    ("p04", "ब्रिटेन के खोए हुए रेनफॉरेस्ट को फिर से लगाना बाढ़ के खतरे को कम कर सकता है।"),
    ("p05", "जंगलों की पूर्ण पुनर्स्थापना से नदी का तेज बहाव चालीस प्रतिशत घट सकता है।"),
    ("p06", "वैज्ञानिकों ने पुराने जंगलों को फिर से पुनर्स्थापित करने में निवेश की सलाह दी है।"),
    ("p07", "इस साल घरेलू एकतरफा एयरफेयर पिछले साल की तुलना में छप्पन प्रतिशत बढ़ गया है।"),
    ("p08", "अपने कोडिंग प्रोजेक्ट के लिए ग्रोक क्लाउड पर मुफ्त खाता बनाकर काम शुरू करें।"),
    ("p09", "आप इस मंच पर व्हिस्पर मॉडल्स को बहुत कम लेटेंसी में जांच सकते हैं।"),
    ("p10", "मुफ्त योजना में रोजाना टोकन और आरपीएम कैप तय हैं जबकि प्रोडक्शन स्केल के लिए पेड योजना है।"),
]


def main(run_audio=True):
    os.makedirs(OUT_DIR, exist_ok=True)
    valid_results = []
    for cid, text, ev, ents in UNSEEN_VALID_CASES:
        res = hlg.evaluate_hindi_script_quality(text, evidence_text=ev, required_entities=ents, allow_llm_eval=False)
        valid_results.append({"id": cid, "passed": res["passed"], "defects": res["defects"], "devanagari_ratio": res["devanagari_ratio"]})

    def_results = []
    for cid, text, ev, ents, cat in UNSEEN_DEFECTIVE_CASES:
        res = hlg.evaluate_hindi_script_quality(text, evidence_text=ev, required_entities=ents, allow_llm_eval=False)
        def_results.append({
            "id": cid,
            "category": cat,
            "rejected_correctly": (not res["passed"]),
            "defects": res["defects"],
        })

    audio_results = []
    if run_audio:
        with tempfile.TemporaryDirectory(prefix="s02_ind_audio_") as tmpdir:
            for pid, raw_text in PRONUNCIATION_AUDIO_CASES:
                t0 = time.time()
                reps = hlg.build_script_representations(raw_text, factual_script=raw_text, simplify=True)
                lang_res = hlg.evaluate_hindi_script_quality(reps["display_hi"], allow_llm_eval=False)
                out_wav = os.path.join(tmpdir, f"{pid}.wav")
                rec_res = snr.synthesize_and_recover_segments(
                    raw_segments=[reps["tts_hi"]],
                    work_dir=os.path.join(tmpdir, f"{pid}_segs"),
                    out_full_wav=out_wav,
                    nfe_step=8,
                    max_repairs_per_segment=2,
                    max_episode_repairs=2,
                    max_episode_runtime_sec=240,
                )
                seg0 = (rec_res.get("segments") or [{}])[0]
                val0 = seg0.get("validation") or {}
                audio_results.append({
                    "id": pid,
                    "original_input": raw_text,
                    "display_hi": reps["display_hi"],
                    "tts_hi": reps["tts_hi"],
                    "language_passed": lang_res["passed"],
                    "language_defects": lang_res["defects"],
                    "acoustic_passed": rec_res["passed"],
                    "asr_transcript": val0.get("transcript"),
                    "similarity": (val0.get("metrics") or {}).get("similarity"),
                    "wer": (val0.get("metrics") or {}).get("wer"),
                    "retries": rec_res.get("retry_count"),
                    "elapsed_sec": round(time.time() - t0, 2),
                    "note": "ASR similarity measures intelligibility; human listening required for final pronunciation approval.",
                })

    valid_passed = sum(1 for r in valid_results if r["passed"])
    def_rejected = sum(1 for r in def_results if r["rejected_correctly"])
    audio_lang_ok = sum(1 for r in audio_results if r["language_passed"])
    audio_ac_ok = sum(1 for r in audio_results if r["acoustic_passed"])

    payload = {
        "benchmark": "Stage 0.2 Independent Language & Pronunciation Benchmark",
        "valid_cases_total": len(valid_results),
        "valid_cases_passed": valid_passed,
        "valid_acceptance_pct": round(100.0 * valid_passed / len(valid_results), 2),
        "defective_cases_total": len(def_results),
        "defective_cases_rejected": def_rejected,
        "defective_false_acceptance": len(def_results) - def_rejected,
        "pronunciation_audio_cases_total": len(audio_results),
        "pronunciation_language_passed": audio_lang_ok,
        "pronunciation_acoustic_passed": audio_ac_ok,
        "valid_results": valid_results,
        "defective_results": def_results,
        "pronunciation_audio_results": audio_results,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(
        f"BENCHMARK SUMMARY: valid={valid_passed}/{len(valid_results)} ({payload['valid_acceptance_pct']}%), "
        f"defective_rejected={def_rejected}/{len(def_results)} (false_accept={payload['defective_false_acceptance']}), "
        f"audio_lang={audio_lang_ok}/{len(audio_results)}, audio_ac={audio_ac_ok}/{len(audio_results)}"
    )


if __name__ == "__main__":
    main(run_audio=("--no-audio" not in sys.argv))
