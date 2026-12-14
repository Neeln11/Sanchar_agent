# Stage 0.1 — Known Failure Replay Report (Cases A, B, C)

**Branch:** `v2.3-editorial-intelligence`  
**Execution Mode:** Local CPU (`TFE_FORCE_CPU=1`), `IndicF5` + `IndicConformer`, `nfe_step=8`  
**Pipeline Entrypoint:** `segment_narration_recovery.synthesize_and_recover_segments()`

## Replay Results

| Case | Input Hindi Sentence | Target Defect | Initial Attempt | Repair Attempt 1 | Final Verdict | Transcript | Metrics | Runtime |
|---|---|---|---|---|---|---|---|---|
| **Case A** | `प्रकाश की किरणें इन रेशों के भीतर बिना रुके लाखों संकेतों को ले जाती हैं।` | `भीतर बिना रुके` negation cue (`भीतर इन रुके` in Stage 0 cold cloud run) | **PASSED** (`seed=42`) | Not needed (`retries=0`) | **PASSED** | `प्रकाश की किरणें इन रेशों के भीतर बिना रुके लाखों संकेतों को ले जाती हैं` | `sim=1.0`, `wer=0.0`, `cer=0.0`, `mismatches=[]` | `122.11s` |
| **Case B** | `बड़े भाई का नाम आरव था जो हर काम में जल्दबाजी करता था।` | `नाम आरव था` entity-role fidelity (`नाम आरोह था` in Stage 0) | **FAILED** (`seed=42`) | **PASSED** (`बड़े भाई का नाम, आरव, था जो हर काम में जल्दबाजी करता था।`, `seed=101`, `speed=0.98`) | **PASSED** | `बड़े भाई का नाम आरव था जो हर काम में जल्दबाजी करता था` | `sim=1.0`, `wer=0.0`, `cer=0.0`, `mismatches=[]` | `103.79s` |
| **Case C** | `वह तुरंत फल देखना चाहता था।` | `तुरंत फल` clarity (`थुल फल` in Stage 0) | **PASSED** (`seed=42`) | Not needed (`retries=0`) | **PASSED** | `वह तुरंत फल देखना चाहता था` | `sim=1.0`, `wer=0.0`, `cer=0.0`, `mismatches=[]` | `53.72s` |

## Findings
1. **Case B (`नाम आरव था`):** Demonstrated live automatic detection and targeted recovery on CPU. The initial synthesis failed segment validation, triggered Repair Attempt 1 with prosodic pauses around the proper name (`नाम, आरव, था`), and passed re-verification with `similarity=1.0`, `wer=0.0`, `cer=0.0`.
2. **Cases A & C:** Passed on the initial deterministic segment synthesis (`similarity=1.0`, `wer=0.0`, `cer=0.0`) with strict `बिना` negation-cue checks and `build_repair_candidate()` unit-tested to preserve negation and swap `तुरंत` -> `फौरन` if an initial attempt fails.
3. **Human Listening:** Not claimed (automated IndicConformer + audio health + semantic equivalence verification only).
