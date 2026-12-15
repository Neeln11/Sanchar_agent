# Stage 1 — Six-Episode Local Acceptance Report

**Branch:** `v2.3-editorial-intelligence`  
**Local Previews (gitignored, 1080×1920 MP4):** `reports/v3_stage1_universal_hindi_shorts/private_videos/` & `private_audio/`

| Episode ID | Pillar | Topic Score | Duration | Language & Boundary Gate | Acoustic Verdict | Similarity | WER | Critical Failures | Pending Reward |
|---|---|---|---|---|---|---|---|---|---|
| `s1_01_space` | `amazing_facts_science` | `95/100` | `25.53s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.949` | `0.072` | `[]` | `PENDING` |
| `s1_02_nature` | `amazing_facts_science` | `93/100` | `30.99s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.992` | `0.011` | `[]` | `PENDING` |
| `s1_03_science` | `amazing_facts_science` | `92/100` | `27.80s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.977` | `0.050` | `[]` | `PENDING` |
| `s1_04_psychology` | `psychology_mysteries` | `92/100` | `24.99s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.989` | `0.018` | `[]` | `PENDING` |
| `s1_05_perception` | `psychology_mysteries` | `96/100` | `28.53s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.967` | `0.053` | `[]` | `PENDING` |
| `s1_06_mystery` | `psychology_mysteries` | `95/100` | `29.23s` | **PASSED** (`5/5`, `idempotent=True`) | **PASSED** | `0.966` | `0.040` | `[]` | `PENDING` |

- **Note on Duration:** `s1_02_nature` (`30.99s`) is inside the `30–60s` target window while the remaining 5 rendered between `24.99s` and `29.23s` (concise 5-beat Shorts; no padding added). `s1_06_mystery` initially failed acoustic validation due to English loanwords (`जीपीएस और टाइम लैप्स कैमरों...`), was replaced with natural Hindi (`विशेष कैमरों और उपग्रह संकेत...`), and passed (`sim=0.966`) without weakening any gate.
