# Stage 1.1 — Cloud Validation Report

- **Branch:** `v2.3-editorial-intelligence`
- **Frozen Executable Commit:** `4cbe027868e634d17dff31a6c14a242a195ef490`
- **Prior Baseline Cloud Validation (Stage 1, [Run 49600534380](https://github.com/Neeln11/Sanchar_agent/actions/runs/49600534380)):** `conclusion=success`, `s1_01_space` (`320.72s`, `sim=0.956`), `s1_04_psychology` (`304.03s`, `sim=0.989`), peak RSS `~3675.4 MB`, `REF_VOICE_CLEANUP_VERIFIED_ABSENT`.
- **Stage 1.1 Status:** Cloud dry-run NOT re-executed after `4cbe027` because the fresh autonomous batch is currently blocked on `auto_b2_psych` (LLM rate limits) and real TTS/ASR errors caught on `auto_a1`/`auto_a2`/`auto_b1`. Once those 4 autonomous episodes pass locally, re-run `daily_fact_engine.yml` (`dry_run=true`, `strict_eval=true`) on the final frozen commit.
