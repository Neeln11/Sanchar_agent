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
OLD_BENCH_DIR = os.path.join(BASE_DIR, "reports", "v2.3.3_final_acceptance", "benchmark_audio")
BENCH_DIR = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "benchmark_audio")
OUT_CSV = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "REAL_AUDIO_BENCHMARK.csv")
OUT_JSON = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "REAL_AUDIO_BENCHMARK_SUMMARY.json")
HELD_OUT_JSON = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "HELD_OUT_BENCHMARK_RESULTS.json")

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
    # --- V2.3.4 Expanded Positive Cases (32 new: years, dates, multi-number, currencies, units, Hinglish) ---
    ("pos_41_year_1971", "यह ऐतिहासिक घटना 1971 में हुई थी।", "1971"),
    ("pos_42_date_16_dec_1971", "यह चित्र 16 दिसंबर 1971 की ऐतिहासिक घटना दर्शाता है।", "16;1971"),
    ("pos_43_year_1947", "भारत को 15 अगस्त 1947 को आजादी मिली।", "15;1947"),
    ("pos_44_year_1950", "भारतीय संविधान 26 जनवरी 1950 को लागू हुआ।", "26;1950"),
    ("pos_45_year_1962", "यह समझौता वर्ष 1962 में किया गया था।", "1962"),
    ("pos_46_year_1984", "यह मिशन 1984 में शुरू किया गया था।", "1984"),
    ("pos_47_year_1991", "आर्थिक सुधारों की शुरुआत 1991 में हुई।", "1991"),
    ("pos_48_year_1999", "करगिल युद्ध 1999 में लड़ा गया था।", "1999"),
    ("pos_49_year_2024", "यह रिपोर्ट 2024 में प्रकाशित हुई थी।", "2024"),
    ("pos_50_year_2025", "कंपनी ने 2025 में नया प्लांट शुरू किया।", "2025"),
    ("pos_51_year_2026", "यह शिखर सम्मेलन 2026 में आयोजित हुआ।", "2026"),
    ("pos_52_year_2030", "सरकार ने 2030 तक यह लक्ष्य रखा है।", "2030"),
    ("pos_53_inr_500", "इस सेवा की फीस ₹500 तय की गई है।", "500"),
    ("pos_54_inr_1200", "नया प्लान ₹1,200 प्रति माह से शुरू होता है।", "1200"),
    ("pos_55_lakh_5", "इस फंड से ₹5 लाख तक की मदद मिलेगी।", "5"),
    ("pos_56_crore_250", "मंत्रालय ने ₹250 करोड़ का बजट पास किया।", "250"),
    ("pos_57_pct_0_5", "तिमाही आधार पर ब्याज दर में 0.5% की वृद्धि हुई।", "0.5"),
    ("pos_58_pct_4_25", "केंद्रीय बैंक ने दर को 4.25% पर रखा।", "4.25"),
    ("pos_59_pct_18", "जीएसटी की मानक दर 18% है।", "18"),
    ("pos_60_bps_25", "नीतिगत दर में 25 bps की बढ़ोतरी की गई।", "25"),
    ("pos_61_bps_75", "पिछले साल कुल 75 bps की कटौती हुई थी।", "75"),
    ("pos_62_km_12_5", "नई मेट्रो लाइन 12.5 km लंबी होगी।", "12.5"),
    ("pos_63_km_45", "यह एक्सप्रेसवे 45 km की दूरी कम करेगा।", "45"),
    ("pos_64_dur_10_yrs", "यह समझौता अगले 10 साल तक लागू रहेगा।", "10"),
    ("pos_65_dur_30_min", "यह प्रक्रिया केवल 30 मिनट में पूरी हो जाती है।", "30"),
    ("pos_66_dur_48_hrs", "विभाग ने 48 घंटे में रिपोर्ट सौंपने को कहा है।", "48"),
    ("pos_67_hinglish_2m", "इस ऐप ने 2 million डाउनलोड का आंकड़ा पार कर लिया।", "2000000"),
    ("pos_68_hinglish_8gb", "बेस मॉडल में 8 जीबी रैम दी गई है।", "8"),
    ("pos_69_hinglish_120hz", "इस फोन में 120 हर्ट्ज डिस्प्ले मिलता है।", "120"),
    ("pos_70_multi_count_pct", "सर्वे में शामिल 40 में से 25 प्रतिशत लोगों ने सहमति जताई।", "25;40"),
    ("pos_71_count_800", "रेलवे इस रूट पर 800 नए कोच जोड़ेगा।", "800"),
    ("pos_72_count_2200", "विश्वविद्यालय में 2,200 नई सीटें बढ़ाई गईं।", "2200"),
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
    # --- V2.3.4 Expanded Negative Cases (18 new -> 30 total) ---
    ("neg_13_wrong_year_1971_vs_1981", "यह घटना 1971 में हुई थी।", "यह घटना उन्नीस सौ इक्यासी में हुई थी।"),
    ("neg_14_wrong_year_1971_vs_12001", "यह चित्र 1971 की घटना दर्शाता है।", "यह चित्र बारह हजार एक की घटना दर्शाता है।"),
    ("neg_15_omitted_year_1971", "यह ऐतिहासिक युद्ध 1971 में हुआ था।", "यह ऐतिहासिक युद्ध कई दशक पहले हुआ था।"),
    ("neg_16_wrong_year_1947_vs_1957", "देश को 1947 में आजादी मिली।", "देश को उन्नीस सौ सत्तावन में आजादी मिली।"),
    ("neg_17_wrong_year_1999_vs_1990", "यह मिशन 1999 में पूरा हुआ।", "यह मिशन उन्नीस सौ नब्बे में पूरा हुआ।"),
    ("neg_18_wrong_year_2026_vs_2006", "यह बैठक 2026 में आयोजित हुई।", "यह बैठक दो हजार छह में आयोजित हुई।"),
    ("neg_19_wrong_year_2024_vs_2022", "यह रिपोर्ट 2024 में जारी हुई।", "यह रिपोर्ट दो हजार बाइस में जारी हुई।"),
    ("neg_20_multi_16_dec_1971_vs_1981", "यह घटना 16 दिसंबर 1971 की है।", "यह घटना सोलह दिसंबर उन्नीस सौ इक्यासी की है।"),
    ("neg_21_wrong_500_vs_50", "इस सेवा की फीस ₹500 है।", "इस सेवा की फीस पचास रुपये है।"),
    ("neg_22_wrong_1200_vs_120", "नया प्लान ₹1,200 का है।", "नया प्लान एक सौ बीस रुपये का है।"),
    ("neg_23_wrong_7_5pct_vs_75pct", "जीडीपी ग्रोथ 7.5% रहने का अनुमान है।", "जीडीपी ग्रोथ पचहत्तर प्रतिशत रहने का अनुमान है।"),
    ("neg_24_wrong_3_5pct_vs_35pct", "मुद्रास्फीति दर 3.5% पर आ गई।", "मुद्रास्फीति दर पैंतीस प्रतिशत पर आ गई।"),
    ("neg_25_wrong_25bps_vs_40bps", "दर में 25 bps की बढ़ोतरी हुई।", "दर में चालीस बेसिस पॉइंट की बढ़ोतरी हुई।"),
    ("neg_26_wrong_45km_vs_85km", "नया मार्ग 45 km लंबा है।", "नया मार्ग पचासी किलोमीटर लंबा है।"),
    ("neg_27_wrong_10yrs_vs_20yrs", "यह नियम 10 साल तक लागू रहेगा।", "यह नियम बीस साल तक लागू रहेगा।"),
    ("neg_28_wrong_48hrs_vs_24hrs", "रिपोर्ट 48 घंटे में देनी होगी।", "रिपोर्ट चौबीस घंटे में देनी होगी।"),
    ("neg_29_omitted_800", "रेलवे 800 नए कोच जोड़ेगा।", "रेलवे कई नए कोच जोड़ेगा।"),
    ("neg_30_wrong_2200_vs_220", "कुल 2,200 सीटें बढ़ाई गईं।", "कुल दो सौ बीस सीटें बढ़ाई गईं।"),
]

# Separate Held-Out Benchmark Set (never used for tuning rules)
HELD_OUT_POSITIVE = [
    ("ho_pos_01_yr_1965", "यह समझौता 1965 में साइन हुआ था।", "1965"),
    ("ho_pos_02_yr_1975", "आर्यभट्ट उपग्रह 1975 में लॉन्च हुआ।", "1975"),
    ("ho_pos_03_date_2_oct_1969", "यह संस्थान 2 अक्टूबर 1969 को बना।", "2;1969"),
    ("ho_pos_04_yr_2028", "अगला बड़ा आयोजन 2028 में होगा।", "2028"),
    ("ho_pos_05_pct_8_2", "इस क्षेत्र में 8.2% की बढ़त दर्ज हुई।", "8.2"),
    ("ho_pos_06_bps_35", "बैंक ने 35 bps का बदलाव किया।", "35"),
    ("ho_pos_07_km_19_5", "यह सुरंग 19.5 km लंबी है।", "19.5"),
    ("ho_pos_08_inr_3500", "सरकार ने ₹3,500 करोड़ की मंजूरी दी।", "3500"),
    ("ho_pos_09_dur_15_min", "सिस्टम 15 मिनट में अपडेट हो जाता है।", "15"),
    ("ho_pos_10_cnt_640", "इस अभियान में 640 टीमें काम कर रही हैं।", "640"),
    ("ho_pos_11_cnt_9500", "पोर्टल पर 9,500 आवेदन प्राप्त हुए।", "9500"),
    ("ho_pos_12_million_3", "प्लेटफॉर्म के 3 million सक्रिय यूजर हैं।", "3000000"),
]

HELD_OUT_NEGATIVE = [
    ("ho_neg_01_yr_1965_vs_1985", "यह समझौता 1965 में साइन हुआ।", "यह समझौता उन्नीस सौ पचासी में साइन हुआ।"),
    ("ho_neg_02_yr_1975_vs_1955", "उपग्रह 1975 में लॉन्च हुआ।", "उपग्रह उन्नीस सौ पचपन में लॉन्च हुआ।"),
    ("ho_neg_03_date_1969_vs_1979", "संस्थान 2 अक्टूबर 1969 को बना।", "संस्थान दो अक्टूबर उन्नीस सौ उनासी को बना।"),
    ("ho_neg_04_pct_8_2_vs_18_2", "इस क्षेत्र में 8.2% की बढ़त हुई।", "इस क्षेत्र में अठारह दशमलव दो प्रतिशत की बढ़त हुई।"),
    ("ho_neg_05_km_19_5_vs_9_5", "यह सुरंग 19.5 km लंबी है।", "यह सुरंग नौ दशमलव पांच किलोमीटर लंबी है।"),
    ("ho_neg_06_inr_3500_vs_5300", "सरकार ने ₹3,500 करोड़ दिए।", "सरकार ने पांच हजार तीन सौ करोड़ दिए।"),
    ("ho_neg_07_omitted_640", "इस अभियान में 640 टीमें हैं।", "इस अभियान में अनेक टीमें हैं।"),
    ("ho_neg_08_wrong_9500_vs_950", "कुल 9,500 आवेदन प्राप्त हुए।", "कुल नौ सौ पचास आवेदन प्राप्त हुए।"),
]


def _log_bench(msg):
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    log_p = os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "benchmark_progress.log")
    os.makedirs(os.path.dirname(log_p), exist_ok=True)
    with open(log_p, "a", encoding="utf-8") as plf:
        plf.write(line + "\n")
        plf.flush()


async def _synth_edge_tts(tts_txt, mp3_p):
    c = edge_tts.Communicate(tts_txt, "hi-IN-SwaraNeural", rate="+0%")
    await c.save(mp3_p)


def _run_suite(pos_cases, neg_cases, bench_dir, reuse_dir=None, checkpoint_path=None):
    os.makedirs(bench_dir, exist_ok=True)
    completed_by_case = {}
    if checkpoint_path and os.path.exists(checkpoint_path):
        with open(checkpoint_path, "r", encoding="utf-8") as cpf:
            for line in cpf:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    completed_by_case[rec["case"]] = rec
                except Exception:
                    pass
    _log_bench(f"Suite start: {len(pos_cases)} pos + {len(neg_cases)} neg (resumed {len(completed_by_case)} from checkpoint)")

    rows = []
    pos_pass = pos_inc = pos_fail = 0
    neg_pass = neg_inc = neg_fail = 0
    total_rt = 0.0

    all_items = [("POSITIVE", n, exp_s, exp_s, exp_num) for n, exp_s, exp_num in pos_cases] + [
        ("NEGATIVE", n, exp_s, spoken_s, None) for n, exp_s, spoken_s in neg_cases
    ]

    for idx, (kind, name, exp_script, spoken_script, _) in enumerate(all_items, 1):
        if name in completed_by_case:
            rec = completed_by_case[name]
            verdict = rec["verdict"]
            total_rt += float(rec.get("runtime_sec", 0.0))
            if kind == "POSITIVE":
                if verdict == "PASSED": pos_pass += 1
                elif verdict == "INCONCLUSIVE": pos_inc += 1
                else: pos_fail += 1
            else:
                if verdict == "PASSED": neg_pass += 1
                elif verdict == "INCONCLUSIVE": neg_inc += 1
                else: neg_fail += 1
            rows.append(rec)
            continue

        mp3_p = os.path.join(bench_dir, f"{name}.mp3")
        wav_p = os.path.join(bench_dir, f"{name}_clean_voice.wav")
        mp4_p = os.path.join(bench_dir, f"{name}.mp4")

        if (not os.path.exists(wav_p) or not os.path.exists(mp4_p)) and reuse_dir:
            old_wav = os.path.join(reuse_dir, f"{name}_clean_voice.wav")
            old_mp4 = os.path.join(reuse_dir, f"{name}.mp4")
            if os.path.exists(old_wav) and os.path.exists(old_mp4):
                import shutil
                shutil.copy2(old_wav, wav_p)
                shutil.copy2(old_mp4, mp4_p)

        if not os.path.exists(wav_p) or not os.path.exists(mp4_p):
            tts_txt = hn.verbalize_hindi_text(spoken_script)
            _log_bench(f"[{idx}/{len(all_items)}] {name}: synthesizing TTS...")
            asyncio.run(_synth_edge_tts(tts_txt, mp3_p))
            subprocess.run([FFMPEG, "-y", "-i", mp3_p, "-ar", "16000", "-ac", "1", wav_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=True)
            subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=5", "-i", wav_p, "-shortest", "-c:v", "libx264", "-c:a", "aac", "-ar", "48000", mp4_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=True)
            if os.path.exists(mp3_p):
                os.remove(mp3_p)

        _log_bench(f"[{idx}/{len(all_items)}] {name}: validating audio...")
        manifest = hn.build_numerical_manifest([{"hi": exp_script}])
        res = av.validate_rendered_audio(mp4_p, exp_script, model_size="tiny", allow_stronger_fallback=True, numerical_manifest=manifest)
        verdict = res.get("verdict")
        total_rt += float(res.get("runtime_sec", 0.0))
        _log_bench(f"[{idx}/{len(all_items)}] {name} -> {verdict} ({res.get('runtime_sec')}s, backend={res.get('asr_backend_used')})")

        if kind == "POSITIVE":
            if verdict == "PASSED": pos_pass += 1
            elif verdict == "INCONCLUSIVE": pos_inc += 1
            else: pos_fail += 1
        else:
            if verdict == "PASSED": neg_pass += 1
            elif verdict == "INCONCLUSIVE": neg_inc += 1
            else: neg_fail += 1

        row_rec = {
            "case": name, "kind": kind, "verdict": verdict,
            "backend": res.get("asr_backend_used"), "expected": ";".join(res.get("expected_numbers", [])),
            "matched": ";".join(res.get("matched_numbers", [])), "missing": ";".join(res.get("missing_numbers", [])),
            "runtime_sec": res.get("runtime_sec"),
        }
        rows.append(row_rec)
        if checkpoint_path:
            with open(checkpoint_path, "a", encoding="utf-8") as cpf:
                cpf.write(json.dumps(row_rec, ensure_ascii=False) + "\n")
                cpf.flush()
                os.fsync(cpf.fileno())

    summary = {
        "total_cases": len(all_items),
        "positive_cases": len(pos_cases),
        "negative_cases": len(neg_cases),
        "positive_passed": pos_pass,
        "positive_inconclusive": pos_inc,
        "positive_failed": pos_fail,
        "correct_acceptance_rate_pct": round(100.0 * pos_pass / max(1, len(pos_cases)), 1),
        "false_rejection_rate_pct": round(100.0 * pos_fail / max(1, len(pos_cases)), 1),
        "inconclusive_rate_pct": round(100.0 * pos_inc / max(1, len(pos_cases)), 1),
        "negative_false_acceptance_count": neg_pass,
        "false_acceptance_rate_pct": round(100.0 * neg_pass / max(1, len(neg_cases)), 1),
        "avg_runtime_sec": round(total_rt / max(1, len(all_items)), 2),
    }
    return rows, summary


def synth_and_eval():
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    main_ckpt = os.path.join(os.path.dirname(OUT_CSV), "benchmark_checkpoint_main.jsonl")
    ho_ckpt = os.path.join(os.path.dirname(OUT_CSV), "benchmark_checkpoint_held_out.jsonl")
    rows, summary = _run_suite(POSITIVE_CASES, NEGATIVE_CASES, BENCH_DIR, reuse_dir=OLD_BENCH_DIR, checkpoint_path=main_ckpt)
    summary["note"] = f"Empirical coverage on {summary['total_cases']} real Edge-TTS clips ({summary['positive_cases']} pos + {summary['negative_cases']} neg)."
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=["case", "kind", "verdict", "backend", "expected", "matched", "missing", "runtime_sec"])
        w.writeheader()
        w.writerows(rows)
    with open(OUT_JSON, "w", encoding="utf-8") as jf:
        json.dump(summary, jf, indent=2)

    ho_rows, ho_summary = _run_suite(HELD_OUT_POSITIVE, HELD_OUT_NEGATIVE, os.path.join(BENCH_DIR, "held_out"), checkpoint_path=ho_ckpt)
    ho_summary["note"] = f"Separate held-out real Edge-TTS suite ({ho_summary['total_cases']} cases)."
    with open(HELD_OUT_JSON, "w", encoding="utf-8") as hjf:
        json.dump({"summary": ho_summary, "cases": ho_rows}, hjf, indent=2, ensure_ascii=False)

    print("MAIN_BENCHMARK:", json.dumps(summary, indent=2))
    print("HELD_OUT_BENCHMARK:", json.dumps(ho_summary, indent=2))


if __name__ == "__main__":
    synth_and_eval()
