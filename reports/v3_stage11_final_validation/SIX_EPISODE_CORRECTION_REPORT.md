# Stage 1.1 — Six-Episode Content Correction Report

All 6 corrected episodes were regenerated under `reports/v3_stage11_final_validation/private_videos/` (`1080×1920`, `38.54s–43.53s`), passing all Hindi, title-coverage, scientific-editorial, and critical-term acoustic checks (`crit=[]`):

| Episode | Key Corrections Applied | Source URL | Duration | Acoustic Sim |
|---|---|---|---|---|
| `s1_01_space_v2` (Venus) | Explicitly distinguishes sidereal rotation (`~243` Earth days), orbital period (`~225` Earth days), and solar day (`~117` Earth days); avoids misleading "day". Checked topic history: unpublished foundation fixture only, never uploaded publicly. | `https://science.nasa.gov/venus/venus-facts/` | `43.53s` | `0.953` |
| `s1_02_nature_v2` (Octopus) | Removed intentionality (`रोक लेता है`); explained 3 hearts (2 branchial -> breathing organs + 1 systemic pausing naturally under swimming pressure) and copper-based hemocyanin blue blood; removed `गलफड़ों` / `एक नई` ambiguity (`पूरे तीन अलग-अलग दिल`). | `https://www.nhm.ac.uk/discover/octopuses-keep-surprising-us-here-are-eight-examples-how.html` | `39.36s` | `0.993` |
| `s1_03_science_v2` (Sky & Sunset) | Covers BOTH daytime blue Rayleigh scattering AND sunset red/orange longer atmospheric path, passing `check_title_question_coverage()`. | `https://spaceplace.nasa.gov/blue-sky/en/` | `39.47s` | `0.961` |
| `s1_04_psychology_v2` (Zeigarnik) | Framed explicitly as a reported cognitive tendency (`देखी गई प्रवृत्ति`), not a universal rule; removed unsupported mental-tension/brain-activity claims; distinguished early study from everyday example. | `https://dictionary.apa.org/zeigarnik-effect` | `41.09s` | `0.992` |
| `s1_05_perception_v2` (Checker Shadow) | Avoided `बल्कि -> बल्ले`; added programmatic `CHECKER_SHADOW_ILLUSION` visual scene in `auto_news_engine.py` rendering Square A & B at identical RGB `(120, 120, 120)` with reveal proof strip. | `https://persci.mit.edu/gallery/checkershadow` | `40.80s` | `0.948` |
| `s1_06_mystery_v2` (Moving Stones) | Verified actual instruments (`GPS` units, weather station, time-lapse cameras), explained winter ice panels melting in sun + light wind + wet mud; enforced dynamic evidence-derived critical-term coverage. | `https://scripps.ucsd.edu/news/mystery-solved-scientists-catch-sailing-stones-act` | `38.54s` | `0.966` |
