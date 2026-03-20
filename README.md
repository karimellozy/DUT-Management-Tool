# DUT Port Management Tool

A full-stack web application for importing, visualising, and managing DUT port configurations for a hardware emulator. The project combines a `FastAPI` backend, a `React` frontend, `PostgreSQL` persistence, Docker-based local development, and automated backend plus end-to-end UI testing.

## Overview
This tool models a Device Under Test (DUT) with:

- `Ports Groups`: slot-based ports where each slot supports a fixed set of allowed speeds
- `Stand-Alone Ports`: fixed ports that always contribute their configured speed
- `Link Distribution`: the mapping between ports and physical hardware links

At runtime, the UI lets you:

- import DUT data from JSON files
- activate or deactivate group ports by clicking speed badges
- view live link load updates
- receive readable validation errors in a centered modal

## Tech Stack
| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 5, Tailwind CSS |
| Backend | FastAPI, Uvicorn, Pydantic v2 |
| Database | PostgreSQL 16, SQLAlchemy 2 |
| Containers | Docker Compose |
| Backend tests | pytest, FastAPI TestClient |
| UI tests | Selenium, headless Chromium |

## Architecture
```text
Browser
  -> frontend (Vite / React, :5173)
  -> backend (FastAPI, :8000)
  -> postgres (PostgreSQL, :5432)

Docker services:
  db        -> live database + test database bootstrap
  backend   -> API + business logic
  frontend  -> UI + Vite dev server
  ui_tests  -> Selenium runner with Chromium/ChromeDriver
```

## Project Structure
```text
dut-manager-pg/
├── docker-compose.yml
├── setup.sh
├── setup.ps1
├── setup.bat
├── README.md
├── postgres/
│   └── init.sh
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   ├── database.py
│   ├── db_models.py
│   ├── models.py
│   ├── crud.py
│   ├── routes/
│   │   └── duts.py
│   ├── services/
│   │   └── dut_service.py
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_dut.py
│   └── README.md
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── index.html
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   ├── api/
│   │   │   └── client.js
│   │   ├── components/
│   │   │   ├── ImportPanel.jsx
│   │   │   ├── DUTCard.jsx
│   │   │   ├── PortSlot.jsx
│   │   │   ├── LinkPanel.jsx
│   │   │   └── Toast.jsx
│   │   └── utils/
│   │       ├── fileParser.js
│   │       └── speed.js
│   └── README.md
└── selenium_tests/
    ├── Dockerfile
    ├── requirements.txt
    └── test_ui.py
```

## Features
- Import DUT configuration and link distribution from JSON
- View groups, standalone ports, and per-link load summaries
- Activate a port by clicking an enabled speed badge such as `100G`, `200G`, or `400G`
- Deactivate a port by clicking its active speed badge again
- Prevent invalid speed changes on occupied slots
- Show human-readable backend validation errors
- Run backend and UI tests in Docker

## Requirements

### Recommended
- Docker Desktop
- Docker Compose

Verify:
```bash
docker --version
docker compose version
```

### For local non-Docker development
- Python 3.10+
- Node.js 18+
- PostgreSQL 16

## Quick Start With Docker

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd dut-manager-pg
```

### 2. Start the full stack
```bash
docker compose up --build
```

### 3. Open the app
- UI: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 4. Stop the stack
```bash
docker compose down
```

To also remove the PostgreSQL volume:
```bash
docker compose down -v
```

## Running Locally Without Docker

### Option 1: use the setup scripts
| Platform | Command |
|---|---|
| Linux / macOS | `chmod +x setup.sh && ./setup.sh` |
| Windows PowerShell | `.\setup.ps1` |
| Windows CMD | `setup.bat` |

### Option 2: start services manually
Backend:
```bash
cd backend
uvicorn main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

You also need a PostgreSQL instance with:

- database: `dut_db`
- username: `dut_user`
- password: `dut_pass`

## How To Use

### Import a DUT
The app expects two JSON files:

1. `DUT Configuration JSON`
2. `Link Distribution JSON`

Example create payload:
```json
{
  "dut_config": {
    "ports_groups": [
      {
        "id": 1,
        "ports_number": 4,
        "ports_1600G_enabled": [0, 0, 0, 0],
        "ports_800G_enabled": [0, 0, 0, 1],
        "ports_400G_enabled": [0, 1, 1, 1],
        "ports_200G_enabled": [0, 1, 1, 1],
        "ports_100G_enabled": [1, 1, 1, 1]
      }
    ],
    "stand_alone_ports": [
      { "id": 3, "speed": 1600 }
    ]
  },
  "link_distribution": {
    "1": ["ports_groups[0].ports_number[0]", "stand_alone_ports[0]"]
  }
}
```

### Manage ports at runtime
- Click an enabled badge on an inactive slot to activate that speed
- Click the active badge again to remove it
- Clicking a different speed on an already-active slot is rejected by the backend
- Stand-alone ports are fixed and cannot be edited

### Link load behavior
- Stand-alone ports always contribute to their assigned link
- Group ports only contribute when active
- Link load updates immediately after add/remove actions

## API Summary
Base URL: `http://localhost:8000`

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/duts` | Create/import a DUT |
| `GET` | `/api/duts` | List DUTs |
| `GET` | `/api/duts/{id}` | Get a single DUT |
| `DELETE` | `/api/duts/{id}` | Delete a DUT |
| `POST` | `/api/duts/{id}/ports/add` | Add a runtime group port |
| `POST` | `/api/duts/{id}/ports/remove` | Remove a runtime group port |

## Testing
This project uses three layers of testing.

### 1. Backend unit and integration tests
Run inside Docker:
```bash
docker compose exec backend pytest tests/ -v
```

Run locally:
```bash
cd backend
pytest tests/ -v
```

Coverage includes:
- port reference parsing
- enabled speed lookup
- add/remove validation rules
- link load calculation
- API integration against PostgreSQL

### 2. End-to-end UI tests
Run inside Docker:
```bash
docker compose up -d
docker compose exec ui_tests pytest -v
```

Current result:
```text
26 passed
```

The Selenium suite verifies:
- page load and empty state
- JSON file import flow
- DUT rendering
- clickable speed badge behavior
- link load updates
- centered error modal behavior

### 3. Manual verification
Useful manual checks:
- import valid DUT JSON files
- activate and remove ports from multiple groups
- verify link loads match active ports
- try invalid speed changes and confirm readable error handling

## Docker Services
| Service | Container | Purpose |
|---|---|---|
| `db` | `dut_postgres` | Live PostgreSQL database |
| `backend` | `dut_backend` | FastAPI API |
| `frontend` | `dut_frontend` | React/Vite frontend |
| `ui_tests` | `dut_ui_tests` | Selenium runner |

## Helpful Commands
Start in background:
```bash
docker compose up -d
```

View logs:
```bash
docker compose logs -f
```

Rebuild after dependency changes:
```bash
docker compose up --build
```

Run only backend tests:
```bash
docker compose exec backend pytest tests/ -v
```

Run only UI tests:
```bash
docker compose exec ui_tests pytest -v
```

## Troubleshooting

### Database does not exist
Reset the Docker volume and rebuild:
```bash
docker compose down -v
docker compose up --build
```

### Frontend cannot reach backend
Check backend logs:
```bash
docker compose logs backend
```

### Port `5432` is already in use
Change the host port mapping in `docker-compose.yml`.

### UI tests fail unexpectedly
The test suite already cleans DUT data before each class, but if you want a full reset:
```bash
docker compose down -v
docker compose up --build
```

## GitHub Repo Notes
If you publish this project on GitHub, these settings work well:

### Suggested repository description
`Full-stack DUT port management tool built with FastAPI, React, PostgreSQL, Docker, and Selenium.`

### Suggested topics
`fastapi`, `react`, `postgresql`, `docker`, `selenium`, `vite`, `sqlalchemy`, `testing`, `hardware-emulator`

### Good assets to add to the repo
- a screenshot of the imported DUT dashboard
- a screenshot of the centered error modal
- a short GIF showing clickable speed badges updating link load

## Additional Docs
- `backend/README.md` for backend implementation details
- `frontend/README.md` for frontend implementation details
