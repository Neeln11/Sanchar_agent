# Factual Verification Report — V2.3 Sample Run (`claim_verification.json`)

| Slot | Claim | Publisher & Method | Relevance / Numerical | Status |
|---|---|---|---|---|
| `01_INTL_TOP5` | Pilot rescued after US fighter jet downed in Strait of Hormuz | `BBC News` (`article_container`) | `1.0` / `MATCHED` | `VERIFIED` |
| `01_INTL_TOP5` | South Africans voted for change and some are not happy the ANC is back | `BBC News` (`article_container`) | `1.0` / `MATCHED` | `VERIFIED` |
| `02_INDIA_TOP5_1` | India-flagged oil tanker targeted in projectile attack near UAE's Fujairah | `The Times Of India` (`jsonld`) | `1.33` / `MATCHED` | `VERIFIED` |
| `02_INDIA_TOP5_1` | Small boats, big blasts: How India set Karachi Port ablaze in 1971 | `news.google.com` (`rss_summary_only_google_redirect`) | `1.5` / `MATCHED` | `VERIFIED` |
| `03_INDIA_TOP5_2` | RBI raises repo rate to 6% | `news.google.com` (`rss_summary_only_google_redirect`) | `1.0` / `MATCHED` | `VERIFIED` |
| `03_INDIA_TOP5_2` | RBI hikes repo rate by 50 bps to 6% | `news.google.com` (`rss_summary_only_google_redirect`) | `1.0` / `MATCHED` | `VERIFIED` |
| `04_FREE_AI_TOOL` | Hugging Face Spaces: Free CPU Spaces & public demos (quotas apply) | `huggingface.co` (`official_url_check`, HTTP 200) | `0.95` / `MATCHED` | `VERIFIED` |

- **Promo Rejection Verified:** `"Looking for the best mutual funds to invest?"` and `"Is low cost still a strength?"` are blocked with `status: UNSUPPORTED` (`01_promo_text_rejection` passed).
