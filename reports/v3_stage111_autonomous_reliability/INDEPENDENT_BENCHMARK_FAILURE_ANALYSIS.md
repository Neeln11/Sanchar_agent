# Stage 1.1.1 — Independent Benchmark Failure Analysis

`STAGE111_FINAL_FROZEN_BENCHMARK.json` is **preserved unchanged** (now classified as regression evidence after fixes).

## Original Frozen Results
- Valid scripts: `17/20` (`fv01`, `fv04`, `fv19` rejected)
- Defective scripts rejected: `28/30` (`fd23`, `fd27` false accepted)
- Valid audio: **`5/5` (`100%`)**
- Defective audio rejected: **`5/5` (`100%`, `0` false accepts)**

## Root Causes & Generalized Fixes
| ID | Expected | Observed | Root Cause | Generalized Fix | Test |
|---|---|---|---|---|---|
| `fv01` | PASS | FAIL (`INCOMPLETE_OR_VERBLESS_SENTENCE:sent_1`) | Subjunctive plural verb `सकें` missing from `_HINDI_VERB_ENDINGS` | Added `सकें`, `रहें`, `चलें`, `मिलें`, `बनें`, `पाएं`, `आएं`, `जाएं`, `बचें`, `समझें`, `सीखें` | `test_10_fv01_fv04_fv19_now_pass` |
| `fv04` | PASS | FAIL (`INCOMPLETE_TITLE_COVERAGE:['लगता']`) | Verb inflection `लगता` treated as missing noun concept | Added `लगता`/`लगती`/`लगते` to `_TITLE_STOP_WORDS` | `test_10_fv01_fv04_fv19_now_pass` |
| `fv19` | PASS | FAIL (`INCOMPLETE_TITLE_COVERAGE:['देखते']`) | Verb inflection `देखते` treated as missing noun concept | Added `देखता`/`देखती`/`देखते` to `_TITLE_STOP_WORDS` | `test_10_fv01_fv04_fv19_now_pass` |
| `fd23` | REJECT | FALSE_ACCEPT | `DUPLICATED_ADJACENT_WORD` missed mixed-number `हैं है` | Added `हैं है`, `है हैं`, `हैं हैं`, `था था`, `थी थी`, `थे थे` | `test_09_fd23_and_fd27_now_caught` |
| `fd27` | REJECT | FALSE_ACCEPT | `GRAMMAR_PLURAL_NUMBER_MISMATCH` lacked `बनाता है` and used `$` end-of-string anchor | Added `बनाता है`, `चलाता है`, `पढ़ाता है`, `लाता है`, `पाता है` and changed `$` to `(?=\s\|$)` | `test_09_fd23_and_fd27_now_caught` |

No special-case benchmark ID exceptions were introduced.
