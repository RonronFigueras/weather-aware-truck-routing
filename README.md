
# Weather-Aware Truck Routing

A full-stack application that helps truck drivers compare alternative routes based on weather conditions, cargo weight, estimated arrival times, and travel duration.

## Features

- Generate three distinct HGV truck route alternatives.
- Geocode origin and destination addresses.
- Generate checkpoints every 10, 25, or 50 miles.
- Calculate estimated arrival times at each checkpoint.
- Retrieve hourly weather forecasts.
- Evaluate wind, rainfall, and snowfall risks.
- Apply cargo-weight risk adjustments.
- Calculate weather-risk exposure by route distance.
- Rank routes based on safety and travel time.
- Display route geometry and checkpoints on an interactive map.
- Visualize weather conditions using a 0–48-hour forecast slider.

## Technology Stack

### Frontend
- React
- TypeScript
- Vite
- Axios
- TanStack Query
- Leaflet
- React Leaflet

### Backend
- Python
- Django
- Django REST Framework
- HTTPX

### External Services
- Simple Routing API — HGV routing
- OpenStreetMap Nominatim — Geocoding
- Open-Meteo — Weather forecasts
- OpenStreetMap — Map tiles

## Project Structure

```text
weather-aware-truck-routing/
├── backend/
│   ├── config/
│   ├── trips/
│   │   ├── services/
│   │   │   ├── geocoding_service.py
│   │   │   ├── routing_service.py
│   │   │   ├── checkpoint_service.py
│   │   │   ├── eta_service.py
│   │   │   ├── weather_service.py
│   │   │   ├── weather_matching_service.py
│   │   │   ├── risk_engine.py
│   │   │   ├── recommendation_service.py
│   │   │   └── trip_analysis_service.py
│   │   ├── tests.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── .env.example
│   ├── requirements.txt
│   └── manage.py
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── features/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   └── package.json
│
├── .gitignore
└── README.md
```

## Requirements

- Python 3.13
- Node.js and npm
- Git
- Simple Routing API key

## Installation

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd weather-aware-truck-routing
```

### 2. Configure the backend

```powershell
cd backend

py -3.13 -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Configure `backend/.env`:

```env
DJANGO_SECRET_KEY=your-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
SIMPLEROUTING_API_KEY=your-api-key
```

Apply database migrations:

```powershell
python manage.py migrate
```

Run backend tests:

```powershell
python manage.py test trips
```

Start Django:

```powershell
python manage.py runserver 127.0.0.1:8000
```

Backend URL:

http://127.0.0.1:8000/

### 3. Configure the frontend

Open another terminal:

```powershell
cd frontend

npm install
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

Configure `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Start React:

```powershell
npm run dev
```

Frontend URL:

http://127.0.0.1:5173/

### 4. Production build

```powershell
npm run build
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health/` | Backend health check |
| POST | `/api/routes/` | Generate truck routes |
| POST | `/api/analyze/` | Complete trip analysis |

### Trip Analysis Request

```json
{
  "origin": "Times Square, New York, NY, USA",
  "destination": "John F. Kennedy International Airport, Queens, NY, USA",
  "departure_time": "2026-12-04T13:00:00Z",
  "load_weight": 35000,
  "interval_miles": 10
}
```

Supported checkpoint intervals: 10, 25, and 50 miles.

## Risk Classification

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind | <25 | 25–34 | 35–44 | 45–54 | >=55 mph |
| Rain | <0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 in/hr |
| Snow | <0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 in/hr |

### Cargo Weight Adjustments

- Wind >=55 mph: No Travel for any load.
- Wind 45–54 mph and cargo weight >30,000 lb: No Travel.
- Wind 35–44 mph and cargo weight >40,000 lb: Severe.

## Route Recommendation

Routes are ranked according to the following priorities:

1. Fewest Severe miles.
2. Fewest High miles.
3. Lowest average risk.
4. Shortest travel time.

Routes with No Travel exposure or incomplete weather data are excluded from recommendations.

## Testing

Run backend automated tests:

```powershell
python manage.py test trips
```

Run frontend production build:

```powershell
npm run build
```

## External Data Sources

- Simple Routing API: Truck routing.
- OpenStreetMap Nominatim: Address geocoding.
- Open-Meteo: Hourly weather forecasts.
- OpenStreetMap: Interactive map tiles.

External service usage policies, licensing, and attribution requirements must be followed.

## Security

- API credentials are stored in environment variables.
- Environment files are excluded from Git.
- Never commit API keys, passwords, or Django secret keys.
- Use production-grade settings and servers before deployment.

## Limitations

- Alternative route availability depends on the routing provider and road network.
- Estimated arrival times are estimates, not guaranteed arrival times.
- Weather forecasts are hourly predictions.
- Checkpoint risk represents sampled weather conditions and does not guarantee road safety.

## Deliverables

- GitHub repository
- Hosted web application
- 5–10 minute Loom walkthrough
