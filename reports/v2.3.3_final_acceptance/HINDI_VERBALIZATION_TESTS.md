# V2.3.3 Hindi Number Verbalization Tests

Implemented in [`hindi_numbers.py`](file:///d:/GTA%206/hindi_numbers.py) and verified via round-trip + [`run_v233_acceptance_tests.py`](file:///d:/GTA%206/run_v233_acceptance_tests.py):
- `100` → `एक सौ` → `['100']`
- `10071` → `दस हजार इकहत्तर` → `['10071']`
- `16649` → `सोलह हजार छह सौ उनचास` → `['16649']`
- `43000` → `तैंतालीस हजार` → `['43000']`
- `₹6,000 crore` → `छह हजार करोड़ रुपये` → `['6000']` (`INR_CRORE`)
- `1 million` → `दस लाख` → `['1000000']` (`MILLION`)
- `14.78 km` → `चौदह दशमलव सात आठ किलोमीटर` → `['14.78']` (`KM`)
- `50 bps` → `पचास बेसिस पॉइंट` → `['50']` (`BPS`)
- `6%` → `छह प्रतिशत` → `['6']` (`PERCENT`)
- Urdu & Devanagari normalization (`10,000 اکتتر کروڑ` → `10071`, `چھا ہزار` → `6000`, `२०२६` → `2026`) verified.
