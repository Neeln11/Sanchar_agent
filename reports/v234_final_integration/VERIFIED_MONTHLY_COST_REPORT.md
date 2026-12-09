# Verified Monthly Compute & Cost Report (V2.3.4)

**Repository:** `Neeln11/Sanchar_agent` (`public`, `private: False`)
**Publication Target:** 4 Shorts daily at **17:00 IST**
**Paid APIs / Billing:** **$0.00 / month** (no payment card, no cloud billing enabled)

---

## 1. GitHub Actions Runner & Storage Allowance

- **Repository Visibility:** Verified `public` via GitHub REST API (`private: False`).
- **Standard Runner Minutes (`ubuntu-latest`):** **Unlimited & Free ($0.00)** for public repositories.
- **GitHub Actions Cache Storage:** **10 GB** free per repository.
  - Observed Hugging Face model cache (`hf-models-v234-Linux-indicf5-conformer`): **3,542.8 MB** (~3.46 GB compressed; `3.8G` uncompressed).
  - Pip cache: < 1 GB. Total cache footprint (~4.2 GB) fits comfortably under the 10 GB cap.
- **Artifact Storage:** 500 MB free (7-day retention configured).
  - Observed per-run artifact (`fact-engine-v2-outputs`): **5.76 MB** (`48335426209`) and **5.80 MB** (`48372597682`).
  - Over 7 days (7 runs): ~40.6 MB (< 9% of 500 MB free cap).

---

## 2. Measured Runtime & Monthly Consumption Projections

Measured GitHub Actions `ubuntu-latest` (16 GB RAM, 4 vCPU) job durations (including 1 slot retry each):
- **Cold-Cache Run (`48335426209`):** `21m 11s` (`21.18 min`) — rounded up per GitHub billing rules: **22 billable min**
- **Warm-Cache Run (`48372597682`):** `25m 01s` (`25.02 min`) — rounded up: **26 billable min** (note: both runs included 1 `POST_GATE_REPAIR` retry; orchestrator wall clock was `19m 22s` and `22m 49s`)
- **Average Observed Daily Run:** ~`23.1 min` (`24` billable min/run)
- **Cold-Cache Events (~2/month due to 7-day cache eviction or dependency updates):** +`0 min` penalty observed (cold download was `~1.5 min`, within normal variance)
- **Retry / Testing / Other Workflow Overhead:** ~`120 min/month` (occasional manual dry-run or extra slot retry)

| Month Length | Scheduled Daily Runs (4 Shorts/day) | Daily Run Minutes (@ ~24 min) | Cold-Cache + Retry + Testing Overhead | Total Runner Minutes | Public Repo Cost |
|---|---:|---:|---:|---:|---:|
| **28 Days** | 28 | 672 min | 120 min | **792 min** | **$0.00 (Unlimited)** |
| **30 Days** | 30 | 720 min | 120 min | **840 min** | **$0.00 (Unlimited)** |
| **31 Days** | 31 | 744 min | 120 min | **864 min** | **$0.00 (Unlimited)** |

> [!NOTE]
> Even if the repository were ever made **private** (2,000 free minutes/month limit), `792–864 min/month` is **39.6%–43.2%** of the 2,000-minute free tier — leaving > 1,100 minutes/month of headroom.

---

## 3. External API & Audio Cost Verification

| Component | Provider / Model | Commercial License | Monthly Cost |
|---|---|---|---|
| **TTS** | `ai4bharat/IndicF5` (`fb652a96e508`) + Authorized Owner Voice | MIT + Explicit Owner Commercial Authorization (`TFE_REFERENCE_VOICE_LICENSED=1`) | **$0.00** |
| **Primary ASR** | `ai4bharat/indic-conformer-600m-multilingual` (`2a77d305038d`) | MIT | **$0.00** |
| **LLM Judge / Repair** | Groq Free Tier + Gemini Free Tier (with quota manager & cache) | Free Tier | **$0.00** |
| **Rendering / BGM / Fonts** | FFmpeg, Procedural Royalty-Free BGM, DejaVuSans-Bold | GPL/LGPL / Original / Bitstream Vera | **$0.00** |

---

## 4. Scheduler Trigger Recommendation

- **Publication Target:** `17:00 IST`
- **Current `cron-job.org` Trigger:** `16:45 IST` (only **15 minutes** before `17:00 IST`)
- **Observed Cloud Runtime:** `21.2 – 25.0 minutes` (up to ~`30–35 minutes` if `apt-get` mirror is slow or multiple slots retry)
- **Verdict on `16:45 IST`:** **Insufficient** — runs reliably finish *after* `17:00 IST` if triggered at `16:45 IST`.
- **Recommended Trigger Time:** **`16:15 IST`** (45-minute window before `17:00 IST`, providing ~20 minutes of safety margin over the 25-minute warm-cache run).
- **Status:** `cron-job.org` was **NOT modified**; awaiting explicit owner approval before updating the trigger after merge to `main`.
