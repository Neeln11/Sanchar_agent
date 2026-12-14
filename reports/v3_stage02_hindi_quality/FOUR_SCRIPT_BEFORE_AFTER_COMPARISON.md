# Stage 0.2 — Four Owner-Reported Scripts: Before vs. After Comparison

**Branch:** `v2.3-editorial-intelligence`  
**Original Source:** `reports/v2342_production_quality/local_batch_1/`  
**Corrected Audio & MP4 Previews:** `reports/v3_stage02_hindi_quality/private_audio/` and `reports/v3_stage02_hindi_quality/private_videos/` (gitignored)

---

## Script 1: Britain Rainforest Restoration (`01_INTL_TOP5`)
- **Verified Evidence (`sciencedaily.com` / University of Leeds):** Restoring Britain's lost rainforests could reduce downstream peak river flows by up to **40%**.
- **Original Script:**
  > ब्रिटेन के खोए हुए रेनफॉरेस्ट को फिर से लगाना बाढ़ को रोक सकता है। लीड्स विश्वविद्यालय के यूके अध्ययन ने दिखाया कि पूर्ण पुनर्स्थापना से नदी के पीक प्रवाह, चालीस प्रतिशत घट सकते हैं। वृक्षों की जड़ें और वनस्पति बारिश को धरती में सोख लेती हैं, जिससे जल प्रवाह धीमा होता है। इसलिए सरकार और समुदायों को इन रेनफॉरेस्ट को पुनर्स्थापित करने में निवेश करना चाहिए, ताकि बाढ़ जोखिम घटे।
- **Original Gate Verdict:** `FAILED` (`UNNATURAL_COMMA_BEFORE_METRIC` on `पीक प्रवाह, चालीस प्रतिशत`). Pronunciation-risk words: `रेनफॉरेस्ट`, `पूर्ण पुनर्स्थापना`, `पुनर्स्थापित`.
- **Corrected `display_hi`:**
  > ब्रिटेन के खोए हुए वर्षावनों को फिर से बसाना बाढ़ के खतरे को कम कर सकता है। लीड्स विश्वविद्यालय के अध्ययन में पाया गया कि वर्षावनों को पूरी तरह बहाल करने से नदी का तेज बहाव चालीस प्रतिशत तक घट सकता है। पेड़ों की जड़ें और घनी वनस्पति बारिश के पानी को मिट्टी में सोख लेती हैं, जिससे पानी का बहाव धीमा हो जाता है। इसलिए बाढ़ का जोखिम घटाने के लिए सरकार और स्थानीय लोगों को वर्षावन बचाने में निवेश करना चाहिए।
- **Corrected Results:** Language Gate `PASSED` (`100/100`), IndicF5 + Segment Recovery + Acoustic Validation `PASSED` (`similarity=0.977`, `wer=0.036`, duration `27.26s`).

---

## Script 2: Nellore Drainage & Development (`02_INDIA_TOP5_1`)
- **Verified Evidence (`The Hindu`):** Foundation stone laid for **₹32 lakh** drainage project in Nellore at **Kommalapudi** village by **Nellore Urban Development Authority (NUDA)**.
- **Original Script:**
  > आंध्र प्रदेश के नेल्लोर में छत्तीस लाख रुपये की लागत से बनने वाली नई ड्रेनेज परियोजना की आधारशिला रखी गई। द हिंदू की रिपोर्ट के मुताबिक नेल्लोर अर्बन डेवलपमेंट अथॉरिटी ने कोम्मलापुडी गांव में इस कार्यक्रम का आयोजन किया। इस दौरान नेताओं ने बयालीस लाख रुपये के पंचायत कार्यालय भवन और अस्सी लाख रुपये की पेयजल योजनाओं का भी उद्घाटन किया। स्थानीय जनप्रतिनिधियों से अपने अपने ग्रामीण क्षेत्रों में तेजी से विकास कार्यों को सुनिश्चित करने की अपील की गई।
- **Original Gate Verdict:** `FAILED` (`MACHINE_TRANSLATION_CALQUE`, `DUPLICATED_ADJACENT_WORD` on `अपने अपने`, plus `छत्तीस लाख` vs source `₹32 lakh`). Pronunciation-risk words: `नेल्लोर`, `ड्रेनेज`, `डेवलपमेंट अथॉरिटी`, `कोम्मलापुडी`, `जनप्रतिनिधियों`.
- **Corrected `display_hi`:**
  > आंध्र प्रदेश के नेल्लोर में बत्तीस लाख रुपये की लागत से बनने वाली नई जल निकासी परियोजना की नींव रखी गई। द हिंदू की रिपोर्ट के अनुसार नेल्लोर शहरी विकास प्राधिकरण ने कोम्मलापुडी गांव में इस कार्यक्रम का आयोजन किया। इस कार्यक्रम में स्थानीय बुनियादी ढांचे को मजबूत करने और जलभराव की समस्या दूर करने पर जोर दिया गया। साथ ही स्थानीय जन प्रतिनिधियों से ग्रामीण क्षेत्रों के विकास कार्यों को तेजी से पूरा करने की अपील की गई।
- **Corrected Results:** Language Gate `PASSED` (`100/100`), IndicF5 + Acoustic Validation `PASSED` (`similarity=0.941`, `wer=0.089`, duration `28.63s`). Note: `कोम्मलापुडी` -> `कोमलापुड़ी` in ASR remains flagged for owner listening.

---

## Script 3: Rising Flight Ticket Prices (`03_INDIA_TOP5_2`)
- **Verified Evidence (`The HinduBusinessLine` / Wego):** Average domestic one-way airfares rose about **56%** over the corresponding period last year.
- **Original Script:**
  > छुट्टियों का मौसम आया, लेकिन हवाई टिकटों की कीमतें आसमान छू रही हैं। वीगो के अनुसार, घरेलू एक‑तरफ़ा एयरफेयर पिछले साल की तुलना में छप्पन प्रतिशत बढ़ा है। इस तेज़ बढ़ोतरी से सभी एयरलाइनों के टिकट महंगे हो गए, छुट्टियों की यात्रा खर्चीली बन गई। यात्रियों को बेहतर दरों के लिए बुकिंग जल्दी करनी चाहिए और विकल्पों की तुलना करनी चाहिए।
- **Original Issues:** Unnatural literal phrase `घरेलू एक‑तरफ़ा एयरफेयर`, non-breaking hyphen `U+2011`, comma splice in beat 3. Pronunciation-risk word: `एयरफेयर`.
- **Corrected `display_hi`:**
  > छुट्टियों का मौसम शुरू होते ही भारत में हवाई टिकटों की कीमतें तेजी से बढ़ गई हैं। ट्रैवल मंच वीगो के अनुसार देश के भीतर एक तरफ का हवाई किराया पिछले साल की तुलना में छप्पन प्रतिशत बढ़ा है। साल के अंत में बढ़ती मांग के कारण लगभग सभी प्रमुख एयरलाइनों के टिकट काफी महंगे हो गए हैं। किफायती टिकट पाने के लिए यात्रियों को समय से पहले बुकिंग करनी चाहिए और अलग विकल्पों की तुलना करनी चाहिए।
- **Corrected Results:** Language Gate `PASSED` (`100/100`), IndicF5 + Acoustic Validation `PASSED` (`similarity=0.954`, `wer=0.058`, duration `25.69s`).

---

## Script 4: Groq Cloud Free API (`04_FREE_AI_TOOL`)
- **Verified Evidence (`console.groq.com` / `groq.com/pricing`):** Free developer tier with daily token & RPM caps; paid tier for production scale; free developer account required.
- **Original Script:**
  > क्या आपको अपने कोडिंग प्रोजेक्ट के लिए तेज और फ्री ए आई एपीआई चाहिए? ग्रोक क्लाउड देखें! पर फ्री एपीआई की बनाएं और लामा व व्हिस्पर मॉडल्स बहुत कम लेटेंसी में टेस्ट करें। फ्री प्लान में फ्री टियर पर डेली टोकन और आरपीएम कैप; प्रोडक्शन स्केल के लिए पेड टियर। शामिल है। इसके लिए मुफ्त डेवलपर खाता। की जरूरत होती है। क्या आप इस ए आई टूल को अपने वर्कफ़्लो में आज़माएंगे?
- **Original Gate Verdict:** `FAILED` (`SEMICOLON_IN_SPOKEN_HINDI`, `PREMATURE_DANDA_BEFORE_POSTPOSITION`, `PREMATURE_DANDA_BEFORE_AUXILIARY`, `INCOMPLETE_OR_VERBLESS_SENTENCE` on `पर फ्री एपीआई की बनाएं...` & `फ्री प्लान में... आरपीएम कैप।`). Pronunciation-risk words: `ए आई एपीआई`, `ग्रोक`, `व्हिस्पर मॉडल्स`, `लेटेंसी`, `फ्री टियर`, `आरपीएम`, `प्रोडक्शन स्केल`, `डेवलपर`.
- **Corrected `display_hi`:**
  > क्या आपको अपने कोडिंग प्रोजेक्ट के लिए तेज और मुफ्त एआई एपीआई सेवा चाहिए तो ग्रोक क्लाउड आजमाएं। ग्रोक क्लाउड पर मुफ्त एपीआई कुंजी बनाकर आप लामा और व्हिस्पर मॉडल को बहुत कम समय में जांच सकते हैं। मुफ्त योजना में रोजाना टोकन और प्रति मिनट अनुरोधों की सीमा तय होती है, जबकि बड़े पैमाने पर उपयोग के लिए पेड योजना लेनी होती है। इसके लिए बस एक मुफ्त डेवलपर खाता बनाना होता है। क्या आप इस एआई टूल को अपने काम में आजमाएंगे?
- **Corrected Results:** Language Gate `PASSED` (`100/100`), Acoustic Validation `PASSED` (`wer=0.071`, `similarity=0.628`, duration `28.61s`). **Open Defect Flagged:** In full-episode ASR, `ए आई एपीआई` was dropped in beat 1 and `डेवलपर` was transcribed as `डेबल पर`, confirming that owner listening is required on `04_FREE_AI_TOOL_corrected.mp4`.
