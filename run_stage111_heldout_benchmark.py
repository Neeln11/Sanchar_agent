"""
Stage 1.1.1 Frozen 60-Case Held-Out Benchmark:
- 20 fresh valid Hindi script cases
- 30 fresh defective Hindi script cases
- 10 real IndicF5 audio acoustic validation cases (5 valid + 5 negative mismatch cases)
Saves reports/v3_stage111_autonomous_reliability/FROZEN_HELDOUT_BENCHMARK.json
"""

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import acoustic_validator as av
import hindi_language_gate as hlg
import indic_audio_models as iam

OUT_DIR = os.path.join(ROOT, "reports", "v3_stage111_autonomous_reliability")
OUT_JSON = os.path.join(OUT_DIR, os.environ.get("STAGE111_BENCH_OUT", "FROZEN_HELDOUT_BENCHMARK.json"))

VALID_SCRIPTS = [
    ("hv01", "समुद्र का पानी खारा क्यों होता है? नदियां चट्टानों से खनिज लवण बहाकर समुद्र तक पहुंचाती हैं। लगातार वाष्पीकरण के कारण ये लवण वहीं जमा होते रहते हैं और पानी खारा हो जाता है।", "समुद्र का पानी खारा क्यों होता है?"),
    ("hv02", "तारे टिमटिमाते हुए क्यों दिखते हैं? तारों से आने वाला प्रकाश पृथ्वी के वायुमंडल की अलग-अलग परतों से गुजरता है। हवा के तापमान और घनत्व में बदलाव से प्रकाश हल्का मुड़ता रहता है।", "तारे टिमटिमाते क्यों दिखते हैं?"),
    ("hv03", "मधुमक्खियां छत्ता षट्कोण आकार में क्यों बनाती हैं? गणित के अनुसार यह आकार सबसे कम मोम में सबसे ज्यादा जगह देता है। इससे छत्ता हल्का होने के साथ मजबूत भी रहता है।", "मधुमक्खियां षट्कोण छत्ता क्यों बनाती हैं?"),
    ("hv04", "पेड़ों की पत्तियां पतझड़ में पीली क्यों पड़ जाती हैं? कम धूप के कारण पत्तियों में हरा क्लोरोफिल धीरे-धीरे टूटने लगता है। तब पत्तियों के भीतर मौजूद पीले और नारंगी रंग दिखाई देने लगते हैं।", "पत्तियां पतझड़ में पीली क्यों होती हैं?"),
    ("hv05", "बर्फ पानी के ऊपर क्यों तैरती है? पानी जमने पर इसके अणु एक खुली संरचना बना लेते हैं। इससे बर्फ का घनत्व तरल पानी से कम हो जाता है और वह तैरती रहती है।", "बर्फ पानी पर क्यों तैरती है?"),
    ("hv06", "बिजली पहले क्यों दिखती है और गरज बाद में क्यों सुनाई देती है? प्रकाश की गति ध्वनि की गति से बहुत अधिक होती है। इसलिए चमक तुरंत दिखती है और आवाज कुछ सेकंड बाद पहुंचती है।", "बिजली पहले और गरज बाद में क्यों?"),
    ("hv07", "नींद में हम सपने क्यों देखते हैं? वैज्ञानिक मानते हैं कि गहरी नींद के एक विशेष चरण में मस्तिष्क सक्रिय रहता है। इस दौरान पुरानी यादें और दिन के अनुभव नई तस्वीरों के रूप में जुड़ते हैं।", "नींद में सपने क्यों आते हैं?"),
    ("hv08", "इंसान को जम्हाई क्यों आती है? कई शोध बताते हैं कि यह मस्तिष्क को ठंडा रखने और सतर्कता बढ़ाने में मदद कर सकती है। हालांकि इसका एकमात्र निश्चित कारण अभी भी अध्ययन का विषय है।", "जम्हाई क्यों आती है?"),
    ("hv09", "प्याज काटते समय आंखों से आंसू क्यों आते हैं? प्याज की कोशिकाएं कटने पर हल्की गंध वाली गैस बाहर निकलती है। यह गैस आंखों की सतह पर नमी से मिलकर जलन पैदा करती है।", "प्याज काटने पर आंसू क्यों आते हैं?"),
    ("hv10", "बिल्लियां अंधेरे में आसानी से कैसे देख लेती हैं? उनकी आंखों के पीछे एक चमकदार परत होती है जो कम प्रकाश को वापस परावर्तित करती है। इससे उन्हें रात में रास्ता पहचानने में मदद मिलती है।", "बिल्लियां अंधेरे में कैसे देखती हैं?"),
    ("hv11", "मरुस्थल में रातें इतनी ठंडी क्यों होती हैं? वहां हवा में नमी और बादल बहुत कम होते हैं। इसलिए दिन में जमा हुई गर्मी सूरज ढलते ही तेजी से अंतरिक्ष में निकल जाती है।", "मरुस्थल में रातें ठंडी क्यों होती हैं?"),
    ("hv12", "ऊंट कई दिनों तक बिना पानी पिए कैसे जीवित रहता है? ऊंट के शरीर में पानी बचाने की अद्भुत क्षमता होती है। उसके कूबड़ में पानी नहीं बल्कि वसा जमा रहती है जो ऊर्जा देती है।", "ऊंट बिना पानी कैसे रहता है?"),
    ("hv13", "पहाड़ों पर खाना देर से क्यों पकता है? ऊंचाई बढ़ने पर वायुमंडलीय दबाव कम हो जाता है। कम दबाव में पानी सौ डिग्री से पहले ही उबलने लगता है इसलिए खाना पकने में समय लगता है।", "पहाड़ों पर खाना देर से क्यों पकता है?"),
    ("hv14", "ध्रुवीय क्षेत्रों में रात में आसमान रंगीन क्यों दिखता है? सूरज से आने वाले आवेशित कण पृथ्वी के चुंबकीय क्षेत्र से टकराते हैं। वायुमंडल की गैसों से मिलने पर वे हरे और गुलाबी रंग की रोशनी फैलाते हैं।", "आसमान रंगीन क्यों दिखता है?"),
    ("hv15", "हमारा दिमाग अधूरे काम ज्यादा क्यों याद रखता है? मनोविज्ञान में इसे जाइगार्निक प्रभाव की एक प्रवृत्ति के रूप में देखा जाता है। हर व्यक्ति पर यह असर समान नहीं होता।", "दिमाग अधूरे काम क्यों याद रखता है?"),
    ("hv16", "कॉफी पीने के बाद नींद कम क्यों आती है? कैफीन मस्तिष्क के उन संकेतों को कुछ समय के लिए रोक देता है जो थकान बताते हैं। इससे व्यक्ति थोड़ी देर तक ज्यादा सतर्क महसूस कर सकता है।", "कॉफी से नींद कम क्यों आती है?"),
    ("hv17", "समुद्री कछुए जन्म के बाद पानी की दिशा कैसे पहचानते हैं? वैज्ञानिकों के अनुसार वे चांद और तारों की रोशनी तथा समुद्र की सतह की चमक का उपयोग करते हैं। यह प्राकृतिक संकेत उन्हें सुरक्षित रास्ता दिखाता है।", "कछुए समुद्र की दिशा कैसे पहचानते हैं?"),
    ("hv18", "शीशे में हमारा चेहरा उल्टा क्यों दिखता है? वास्तव में दर्पण दाएं और बाएं को नहीं बल्कि आगे और पीछे की दिशा को पलटता है। इसी कारण हमें अक्षर और संकेत उल्टे प्रतीत होते हैं।", "शीशे में चेहरा उल्टा क्यों दिखता है?"),
    ("hv19", "बारिश के बाद मिट्टी से सौंधी खुशबू क्यों आती है? लंबे सूखे के बाद पानी की पहली बूंदें मिट्टी में मौजूद कुछ प्राकृतिक तत्वों को हवा में फैलाती हैं। यही हल्की गंध हमें ताजी और सुहानी लगती है।", "बारिश के बाद मिट्टी की खुशबू क्यों आती है?"),
    ("hv20", "चांद का एक ही हिस्सा हमें हमेशा क्यों दिखाई देता है? चंद्रमा अपनी धुरी पर घूमने में ठीक उतना ही समय लेता है जितना पृथ्वी का एक चक्कर लगाने में। इसलिए उसका दूसरा पक्ष हमसे छिपा रहता है।", "चांद का एक ही हिस्सा क्यों दिखता है?"),
]

DEFECTIVE_SCRIPTS = [
    ("hd01", "पृथ्वी घूमती है और और दिन रात होते हैं।", "", "DUPLICATED_ADJACENT_WORD"),
    ("hd02", "जंगलों की जंगलों को बचाना बहुत जरूरी है।", "", "ECHO_PHRASE_REPETITION"),
    ("hd03", "वैज्ञानिकों ने नए प्रयोग को फिर से फिर से दोहराया है।", "", "REPEATED_2GRAM"),
    ("hd04", "पर सूर्य की किरणें पृथ्वी तक पहुंचती हैं।", "", "LEADING_ORPHAN_CONJUNCTION"),
    ("hd05", "प्रकाश सीधा चलता है। की गति बहुत तेज होती है।", "", "PREMATURE_DANDA_BEFORE_POSTPOSITION"),
    ("hd06", "हवा में नमी मौजूद है। शामिल है।", "", "PREMATURE_DANDA_BEFORE_AUXILIARY"),
    ("hd07", "यह जानकारी https://example.com पर उपलब्ध है।", "", "RAW_URL_IN_HINDI_SCRIPT"),
    ("hd08", "समुद्र बहुत गहरा होता है… और रहस्य भी हैं।", "", "ELLIPSIS_IN_NARRATION"),
    ("hd09", "आकाश नीला होता है; रात में काला दिखता है।", "", "SEMICOLON_IN_SPOKEN_HINDI"),
    ("hd10", "इस परियोजना को सुनिश्चित करने की अपील की गई है।", "", "MACHINE_TRANSLATION_CALQUE"),
    ("hd11", "मुफ्त योजना में रोजाना टोकन की सीमा तय हैं।", "", "GRAMMAR_SINGULAR_PLURAL_MISMATCH"),
    ("hd12", "लोग अक्सर इस रहस्य के बारे में सवाल पूछता है।", "", "GRAMMAR_PLURAL_NUMBER_MISMATCH"),
    ("hd13", "लड़की कल स्कूल से घर गया।", "", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    ("hd14", "लड़का सुबह जल्दी उठकर बाजार गई।", "", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    ("hd15", "योजनाएं समय पर पूरी नहीं हुआ।", "", "GRAMMAR_PLURAL_FEMININE_MISMATCH"),
    ("hd16", "आज हमने विज्ञान के बारे में बहुत कुछ।", "", "INCOMPLETE_SENTENCE"),
    ("hd17", "नीला आसमान और गहरा समुद्र बहुत सुंदर है। नीला आसमान और गहरा समुद्र बहुत सुंदर है।", "", "DUPLICATED_SENTENCE"),
    ("hd18", "बहुत सुंदर सुबह के लिए आज एक नया दिन।", "", "MISSING_FINITE_VERB"),
    ("hd19", "यह शोध कहता है कि तापमान 40 प्रतिशत, है।", "", "BROKEN_COMMA_CLAUSE"),
    ("hd20", "हमारे पास आज आपके लिए यह खास जानकारी।", "", "MISSING_FINITE_VERB"),
    ("hd21", "क्या आपको यह तथ्य पसंद आया? शेयर करें।", "", "LOW_CONTENT_FRAGMENT"),
    ("hd22", "के अनुसार चांद पृथ्वी का उपग्रह है।", "", "LEADING_ORPHAN_POSTPOSITION"),
    ("hd23", "सौरमंडल में ग्रह होते हैं और और तारे भी चमकते हैं।", "", "DUPLICATED_ADJACENT_WORD"),
    ("hd24", "नदी का पानी नदी का पानी बहुत ठंडा होता है।", "", "REPEATED_3GRAM"),
    ("hd25", "यह मॉडल example.org/docs से डाउनलोड किया जाता है।", "", "RAW_URL_IN_HINDI_SCRIPT"),
    ("hd26", "विज्ञान हमें प्रकृति के रहस्य सिखाता है... आगे देखते हैं।", "", "ELLIPSIS_IN_NARRATION"),
    ("hd27", "छात्रों ने परीक्षा के लिए बहुत तैयारी करता है।", "", "GRAMMAR_PLURAL_NUMBER_MISMATCH"),
    ("hd28", "कहते हैं कि समय किसी के लिए रुकता नहीं; यह सच है।", "", "SEMICOLON_IN_SPOKEN_HINDI"),
    ("hd29", "पहाड़ों की पहाड़ों पर बर्फ बहुत जल्दी जमती है।", "", "ECHO_PHRASE_REPETITION"),
    ("hd30", "विकास कार्यों को सुनिश्चित करने की अपील की गई।", "", "MACHINE_TRANSLATION_CALQUE"),
]

# Real IndicF5 audio cases from prior preserved private_audio folders
AUDIO_CASES = [
    ("ha01_pos", "reports/v3_stage11_final_validation/private_audio/s1_01_space_v2_clean_voice.wav", True, "s1_01_space_v2"),
    ("ha02_pos", "reports/v3_stage11_final_validation/private_audio/s1_02_nature_v2_clean_voice.wav", True, "s1_02_nature_v2"),
    ("ha03_pos", "reports/v3_stage11_final_validation/private_audio/s1_03_science_v2_clean_voice.wav", True, "s1_03_science_v2"),
    ("ha04_pos", "reports/v3_stage11_final_validation/private_audio/s1_04_psychology_v2_clean_voice.wav", True, "s1_04_psychology_v2"),
    ("ha05_pos", "reports/v3_stage11_final_validation/private_audio/s1_05_perception_v2_clean_voice.wav", True, "s1_05_perception_v2"),
    ("ha06_neg", "reports/v3_stage11_final_validation/private_audio/s1_01_space_v2_clean_voice.wav", False, "MISMATCH_WRONG_TOPIC_SPACE_VS_OCTOPUS"),
    ("ha07_neg", "reports/v3_stage11_final_validation/private_audio/s1_02_nature_v2_clean_voice.wav", False, "MISMATCH_WRONG_TOPIC_NATURE_VS_SKY"),
    ("ha08_neg", "reports/v3_stage11_final_validation/private_audio/s1_03_science_v2_clean_voice.wav", False, "MISMATCH_WRONG_TOPIC_SCIENCE_VS_VENUS"),
    ("ha09_neg", "reports/v3_stage11_final_validation/private_audio/s1_04_psychology_v2_clean_voice.wav", False, "MISMATCH_WRONG_NUMBERS"),
    ("ha10_neg", "reports/v3_stage11_final_validation/private_audio/s1_05_perception_v2_clean_voice.wav", False, "MISMATCH_WRONG_NEGATION"),
]


def _load_s11_expected_texts():
    p = os.path.join(ROOT, "reports", "v3_stage11_final_validation", "private_audio", "stage11_corrected_six_results.json")
    if not os.path.exists(p):
        return {}
    data = json.load(open(p, encoding="utf-8"))
    out = {}
    items = data if isinstance(data, list) else data.get("episodes", [])
    for it in items:
        eid = it.get("episode_id")
        txt = it.get("tts_hi") or it.get("narration_hi") or ""
        if eid and txt:
            out[eid] = txt
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = {
        "benchmark_version": "stage111_frozen_60",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "valid_scripts": [],
        "defective_scripts": [],
        "audio_cases": [],
    }

    # 1. Valid scripts (20)
    v_pass = 0
    for cid, txt, title in VALID_SCRIPTS:
        res = hlg.evaluate_hindi_script_quality(txt, evidence_text="", title=title, allow_llm_eval=False)
        ok = bool(res.get("passed"))
        if ok:
            v_pass += 1
        results["valid_scripts"].append({
            "id": cid,
            "expected": "PASS",
            "actual": "PASS" if ok else "FAIL",
            "defects": res.get("defects", []),
            "score": res.get("score"),
        })

    # 2. Defective scripts (30)
    d_rej = 0
    for cid, txt, title, defect_type in DEFECTIVE_SCRIPTS:
        res = hlg.evaluate_hindi_script_quality(txt, evidence_text="", title=title, allow_llm_eval=False)
        ok_rej = not bool(res.get("passed"))
        if ok_rej:
            d_rej += 1
        results["defective_scripts"].append({
            "id": cid,
            "defect_type": defect_type,
            "expected": "REJECT",
            "actual": "REJECT" if ok_rej else "FALSE_ACCEPT",
            "defects": res.get("defects", []),
        })

    # 3. Real audio cases (10)
    exp_map = _load_s11_expected_texts()
    neg_texts = {
        "ha06_neg": "ऑक्टोपस के तीन हृदय होते हैं और इसका खून नीला होता है। जब यह तैरता है तो मुख्य दिल रुक जाता है।",
        "ha07_neg": "दिन के समय आकाश नीला और सूर्यास्त के समय लाल दिखाई देता है क्योंकि वायुमंडल प्रकाश को फैलाता है।",
        "ha08_neg": "शुक्र ग्रह पर एक साल करीब दो सौ पच्चीस पृथ्वी दिनों का होता है और घूर्णन उल्टा होता है।",
        "ha09_neg": "भारत का क्षेत्रफल लगभग तीन लाख वर्ग किलोमीटर है और यहां चार सौ नब्बे नदियां बहती हैं।",
        "ha10_neg": "यह प्रयोग पूरी तरह असफल रहा और कोई भी परिणाम नहीं मिल पाया।",
    }
    a_pass = 0
    a_false_acc = 0
    a_executed = 0
    iam.get_indic_conformer_asr()
    for cid, rel_wav, is_pos, ref in AUDIO_CASES:
        wav_path = os.path.join(ROOT, rel_wav)
        if not os.path.exists(wav_path):
            results["audio_cases"].append({"id": cid, "status": "SKIPPED_MISSING_WAV", "path": rel_wav})
            continue
        expected_txt = exp_map.get(ref, "") if is_pos else neg_texts[cid]
        if not expected_txt:
            results["audio_cases"].append({"id": cid, "status": "SKIPPED_MISSING_EXPECTED_TEXT", "ref": ref})
            continue
        a_executed += 1
        vres = av.validate_rendered_audio(wav_path, expected_txt, numerical_manifest=[])
        verdict = vres.get("verdict")
        # Positive expects PASSED; negative expects non-PASSED
        if is_pos and verdict == "PASSED":
            a_pass += 1
        if not is_pos and verdict == "PASSED":
            a_false_acc += 1
        results["audio_cases"].append({
            "id": cid,
            "is_positive": is_pos,
            "expected": "PASSED" if is_pos else "REJECT",
            "actual": verdict,
            "transcript_len": len(vres.get("transcript", "")),
            "narration_metrics": vres.get("narration_metrics"),
            "failures": vres.get("failures", [])[:4],
        })
    iam.unload_indic_conformer_asr()

    pos_acc_pct = round(100.0 * v_pass / len(VALID_SCRIPTS), 1)
    neg_rej_pct = round(100.0 * d_rej / len(DEFECTIVE_SCRIPTS), 1)
    results["summary"] = {
        "valid_scripts_passed": v_pass,
        "valid_scripts_total": len(VALID_SCRIPTS),
        "valid_scripts_pct": pos_acc_pct,
        "defective_scripts_rejected": d_rej,
        "defective_scripts_total": len(DEFECTIVE_SCRIPTS),
        "defective_scripts_pct": neg_rej_pct,
        "audio_executed": a_executed,
        "audio_positive_passed": a_pass,
        "audio_negative_false_accepts": a_false_acc,
        "passed_gate": (pos_acc_pct >= 95.0 and d_rej == len(DEFECTIVE_SCRIPTS) and a_false_acc == 0),
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results["summary"], indent=2), flush=True)


if __name__ == "__main__":
    main()
