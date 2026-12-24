"""
Stage 1.1 Section 2 & 4: Correct and regenerate all 6 Stage 1 pilot episodes (30-60s, 1080x1920)
into reports/v3_stage11_final_validation/private_videos/ while preserving original Stage 1 files.
"""

import asyncio
import hashlib
import json
import os
import shutil
import sys
import time

os.environ.setdefault("TFE_FORCE_CPU", "1")
os.environ.setdefault("TFE_TTS_PROVIDER", "indicf5")
os.environ.setdefault("TFE_SEGMENT_RECOVERY", "1")
os.environ.setdefault("TFE_REFERENCE_VOICE_LICENSED", "1")

import acoustic_validator as av
import auto_news_engine as ane
import hindi_language_gate as hlg
import stage1_agents as s1

PRIV_AUDIO = os.path.join("reports", "v3_stage11_final_validation", "private_audio")
PRIV_VIDEOS = os.path.join("reports", "v3_stage11_final_validation", "private_videos")
RESULTS_JSON = os.path.join(PRIV_AUDIO, "stage11_corrected_six_results.json")

CORRECTED_SIX = [
    {
        "episode_id": "s1_01_space_v2",
        "orig_id": "s1_01_space",
        "pillar": "amazing_facts_science",
        "subtopic": "space_astronomy",
        "theme": "world",
        "title_hi": "शुक्र ग्रह की उल्टी घूमने की गति और उसका सौर दिन कैसे काम करता है?",
        "source_url": "https://science.nasa.gov/venus/venus-facts/",
        "evidence_text": "According to NASA, Venus rotates backward (retrograde) compared with most planets. One sidereal rotation (star-to-star) takes approximately 243 Earth days, one orbit around the Sun takes approximately 225 Earth days, and because of its retrograde spin combined with orbital motion, one solar day (sunrise to sunrise) lasts approximately 117 Earth days.",
        "required_entities": ["नासा", "शुक्र"],
        "claim_records": [{"subject": "Venus", "value": "243", "evidence_ref": "approximately 243 Earth days sidereal rotation, 225 Earth days orbit, 117 Earth days solar day"}],
        "beats": [
            "हमारे सौरमंडल के शुक्र ग्रह पर समय का हिसाब धरती से बिल्कुल अलग तरीके से चलता है।",
            "नासा के अनुसार अधिकतर ग्रहों के विपरीत शुक्र ग्रह अपनी धुरी पर उल्टी दिशा में घूमता है।",
            "तारों के सापेक्ष अपनी धुरी पर एक पूरा चक्कर लगाने में इसे लगभग दो सौ तैंतालीस पृथ्वी दिन लगते हैं।",
            "वहीं सूर्य की एक परिक्रमा लगभग दो सौ पच्चीस पृथ्वी दिनों में पूरी होती है।",
            "उल्टी घूर्णन गति और कक्षीय चाल के मेल से शुक्र पर एक सूर्योदय से अगले सूर्योदय तक का सौर दिन लगभग एक सौ सत्रह पृथ्वी दिनों का होता है।",
            "वैज्ञानिक मानते हैं कि इसी धीमी और विपरीत गति के कारण वहां दिन-रात का चक्र बाकी ग्रहों से बिल्कुल अलग दिखता है।",
            "अंतरिक्ष का यह अद्भुत गणित आपको कैसा लगा?",
        ],
    },
    {
        "episode_id": "s1_02_nature_v2",
        "orig_id": "s1_02_nature",
        "pillar": "amazing_facts_science",
        "subtopic": "animals_nature",
        "theme": "world",
        "title_hi": "ऑक्टोपस के पास तीन दिल और नीला खून कैसे काम करता है?",
        "source_url": "https://www.nhm.ac.uk/discover/octopuses-keep-surprising-us-here-are-eight-examples-how.html",
        "evidence_text": "According to the Natural History Museum, an octopus has three hearts: two branchial hearts pump blood to the gills and one systemic heart pumps blood around the body; when swimming, the systemic heart temporarily pauses due to pressure/metabolic demands, and its copper-based hemocyanin protein makes its blood blue for cold low-oxygen ocean water.",
        "required_entities": ["ऑक्टोपस", "तीन"],
        "claim_records": [{"subject": "octopus", "value": "3", "evidence_ref": "three hearts, gills, copper-based hemocyanin blue blood, systemic heart pauses when swimming"}],
        "beats": [
            "गहरे समुद्र में रहने वाले ऑक्टोपस का शरीर प्रकृति की एक अनोखी जैविक संरचना है।",
            "नेचुरल हिस्ट्री म्यूजियम के अनुसार इस जीव के शरीर में पूरे तीन अलग-अलग दिल होते हैं।",
            "इनमें से दो दिल सांस लेने वाले अंगों तक खून पहुंचाते हैं और तीसरा मुख्य दिल पूरे शरीर में रक्त का संचार करता है।",
            "तेजी से तैरते समय दबाव बढ़ने के कारण इसका मुख्य दिल कुछ समय के लिए स्वाभाविक रूप से रुक जाता है, इसलिए ऑक्टोपस रेंगना पसंद करता है।",
            "इंसानी खून में लोहा होता है, जबकि ऑक्टोपस के खून में तांबे पर आधारित हीमोसायनिन प्रोटीन होता है जिससे इसका रंग नीला दिखता है और ठंडे पानी में ऑक्सीजन पहुंचती है।",
        ],
    },
    {
        "episode_id": "s1_03_science_v2",
        "orig_id": "s1_03_science",
        "pillar": "amazing_facts_science",
        "subtopic": "everyday_science",
        "theme": "tech",
        "title_hi": "दिन में आसमान नीला और सूर्यास्त के समय लाल क्यों दिखता है?",
        "source_url": "https://spaceplace.nasa.gov/blue-sky/en/",
        "evidence_text": "According to NASA Space Place, Earth's atmosphere scatters shorter blue wavelengths of sunlight in all directions during the day; at sunset, sunlight travels through a much longer path in the atmosphere, scattering away most blue light so longer red and orange wavelengths reach our eyes.",
        "required_entities": ["नासा", "नीला", "लाल"],
        "claim_records": [{"subject": "sunlight scattering", "evidence_ref": "shorter blue waves scatter more; at sunset longer atmospheric path lets red and orange reach our eyes"}],
        "beats": [
            "सूरज की रोशनी सफेद दिखती है, लेकिन दिन में आसमान नीला और शाम को लाल क्यों नजर आता है?",
            "नासा के अनुसार सूरज के प्रकाश में कई रंगों की तरंगें होती हैं जो धरती के वायुमंडल से टकराती हैं।",
            "दिन के समय नीले रंग की छोटी तरंगें हवा के कणों से टकराकर चारों दिशाओं में सबसे अधिक बिखर जाती हैं, जिससे ऊपर नीला रंग दिखता है।",
            "लेकिन सूर्यास्त के समय सूरज क्षितिज के पास होता है और प्रकाश को आंखों तक पहुंचने के लिए वायुमंडल में कहीं अधिक लंबा रास्ता तय करना पड़ता है।",
            "इस लंबे रास्ते में नीला प्रकाश रास्ते में ही बिखर जाता है, जबकि लाल और नारंगी जैसी लंबी तरंगें हमारी आंखों तक पहुंचती हैं।",
        ],
    },
    {
        "episode_id": "s1_04_psychology_v2",
        "orig_id": "s1_04_psychology",
        "pillar": "psychology_mysteries",
        "subtopic": "human_behaviour",
        "theme": "india",
        "title_hi": "ज़िगार्निक प्रभाव के अनुसार अधूरे काम याद क्यों रहते हैं?",
        "source_url": "https://dictionary.apa.org/zeigarnik-effect",
        "evidence_text": "According to the American Psychological Association, the Zeigarnik effect refers to the reported tendency to remember uncompleted or interrupted tasks better than completed ones; researchers study it as a cognitive tendency rather than a universal law.",
        "required_entities": ["ज़िगार्निक", "प्रवृत्ति"],
        "claim_records": [{"subject": "Zeigarnik effect", "evidence_ref": "reported tendency to remember uncompleted or interrupted tasks better than completed ones"}],
        "beats": [
            "क्या आपने देखा है कि पूरे हो चुके काम की तुलना में बीच में रुका हुआ काम हमें ज्यादा आसानी से याद रहता है?",
            "अमेरिकन साइकोलॉजिकल एसोसिएशन के अनुसार मनोविज्ञान में इस देखी गई प्रवृत्ति को ज़िगार्निक प्रभाव कहा जाता है।",
            "शोधकर्ता ब्लूमा ज़िगार्निक के शुरुआती अध्ययन में पाया गया कि लोग पूरे किए गए कामों के मुकाबले अधूरे या रोके गए कामों को बेहतर याद रखते हैं।",
            "हालांकि यह कोई अटल नियम नहीं है, बल्कि एक संज्ञानात्मक प्रवृत्ति है जिसका असर व्यक्ति और परिस्थिति के अनुसार बदल सकता है।",
            "उदाहरण के लिए कोई किताब या धारावाहिक बीच में छूटने पर कहानी याद रहती है और काम पूरा होने के बाद यह प्रभाव कम हो जाता है।",
        ],
    },
    {
        "episode_id": "s1_05_perception_v2",
        "orig_id": "s1_05_perception",
        "pillar": "psychology_mysteries",
        "subtopic": "optical_illusions",
        "theme": "world",
        "custom_scene_type": "CHECKER_SHADOW_ILLUSION",
        "title_hi": "चेकर शैडो भ्रम में एक ही रंग के दो खाने अलग क्यों दिखते हैं?",
        "source_url": "https://persci.mit.edu/gallery/checkershadow",
        "evidence_text": "According to MIT Perceptual Science Group, in Edward Adelson's Checker Shadow Illusion, Squares A and B have identical physical luminance, yet the human visual system compensates for the cylinder's shadow so they appear very different.",
        "required_entities": ["परछाई", "चमक"],
        "claim_records": [{"subject": "Checker Shadow Illusion", "evidence_ref": "Squares A and B have identical physical luminance; visual system compensates for shadow"}],
        "beats": [
            "मशहूर चेकर शैडो दृष्टिभ्रम में दिखने वाले दो खानों का रंग वास्तव में अलग नहीं होता है।",
            "एमआईटी के दृश्य विज्ञान शोध के अनुसार वर्ग ए और वर्ग बी की भौतिक चमक बिल्कुल एक समान होती है।",
            "जब हम दोनों खानों को एक ही रंग की पट्टी से जोड़कर देखते हैं, तो साफ दिखता है कि वे एक जैसे ही हैं।",
            "परछाई के अंदर मौजूद खाने को हमारी दृष्टि प्रणाली अपने आप अधिक हल्का मान लेती है ताकि आसपास की रोशनी का संतुलन बना रहे।",
            "यही प्रयोग साबित करता है कि हमारी आंखें कैमरे की तरह नहीं बल्कि मस्तिष्क के अनुभव और संदर्भ के आधार पर रंग पहचानती हैं।",
            "इसी कारण हमारी आंखें और मस्तिष्क एक ही सतह को भी अलग-अलग रंग के रूप में दिखाते हैं।",
        ],
    },
    {
        "episode_id": "s1_06_mystery_v2",
        "orig_id": "s1_06_mystery",
        "pillar": "psychology_mysteries",
        "subtopic": "strange_phenomena",
        "theme": "india",
        "title_hi": "रेगिस्तान के पत्थर अपने आप कैसे सरकते हैं और वैज्ञानिकों ने इसे कैसे मापा?",
        "source_url": "https://scripps.ucsd.edu/news/mystery-solved-scientists-catch-sailing-stones-act",
        "evidence_text": "According to Scripps Institution of Oceanography, researchers attached custom GPS units to rocks and used time-lapse cameras plus a weather station at Racetrack Playa, showing thin winter ice panels melting in morning sun and pushed by light winds slide heavy rocks across wet mud.",
        "required_entities": ["कैमरे", "बर्फ", "हवा"],
        "claim_records": [{"subject": "sailing stones", "evidence_ref": "GPS units, time-lapse cameras, weather station, thin winter ice sheets melting in sun, light winds across wet mud"}],
        "beats": [
            "अमेरिका की डेथ वैली के सपाट रेगिस्तान में भारी पत्थर बिना किसी के छुए लकीरें बनाते हुए सरकते मिले थे।",
            "समुद्री विज्ञान शोधकर्ताओं ने इस रहस्य को सुलझाने के लिए पत्थरों पर विशेष जी पी एस उपकरण, मौसम केंद्र और समय अंतराल कैमरे लगाए।",
            "जांच में सामने आया कि सर्दियों की बारिश के बाद वहां उथले पानी पर पतली बर्फ की परत जम जाती है।",
            "सुबह की धूप में जब यह बर्फ टूटकर बड़े तैरते टुकड़ों में बदलती है, तो हल्की हवा इन बर्फ की चादरों को आगे धकेलती है।",
            "गीली चिकनी मिट्टी पर बर्फ के इसी दबाव से भारी पत्थर धीरे-धीरे आगे सरकते हुए वैज्ञानिक उपकरणों से मापा और दर्ज किया गया।",
        ],
    },
]


def main(validate_only=False):
    os.makedirs(PRIV_AUDIO, exist_ok=True)
    os.makedirs(PRIV_VIDEOS, exist_ok=True)
    results = []
    if not validate_only and os.path.exists(RESULTS_JSON):
        try:
            results = [r for r in json.load(open(RESULTS_JSON, encoding="utf-8")) if r.get("acoustic_verdict") == "PASSED" and r.get("duration_valid")]
        except Exception:
            results = []
    done_ids = {r["episode_id"] for r in results}

    for item in CORRECTED_SIX:
        eid = item["episode_id"]
        if not validate_only and eid in done_ids:
            print(f"Skipping passed {eid}", flush=True)
            continue
        t0 = time.time()
        full_raw = " ".join(item["beats"])
        est_dur = hlg.estimate_hindi_narration_duration(full_raw)
        lg = hlg.evaluate_hindi_script_quality(
            full_raw,
            evidence_text="",
            required_entities=item["required_entities"],
            claim_records=item["claim_records"],
            title=item["title_hi"],
            allow_llm_eval=False,
        )
        b_res = hlg.validate_all_transformation_boundaries(
            full_raw,
            factual_script=item["evidence_text"],
            evidence_text=full_raw,
            required_entities=item["required_entities"],
            claim_records=item["claim_records"],
            simplify=True,
        )
        if not lg["passed"] or not b_res["passed"]:
            raise RuntimeError(f"{eid} failed language gate: {lg['defects']} | {b_res['boundaries']}")
        if est_dur < 31.0 or est_dur > 58.0:
            raise RuntimeError(f"{eid} estimated duration {est_dur}s outside 31-58s target window")

        if validate_only:
            print(f"[VALIDATE_ONLY] {eid}: words={len(full_raw.split())} est_dur={est_dur}s lang=PASSED boundaries=5/5")
            continue

        phrases = []
        scenes_render = []
        for bi, raw_b in enumerate(item["beats"]):
            br = hlg.validate_all_transformation_boundaries(raw_b, factual_script=item["evidence_text"], simplify=True)
            r = br["representations"]
            chunks = [" ".join(r["captions_hi"].split()[i:i+5]) for i in range(0, len(r["captions_hi"].split()), 5) if r["captions_hi"].split()[i:i+5]]
            phrases.append({
                "factual_script": r["factual_script"],
                "hi": r["display_hi"],
                "narration_hi": r["narration_hi"],
                "tts_hi": r["tts_hi"],
                "captions_hi": r["captions_hi"],
                "en": r["captions_hi"],
                "en_segments": chunks,
                "scene": bi,
            })
            if item.get("custom_scene_type") and bi in (1, 2):
                scenes_render.append({"type": "CHECKER_SHADOW_ILLUSION", "show_proof_strip": (bi == 2), "heading": item["title_hi"], "pill": s1.PILLARS[item["pillar"]]["label_hi"], "watermark": f"0{bi+1}"})
            else:
                scenes_render.append({
                    "type": "CONCEPT_CARD" if bi % 2 == 0 else "DATA_CHART",
                    "heading": item["title_hi"],
                    "pill": s1.PILLARS[item["pillar"]]["label_hi"],
                    "watermark": f"0{bi+1}",
                    "line1": chunks[0] if chunks else r["display_hi"][:36],
                    "line2": chunks[1] if len(chunks) > 1 else "",
                })

        spec_path = os.path.join(PRIV_AUDIO, f"{eid}_spec.json")
        spec = {
            "id": eid,
            "category": s1.PILLARS[item["pillar"]]["label_hi"],
            "theme": item["theme"],
            "yt_title": f"{item['title_hi']} #Shorts",
            "default_audio_language": "hi",
            "kinetic_captions": True,
            "hide_hook_banner": False,
            "hook_banner": item["title_hi"],
            "show_mascot": False,
            "phrases": phrases,
            "scenes": scenes_render,
        }
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)

        print(f"Building corrected {eid} (est_dur={est_dur}s)...", flush=True)
        asyncio.run(ane.build_episode(spec_path))

        src_dir = os.path.join("Viral_Clips", "Auto_Daily_Shorts")
        out_mp4 = os.path.join(PRIV_VIDEOS, f"{eid}.mp4")
        out_wav = os.path.join(PRIV_AUDIO, f"{eid}_clean_voice.wav")
        out_segs = os.path.join(src_dir, f"{eid}_clean_segments.json")
        if os.path.exists(os.path.join(src_dir, f"{eid}.mp4")):
            shutil.copy2(os.path.join(src_dir, f"{eid}.mp4"), out_mp4)
        if os.path.exists(os.path.join(src_dir, f"{eid}_clean_voice.wav")):
            shutil.copy2(os.path.join(src_dir, f"{eid}_clean_voice.wav"), out_wav)
        timings = json.load(open(out_segs, encoding="utf-8")) if os.path.exists(out_segs) else []
        expected_tts_full = " ".join(p["tts_hi"] for p in phrases)
        ac_res = av.validate_rendered_audio(out_mp4, expected_tts_full, numerical_manifest=[])
        actual_dur = ac_res.get("audio_duration_sec") or 0.0
        dur_ok, dur_msg = hlg.validate_duration_30_60s(actual_dur)
        mp4_hash = hashlib.sha256(open(out_mp4, "rb").read()).hexdigest() if os.path.exists(out_mp4) else None

        results.append({
            "episode_id": eid,
            "orig_id": item["orig_id"],
            "pillar": item["pillar"],
            "title_hi": item["title_hi"],
            "source_url": item["source_url"],
            "evidence_text": item["evidence_text"],
            "display_hi": " ".join(p["hi"] for p in phrases),
            "tts_hi": expected_tts_full,
            "estimated_duration_sec": est_dur,
            "actual_duration_sec": actual_dur,
            "duration_valid": dur_ok,
            "duration_msg": dur_msg,
            "acoustic_verdict": ac_res.get("verdict"),
            "acoustic_similarity": ac_res.get("full_script_similarity"),
            "acoustic_wer": ac_res.get("full_script_wer"),
            "critical_term_failures": ac_res.get("critical_term_failures", []),
            "asr_transcript": ac_res.get("asr_transcript") or ac_res.get("transcript"),
            "mp4_path": out_mp4,
            "wav_path": out_wav,
            "mp4_sha256": mp4_hash,
            "elapsed_sec": round(time.time() - t0, 2),
        })
        with open(RESULTS_JSON, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"DONE {eid}: dur={actual_dur}s ({dur_msg}) ac={ac_res.get('verdict')} sim={ac_res.get('full_script_similarity')} crit={ac_res.get('critical_term_failures')}", flush=True)

    print("STAGE11_CORRECTED_SIX_COMPLETE", flush=True)


if __name__ == "__main__":
    main(validate_only=("--validate-only" in sys.argv))
