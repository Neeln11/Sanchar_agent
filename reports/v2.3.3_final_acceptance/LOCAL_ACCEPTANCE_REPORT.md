# V2.3.3 Strict Local Acceptance Report (Dec 7, 2026)

- **Command**: `python -m dotenv -f .env run --override -- python -u daily_orchestrator.py --dry-run --strict-eval`
- **Duration**: **6m 34s** (`19:15:12` → `19:21:46`)
- **LLM Preflight**: `available: true`, `provider: groq`, `model: openai/gpt-oss-120b`
- **LLM Usage**: `30` requests (`groq`: `28` req / `25` ok / `3` fail; `gemini`: `2` req / `2` ok / `0` fail)
- **Public Uploads / State Mutations**: **0**

| Episode | Gate State | Passed | Score | LLM Eval | Acoustic STT (Expected / Matched / Missing / Backend) | Duration |
| :--- | :--- | :---: | :---: | :--- | :--- | :---: |
| `DAILY_20261207_01_INTL_TOP5` | `PASSED` | `true` | **94/100** | `EVALUATED` | `PASSED` (`[]` / `[]` / `[]` / `faster-whisper-tiny`) | 27.73s |
| `DAILY_20261207_02_INDIA_TOP5_1` | `INCONCLUSIVE` | `false` | 92/100 | `EVALUATED` | `INCONCLUSIVE` (`['16','1971']` / `['16']` / `['1971']` / `faster-whisper-small`) | 31.00s |
| `DAILY_20261207_03_INDIA_TOP5_2` | `PASSED` | `true` | **94/100** | `EVALUATED` | `PASSED` (`['15','2024']` / `['15','2024']` / `[]` / `faster-whisper-small`) | 28.70s |
| `DAILY_20261207_04_FREE_AI_TOOL` | `PASSED` | `true` | **95/100** | `EVALUATED` | `PASSED` (`['1000000']` / `['1000000']` / `[]` / `faster-whisper-base`) | 33.67s |

**Verdict**: **`NOT_READY_FOR_PRODUCTION`** — 3/4 episodes passed (`INTL_TOP5`, `INDIA_TOP5_2`, `FREE_AI_TOOL`), while `INDIA_TOP5_1` was accurately blocked (`INCONCLUSIVE`) when `faster-whisper-small` did not recognize `1971` (`उन्नीस सौ इकहत्तर`).
