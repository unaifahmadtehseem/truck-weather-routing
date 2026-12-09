# Weather-Aware Truck Routing

A React + Django app that compares up to three driving routes for a truck and recommends the one with the least weather risk, using the weather forecast for the time the truck actually reaches each checkpoint.

## Features

- Inputs: origin, destination, departure date/time, load weight (lb), checkpoint interval (10 / 25 / 50 mi).
- Up to 3 route alternatives (Mapbox Directions). If fewer come back, the UI says so.
- Checkpoints placed along the real route geometry, each with distance, coordinates, cumulative travel time and ETA.
- Hourly weather (Open-Meteo) read at each checkpoint's ETA, classified with the assessment's wind/rain/snow thresholds and load rules.
- Route summaries (distance, time, Severe / High miles, average and worst risk) and a recommendation that explains itself from the actual numbers.
- Leaflet map: all routes, selected route highlighted, risk-coloured checkpoints with popups, A/B markers, legend.
- Weather corridor along the selected route with a 0-48 h forecast slider (client-side, no refetching).

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React 18, Vite, Leaflet + React-Leaflet |
| Backend | Django 5 (plain JSON views, no database), django-cors-headers, gunicorn |
| Routing / geocoding | Mapbox Directions + Geocoding (token kept server-side) |
| Weather | Open-Meteo hourly forecast (no key) |
| Hosting | Vercel (frontend) + Render (backend) |

## Architecture

```
backend/
  config/            settings, urls, wsgi
  api/
    views.py         request/response handling + error mapping
    validation.py    input validation with user-facing messages
    errors.py        ApiError (message safe to show users)
    services/
      routing.py         Mapbox geocoding + directions
      checkpoints.py     resampling along geometry, ETAs, miles per checkpoint
      weather.py         Open-Meteo client, chunking, caching
      risk.py            thresholds, load rules, route statistics
      recommendation.py  priority ranking + generated explanation
      analysis.py        ties weather + risk + recommendation together
      geo.py             haversine, interpolation, display thinning
    tests/
frontend/src/
  components/  SearchForm, RouteList/RouteCard, Map (+RouteLayer, CheckpointLayer, WeatherHeatmap),
               ForecastSlider, RiskLegend, LoadingStatus, ErrorBanner, CheckpointPopup
  hooks/useRoutePlanner.js   request flow + state
  services/api.js            fetch wrapper, error messages
  utils/                     risk colours/labels, formatting
```

### Request flow

1. `POST /api/routes/` - geocode both places, fetch routes, build checkpoints and ETAs. Returns geometry (thinned for drawing) and checkpoints.
2. `POST /api/assess/` - the client sends back checkpoint positions/ETAs. The server fetches hourly weather once for all routes, classifies risk at each ETA, summarizes each route and recommends one. It also returns the 0-48 h forecast risk per checkpoint, which drives the slider.

Two calls keep the loading states honest: the routes appear on the map as soon as step 1 finishes.

## Local setup

Prerequisites: Python 3.10+, Node 18+, a Mapbox token (free account, default public token works).

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then set MAPBOX_ACCESS_TOKEN
python manage.py runserver                              # http://localhost:8000

# frontend (new terminal)
cd frontend
npm install
cp .env.example .env                                    # VITE_API_BASE_URL=http://localhost:8000
npm run dev                                             # http://localhost:5173
```

### Environment variables

Backend (`backend/.env`):

| Variable | Purpose |
|---|---|
| `MAPBOX_ACCESS_TOKEN` | Required. Geocoding + Directions. |
| `DJANGO_SECRET_KEY` | Required when `DJANGO_DEBUG` is not `true`. |
| `DJANGO_DEBUG` | `true` for local development only. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts (Render's hostname is added automatically). |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend origins, e.g. your Vercel URL. |
| `CORS_ALLOWED_ORIGIN_REGEX` | Optional, e.g. `^https://.*\.vercel\.app$` for preview deploys. |
| `GEOCODER_COUNTRY` | ISO code to bias/restrict geocoding (default `us`; empty = worldwide). |

Frontend (`frontend/.env`): `VITE_API_BASE_URL` - base URL of the API. Only public values belong here; the Mapbox token is never sent to the browser.

## Testing

```bash
cd backend
python manage.py test
```

Covers wind/rain/snow boundaries (25, 35, 45, 55 mph; 0.25 in/hr rain; 1.0 / 3.0 snow), load rules (30,000 / 40,000 lb), risk combination, recommendation priority and tie-breaks, checkpoint spacing/ETAs, and API validation errors.

## Deployment

**Backend on Render**

1. Push the repo to GitHub. In Render choose New > Blueprint and select the repo (it reads `render.yaml`), or create a Web Service manually with root directory `backend`, build `pip install -r requirements.txt`, start `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120`.
2. Set `MAPBOX_ACCESS_TOKEN`. `DJANGO_SECRET_KEY` is generated by the blueprint. Leave `CORS_ALLOWED_ORIGINS` for step 4.
3. Check `https://<service>.onrender.com/api/health/` returns `{"status": "ok"}`.

**Frontend on Vercel**

1. Import the repo, set Root Directory to `frontend` (Vite is auto-detected).
2. Add `VITE_API_BASE_URL=https://<service>.onrender.com` and deploy.

**Finish**

4. Back on Render set `CORS_ALLOWED_ORIGINS=https://<your-app>.vercel.app` (no trailing slash) and redeploy.

Render's free tier sleeps when idle; the first request after a pause can take about a minute (the client waits up to 90 s).

## Risk calculation

Per checkpoint, using wind (mph), rain (in/hr) and snow (in/hr) at the ETA hour:

| | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind | <25 | 25-34 | 35-44 | 45-54 | >=55 |
| Rain | <0.10 | 0.10-0.25 | 0.25-0.50 | 0.50-1.00 | >1.00 |
| Snow | <0.5 | 0.5-1.0 | 1.0-2.0 | 2.0-3.0 | >3.0 |

- The PDF's ranges overlap at their edges; at an overlap the **higher** level wins (rain 0.25 = High). Where the PDF writes No Travel with a strict ">", the value itself stays Severe (rain 1.00, snow 3.0).
- Checkpoint risk is the worst of wind, rain and snow. Load rules can only raise it: wind >=55 = No Travel; wind 45-54 with load >30,000 lb = No Travel; wind 35-44 with load >40,000 lb = Severe.
- Each checkpoint represents the stretch halfway to its neighbours on each side (origin and destination get half a stretch), so Severe/High miles are mile-weighted and sum to the route length. Average risk is the mile-weighted mean of levels 0-4.

## Recommendation logic

Strict priority order from the assessment, no weighted score: fewest Severe miles, then fewest High miles, then lowest average risk, then shortest travel time. Values are rounded (0.1 mi, 0.01 risk) before comparing so floating-point noise can't decide a tie. The explanation names the first criterion where the winner beats the runner-up and quotes both values. Other routes get a one-line reason they ranked lower.

## Design decisions

- Weather is fetched once as 49 hourly values per checkpoint (departure hour to +48 h, longer if the trip is longer). ETAs read the nearest hour; the slider reads the same arrays, so it never calls the network.
- Slider meaning: it shows the forecast at *departure hour + N* for the whole corridor. Route risk and ETAs are unaffected by the slider.
- Weather is looked up on a ~1 km grid and cached 30 min (per process), so nearby checkpoints and shared road sections reuse one fetch. Geocoding is cached 24 h, directions 10 min.
- Checkpoint ETAs use Mapbox's per-segment durations when they match the geometry, otherwise constant speed.
- The heat layer is one translucent circle per checkpoint in its own blurred map pane, restyled in place when the slider moves.

## Known limitations

- Mapbox's driving profile is for cars, not trucks: no height/weight/hazmat restrictions, and durations are car durations.
- Per the specified priority, only Severe-level miles count as "Severe miles". A route with No Travel miles but no Severe miles can therefore be recommended; the UI shows No Travel miles on the card and a warning on the recommendation.
- Wind is Open-Meteo's sustained 10 m wind (not gusts); rain is rain + showers; snow is snowfall depth per hour in inches.
- Forecasts run about two weeks ahead, so departures are limited to 13 days out. ETAs and the slider are shown in the browser's timezone.
- Open-Meteo's free tier is for non-commercial use and rate limited; very long trips at 10-mile spacing make many weather lookups on first load.
- Caches are per process (no Redis); each gunicorn worker keeps its own.
- Some Mapbox trips return fewer than 3 alternatives.
