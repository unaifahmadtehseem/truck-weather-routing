# Requirement checklist

"Unit tested" = covered by tests in `backend/api/tests` (pure-logic tests were run; see README). "Manual" = needs a live run with a Mapbox token and a browser; fill in the last column as you verify.

| Requirement (PDF) | Implemented | How verified | Your check |
|---|---|---|---|
| Inputs: origin, destination, departure, load | Yes (`SearchForm`, `validation.py`) | API validation tests; manual | [ ] |
| 3 route options via routing API | Yes (Mapbox `alternatives=true`; fewer is handled) | Manual (needs token) | [ ] |
| Checkpoints every 10 / 25 / 50 mi | Yes (`checkpoints.py`) | Unit tested | [ ] |
| Weather at truck's ETA per checkpoint | Yes (`analysis.py`, `weather.py`) | ETA unit tests; weather manual | [ ] |
| Risk from wind/rain/snow table | Yes (`risk.py`) | Unit tested incl. boundaries | [ ] |
| Load rules | Yes (`apply_load_rules`) | Unit tested (30,000 / 40,000 lb) | [ ] |
| Recommendation (priority order) | Yes (`recommendation.py`) | Unit tested | [ ] |
| Routes, checkpoints (all routes), risk, ETAs, summaries on map | Yes (`Map`, layers, `RouteCard`) | Manual | [ ] |
| Weather heatmap along corridor | Yes (`WeatherHeatmap`) | Manual | [ ] |
| 0-48 h forecast slider | Yes (`ForecastSlider`, client-side) | Manual | [ ] |
| Error handling | Yes (`views.api_view`, `api.js`) | API tests; manual | [ ] |
| GitHub repo, hosted app, Loom | Repo ready; hosting and Loom are yours | See README, `LOOM_SCRIPT.md` | [ ] |
