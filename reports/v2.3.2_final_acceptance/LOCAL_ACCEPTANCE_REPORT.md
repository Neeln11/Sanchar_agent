# V2.3.2 Strict Local Acceptance Report

- **Command**: `python -m dotenv -f .env run --override -- python -u daily_orchestrator.py --dry-run --strict-eval`
- **Duration**: **5m 38s** (`18:20:43` → `18:26:21`)
- **LLM Preflight**: `available: true`, `provider: groq`, `model: openai/gpt-oss-120b` (`0.668s`)
- **LLM Usage**: `30` requests (`groq`: `10` req / `6` ok / `4` fail; `gemini`: `20` req / `19` ok / `1` fail)
- **Public Uploads / State Mutations**: **0**

| Episode | Gate State | Passed | Score | LLM Eval | Acoustic STT (Expected / Matched / Missing) | Duration |
| :--- | :--- | :---: | :---: | :--- | :--- | :---: |
| `DAILY_20261206_01_INTL_TOP5` | `INCONCLUSIVE` | `false` | 92 | `EVALUATED` | `INCONCLUSIVE` (`['1','100']` / `['1']` / `['100']`, `small` 21.58s) | 28.80s |
| `DAILY_20261206_02_INDIA_TOP5_1` | `REPAIR_REQUIRED` | `false` | 92 | `EVALUATED` | `FAILED` (`['10071','16649','43','43000']` / `[]` / all, `small` 32.05s) | 38.03s |
| `DAILY_20261206_03_INDIA_TOP5_2` | `INCONCLUSIVE` | `false` | 92 | `EVALUATED` | `INCONCLUSIVE` (`['10','6000','7']` / `['7']` / `['10','6000']`, `small` 22.71s) | 32.07s |
| `DAILY_20261206_04_FREE_AI_TOOL` | `PASSED` | `true` | 95 | `EVALUATED` | `PASSED` (`['1000000']` / `['1000000']` / `[]`, `base` 5.28s) | 33.67s |

**Verdict**: `NOT_READY_FOR_PRODUCTION` — Fail-closed acoustic gates accurately blocked Slots 1–3 due to Hindi/Urdu ASR numeric transcription limitations on `faster-whisper-tiny`/`base`/`small` (`int8`).
