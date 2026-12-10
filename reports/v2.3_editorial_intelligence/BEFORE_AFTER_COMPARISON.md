# Before / After Comparison — Dec 5 Production (V2.2) vs. V2.3 Sample Output

| Dimension | Dec 5 Live Uploads (V2.2) | V2.3 Dry-Run Output |
|---|---|---|
| **Title Integrity** | Mid-word cuts (`investor w`, `if it ‘a`, `Long-Short F`) | Complete word-boundary titles (`#Shorts`) |
| **Audio Language Metadata** | `bn` (Bengali) on 3/4 uploads | Explicitly `hi` (Hindi) + read-back validation |
| **Article Evidence** | ET promo widgets (`"Looking for the best mutual funds..."`) | JSON-LD & `<article>` body (`BBC News`, `Times of India`, `Hugging Face`) |
| **Story Focus & Duration** | 5 unrelated headlines (`49–70s`) | 1–2 focused stories (`30.6–61.6s`) |
| **Visual Accuracy** | `99%` ring over `110.66%`; fake `Q:/A:` splits; `Noteb`/`googl OK` clips | `METRIC_CARD` for `>100%`; `EDITORIAL_CARD` + `WHY_IT_MATTERS`; clean pill fitting |
| **AI Tool Rotation** | Repeated `NotebookLM` Dec 4 & Dec 5 | `Hugging Face Spaces` with 30-day cooldown |
| **Quality Gate** | Scored `94–98/100` despite promo/chart/title defects | Hard-failure gates block all 15 regression & 16 negative defects |
| **YouTube Analytics API** | `403 accessNotConfigured` | `AVAILABLE` (enabled on GCP `864140688004`) |
