# SENTINEL AI

**An urban flash-flood prediction, verification, and emergency response decision-support prototype.**

SENTINEL AI combines a React + Vite geospatial dashboard with a FastAPI backend to support flood risk analysis, rule-based citizen incident verification, deterministic workflow orchestration, and human-in-the-loop response recommendations.

## Key Features

- **Geospatial Situation Map:** Interactive Leaflet + OpenStreetMap dashboard displaying geolocated incidents, severity markers, popups, and dark/standard layer switching (with offline fallback to a local sample dataset if the backend is unavailable).
- **Citizen Incident Reporting & Deterministic Verification:** Submit reports (`POST /api/incidents`) and run rule-based completeness, suspicious-pattern, and cross-incident duplicate checks (`POST /api/incidents/{incident_id}/verify`).
- **Explainable Flood Risk Analysis:** Calculate localized flood risk scores (`0–100`) and factor breakdowns from rainfall intensity, water level, drainage condition, and location type (`POST /api/risk/analyze`, `GET /api/risk/zones`).
- **Deterministic Agent Orchestrator & Chronological Timeline:** Automatically coordinate verification, risk scoring, recommendation drafting, and audit-trail logging (`POST /api/incidents/{incident_id}/orchestrate`, `GET /api/incidents/{incident_id}/timeline`).
- **Human-in-the-Loop (HITL) Response Center:** Generate prioritized action recommendations (`POST /api/response/recommend`) that require explicit human operator approval, rejection, and execution status transitions (`APPROVED` → `IN_PROGRESS` → `COMPLETED`).

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | React 18, Vite 5 |
| Mapping | Leaflet, OpenStreetMap |
| Backend | Python 3.10+, FastAPI, Uvicorn |
| Data Validation | Pydantic v2 |
| Testing | Python `unittest` (FastAPI/Pydantic test suite) |

## Project Structure

```text
SENTINEL-AI/
├── backend/
│   ├── app/
│   │   ├── agents/          # Deterministic orchestrator & response recommendation agent
│   │   ├── api/             # FastAPI routers (incidents, risk, response)
│   │   ├── core/            # Core module directory
│   │   ├── models/          # Pydantic request/response schemas
│   │   ├── risk_analysis/   # Explainable weighted flood risk scorer
│   │   ├── services/        # In-memory stores & verification logic
│   │   └── main.py          # FastAPI entrypoint & CORS configuration
│   ├── tests/               # Unit & API handler tests
│   └── requirements.txt
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── dashboard/   # Header, KPI cards, filters, inspector, risk & response panels
│   │   │   └── map/         # Leaflet map component
│   │   ├── hooks/
│   │   ├── services/        # API client & local simulation fallback data
│   │   ├── styles/          # Command center CSS
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example         # Example frontend environment variables
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

### Backend Setup & Run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- Backend API base URL: `http://127.0.0.1:8000`
- Interactive Swagger API docs: `http://127.0.0.1:8000/docs`
- Health check endpoint: `http://127.0.0.1:8000/api/health`

### Frontend Setup & Run

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

- Frontend dev server: `http://localhost:5173`
- Production bundle build:

```powershell
cd frontend
npm run build
```

## Running Tests

From the `backend/` directory (with your virtual environment active, and `httpx` installed if testing FastAPI endpoints via TestClient):

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Current Limitations & Prototype Scope

- **In-Memory Storage Only:** Incidents, workflow timeline events, and response recommendations are stored in Python memory and reset whenever the FastAPI server restarts (no persistent database is configured yet).
- **Seeded Demo Data:** Initial incidents (`INC-101` through `INC-104`), demo risk zones (`DEMO-Z1` through `DEMO-Z4`), and frontend offline simulation entries use fictional coordinates and sample scenarios for demonstration.
- **Deterministic / Rule-Based AI Layer:** Verification, risk scoring, and response recommendations use deterministic heuristics and scoring formulas rather than external LLM APIs or live meteorological/sensor feeds.
- **No Authentication or Access Control:** API routes and operator approval actions do not implement user authentication or role-based permissions.
- **External Map Tiles:** The live map loads street tiles from OpenStreetMap (`tile.openstreetmap.org`); when offline or unreachable, it falls back to a coordinate grid overlay with markers.

**Disclaimer:** SENTINEL AI is a prototype decision-support tool and does not replace official emergency alerts or professional disaster management procedures.
