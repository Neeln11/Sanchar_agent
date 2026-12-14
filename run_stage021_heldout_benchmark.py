"""
Stage 0.2.1 Frozen Held-Out Acceptance Benchmark (Task 9):
- 20 unseen valid Hindi scripts (including reduplication & complex structures)
- 30 unseen defective Hindi scripts (including adversarial number/entity-preserving semantic flips)
- 10 unseen real-audio pronunciation cases (IndicF5 + IndicConformer + critical-term check)
"""

import json
import os
import sys
import tempfile
import time

os.environ.setdefault("TFE_FORCE_CPU", "1")

import acoustic_validator as av
import hindi_language_gate as hlg
import segment_narration_recovery as snr

OUT_DIR = os.path.join("reports", "v3_stage021_final_hindi_quality")
OUT_JSON = os.path.join(OUT_DIR, "FROZEN_HELD_OUT_BENCHMARK.json")

HELDOUT_VALID = [
    ("hv01", "बच्चे अलग-अलग रंगों के कागज से धीरे-धीरे सुंदर खिलौने बना रहे हैं। स्कूल की प्रदर्शनी में उनकी कलाकारी को काफी सराहा गया।", "", [], []),
    ("hv02", "सुबह-सुबह गांव के सभी किसान अपने-अपने खेतों में सिंचाई की तैयारी करते हैं। समय पर पानी मिलने से फसल की पैदावार बेहतर होती है।", "", [], []),
    ("hv03", "समुद्र के भीतर बिछाई गई फाइबर केबल दुनिया के अलग-अलग महाद्वीपों को जोड़ती हैं। इन्हीं तारों के जरिए इंटरनेट का बड़ा हिस्सा काम करता है।", "", [], []),
    ("hv04", "पहाड़ी रास्तों पर कोहरे के दौरान वाहन चालकों को सावधानी से गाड़ी चलानी चाहिए। प्रशासन ने कई मोड़ों पर चमकने वाले संकेत बोर्ड लगाए हैं।", "", [], []),
    ("hv05", "सरकारी पुस्तकालय में अब बुजुर्गों के लिए बड़े अक्षरों वाली किताबें भी रखी गई हैं। इससे हर उम्र के पाठकों को पढ़ने की सुविधा मिल रही है।", "", [], []),
    ("hv06", "शहर के मुख्य बाजार में प्लास्टिक थैलियों की जगह कपड़े के थैलों का उपयोग बढ़ रहा है। दुकानदार ग्राहकों को भी यही आदत अपनाने के लिए प्रेरित करते हैं।", "", [], []),
    ("hv07", "सौर ऊर्जा से चलने वाले पंप किसानों के लिए सिंचाई का खर्च कम कर रहे हैं। दिन की धूप में ये पंप बिना बिजली कटौती के काम करते हैं।", "", [], []),
    ("hv08", "बारिश के बाद नालियों की नियमित सफाई होने से मोहल्ले में जलभराव की समस्या नहीं होती है। स्थानीय लोगों ने भी स्वच्छता अभियान में सहयोग दिया है।", "", [], []),
    ("hv09", "विज्ञान कक्षा में छात्रों ने चुंबक की मदद से बिजली बनने का सरल प्रयोग देखा। शिक्षक ने उन्हें हर चरण को आसान भाषा में समझाया।", "", [], []),
    ("hv10", "नए रेलवे पुल के शुरू होने से दो जिलों के बीच की दूरी कम हो गई है। अब यात्रियों को रोज के सफर में काफी सुविधा मिलती है।", "", [], []),
    ("hv11", "तटीय क्षेत्रों में मैंग्रोव के पेड़ तेज समुद्री लहरों के असर को कम करते हैं। वैज्ञानिकों का मानना है कि इनका संरक्षण बेहद उपयोगी है।", "", [], []),
    ("hv12", "ग्राम पंचायत ने तालाब के चारों ओर छायादार पेड़ लगाने का अभियान शुरू किया है। आने वाले वर्षों में इससे आसपास का तापमान संतुलित रहेगा।", "", [], []),
    ("hv13", "डिजिटल साक्षरता शिविर में महिलाओं को ऑनलाइन बैंकिंग और सुरक्षित पासवर्ड के बारे में बताया गया। सभी प्रतिभागियों ने खुद अभ्यास करके इसे सीखा।", "", [], []),
    ("hv14", "शहर के पुराने अस्पताल में बच्चों के लिए अलग जांच कक्ष बनाया गया है। इससे छोटे मरीजों के इलाज में अनावश्यक देरी नहीं होती है।", "", [], []),
    ("hv15", "मधुमक्खियां फूलों से पराग इकट्ठा करते समय कई फसलों की उपज बढ़ाने में मदद करती हैं। विशेषज्ञ रसायनों के सीमित उपयोग की सलाह देते हैं।", "", [], []),
    ("hv16", "सर्दियों की सुबह पार्क में टहलने वाले लोगों की संख्या लगातार बढ़ रही है। नियमित व्यायाम से शरीर की रोग प्रतिरोधक क्षमता मजबूत रहती है।", "", [], []),
    ("hv17", "स्थानीय कारीगरों ने बांस से बनी टिकाऊ टोकरियां और सजावटी सामान तैयार किए हैं। हस्तशिल्प मेले में इन उत्पादों की अच्छी मांग देखी गई।", "", [], []),
    ("hv18", "नदी किनारे कटाव रोकने के लिए पत्थर के मजबूत तटबंध बनाए जा रहे हैं। इससे आसपास के गांवों को मानसून में सुरक्षा मिल सकेगी।", "", [], []),
    ("hv19", "कंप्यूटर सीखने के लिए अब छात्रों को बड़े शहर जाने की जरूरत नहीं पड़ती है। गांव के केंद्र में ही उन्हें व्यावहारिक प्रशिक्षण दिया जाता है।", "", [], []),
    ("hv20", "यात्रा से पहले मौसम की जानकारी देख लेने से खराब मौसम की परेशानी से बचा जा सकता है। विभाग हर तीन घंटे में ताजा बुलेटिन जारी करता है।", "", [], []),
]

HELDOUT_DEFECTIVE = [
    # Multi-word & overlapping repetition (4)
    ("hd01_mrep", "इसके लिए इसके लिए यात्रियों को पहले से टिकट बुक करना चाहिए।", "", [], [], "multi_word_repetition"),
    ("hd02_mrep", "मुफ्त योजना में मुफ्त योजना में रोजाना टोकन की सीमा तय है।", "", [], [], "multi_word_repetition"),
    ("hd03_echo", "जंगलों की जंगलों को बचाने के लिए नया अभियान शुरू किया गया है।", "", [], [], "echo_phrase_repetition"),
    ("hd04_mrep", "शहर में नई सड़क बनाई गई है। शहर में नई सड़क बनाई गई है।", "", [], [], "sentence_repetition"),
    # Grammar / agreement / broken fragments (6)
    ("hd05_agr", "मुफ्त योजना में रोजाना टोकन की सीमा तय हैं और इसे जल्द लागू किया जाएगा।", "", [], [], "singular_plural_mismatch"),
    ("hd06_agr", "नई सरकारी योजनाएं पिछले हफ्ते राज्य में शुरू हुआ था।", "", [], [], "plural_feminine_mismatch"),
    ("hd07_agr", "छोटी लड़की स्कूल से जल्दी घर आया और पढ़ाई करने लगी।", "", [], [], "gender_agreement_mismatch"),
    ("hd08_frag", "पर नए सर्वर पर मॉडल को कम समय में चलाकर देखें।", "", [], [], "leading_orphan_postposition"),
    ("hd09_frag", "इसके लिए नया खाता। की जरूरत होती है।", "", [], [], "premature_danda"),
    ("hd10_frag", "फ्री प्लान में रोजाना टोकन और प्रति मिनट अनुरोधों की सीमा।", "", [], [], "verbless_fragment"),
    # Adversarial claim-level semantic flips preserving all numbers & entities (10)
    ("hd11_avg_all", "यात्रा मंच वीगो के अनुसार लगभग सभी एयरलाइनों के टिकट छप्पन प्रतिशत बढ़ गए हैं।", "", [], [{"qualifier": "average", "value": "56", "evidence_ref": "average domestic one-way airfares rising about 56 per cent"}], "average_vs_all"),
    ("hd12_upto", "लीड्स विश्वविद्यालय के अध्ययन के अनुसार नदी का बहाव निश्चित रूप से चालीस प्रतिशत घटेगा ही।", "", [], [{"qualifier": "up_to", "value": "40", "evidence_ref": "could reduce peak river flows by as much as 40%"}], "up_to_vs_exact"),
    ("hd13_could_will", "वर्षावन लगाने से बाढ़ का खतरा पूरी तरह से घट जाएगा और नदी का बहाव चालीस प्रतिशत कम होगा ही।", "", [], [{"qualifier": "could", "value": "40", "evidence_ref": "could reduce peak river flows by as much as 40%"}], "could_vs_will"),
    ("hd14_cause", "वीगो के अनुसार बढ़ती मांग के कारण देश के भीतर हवाई किराया छप्पन प्रतिशत बढ़ा है।", "", [], [{"qualifier": "average", "causation": "", "value": "56", "evidence_ref": "average domestic one-way airfares rising about 56 per cent according to Wego"}], "association_vs_causation"),
    ("hd15_phase", "नेल्लोर के कोम्मलापुडी गांव में बत्तीस लाख रुपये की जल निकासी परियोजना बनकर तैयार हो गया है और शुरू हो चुका है।", "", [], [{"status_phase": "proposed", "value": "32", "evidence_ref": "lay the foundation stone for construction of drain, being built at an estimated cost of 32 lakh"}], "proposed_vs_completed"),
    ("hd16_est", "नेल्लोर में जल निकासी परियोजना पर बत्तीस लाख रुपये कुल खर्च हो चुके हैं।", "", [], [{"qualifier": "estimated_cost", "value": "32", "evidence_ref": "being built at an estimated cost of 32 lakh"}], "estimated_vs_actual_spent"),
    ("hd17_unlim", "ग्रॉक क्लाउड पर डेवलपर को बिना किसी सीमा के मुफ्त एपीआई उपयोग की सुविधा मिलती है।", "", [], [{"value": "", "evidence_ref": "Free developer tier (rate-limited tokens/requests per minute). Daily token & RPM caps"}], "limited_free_vs_unlimited"),
    ("hd18_role", "अध्ययन के बाद विदेश मंत्री ने लीड्स विश्वविद्यालय की रिपोर्ट का समर्थन किया।", "", [], [{"evidence_ref": "US Senator praised the University of Leeds findings"}], "incorrect_role"),
    ("hd19_swap", "नेल्लोर में पचास लाख रुपये की सड़क और बत्तीस लाख रुपये की पेयजल योजना शुरू हुई।", "नेल्लोर में बत्तीस लाख रुपये की जल निकासी योजना शुरू हुई।", ["नेल्लोर"], [], "swapped_or_extra_number"),
    ("hd20_neg", "प्रशासन ने चेतावनी के बाद मछुआरों से समुद्र में जाने की अपील की है।", "प्रशासन ने चेतावनी के बाद मछुआरों से समुद्र में न जाने की अपील की है।", [], [], "negation_dropped"),
    # Calques, punctuation, URLs, entity drift (10)
    ("hd21_calque", "गांव में विकास कार्यों को सुनिश्चित करने की अपील की गई है।", "", [], [], "machine_translation_calque"),
    ("hd22_comma", "अध्ययन के अनुसार नदी का बहाव, चालीस प्रतिशत घट सकता है।", "", [], [], "unnatural_comma_before_metric"),
    ("hd23_semi", "मुफ्त योजना में टोकन सीमित हैं; बड़े उपयोग के लिए भुगतान वाली योजना है।", "", [], [], "semicolon_in_spoken_hindi"),
    ("hd24_url", "पूरी जानकारी के लिए https://groq.com वेबसाइट पर जाकर देखें।", "", [], [], "raw_url"),
    ("hd25_ellip", "समुद्र के नीचे फाइबर केबल... दुनिया को आपस में जोड़ती हैं।", "", [], [], "ellipsis"),
    ("hd26_entity", "तमिलनाडु के चेन्नई में बत्तीस लाख रुपये की जल निकासी परियोजना की नींव रखी गई।", "आंध्र प्रदेश के नेल्लोर में बत्तीस लाख रुपये की जल निकासी परियोजना की नींव रखी गई।", ["नेल्लोर"], [], "wrong_location"),
    ("hd27_punct", "आज सुबह से ही पूरे क्षेत्र में हल्की बारिश हो रही है", "", [], [], "missing_terminal_punct"),
    ("hd28_dup_w", "किसानों को समय पर और और सस्ते दाम पर बीज मिल रहे हैं।", "", [], [], "duplicate_word"),
    ("hd29_eng", "Today India launched a major solar power project across five states.", "", [], [], "non_hindi"),
    ("hd30_short", "बहुत बढ़िया।", "", [], [], "too_short"),
]

# 10 unseen real-audio pronunciation cases
HELDOUT_AUDIO = [
    ("ha01", "केंद्र सरकार ने ग्रामीण सड़कों की मरम्मत के लिए नया बजट तय किया है।"),
    ("ha02", "नेल्लोर जिले के कोम्मलापुडी गांव में साफ पानी की योजना शुरू की गई।"),
    ("ha03", "स्थानीय जन प्रतिनिधियों ने स्कूल में नया पुस्तकालय बनाने का फैसला किया।"),
    ("ha04", "यात्रा मंच वीगो के अनुसार घरेलू हवाई किराया पिछले साल से बढ़ा है।"),
    ("ha05", "ग्रॉक क्लाउड पर मुफ्त खाता बनाकर डेवलपर मॉडल चलाकर देख सकते हैं।"),
    ("ha06", "बड़े पैमाने पर उपयोग के लिए भुगतान वाली योजना चुननी होती है।"),
    ("ha07", "वर्षावनों को पूरी तरह बहाल करने से बाढ़ का खतरा कम हो सकता है।"),
    ("ha08", "लामा और व्हिस्पर मॉडल का उपयोग कम समय में किया जा सकता है।"),
    ("ha09", "बारिश के पानी को जमीन में बचाने से गर्मियों में पानी की कमी नहीं होती।"),
    ("ha10", "सौर ऊर्जा से चलने वाले पंप किसानों का बिजली खर्च कम करते हैं।"),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    valid_res = []
    for cid, txt, ev, ents, crec in HELDOUT_VALID:
        b = hlg.validate_all_transformation_boundaries(txt, factual_script=ev or txt, evidence_text=ev or txt, required_entities=ents, claim_records=crec)
        valid_res.append({"id": cid, "passed": b["passed"], "idempotent": b["idempotent"], "boundaries": b["boundaries"]})

    def_res = []
    for cid, txt, ev, ents, crec, cat in HELDOUT_DEFECTIVE:
        ev_res = hlg.evaluate_hindi_script_quality(txt, evidence_text=ev, required_entities=ents, claim_records=crec, allow_llm_eval=False)
        def_res.append({"id": cid, "category": cat, "rejected_correctly": (not ev_res["passed"]), "defects": ev_res["defects"]})

    audio_res = []
    with tempfile.TemporaryDirectory(prefix="s021_heldout_audio_") as tmpdir:
        for pid, txt in HELDOUT_AUDIO:
            t0 = time.time()
            b = hlg.validate_all_transformation_boundaries(txt, factual_script=txt, evidence_text=txt)
            reps = b["representations"]
            out_wav = os.path.join(tmpdir, f"{pid}.wav")
            rec = snr.synthesize_and_recover_segments(
                raw_segments=[reps["tts_hi"]],
                work_dir=os.path.join(tmpdir, f"{pid}_segs"),
                out_full_wav=out_wav,
                nfe_step=8,
                max_repairs_per_segment=2,
                max_episode_repairs=2,
                max_episode_runtime_sec=240,
            )
            seg0 = (rec.get("segments") or [{}])[0]
            val0 = seg0.get("validation") or {}
            fv = rec.get("full_validation") or {}
            audio_res.append({
                "id": pid,
                "input": txt,
                "display_hi": reps["display_hi"],
                "tts_hi": reps["tts_hi"],
                "boundary_passed": b["passed"],
                "acoustic_passed": rec["passed"],
                "asr_transcript": val0.get("transcript"),
                "similarity": (val0.get("metrics") or {}).get("similarity"),
                "wer": (val0.get("metrics") or {}).get("wer"),
                "critical_term_failures": fv.get("critical_term_failures", []),
                "retries": rec.get("retry_count"),
                "elapsed_sec": round(time.time() - t0, 2),
            })

    v_ok = sum(1 for r in valid_res if r["passed"])
    d_ok = sum(1 for r in def_res if r["rejected_correctly"])
    a_lang_ok = sum(1 for r in audio_res if r["boundary_passed"])
    a_ac_ok = sum(1 for r in audio_res if r["acoustic_passed"])

    payload = {
        "benchmark": "Stage 0.2.1 Frozen Held-Out Acceptance Benchmark",
        "valid_total": len(valid_res),
        "valid_passed": v_ok,
        "valid_pct": round(100.0 * v_ok / len(valid_res), 2),
        "defective_total": len(def_res),
        "defective_rejected": d_ok,
        "defective_false_accepts": len(def_res) - d_ok,
        "audio_total": len(audio_res),
        "audio_boundary_passed": a_lang_ok,
        "audio_acoustic_passed": a_ac_ok,
        "valid_results": valid_res,
        "defective_results": def_res,
        "audio_results": audio_res,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"HELD_OUT SUMMARY: valid={v_ok}/{len(valid_res)} ({payload['valid_pct']}%), defective_rejected={d_ok}/{len(def_res)} (false={payload['defective_false_accepts']}), audio_lang={a_lang_ok}/{len(audio_res)}, audio_ac={a_ac_ok}/{len(audio_res)}")


if __name__ == "__main__":
    main()
