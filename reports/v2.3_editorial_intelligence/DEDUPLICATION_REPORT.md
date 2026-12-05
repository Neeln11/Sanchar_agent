# Deduplication & Content Memory Report — V2.3

- **Persistent Store:** `Viral_Clips/Metadata/content_history.json` (`load_content_history`, `save_content_history`, `is_duplicate_in_history`).
- **Tracked Fields:** `story_id`, `canonical_url`, `normalized_headline`, `semantic_fingerprint`, `category`, `pub_date`, `video_id`, `gen_status`, `upload_status`, `ai_tools` cooldown timestamps.
- **AI Tool 30-Day Cooldown:** Catalog expanded to 7 verified tools (`Google AI Studio`, `Perplexity Free`, `Ollama`, `Hugging Face Spaces`, `Groq Cloud`, `Claude Free`, `NotebookLM`). On Dec 5 dry-run, Slot 4 cleanly selected **`Hugging Face Spaces`** instead of repeating `NotebookLM`. When all tools are within 30 days, `select_verified_ai_tool()` returns `None` (no silent fallback to tool #0).
- **Dry-Run Isolation:** Verified `--dry-run` never marks stories or AI tools as published in `content_history.json` or `used_headlines.json`.
