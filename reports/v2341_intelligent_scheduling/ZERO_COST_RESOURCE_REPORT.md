# Zero-Cost Resource Validation Report (Phase 11)

## 1. Single-Slot vs Full-Batch Measured Cloud Performance
| Mode / Run | Total Job Duration | Orchestrator Wall Clock | Peak RSS |
|---|---:|---:|---:|
| `FREE_AI_TOOL` (`48443569160`, 1 attempt) | `6m 01s` | `4m 02.47s` | `3.40 GB` |
| `INTL_TOP5` (`48443550511`, 3 attempts) | `11m 41s` | `9m 58.81s` | `3.40 GB` |
| `INDIA_TOP5_1` (`48443556522`, 2 attempts) | `12m 45s` | `10m 49.76s` | `3.40 GB` |
| `INDIA_TOP5_2` (`48443562636`, 3 attempts) | `~16m 20s` | `14m 26.95s` | `3.40 GB` |
| **V2.3.4 Full-Batch Warm (`48372597682`)** | `25m 01s` | `22m 48.77s` | `3.49 GB` |

## 2. Monthly Projections (4 Independent Slots/Day + Analytics)
- **Daily Runner Minutes:** ~`30–47 min/day` (vs `21–25 min/day` for `full_batch`, due to 4x ~2m setup overhead).
- **Analytics Collector:** `0` LLM calls; ~`1 min` per run (~`3–5 min/day` if run 3–5x/day).
- **Monthly Total (30 days):** ~`1,000–1,450 min/month`.
- **GitHub Actions Cost:** **$0.00/month** (`Neeln11/Sanchar_agent` is `public` -> unlimited standard `ubuntu-latest` minutes; even on a private 2,000-min tier, `< 73%` utilization).
- **Lead-Time Validation:** With worst-case 3-attempt single-slot runtime at `~16m 20s`, the **30-minute lead time** (`08:00->08:30`, `12:30->13:00`, `17:30->18:00`, `20:30->21:00`) leaves **`~13.7–24 min`** of safety margin.
