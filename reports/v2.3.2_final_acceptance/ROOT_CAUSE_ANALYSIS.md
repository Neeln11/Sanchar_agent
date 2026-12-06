# V2.3.2 Root Cause Analysis

1. **Aggregate Score Overriding Factual/Storytelling Failures**: `quality_gate.py` previously computed `passed = (len(critical_failures) == 0) and (total_score >= 85)` without checking individual LLM pillar minimums (`factual >= 4/5`, `storytelling >= 3/5`, `editorial_originality >= 3/5`, `hook >= 3/5`) or acoustic `INCONCLUSIVE` verdicts.
2. **Unrelated Multi-Story Combinations**: `daily_orchestrator.py` forced `count=2` per news slot, causing unrelated stories (e.g., Shraddha Walkar case + CMC encroachment clearance) to be stitched into one 40s Short.
3. **Mechanical Sentence-by-Sentence Translation & Generic Hooks**: `build_news_presenter_script` translated isolated headlines with generic boilerplate (`"क्या आपने ये अपडेट देखा?"`), leading to repetitive captions and low storytelling/originality scores.
4. **Numerical Grouping & Crore/Lakh Scaling Bugs**: `acoustic_validator.py` previously split `10,000` into `10` and `000`, generated phantom `60000000000`/`160000000` tokens for crore phrases, and missed Hindi-Latin ASR variants (`das hazar`, `sola`, `kulchhe`, `ek million`).
5. **AI Tool Free-Plan Verification**: `verify_ai_tool_live()` previously accepted HTTP 200 with generic markers (`api`, `50`) and fabricated `pub_timestamp` for evergreen docs.
