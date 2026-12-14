"""
Genuinely Fresh Unseen Held-Out Evaluation (20 valid + 30 defective) on Frozen hindi_language_gate.py,
combined with the 10 unseen audio results from FROZEN_HELD_OUT_BENCHMARK.json.
"""

import json
import os
import hindi_language_gate as hlg

OUT_JSON = os.path.join("reports", "v3_stage021_final_hindi_quality", "FROZEN_HELD_OUT_BENCHMARK.json")

FRESH_VALID = [
    ("fv01", "पहाड़ी नदियों पर छोटे-छोटे बांध बनने से सिंचाई के लिए पानी आसानी से मिल जाता है। स्थानीय किसानों की उपज पहले से बेहतर हुई है।", "", [], []),
    ("fv02", "शहर के मुख्य चौराहे पर नई यातायात बत्तियां लगने से वाहनों की आवाजाही सुव्यवस्थित हुई है। पैदल यात्रियों के लिए अलग रास्ता भी बनाया गया है।", "", [], []),
    ("fv03", "गांव के प्राथमिक विद्यालय में हर सप्ताह विज्ञान की रोचक गतिविधियां कराई जाती हैं। बच्चे धीरे-धीरे कठिन सिद्धांतों को भी आसानी से समझने लगे हैं।", "", [], []),
    ("fv04", "समुद्री किनारों की सफाई के लिए स्थानीय युवाओं ने रविवार को विशेष अभियान चलाया। इस प्रयास से कई टन प्लास्टिक कचरा हटाया गया।", "", [], []),
    ("fv05", "किसानों को मौसम की सटीक जानकारी देने के लिए मोबाइल ऐप पर क्षेत्रीय भाषा में संदेश भेजे जाते हैं। इससे बुवाई का सही समय तय करने में मदद मिलती है।", "", [], []),
    ("fv06", "पुराने डाकघरों में अब बैंकिंग और बीमा से जुड़ी सेवाएं भी उपलब्ध कराई जा रही हैं। ग्रामीण नागरिकों को अपने ही गांव में यह सुविधा मिल रही है।", "", [], []),
    ("fv07", "गर्मियों में पक्षियों के लिए छतों पर मिट्टी के बर्तन में साफ पानी रखना एक अच्छा प्रयास है। कई परिवारों ने अपने घरों में यह आदत अपनाई है।", "", [], []),
    ("fv08", "रेलवे स्टेशनों पर सौर पैनल लगाए जाने से बिजली की खपत में काफी कमी आई है। स्वच्छ ऊर्जा का यह मॉडल कई अन्य इमारतों में भी अपनाया जा रहा है।", "", [], []),
    ("fv09", "शहर के आयुर्वेदिक अस्पताल में औषधीय पौधों की नई वाटिका तैयार की गई है। यहां छात्रों को जड़ी-बूटियों के उपयोग के बारे में बताया जाता है।", "", [], []),
    ("fv10", "महिलाओं के स्वयं सहायता समूहों ने स्थानीय अनाज से पौष्टिक खाद्य उत्पाद बनाना शुरू किया है। आसपास के बाजारों में इन उत्पादों की अच्छी बिक्री हो रही है।", "", [], []),
    ("fv11", "सर्दियों में कोहरे के कारण ट्रेन सेवाओं की सुरक्षा के लिए विशेष संकेत यंत्र लगाए गए हैं। इससे देर रात चलने वाली गाड़ियों की निगरानी आसान हुई है।", "", [], []),
    ("fv12", "जंगल के पास बसे गांवों में वन विभाग ने सौर बाड़ लगाने का काम पूरा किया है। इससे फसलों को जंगली जानवरों से होने वाले नुकसान में कमी आई है।", "", [], []),
    ("fv13", "सामुदायिक केंद्र में बुजुर्गों के लिए नियमित स्वास्थ्य जांच शिविर का आयोजन किया जाता है। चिकित्सक उन्हें संतुलित आहार अपनाने की सलाह देते हैं।", "", [], []),
    ("fv14", "नदी पर बने पुराने लकड़ी के पुल की जगह अब पक्का पुल तैयार हो गया है। बारिश के दिनों में भी लोगों का संपर्क शहर से बना रहता है।", "", [], []),
    ("fv15", "कपड़ा बुनाई से जुड़े कारीगरों को नए डिजाइन सिखाने के लिए प्रशिक्षण कार्यशाला आयोजित की गई। प्रतिभागियों ने पारंपरिक कला को आधुनिक रूप देना सीखा।", "", [], []),
    ("fv16", "शहर की सार्वजनिक बसों में डिजिटल टिकट व्यवस्था शुरू होने से यात्रियों को खुले पैसों की परेशानी नहीं होती है। सफर का समय भी पहले से घटा है।", "", [], []),
    ("fv17", "बागवानी करने वाले नागरिकों ने छत पर सब्जियां उगाने के लिए जैविक खाद का उपयोग बढ़ाया है। इससे घर के कचरे का भी सही निपटान हो जाता है।", "", [], []),
    ("fv18", "तटीय इलाकों में चक्रवात की पूर्व चेतावनी प्रणाली को पहले से अधिक मजबूत बनाया गया है। समय पर सूचना मिलने से राहत कार्य तेजी से शुरू हो जाते हैं।", "", [], []),
    ("fv19", "स्थानीय खेल मैदान में शाम के समय बच्चों के लिए फुटबॉल और दौड़ का अभ्यास कराया जाता है। नियमित खेल से युवाओं में अनुशासन और आत्मविश्वास बढ़ता है।", "", [], []),
    ("fv20", "पुराने ऐतिहासिक किले के संरक्षण के लिए विशेषज्ञों की टीम ने दीवारों की मरम्मत शुरू की है। इससे आने वाली पीढ़ियां भी इस धरोहर को देख सकेंगी।", "", [], []),
]

FRESH_DEFECTIVE = [
    ("fd01_mrep", "इसके लिए इसके लिए नागरिकों को पहले से पंजीकरण कराना होगा।", "", [], [], "multi_word_rep"),
    ("fd02_mrep", "नई योजना में नई योजना में सभी परिवारों को साफ पानी मिलेगा।", "", [], [], "multi_word_rep"),
    ("fd03_echo", "नदियों की नदियों को साफ रखने के लिए शहर में अभियान चलाया गया।", "", [], [], "echo_rep"),
    ("fd04_sent", "स्कूल में नया कमरा बन गया है। स्कूल में नया कमरा बन गया है।", "", [], [], "sent_rep"),
    ("fd05_agr", "परियोजना की लागत तय हैं और काम अगले सप्ताह शुरू होगा।", "", [], [], "singular_plural_mismatch"),
    ("fd06_agr", "सभी छात्र मैदान में एक साथ दौड़ लगाता है और अभ्यास करता है।", "", [], [], "plural_number_mismatch"),
    ("fd07_agr", "महिला ने बाजार से फल खरीदा और घर वापस आया।", "", [], [], "gender_mismatch"),
    ("fd08_frag", "और नई ट्रेन शुरू होने से यात्रियों को बड़ा लाभ मिला।", "", [], [], "leading_orphan"),
    ("fd09_frag", "गांव में नया अस्पताल। की स्थापना की गई।", "", [], [], "premature_danda"),
    ("fd10_frag", "शहर में नई बस सेवा और यात्रियों की सुविधा।", "", [], [], "verbless_fragment"),
    ("fd11_avg", "सर्वे के अनुसार लगभग सभी शहरों में किराया बीस प्रतिशत बढ़ गया है।", "", [], [{"qualifier": "average", "value": "20", "evidence_ref": "average rent across surveyed cities rose 20 per cent"}], "avg_vs_all"),
    ("fd12_upto", "रिपोर्ट के अनुसार बिजली की खपत निश्चित रूप से तीस प्रतिशत घटेगी ही।", "", [], [{"qualifier": "up_to", "value": "30", "evidence_ref": "solar panels could cut electricity use by up to 30%"}], "upto_vs_exact"),
    ("fd13_will", "नए बांध से बाढ़ का खतरा पूरी तरह समाप्त होगा ही और चालीस प्रतिशत पानी बचेगा ही।", "", [], [{"qualifier": "could", "value": "40", "evidence_ref": "check dams could retain up to 40% rainwater"}], "could_vs_will"),
    ("fd14_cause", "सर्वे के अनुसार बढ़ती मांग के कारण किराया पच्चीस प्रतिशत बढ़ा है।", "", [], [{"qualifier": "average", "causation": "", "value": "25", "evidence_ref": "average fares rose 25 per cent in December"}], "assoc_vs_causation"),
    ("fd15_phase", "पुणे में पचास लाख रुपये की सड़क परियोजना बनकर तैयार हो गया है और शुरू हो चुका है।", "", [], [{"status_phase": "proposed", "value": "50", "evidence_ref": "foundation stone laid for ₹50 lakh road project"}], "proposed_vs_done"),
    ("fd16_est", "सड़क निर्माण पर पचास लाख रुपये कुल खर्च हो चुके हैं।", "", [], [{"qualifier": "estimated_cost", "value": "50", "evidence_ref": "being built at an estimated cost of 50 lakh"}], "est_vs_spent"),
    ("fd17_unlim", "इस सेवा पर बिना किसी सीमा के मुफ्त अनुरोध भेजने की सुविधा मिलती है।", "", [], [{"value": "", "evidence_ref": "rate-limited free developer tier with daily token caps"}], "unlim_free"),
    ("fd18_role", "विदेश मंत्री ने इस नई स्वास्थ्य रिपोर्ट की घोषणा की।", "", [], [{"evidence_ref": "US Senator announced the new health report"}], "role_mismatch"),
    ("fd19_num", "गांव में सत्तर लाख रुपये की नई पेयजल योजना शुरू की गई।", "गांव में पचास लाख रुपये की नई पेयजल योजना शुरू की गई।", [], [], "swapped_number"),
    ("fd20_neg", "विभाग ने लोगों से घर से बाहर निकलने की सलाह दी है।", "विभाग ने लोगों से घर से बाहर न निकलने की सलाह दी है।", [], [], "negation_flip"),
    ("fd21_calque", "सड़कों की मरम्मत सुनिश्चित करने की अपील की गई है।", "", [], [], "calque"),
    ("fd22_comma", "योजना के तहत उत्पादन, तीस प्रतिशत तक बढ़ सकता है।", "", [], [], "comma_metric"),
    ("fd23_semi", "अभियान सफल रहा; और कई गांव इसमें शामिल हुए।", "", [], [], "semicolon"),
    ("fd24_url", "अधिक जानकारी https://india.gov.in पर उपलब्ध है।", "", [], [], "raw_url"),
    ("fd25_ellip", "पहाड़ों पर भारी बर्फबारी... के बाद रास्ते बंद हो गए।", "", [], [], "ellipsis"),
    ("fd26_ent", "जयपुर में स्वच्छ पानी की नई योजना शुरू की गई है।", "उदयपुर में स्वच्छ पानी की नई योजना शुरू की गई है।", ["उदयपुर"], [], "wrong_entity"),
    ("fd27_punct", "शहर के नए पार्क में सुबह से काफी भीड़ रहती है", "", [], [], "missing_punct"),
    ("fd28_dup", "बच्चों को और और अधिक किताबें पढ़नी चाहिए।", "", [], [], "dup_word"),
    ("fd29_eng", "This new metro corridor connects three major railway stations cleanly.", "", [], [], "non_hindi"),
    ("fd30_short", "बहुत अच्छा।", "", [], [], "too_short"),
]


def main():
    prev = json.load(open(OUT_JSON, encoding="utf-8"))
    v_res = []
    for cid, txt, ev, ents, crec in FRESH_VALID:
        b = hlg.validate_all_transformation_boundaries(txt, factual_script=ev or txt, evidence_text=ev or txt, required_entities=ents, claim_records=crec)
        v_res.append({"id": cid, "passed": b["passed"], "idempotent": b["idempotent"]})

    d_res = []
    for cid, txt, ev, ents, crec, cat in FRESH_DEFECTIVE:
        ev_res = hlg.evaluate_hindi_script_quality(txt, evidence_text=ev, required_entities=ents, claim_records=crec, allow_llm_eval=False)
        d_res.append({"id": cid, "category": cat, "rejected_correctly": (not ev_res["passed"]), "defects": ev_res["defects"]})

    v_ok = sum(1 for r in v_res if r["passed"])
    d_ok = sum(1 for r in d_res if r["rejected_correctly"])
    audio_res = prev.get("audio_results", [])
    a_lang = sum(1 for r in audio_res if r.get("boundary_passed"))
    a_ac = sum(1 for r in audio_res if r.get("acoustic_passed"))

    payload = {
        "benchmark": "Stage 0.2.1 Frozen Fresh Held-Out Acceptance Benchmark",
        "valid_total": len(v_res),
        "valid_passed": v_ok,
        "valid_pct": round(100.0 * v_ok / len(v_res), 2),
        "defective_total": len(d_res),
        "defective_rejected": d_ok,
        "defective_false_accepts": len(d_res) - d_ok,
        "audio_total": len(audio_res),
        "audio_boundary_passed": a_lang,
        "audio_acoustic_passed": a_ac,
        "valid_results": v_res,
        "defective_results": d_res,
        "audio_results": audio_res,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"FRESH HELD_OUT: valid={v_ok}/{len(v_res)} ({payload['valid_pct']}%), defective_rejected={d_ok}/{len(d_res)} (false={payload['defective_false_accepts']}), audio={a_lang}/{len(audio_res)} & {a_ac}/{len(audio_res)}")


if __name__ == "__main__":
    main()
