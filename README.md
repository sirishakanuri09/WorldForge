# WorldForge – Action-Conditioned World Model

WorldForge is a web-based simulation project built using React and FastAPI.

## Technologies
- React
- Vite
- JavaScript
- Python
- FastAPI
- Uvicorn

## Features
- Environment image upload (PNG/JPG, up to 5 MB)
- Simulation start and stop
- W/A/S/D keyboard movement
- On-screen movement controls
- Backend API integration
- Backend connection status
- Action counter and movement latency

## Run Frontend

Open PowerShell:

    cd frontend
    npm.cmd install
    npm.cmd run dev

Frontend URL: http://localhost:5173/

## Run Backend

Open another PowerShell:

    cd backend
    .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

Backend URL: http://127.0.0.1:8000/

API documentation: http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Backend health |
| POST | /upload-image | Upload environment |
| POST | /simulation/start | Start simulation |
| POST | /simulation/stop | Stop simulation |
| GET | /simulation/status | Simulation status |
| POST | /action | Movement action |
| GET | /action/history | Action history |
| GET | /simulation/statistics | Action statistics |

## Movement Controls

| Key | Direction |
|---|---|
| W | Forward |
| A | Left |
| S | Backward |
| D | Right |

## Member 1 – Frontend Responsibilities

- React dashboard and navigation
- Image upload interface
- Keyboard and mouse controls
- Simulation controls
- Backend API integration
- Error handling and responsive UI

## Current Limitations

Actual FPS measurement and backend-generated imagined-world frames are not yet implemented in the backend.

## Validation

    cd frontend
    npm.cmd run lint
    npm.cmd run build

## GitHub Repository

https://github.com/sirishakanuri09/WorldForge
