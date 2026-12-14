# Stage 0.2.1 — Claim-Level Factual Validation Report

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**Function:** `hindi_language_gate.validate_claim_semantics()`

## 1. Structured Claim Representation
Material claims are validated using structured `ClaimRecord` fields (`subject`, `action`, `object`, `value`, `unit`, `time_period`, `scope`, `qualifier`, `causation`, `status_phase`, `evidence_ref`).

## 2. Adversarial Distortions Detected (Even When Numbers & Entities Match)
1. **Average vs. All (`CLAIM_DISTORTION_AVERAGE_AS_ALL`):** Rejects `लगभग सभी एयरलाइनों` when source reports `average domestic one-way airfares`.
2. **Up-To vs. Exact (`CLAIM_DISTORTION_UP_TO_DROPPED_OR_EXACT`):** Rejects `निश्चित रूप से` / dropped `तक` when source says `up to` / `as much as 40%`.
3. **Could vs. Will (`CLAIM_DISTORTION_COULD_AS_WILL`):** Rejects `घटेगा ही` / `होगा ही` when source says `could reduce`.
4. **Association vs. Causation (`CLAIM_DISTORTION_UNSUPPORTED_CAUSATION`):** Rejects unverified causal claims (`बढ़ती मांग के कारण`) when `causation` is unsupported.
5. **Proposed vs. Completed (`CLAIM_DISTORTION_PROPOSED_AS_COMPLETED`):** Rejects `बनकर तैयार हो गया` when evidence states `foundation stone laid` / `being built`.
6. **Estimated Cost vs. Actual Spent (`CLAIM_DISTORTION_ESTIMATED_AS_ACTUAL_SPENT`):** Rejects `कुल खर्च हो चुके हैं` when evidence states `estimated cost`.
7. **Limited Free vs. Unlimited (`CLAIM_DISTORTION_LIMITED_FREE_AS_UNLIMITED`):** Rejects `बिना किसी सीमा के मुफ्त` when evidence specifies `rate-limited` / `daily token & RPM caps`.
8. **Role Mismatch (`CLAIM_DISTORTION_INCORRECT_ROLE`):** Rejects `विदेश मंत्री` / `Secretary of State` when source states `Senator`.
9. **Swapped/Extra Values & Negation Flips:** Handled jointly with `verify_semantic_preservation()`.
