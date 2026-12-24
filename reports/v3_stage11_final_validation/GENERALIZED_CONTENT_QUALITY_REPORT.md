# Stage 1.1 — Generalized Content Quality Validation Report

Implemented in `hindi_language_gate.py` & `acoustic_validator.py`:
1. **Title-Question-to-Narration Coverage (`check_title_question_coverage()`):** Extracts key title concepts and blocks scripts that answer only half of a multi-part title question (e.g., daytime blue sky without sunset red).
2. **Scientific & Editorial Gate (`check_scientific_and_editorial_quality()`):** Rejects unsupported animal/natural intentionality (`UNSUPPORTED_INTENTIONALITY`), tendencies overstated as universal laws (`CLAIM_DISTORTION_TENDENCY_AS_UNIVERSAL_RULE`), unsupported brain/tension causation (`UNSUPPORTED_CAUSAL_MECHANISM`), generic cliché endings (`GENERIC_REPETITIVE_ENDING`), and sweeping generalizations (`UNSUPPORTED_GENERALIZATION`).
3. **Dynamic Evidence-Derived Critical Terms (`derive_critical_terms_from_evidence()`):** Automatically extracts material instruments, mechanisms, consonant-cluster nouns, and claim-linked terms from each episode's expected narration & evidence rather than relying solely on a static word list, plus `बल्कि -> बल्ले` and compound-space matching for `>=5`-char Hindi compounds.
