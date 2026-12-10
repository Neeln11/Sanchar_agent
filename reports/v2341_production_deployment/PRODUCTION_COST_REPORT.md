# Production Cost Report (V2.3.4.1 — Corrected Estimates)

- **Repository Visibility:** `public` (`Neeln11/Sanchar_agent`) -> **$0.00** unlimited `ubuntu-latest` GitHub Actions runner minutes.
- **Corrected 30-Day Billable Runner Minutes (GitHub rounds each job up to the nearest whole minute):**
  - **Periodic Dispatcher (every 15 min = 2,880 runs/30 days @ 5s -> 1 billable min/run):** `2,880 billable min/month` (~`240` actual compute min).
  - **4 Independent Content Slots/Day (120 runs/30 days @ ~9.5 min):** `~1,140 billable min/month`.
  - **Analytics Collector (5 runs/day = 150 runs/30 days @ ~19s -> 1 billable min/run):** `150 billable min/month`.
  - **Total Projected:** **`~4,170 billable min/month`** (**$0.00/month** on `public` repo).
- **Private-Repo Note:** On a private repo (2,000 free min/month cap), 2,880 dispatcher checks alone would exceed 2,000 min/month; if the repo were ever made private, switch to a 60-minute dispatcher interval (`720 min/mo`) or fixed triggers.
