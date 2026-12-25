# Stage 1.1.1 — Critical-Term Root-Cause Report

Exact classification of all 9 critical-token discrepancies across the 6 fail-closed videos (no tokens whitelisted; raw transcripts preserved):

| Episode | Expected Token | Observed in Transcript | Classification | Action |
|---|---|---|---|---|
| `s111_auto_a1` | `प्राचीन` | *(omitted)* | TTS/ASR Omission | Regenerate segment (prefer `गोलाकार तारा समूह`) |
| `s111_auto_a1` | `ग्लोब्यूलर` | `ग्लोबुलर` | Orthographic Transliteration Variant | Use natural Hindi `गोलाकार तारा समूह` |
| `s111_auto_b1` | `एक्स-रे` | `एक से` | Hyphenated Term Transliteration / TTS Error | Spell clearly / segment repair |
| `orig_replay_sparks` | `विस्फोट` | *(omitted)* | TTS/ASR Omission | Regenerate segment |
| `orig_replay_sparks` | `तेज़` | `तेज` | **Loanword Nukta Orthographic Variant** | **Resolved** via `_strip_nukta()` (`ज/ज़`, `फ/फ़`, `क/क़` ONLY — **preserves `ड/ड़` so `पेड ≠ पेड़`!**) |
| `orig_replay_tardigrades` | `पराबैंगनी` | `परावैंग` | TTS/ASR Cluster Truncation | Apply validated `पराबैंगनी किरणें` (`sim=1.0`) |
| `s111_auto_b2` | `चैटबॉट` | `चैट बॉड` | Word Segmentation + Stop Confusion | Targeted segment repair |
| `s111_auto_b2` | `प्रणाली` | `प्रलि` | TTS/ASR Syllable Elision | Targeted segment repair |
| `s111_unseen_b1` | `आनुवंशिक रहस्य` | `अनुवंशित रस` | Actual TTS/ASR Corruption | Regenerate segment |
