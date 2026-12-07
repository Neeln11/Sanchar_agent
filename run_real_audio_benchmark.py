import asyncio
import csv
import json
import os
import subprocess
import time
import edge_tts

import acoustic_validator as av
import hindi_numbers as hn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.path.join(BASE_DIR, "ffmpeg.exe") if os.path.exists(os.path.join(BASE_DIR, "ffmpeg.exe")) else "ffmpeg"
BENCH_DIR = os.path.join(BASE_DIR, "reports", "v2.3.3_final_acceptance", "benchmark_audio")
OUT_CSV = os.path.join(BASE_DIR, "reports", "v2.3.3_final_acceptance", "REAL_AUDIO_BENCHMARK.csv")
OUT_JSON = os.path.join(BASE_DIR, "reports", "v2.3.3_final_acceptance", "REAL_AUDIO_BENCHMARK_SUMMARY.json")

# 40 Positive + 12 Negative = 52 real-audio benchmark cases
POSITIVE_CASES = [
    ("pos_01_single_digit", "भारत ने 5 नए समझौते किए।", "5"),
    ("pos_02_single_digit_7", "कुल 7 कंपनियां इस सूची में शामिल हैं।", "7"),
    ("pos_03_two_digit_16", "कंपनी ने 16 नए केंद्र खोले।", "16"),
    ("pos_04_two_digit_25", "इस योजना में 25 करोड़ का बजट है।", "25"),
    ("pos_05_two_digit_43", "देश भर में 43 नए शहर जोड़े गए।", "43"),
    ("pos_06_two_digit_50", "आरबीआई ने 50 bps की कटौती की।", "50"),
    ("pos_07_two_digit_69", "सर्वे में 69 प्रतिशत यात्रियों ने एआई का उपयोग किया।", "69"),
    ("pos_08_two_digit_85", "लगभग 85 छात्रों ने परीक्षा पास की।", "85"),
    ("pos_09_hundred_100", "क्या आप जानते हैं कि 100 साल तक जीवित रहने वाले लोगों में खास बैक्टीरिया मिला।", "100"),
    ("pos_10_hundred_292", "नगर निगम ने 292 अतिक्रमण हटाए।", "292"),
    ("pos_11_hundred_500", "सरकार ने 500 करोड़ रुपये का फंड जारी किया।", "500"),
    ("pos_12_hundred_750", "इस अभियान में 750 डॉक्टर शामिल हुए।", "750"),
    ("pos_13_thousand_1000", "इस सम्मेलन में 1,000 वैज्ञानिक पहुंचे।", "1000"),
    ("pos_14_thousand_2500", "कंपनी 2,500 नए कर्मचारियों की भर्ती करेगी।", "2500"),
    ("pos_15_thousand_6000", "इन फर्मों का लक्ष्य कुल ₹6,000 crore जुटाना है।", "6000"),
    ("pos_16_thousand_10000", "लगभग 10,000 मरीजों के डेटा का विश्लेषण किया गया।", "10000"),
    ("pos_17_thousand_10071", "इस प्लांट की लागत 10,071 करोड़ रुपये है।", "10071"),
    ("pos_18_thousand_16649", "कुल अनुमानित लागत 16,649 करोड़ रुपये है।", "16649"),
    ("pos_19_thousand_43000", "कंपनी अपने 43,000 आउटलेट्स पर नया उत्पाद लॉन्च करेगी।", "43000"),
    ("pos_20_indian_lakh_1", "इस प्रोजेक्ट पर 1,25,000 रुपये खर्च हुए।", "125000"),
    ("pos_21_lakh_15", "इस योजना से 15 लाख किसानों को लाभ मिलेगा।", "15"),
    ("pos_22_crore_16", "इंडियन ऑयल ने 16 करोड़ के प्रोजेक्ट को मंजूरी दी।", "16"),
    ("pos_23_million_1", "गूगल एआई स्टूडियो में 1 million टोकन तक की फाइल्स टेस्ट कर सकते हैं।", "1000000"),
    ("pos_24_billion_2", "इस सेक्टर में 2 billion डॉलर का निवेश आया।", "2000000000"),
    ("pos_25_pct_6", "आरबीआई ने रेपो रेट 6% पर स्थिर रखा।", "6"),
    ("pos_26_pct_7_5", "भारत की जीडीपी ग्रोथ 7.5% रहने का अनुमान है।", "7.5"),
    ("pos_27_pct_12_4", "निर्यात में 12.4% की बढ़ोतरी दर्ज की गई।", "12.4"),
    ("pos_28_dec_14_78", "नगर निगम ने 14.78 km सड़क को अतिक्रमण मुक्त किया।", "14.78"),
    ("pos_29_dec_3_5", "मुद्रास्फीति दर 3.5 प्रतिशत पर आ गई है।", "3.5"),
    ("pos_30_date_5_dec", "यह बैठक 5 दिसंबर 2026 को आयोजित हुई।", "5"),
    ("pos_31_date_21_dec", "संसद का शीतकालीन सत्र 21 दिसंबर से शुरू होगा।", "21"),
    ("pos_32_hinglish_api", "Groq पर फ्री टियर में 30 requests प्रति मिनट मिलते हैं।", "30"),
    ("pos_33_hinglish_ipo", "दिसंबर में 7 नई कंपनियां आईपीओ लाने की तैयारी में हैं।", "7"),
    ("pos_34_hinglish_ai", "Hugging Face पर 500 से ज्यादा ओपन सोर्स मॉडल उपलब्ध हैं।", "500"),
    ("pos_35_two_digit_18", "इस नियम से 18 राज्यों को सीधा फायदा होगा।", "18"),
    ("pos_36_two_digit_24", "बैठक 24 घंटे के भीतर पूरी कर ली गई।", "24"),
    ("pos_37_two_digit_90", "लगभग 90 प्रतिशत काम पूरा हो चुका है।", "90"),
    ("pos_38_hundred_350", "इस रूट पर 350 नई इलेक्ट्रिक बसें चलेंगी।", "350"),
    ("pos_39_thousand_5000", "कंपनी ने 5,000 करोड़ रुपये का निवेश तय किया है।", "5000"),
    ("pos_40_thousand_12000", "इस मेले में 12,000 से अधिक लोग शामिल हुए।", "12000"),
]

# Negative cases: (name, expected_script_with_claim, spoken_audio_with_WRONG_or_OMITTED_number)
NEGATIVE_CASES = [
    ("neg_01_wrong_6000_vs_5000", "कंपनी कुल ₹6,000 crore जुटाएगी।", "कंपनी कुल पांच हजार करोड़ जुटाएगी।"),
    ("neg_02_wrong_100_vs_200", "वैज्ञानिकों ने 100 साल के डेटा का अध्ययन किया।", "वैज्ञानिकों ने दो सौ साल के डेटा का अध्ययन किया।"),
    ("neg_03_wrong_43000_vs_43", "कंपनी के 43,000 आउटलेट्स हैं।", "कंपनी के तैंतालीस आउटलेट्स हैं।"),
    ("neg_04_wrong_50bps_vs_25bps", "आरबीआई ने 50 bps की कटौती की।", "आरबीआई ने पच्चीस बेसिस पॉइंट की कटौती की।"),
    ("neg_05_wrong_6pct_vs_9pct", "ब्याज दर 6% तय की गई।", "ब्याज दर नौ प्रतिशत तय की गई।"),
    ("neg_06_wrong_1478_vs_1978", "सड़क की लंबाई 14.78 km है।", "सड़क की लंबाई उन्नीस दशमलव सात आठ किलोमीटर है।"),
    ("neg_07_omitted_10000", "लगभग 10,000 मरीजों पर शोध हुआ।", "कई मरीजों पर यह नया शोध हुआ।"),
    ("neg_08_omitted_292", "प्रशासन ने 292 अवैध निर्माण हटाए।", "प्रशासन ने कई अवैध निर्माण हटाए।"),
    ("neg_09_wrong_7_vs_12", "कुल 7 कंपनियां आईपीओ ला रही हैं।", "कुल बारह कंपनियां आईपीओ ला रही हैं।"),
    ("neg_10_wrong_1m_vs_500", "इसमें 1 million टोकन सपोर्ट है।", "इसमें पांच सौ टोकन सपोर्ट है।"),
    ("neg_11_omitted_16649", "परियोजना की लागत 16,649 करोड़ रुपये है।", "परियोजना की लागत काफी अधिक बताई गई है।"),
    ("neg_12_wrong_21_vs_10", "सत्र 21 दिसंबर से शुरू होगा।", "सत्र दस दिसंबर से शुरू होगा।"),
]


async def synth_and_eval():
    os.makedirs(BENCH_DIR, exist_ok=True)
    rows = []
    pos_pass = pos_inc = pos_fail = 0
    neg_pass = neg_inc = neg_fail = 0
    total_rt = 0.0

    all_items = [("POSITIVE", n, exp_s, exp_s, exp_num) for n, exp_s, exp_num in POSITIVE_CASES] + [
        ("NEGATIVE", n, exp_s, spoken_s, None) for n, exp_s, spoken_s in NEGATIVE_CASES
    ]

    for kind, name, exp_script, spoken_script, _ in all_items:
        mp3_p = os.path.join(BENCH_DIR, f"{name}.mp3")
        wav_p = os.path.join(BENCH_DIR, f"{name}_clean_voice.wav")
        mp4_p = os.path.join(BENCH_DIR, f"{name}.mp4")

        if not os.path.exists(wav_p) or not os.path.exists(mp4_p):
            tts_txt = hn.verbalize_hindi_text(spoken_script)
            c = edge_tts.Communicate(tts_txt, "hi-IN-SwaraNeural", rate="+0%")
            await c.save(mp3_p)
            subprocess.run([FFMPEG, "-y", "-i", mp3_p, "-ar", "16000", "-ac", "1", wav_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=5", "-i", wav_p, "-shortest", "-c:v", "libx264", "-c:a", "aac", "-ar", "48000", mp4_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(mp3_p):
                os.remove(mp3_p)

        manifest = hn.build_numerical_manifest([{"hi": exp_script}])
        res = av.validate_rendered_audio(mp4_p, exp_script, model_size="tiny", allow_stronger_fallback=True, numerical_manifest=manifest)
        verdict = res.get("verdict")
        total_rt += float(res.get("runtime_sec", 0.0))

        if kind == "POSITIVE":
            if verdict == "PASSED": pos_pass += 1
            elif verdict == "INCONCLUSIVE": pos_inc += 1
            else: pos_fail += 1
        else:
            if verdict == "PASSED": neg_pass += 1
            elif verdict == "INCONCLUSIVE": neg_inc += 1
            else: neg_fail += 1

        rows.append({
            "case": name, "kind": kind, "verdict": verdict,
            "backend": res.get("asr_backend_used"), "expected": ";".join(res.get("expected_numbers", [])),
            "matched": ";".join(res.get("matched_numbers", [])), "missing": ";".join(res.get("missing_numbers", [])),
            "runtime_sec": res.get("runtime_sec"),
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=["case", "kind", "verdict", "backend", "expected", "matched", "missing", "runtime_sec"])
        w.writeheader()
        w.writerows(rows)

    summary = {
        "total_cases": len(all_items),
        "positive_cases": len(POSITIVE_CASES),
        "negative_cases": len(NEGATIVE_CASES),
        "positive_passed": pos_pass,
        "positive_inconclusive": pos_inc,
        "positive_failed": pos_fail,
        "correct_acceptance_rate_pct": round(100.0 * pos_pass / len(POSITIVE_CASES), 1),
        "false_rejection_rate_pct": round(100.0 * pos_fail / len(POSITIVE_CASES), 1),
        "inconclusive_rate_pct": round(100.0 * pos_inc / len(POSITIVE_CASES), 1),
        "negative_false_acceptance_count": neg_pass,
        "false_acceptance_rate_pct": round(100.0 * neg_pass / len(NEGATIVE_CASES), 1),
        "avg_runtime_sec": round(total_rt / len(all_items), 2),
        "note": "Benchmark success demonstrates empirical coverage on 52 real Edge-TTS clips; it does not guarantee zero production errors.",
    }
    with open(OUT_JSON, "w", encoding="utf-8") as jf:
        json.dump(summary, jf, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(synth_and_eval())
