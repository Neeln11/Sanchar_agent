# Stage 1.1.1 — Final Audio Discrepancy Report

Audit of ASR vs expected Hindi narration across the three rendered Stage 1.1.1 episodes (no thresholds weakened):

## `orig_replay_sparks` (`44.22s`)
- `परतें` → `पड़ते`: IndicConformer dental/retroflex ASR confusion (single-word phonetic variant).
- `अणुओं` → `कणुओं`: Probable consonant onset ASR/TTS confusion.
- `पहेली` → `पहली`: IndicConformer vowel-length confusion (`पहेली` vs `पहली`).
- `अपना योगदान` → `अप योगदान`: Mild syllable clipping / elision — candidate for targeted segment repair on regeneration.
- `ये छोटे विद्युत चिंगारे` → **Script grammar defect** (not ASR): feminine/masculine agreement issue (`चिंगारियां`/`छोटी`).

## `s111_auto_a1` (`43.38s`)
- `खगोलविदों` → `भगोलविदो`: Onset stop confusion (`ख` → `भ`).
- **`enigmatic cosmic` → `एडम`**: **Script Hindi-only defect** (English leak caused garbled TTS). Fixed via `hindi_only_policy.py` lowercase leak detection; episode flagged `NEEDS_REGENERATION`.

## `s111_auto_b1` (Sleep Habits, `40.70s`)
- `आदतें` → `आते`, `आदतों` → `आतो`: Consistent IndicConformer/IndicF5 medial-`द` elision (`आदत` → `आत`).

## `lex_024_ultraviolet` & `lex_023_tardigrades`
- Latest validated ultraviolet audio (`uv_v2_kirane.wav`, **`sim=1.0`**): `सूर्य की तेज पराबैंगनी किरणें जीवित कोशिकाओं को नुकसान पहुंचा सकती हैं।` (Note: only use `सूर्य की` when source context is solar; otherwise use `पराबैंगनी किरणें`).
- Latest validated tardigrade identity phrase: `टार्डीग्रेड, यानी वॉटर बियर`.
- All pronunciation entries remain `human_approval_status: "PENDING"`.
