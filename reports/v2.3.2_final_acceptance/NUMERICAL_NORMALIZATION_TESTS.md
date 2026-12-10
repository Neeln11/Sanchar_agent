# V2.3.2 Numerical Normalization Tests & Results

Implemented in [`acoustic_validator.py`](file:///d:/GTA%206/acoustic_validator.py) (`normalize_numbers_structured`) and verified in [`run_v232_acceptance_tests.py`](file:///d:/GTA%206/run_v232_acceptance_tests.py):
- `"10,000"` / `"दस हजार"` / `"das hazar"` → `['10000']` (never split into `10` and `000`)
- `"₹6,000 crore"` / `"छह हजार करोड़ रुपये"` → `['6000']`
- `"292"` / `"दो सौ बानवे"` → `['292']`
- `"14.78 km"` / `"चौदह दशमलव सात आठ किलोमीटर"` → `['14.78']`
- `"50 bps"` / `"पचास बेसिस पॉइंट"` → `['50']`
- `"6%"` / `"छह प्रतिशत"` → `['6']`
- `"1M+"` / `"1 मिलियन"` / `"ek million"` → `['1000000']`
- Devanagari digits (`२०२६` → `2026`) and multi-tier ASR fallback (`faster-whisper-tiny` → `base` → `small`) verified.
