# Public Repository Privacy Audit (Phase 1 & 8)

- **Tracked Metadata Files (`git ls-files Viral_Clips/Metadata/`):** Only `upload_state.json` and `used_headlines.json` (public video IDs and headlines).
- **Private Analytics Isolation:** `Viral_Clips/Metadata/performance_history.json` is **excluded** from `sync_and_push_durable_state()` and `analytics_collector.yml` Git commits. Detailed retention, watch time, and subscriber analytics are persisted privately via `actions/cache@v4` (`tfe-private-analytics-<branch>-`) and never committed to public Git history.
- **Reference Voice & Credentials:** Chunked in GitHub Secrets, reconstructed only into `/tmp/tfe_ref_voice.wav`, cleaned up `if: always()` (`REF_VOICE_CLEANUP_VERIFIED_ABSENT`), never in Git or artifacts.
