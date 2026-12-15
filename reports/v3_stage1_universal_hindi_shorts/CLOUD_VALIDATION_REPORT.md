# Stage 1 — Cloud Validation Report (`ubuntu-latest`, CPU-Only)

**Branch:** `v2.3-editorial-intelligence`  
**Tested Executable Commit:** `5d4abe7e6f12593833530244b5cf398d435f1d79`  
**GitHub Actions Run:** [49600534380](https://github.com/Neeln11/Sanchar_agent/actions/runs/49600534380)  
**Conclusion:** `success` (`798s` total polling duration, zero public uploads, zero production state mutations)

| Episode ID | Pillar | Duration | Runtime | Acoustic Verdict | Similarity | WER | Critical Failures | Pending Reward |
|---|---|---|---|---|---|---|---|---|
| `s1_01_space` | `amazing_facts_science` | `25.54s` | `320.72s` | **PASSED** | `0.956` | `0.060` | `[]` | `PENDING` |
| `s1_04_psychology` | `psychology_mysteries` | `25.00s` | `304.03s` | **PASSED** | `0.989` | `0.018` | `[]` | `PENDING` |

- **Peak RAM (`Maximum resident set size`):** `3,763,652 KB` (`~3675.4 MB`).
- **Decision & Outcome Logs:** `rl_decisions.jsonl` (`2` rows), `rl_outcomes.jsonl` (`2` rows).
- **API Requests:** `0` paid API calls (`$0.00`).
- **Reference Voice Cleanup:** `REF_VOICE_CLEANUP_VERIFIED_ABSENT` (`cleanup_verified: true`).
