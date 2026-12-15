"""
Stage 1 Local 6-Episode Pilot Generator & Validator (Section 17):
3 Amazing Facts & Science (Space, Nature, Everyday Science) +
3 Psychology & Mysteries (Psychology, Optical Illusion, Historical Mystery).
Outputs private MP4s/WAVs to gitignored folders; never uploads publicly.
"""

import asyncio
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
import contextual_bandit as cb_mod
import stage1_agents as s1

PRIV_AUDIO = os.path.join("reports", "v3_stage1_universal_hindi_shorts", "private_audio")
PRIV_VIDEOS = os.path.join("reports", "v3_stage1_universal_hindi_shorts", "private_videos")
RESULTS_JSON = os.path.join(PRIV_AUDIO, "stage1_pilot_results.json")

PILOT_CANDIDATES = [
    {
        "episode_id": "s1_01_space",
        "pillar": "amazing_facts_science",
        "subtopic": "space_astronomy",
        "subject_key": "venus_retrograde_rotation",
        "angle_key": "day_longer_than_year",
        "theme": "world",
        "title_hi": "शुक्र ग्रह पर एक दिन उसके एक साल से भी बड़ा क्यों होता है?",
        "topic_summary": "Venus rotates backwards (retrograde) so slowly that one Venusian day takes 243 Earth days while its orbit takes 225 Earth days.",
        "evidence_text": "According to NASA, Venus rotates backward (retrograde) compared with most planets, and one sidereal day on Venus lasts 243 Earth days while one orbit around the Sun takes 225 Earth days.",
        "source_url": "https://science.nasa.gov/venus/venus-facts/",
        "audience_relevance": 18, "curiosity_potential": 19, "evidence_reliability": 20,
        "visual_storytelling": 14, "originality": 14, "timeliness_or_evergreen": 10,
        "required_entities": ["नासा", "शुक्र"],
        "claim_records": [{"subject": "Venus", "value": "243", "unit": "COUNT", "evidence_ref": "one day on Venus lasts 243 Earth days while one orbit takes 225 Earth days"}],
        "candidate_hooks": [
            {"hook_type": "surprising_comparison", "hi": "हमारे सौरमंडल के शुक्र ग्रह पर एक दिन उसके पूरे एक साल से भी लंबा होता है।"},
            {"hook_type": "curiosity_question", "hi": "क्या आप सोच सकते हैं कि किसी ग्रह पर सूरज पश्चिम से उगता दिखाई दे?"},
            {"hook_type": "contrast_lead", "hi": "धरती जहां चौबीस घंटे में घूमती है, वहीं शुक्र ग्रह उल्टी दिशा में बेहद धीरे घूमता है।"},
            {"hook_type": "mystery_lead", "hi": "सौरमंडल का एक ऐसा अनोखा ग्रह है जहां कल से पहले अगला साल आ जाता है।"},
            {"hook_type": "metric_lead", "hi": "शुक्र ग्रह अपनी धुरी पर एक चक्कर पूरा करने में दो सौ तैंतालीस दिन लगाता है।"},
        ],
        "body_beats": [
            "नासा के अनुसार अधिकतर ग्रहों के विपरीत शुक्र ग्रह उल्टी दिशा में घूमता है।",
            "अपनी धुरी पर एक चक्कर पूरा करने में इसे दो सौ तैंतालीस दिन लगते हैं, जबकि सूर्य का चक्कर दो सौ पच्चीस दिन में पूरा होता है।",
            "इसी धीमी और उल्टी गति के कारण वहां का एक दिन एक साल से बड़ा हो जाता है।",
            "अंतरिक्ष का यह अद्भुत नियम आपको कैसा लगा?",
        ],
        "hashtags": ["#अंतरिक्ष", "#शुक्रग्रह", "#विज्ञान", "#TheFactEngine", "#Shorts"],
    },
    {
        "episode_id": "s1_02_nature",
        "pillar": "amazing_facts_science",
        "subtopic": "animals_nature",
        "subject_key": "octopus_three_hearts_blue_blood",
        "angle_key": "oxygen_adaptation_deep_sea",
        "theme": "world",
        "title_hi": "ऑक्टोपस के पास तीन दिल और नीला खून क्यों होता है?",
        "topic_summary": "Octopuses have three hearts and copper-rich hemocyanin blue blood adapted for cold low-oxygen ocean water.",
        "evidence_text": "According to marine biologists at the Natural History Museum, an octopus has three hearts (two pump blood to the gills and one pumps to the body) and uses copper-based hemocyanin, making its blood blue.",
        "source_url": "https://www.nhm.ac.uk/discover/octopuses-keep-surprising-us-here-are-eight-examples-how.html",
        "audience_relevance": 18, "curiosity_potential": 19, "evidence_reliability": 19,
        "visual_storytelling": 14, "originality": 13, "timeliness_or_evergreen": 10,
        "required_entities": ["ऑक्टोपस", "तीन"],
        "claim_records": [{"subject": "octopus", "value": "3", "unit": "COUNT", "evidence_ref": "an octopus has three hearts and copper-based blue blood"}],
        "candidate_hooks": [
            {"hook_type": "surprising_fact", "hi": "समुद्र में रहने वाले ऑक्टोपस के शरीर में एक नहीं बल्कि तीन अलग-अलग दिल धड़कते हैं।"},
            {"hook_type": "curiosity_question", "hi": "इंसानों का खून लाल होता है, लेकिन ऑक्टोपस का खून नीला क्यों दिखाई देता है?"},
            {"hook_type": "contrast_lead", "hi": "गहरे समुद्र में जिंदा रहने के लिए ऑक्टोपस के पास तीन दिल और नीला खून होता है।"},
            {"hook_type": "mystery_lead", "hi": "समुद्र का यह अनोखा जीव तैरते समय अपने एक दिल को थोड़ी देर के लिए रोक लेता है।"},
            {"hook_type": "nature_hook", "hi": "प्रकृति ने गहरे पानी में रहने वाले ऑक्टोपस को तीन दिलों की अनोखी ताकत दी है।"},
        ],
        "body_beats": [
            "समुद्री जीव विज्ञानियों के अनुसार इसके तीन दिलों में से दो दिल गलफड़ों तक खून पहुंचाते हैं और तीसरा दिल पूरे शरीर में खून भेजता है।",
            "इंसानी खून में लोहा होता है, जबकि ऑक्टोपस के खून में तांबे पर आधारित प्रोटीन होता है जिससे इसका रंग नीला दिखता है।",
            "नीला खून ठंडे और कम ऑक्सीजन वाले गहरे पानी में भी शरीर को पर्याप्त ऑक्सीजन देता रहता है।",
            "प्रकृति की यह अनोखी बनावट आपको कैसी लगी?",
        ],
        "hashtags": ["#प्रकृति", "#समुद्रीजीव", "#विज्ञान", "#TheFactEngine", "#Shorts"],
    },
    {
        "episode_id": "s1_03_science",
        "pillar": "amazing_facts_science",
        "subtopic": "everyday_science",
        "subject_key": "rayleigh_scattering_blue_sky",
        "angle_key": "short_wavelength_scattering",
        "theme": "tech",
        "title_hi": "दिन में आसमान नीला और शाम को लाल क्यों दिखता है?",
        "topic_summary": "Earth's atmosphere scatters shorter blue wavelengths of sunlight in all directions (Rayleigh scattering), making the daytime sky appear blue.",
        "evidence_text": "According to NASA Space Place, sunlight reaches Earth's atmosphere and is scattered in all directions by gases and particles; blue light travels in shorter waves and scatters more than other colors.",
        "source_url": "https://spaceplace.nasa.gov/blue-sky/en/",
        "audience_relevance": 19, "curiosity_potential": 17, "evidence_reliability": 20,
        "visual_storytelling": 14, "originality": 12, "timeliness_or_evergreen": 10,
        "required_entities": ["नासा", "नीला"],
        "claim_records": [{"subject": "sunlight blue waves", "evidence_ref": "blue light travels in shorter waves and scatters more than other colors"}],
        "candidate_hooks": [
            {"hook_type": "everyday_mystery", "hi": "सूरज की रोशनी सफेद दिखती है, फिर भी दिन में पूरा आसमान नीला क्यों नजर आता है?"},
            {"hook_type": "curiosity_question", "hi": "क्या आपने कभी सोचा है कि अंतरिक्ष काला होने पर भी हमारा आसमान नीला क्यों दिखता है?"},
            {"hook_type": "science_lead", "hi": "आसमान का नीला रंग किसी पानी या समुद्र की वजह से नहीं बल्कि रोशनी के बिखरने से दिखता है।"},
            {"hook_type": "contrast_lead", "hi": "सूर्योदय के समय जो आसमान लाल दिखता है, वही दोपहर तक गहरा नीला बन जाता है।"},
            {"hook_type": "observation_lead", "hi": "धरती का वायुमंडल सूरज की किरणों में मौजूद नीले रंग को हर दिशा में फैला देता है।"},
        ],
        "body_beats": [
            "नासा के अनुसार सूरज की रोशनी में कई रंग छिपे होते हैं जो अलग-अलग तरंगों के रूप में धरती तक आते हैं।",
            "नीले रंग की तरंगें काफी छोटी होती हैं, इसलिए हवा के कणों से टकराकर वे चारों तरफ सबसे ज्यादा बिखर जाती हैं।",
            "यही बिखरा हुआ नीला प्रकाश ऊपर देखने पर हमें नीले आसमान के रूप में दिखाई देता है।",
            "रोजमर्रा के विज्ञान का यह नियम आपको कैसा लगा?",
        ],
        "hashtags": ["#विज्ञान", "#आसमान", "#रोचकतथ्य", "#TheFactEngine", "#Shorts"],
    },
    {
        "episode_id": "s1_04_psychology",
        "pillar": "psychology_mysteries",
        "subtopic": "human_behaviour",
        "subject_key": "zeigarnik_effect_unfinished_tasks",
        "angle_key": "cognitive_tension_memory",
        "theme": "india",
        "title_hi": "हमारा दिमाग अधूरे कामों को ज्यादा समय तक क्यों याद रखता है?",
        "topic_summary": "The Zeigarnik effect describes how people tend to recall interrupted or uncompleted tasks better than completed tasks.",
        "evidence_text": "According to the American Psychological Association, the Zeigarnik effect refers to the tendency to remember uncompleted or interrupted tasks better than completed ones.",
        "source_url": "https://dictionary.apa.org/zeigarnik-effect",
        "audience_relevance": 19, "curiosity_potential": 18, "evidence_reliability": 19,
        "visual_storytelling": 13, "originality": 13, "timeliness_or_evergreen": 10,
        "required_entities": ["दिमाग", "मस्तिष्क"],
        "claim_records": [{"subject": "Zeigarnik effect", "evidence_ref": "tendency to remember uncompleted or interrupted tasks better than completed ones"}],
        "candidate_hooks": [
            {"hook_type": "relatable_hook", "hi": "हम पूरे हो चुके काम जल्दी भूल जाते हैं, लेकिन अधूरे काम दिमाग में बार-बार घूमते रहते हैं।"},
            {"hook_type": "curiosity_question", "hi": "कोई फिल्म या किताब बीच में छूट जाने पर दिमाग उसे पूरा करने के लिए बेचैन क्यों रहता है?"},
            {"hook_type": "psychology_lead", "hi": "मनोविज्ञान में दिमाग की इस अनोखी आदत को ज़िगार्निक प्रभाव कहा जाता है।"},
            {"hook_type": "contrast_lead", "hi": "परीक्षा खत्म होते ही पढ़ाई भूल जाना आम है, लेकिन अधूरा काम लंबे समय तक याद रहता है।"},
            {"hook_type": "insight_hook", "hi": "हमारे दिमाग को अधूरी रह गई चीजों को याद रखने की खास प्रवृत्ति होती है।"},
        ],
        "body_beats": [
            "मनोवैज्ञानिक शोध में देखा गया कि अधूरा या बीच में रोका गया काम दिमाग में एक हल्का तनाव बनाए रखता है।",
            "जब तक वह काम पूरा नहीं हो जाता, हमारा मस्तिष्क उससे जुड़ी जानकारी को सक्रिय रखता है।",
            "काम पूरा होते ही यह मानसिक दबाव कम हो जाता है और दिमाग आगे बढ़ जाता है।",
            "क्या आपके साथ भी ऐसा कभी हुआ है?",
        ],
        "hashtags": ["#मनोविज्ञान", "#दिमाग", "#रोचकतथ्य", "#TheFactEngine", "#Shorts"],
    },
    {
        "episode_id": "s1_05_perception",
        "pillar": "psychology_mysteries",
        "subtopic": "optical_illusions",
        "subject_key": "checker_shadow_illusion",
        "angle_key": "luminance_constancy_perception",
        "theme": "world",
        "title_hi": "हमारी आंखें एक ही रंग को अलग-अलग क्यों देखती हैं?",
        "topic_summary": "In Edward Adelson's Checker Shadow Illusion, two squares appear completely different shades despite having identical physical luminance.",
        "evidence_text": "According to MIT Perceptual Science Group, Squares A and B in the Checker Shadow Illusion have the exact same physical luminance, but the visual system compensates for the cylinder's shadow.",
        "source_url": "https://persci.mit.edu/gallery/checkershadow",
        "audience_relevance": 18, "curiosity_potential": 19, "evidence_reliability": 20,
        "visual_storytelling": 15, "originality": 14, "timeliness_or_evergreen": 10,
        "required_entities": ["दिमाग", "परछाई"],
        "claim_records": [{"subject": "Checker Shadow Illusion", "evidence_ref": "Squares A and B have the exact same physical luminance, but the brain compensates for shadow"}],
        "candidate_hooks": [
            {"hook_type": "illusion_hook", "hi": "कई बार हमारी आंखें दो बिल्कुल एक जैसे रंगों को भी पूरी तरह अलग मान लेती हैं।"},
            {"hook_type": "curiosity_question", "hi": "आखिर एक ही चमक वाले दो खाने हमारी नजरों को अलग-अलग रंग के क्यों दिखते हैं?"},
            {"hook_type": "perception_lead", "hi": "हम जो कुछ देखते हैं, उसे सीधे आंखें नहीं बल्कि हमारा दिमाग समझकर दिखाता है।"},
            {"hook_type": "contrast_lead", "hi": "मशहूर चेकर शैडो भ्रम में गहरे और हल्के दिखने वाले दो खानों का रंग वास्तव में एक ही होता है।"},
            {"hook_type": "brain_hook", "hi": "हमारा दिमाग रोशनी और परछाई देखकर रंगों का अंदाजा खुद ही बदल देता है।"},
        ],
        "body_beats": [
            "एमआईटी के दृश्य विज्ञान शोध के अनुसार जब किसी हिस्से पर परछाई पड़ती है तो दिमाग उसे अपने आप हल्का मान लेता है।",
            "परछाई के असर को घटाने के इस प्रयास में एक ही चमक वाली सतह भी हमें अलग रंग की दिखने लगती है।",
            "यह प्रयोग दिखाता है कि हमारी दृष्टि कैमरे की तरह नहीं बल्कि अनुभव के आधार पर काम करती है।",
            "दिमाग के इस अनोखे भ्रम पर आपका क्या सोचना है?",
        ],
        "hashtags": ["#दृष्टिभ्रम", "#मनोविज्ञान", "#विज्ञान", "#TheFactEngine", "#Shorts"],
    },
    {
        "episode_id": "s1_06_mystery",
        "pillar": "psychology_mysteries",
        "subtopic": "strange_phenomena",
        "subject_key": "death_valley_sailing_stones",
        "angle_key": "ice_sheet_wind_mechanism",
        "theme": "india",
        "title_hi": "रेगिस्तान में भारी पत्थर अपने आप कैसे सरकते हैं?",
        "topic_summary": "At Racetrack Playa in Death Valley, thin winter ice sheets melting in sunlight and pushed by light winds move heavy rocks across wet mud.",
        "evidence_text": "According to researchers at Scripps Institution of Oceanography, thin winter ice panels melting in the morning sun and driven by light winds push heavy rocks across wet mud at Racetrack Playa.",
        "source_url": "https://scripps.ucsd.edu/news/mystery-solved-scientists-catch-sailing-stones-act",
        "audience_relevance": 18, "curiosity_potential": 20, "evidence_reliability": 19,
        "visual_storytelling": 14, "originality": 14, "timeliness_or_evergreen": 10,
        "required_entities": ["पत्थर", "हवा"],
        "claim_records": [{"subject": "sailing stones", "evidence_ref": "thin winter ice panels melting in sunlight and driven by light winds move heavy rocks"}],
        "candidate_hooks": [
            {"hook_type": "mystery_hook", "hi": "अमेरिका के एक सूखे रेगिस्तान में भारी पत्थर बिना किसी के छुए अपने आप सरकते हुए मिले।"},
            {"hook_type": "curiosity_question", "hi": "दशकों तक वैज्ञानिक भी हैरान थे कि सैकड़ों किलो के पत्थर रेत पर लकीरें कैसे बना रहे हैं?"},
            {"hook_type": "discovery_lead", "hi": "कैमरों और जीपीएस की मदद से आखिरकार रेगिस्तान के चलते पत्थरों का पुराना रहस्य सुलझ गया।"},
            {"hook_type": "contrast_lead", "hi": "गर्म दिखने वाले इस रेगिस्तान में सर्दियों की पतली बर्फ ही इन भारी पत्थरों को आगे धकेलती है।"},
            {"hook_type": "phenomenon_lead", "hi": "डेथ वैली की सपाट जमीन पर पत्थरों के अपने आप खिसकने की पहेली विज्ञान ने सुलझा दी।"},
        ],
        "body_beats": [
            "समुद्री विज्ञान के शोधकर्ताओं ने विशेष कैमरों और उपग्रह संकेत की मदद से इस घटना को पहली बार दर्ज किया।",
            "सर्दियों में बारिश के बाद वहां पतली बर्फ की परत जमती है जो सुबह की धूप में टूटकर तैरने लगती है।",
            "हल्की हवा जब इन बड़ी बर्फ की चादरों को धकेलती है, तो गीली मिट्टी पर पत्थर धीरे-धीरे आगे सरक जाते हैं।",
            "प्रकृति का यह सुलझा हुआ रहस्य आपको कैसा लगा?",
        ],
        "hashtags": ["#रहस्य", "#विज्ञान", "#रोचकतथ्य", "#TheFactEngine", "#Shorts"],
    },
]


def main(validate_only=False, selected_cases=None):
    os.makedirs(PRIV_AUDIO, exist_ok=True)
    os.makedirs(PRIV_VIDEOS, exist_ok=True)
    shadow_bandit = cb_mod.LinUCBContextualBandit(mode="SHADOW_MODE")
    history = []
    results = []
    if not validate_only and os.path.exists(RESULTS_JSON):
        try:
            results = [r for r in json.load(open(RESULTS_JSON, encoding="utf-8")) if r.get("acoustic_verdict") == "PASSED"]
        except Exception:
            results = []
    done_ids = {r["episode_id"] for r in results}

    for idx, cand in enumerate(PILOT_CANDIDATES):
        eid = cand["episode_id"]
        if selected_cases and eid not in selected_cases:
            continue
        if not validate_only and eid in done_ids:
            print(f"Skipping passed {eid}", flush=True)
            history.append({"subject_key": cand["subject_key"], "angle_key": cand["angle_key"], "topic_summary": cand["topic_summary"]})
            continue
        t0 = time.time()
        plan_res = s1.run_stage1_episode_pipeline(cand, history, shadow_bandit=shadow_bandit, seed=42 + idx)
        history.append({"subject_key": cand["subject_key"], "angle_key": cand["angle_key"], "topic_summary": cand["topic_summary"]})

        phrases = []
        scenes_render = []
        for bi, b in enumerate(plan_res["beats"]):
            chunks = [w for w in (" ".join(b["captions_hi"].split()[i:i+5]) for i in range(0, len(b["captions_hi"].split()), 5)) if w]
            phrases.append({
                "factual_script": b["factual_script"],
                "hi": b["display_hi"],
                "narration_hi": b["narration_hi"],
                "tts_hi": b["tts_hi"],
                "captions_hi": b["captions_hi"],
                "en": b["captions_hi"],
                "en_segments": chunks,
                "scene": bi,
            })
            scenes_render.append({
                "type": "CONCEPT_CARD" if bi % 2 == 0 else "DATA_CHART",
                "heading": cand["title_hi"],
                "pill": s1.PILLARS[cand["pillar"]]["label_hi"],
                "watermark": f"0{bi+1}",
                "line1": chunks[0] if chunks else b["display_hi"][:36],
                "line2": chunks[1] if len(chunks) > 1 else "",
            })

        if validate_only:
            results.append({
                "episode_id": eid,
                "rank_score": plan_res["rank"]["total_score"],
                "hook_type": plan_res["best_hook"]["hook_type"],
                "decision_hash": plan_res["decision_record"]["content_hash"],
                "reward_status": plan_res["pending_reward"]["status"],
                "boundary_passed": True,
            })
            print(f"[VALIDATE_ONLY] {eid}: score={plan_res['rank']['total_score']}/100 hook={plan_res['best_hook']['hook_type']} reward={plan_res['pending_reward']['status']}")
            continue

        spec_path = os.path.join(PRIV_AUDIO, f"{eid}_spec.json")
        spec = {
            "id": eid,
            "category": s1.PILLARS[cand["pillar"]]["label_hi"],
            "theme": cand["theme"],
            "yt_title": plan_res["metadata"]["yt_title"],
            "default_audio_language": "hi",
            "kinetic_captions": True,
            "hide_hook_banner": False,
            "hook_banner": cand["title_hi"],
            "show_mascot": False,
            "phrases": phrases,
            "scenes": scenes_render,
        }
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)

        print(f"Building Stage 1 pilot {eid}...", flush=True)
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
        scene_plan = s1.build_renderer_independent_scene_plan(eid, plan_res["beats"], timings, cand["title_hi"], cand["source_url"])

        expected_tts_full = " ".join(p["tts_hi"] for p in phrases)
        ac_res = av.validate_rendered_audio(out_mp4, expected_tts_full, numerical_manifest=[])
        results.append({
            "episode_id": eid,
            "pillar": cand["pillar"],
            "subtopic": cand["subtopic"],
            "title_hi": cand["title_hi"],
            "source_url": cand["source_url"],
            "evidence_text": cand["evidence_text"],
            "rank": plan_res["rank"],
            "best_hook": plan_res["best_hook"],
            "all_hooks": plan_res["all_hooks"],
            "display_hi": " ".join(p["hi"] for p in phrases),
            "tts_hi": expected_tts_full,
            "metadata": plan_res["metadata"],
            "decision_record": plan_res["decision_record"],
            "pending_reward": plan_res["pending_reward"],
            "scene_plan": scene_plan,
            "acoustic_verdict": ac_res.get("verdict"),
            "acoustic_similarity": ac_res.get("full_script_similarity"),
            "acoustic_wer": ac_res.get("full_script_wer"),
            "critical_term_failures": ac_res.get("critical_term_failures", []),
            "asr_transcript": ac_res.get("asr_transcript") or ac_res.get("transcript"),
            "audio_duration_sec": ac_res.get("audio_duration_sec"),
            "mp4_path": out_mp4,
            "wav_path": out_wav,
            "elapsed_sec": round(time.time() - t0, 2),
        })
        with open(RESULTS_JSON, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"DONE {eid}: acoustic={ac_res.get('verdict')} sim={ac_res.get('full_script_similarity')} dur={ac_res.get('audio_duration_sec')}s", flush=True)

    print("STAGE1_PILOT_COMPLETE", flush=True)


if __name__ == "__main__":
    cases_arg = None
    if "--cases" in sys.argv:
        ci = sys.argv.index("--cases")
        if ci + 1 < len(sys.argv) and sys.argv[ci + 1].strip():
            cases_arg = {x.strip() for x in sys.argv[ci + 1].split(",") if x.strip()}
    main(validate_only=("--validate-only" in sys.argv), selected_cases=cases_arg)
