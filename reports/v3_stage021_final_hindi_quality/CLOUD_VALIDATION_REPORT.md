# Stage 0.2.1 — Cloud Validation Report (`ubuntu-latest`, CPU-Only)

**Branch:** `v2.3-editorial-intelligence`  
**Tested Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**GitHub Actions Run:** [49374569708](https://github.com/Neeln11/Sanchar_agent/actions/runs/49374569708)  
**Conclusion:** `success` (total polling duration `1443s`, `all_passed: true`)

| Case | Audio Duration | Total Runtime | Peak RAM | Retries | Similarity | WER | CER | Verdict |
|---|---|---|---|---|---|---|---|---|
| `sci_60s` (~60s Short) | `66.31s` | `365.47s` | `3837.2 MB` | `1` | `0.988` | `0.022` | `0.008` | **PASSED** |
| `moral_180s` (150–180s Story) | `157.42s` | `880.15s` | `5440.6 MB` | `3` | `0.975` | `0.037` | `0.008` | **PASSED** |

- **Privacy & Cleanup:** `REF_VOICE_CLEANUP_VERIFIED_ABSENT` verified in job log (`cleanup_verified: true`). Zero private audio in Git or public artifacts.
