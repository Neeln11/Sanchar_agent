# Before / After Comparison — Dec 5 Production (V2.2) vs. V2.3 Validation

| Check | Dec 5 Live Uploads (V2.2) | V2.3 Final Validation |
|---|---|---|
| **Titles** | `investor w`, `if it ‘a`, `Long-Short F` | Complete word-boundary titles (`#Shorts`) |
| **Audio Language** | `bn` (Bengali) on 3/4 videos | `hi` (Hindi) enforced + `videos().list` read-back |
| **Evidence Quality** | ET promo widgets (`"Looking for the best..."`, `"Is low cost..."`) | JSON-LD & `<article>` body (`BBC News`, `Times of India`, `Hugging Face`) |
| **Charts & Visuals** | `99%` above `110.66%`; fake `Q:/A:` splits; `Noteb`/`googl OK` clips | `METRIC_CARD` for `>100%`; `EDITORIAL_CARD` + `WHY_IT_MATTERS`; clean pills |
| **AI Tool Rotation** | Repeated `NotebookLM` Dec 4 & 5 | `Hugging Face Spaces` with 30-day cooldown |
| **Quality Gate** | Passed defective videos at `94–98/100` | Hard-failure gates block all 31/31 test defects |
| **Analytics API** | `403 accessNotConfigured` | `200 OK` (`rows: []` for same-day Dec 5 due to 24–48h lag) |
