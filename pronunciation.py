import re

# Reusable Hindi TTS pronunciation dictionary (brands, AI models, tech/finance terms, currency, dates)
PRONUNCIATION_DICT = {
    r"\bOpenAI\b": "ओपन एआई",
    r"\bChatGPT\b": "चैट जीपीटी",
    r"\bAnthropic\b": "एंथ्रोपिक",
    r"\bClaude\b": "क्लॉड",
    r"\bGoogle\b": "गूगल",
    r"\bGemini\b": "जेमिनी",
    r"\bDeepSeek\b": "डीपसीक",
    r"\bMicrosoft\b": "माइक्रोसॉफ्ट",
    r"\bNvidia\b": "एनवीडिया",
    r"\bMeta\b": "मेटा",
    r"\bApple\b": "एप्पल",
    r"\bAmazon\b": "अमेज़न",
    r"\bGroq\b": "ग्रोक",
    r"\bLlama\b": "लामा",
    r"\bWhisper\b": "व्हिस्पर",
    r"\bOllama\b": "ओलामा",
    r"\bPerplexity\b": "परप्लेक्सिटी",
    r"\bHugging Face\b": "हगिंग फेस",
    r"\bGitHub\b": "गिटहब",
    r"\bCopilot\b": "कोपायलट",
    r"\bNotebookLM\b": "नोटबुक एलएम",
    r"\bColab\b": "कोलाब",
    r"\bISRO\b": "इसरो",
    r"\bRBI\b": "आरबीआई",
    r"\bSEBI\b": "सेबी",
    r"\bNASA\b": "नासा",
    r"\bUNESCO\b": "यूनेस्को",
    r"\bHDFC\b": "एचडीएफसी",
    r"\bNFO\b": "एनएफओ",
    r"\bFIIs?\b": "एफआईआई",
    r"\bDIIs?\b": "डीआईआई",
    r"\bNifty\b": "निफ्टी",
    r"\bSensex\b": "सेंसेक्स",
    r"\bS&P\b": "एस एंड पी",
    r"\bTMC\b": "टीएमसी",
    r"\bMEA\b": "विदेश मंत्रालय",
    r"\bNHRC\b": "एनएचआरसी",
    r"\bUNSC\b": "यूएनएससी",
    r"\bAI\b": "एआई",
    r"\bML\b": "एमएल",
    r"\bLLM\b": "एलएलएम",
    r"\bSLM\b": "एसएलएम",
    r"\bAPI\b": "एपीआई",
    r"\bGPU\b": "जीपीयू",
    r"\bCPU\b": "सीपीयू",
    r"\bPDF\b": "पीडीएफ",
    r"\bIPO\b": "आईपीओ",
    r"\bGDP\b": "जीडीपी",
    r"\bUPI\b": "यूपीआई",
    r"\bVS Code\b": "वीएस कोड",
    r"\bRs\.?\b": "रुपये",
    r"\bINR\b": "रुपये",
    r"\bUSD\b": "डॉलर",
    r"\bcrore\b": "करोड़",
    r"\blakh\b": "लाख",
    r"\bbps\b": "बेसिस पॉइंट्स",
    r"\bJAN\b": "जनवरी",
    r"\bFEB\b": "फरवरी",
    r"\bMAR\b": "मार्च",
    r"\bAPR\b": "अप्रैल",
    r"\bMAY\b": "मई",
    r"\bJUN\b": "जून",
    r"\bJUL\b": "जुलाई",
    r"\bAUG\b": "अगस्त",
    r"\bSEP\b": "सितंबर",
    r"\bOCT\b": "अक्टूबर",
    r"\bNOV\b": "नवंबर",
    r"\bDEC\b": "दिसंबर",
    r"\.com\b": " डॉट कॉम",
    r"\.ai\b": " डॉट एआई",
    r"\.google\b": " डॉट गूगल",
    r"\.org\b": " डॉट ओआरजी",
    r"\.dev\b": " डॉट डेव",
}


def clean_for_hindi_tts(text):
    """Normalize English terms, currency, percentages, and punctuation for clear Hindi TTS."""
    t = re.sub(r"[\"'()\[\]{}]+", "", text or "").strip()
    t = re.sub(r"\$(\d+(?:[\.,]\d+)?)", r"\1 डॉलर", t)
    t = re.sub(r"₹\s*(\d+(?:[\.,]\d+)?)", r"\1 रुपये", t)
    t = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"\1 प्रतिशत", t)
    t = re.sub(r"(\w+)'s\b", r"\1", t)
    for pat, rep in PRONUNCIATION_DICT.items():
        t = re.sub(pat, rep, t, flags=re.IGNORECASE)
    t = t.replace(":", ", ").replace(" - ", ", ").replace("—", ", ")
    return re.sub(r"\s+", " ", t).strip()


def compute_punctuation_pause(text):
    """Return natural pause duration (seconds) based on trailing punctuation."""
    s = (text or "").strip()
    if s.endswith(("?", "!")):
        return 0.42
    if s.endswith(("।", ".")):
        return 0.34
    if s.endswith((",", ";")):
        return 0.20
    return 0.28
