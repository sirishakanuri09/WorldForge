# WorldForge – Action-Conditioned Generative World Model Simulator

## 1. Project Overview

WorldForge is an action-conditioned generative world model simulator designed to explore how an environment responds to user actions.

The backend is developed using FastAPI and provides REST APIs for uploading environment images, controlling simulations, receiving movement actions, and tracking simulation statistics.

## 2. Technologies Used

- Python
- FastAPI
- Uvicorn
- REST API
- OpenAPI / Swagger UI
- Logging

## 3. Backend Features

- Environment image upload (PNG and JPEG).
- Image size validation (maximum 5 MB).
- W, A, S, D movement action handling.
- Simulation start and stop controls.
- Environment image retrieval.
- Action history tracking.
- Simulation statistics.
- Backend logging and error handling.

## 4. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Home |
| GET | `/health` | Check backend health |
| POST | `/upload-image` | Upload environment image |
| POST | `/action` | Receive movement actions |
| POST | `/simulation/start` | Start simulation |
| POST | `/simulation/stop` | Stop simulation |
| GET | `/simulation/status` | Check simulation status |
| GET | `/environment/image` | Retrieve uploaded image |
| GET | `/action/history` | View action history |
| GET | `/simulation/statistics` | View action statistics |

## 5. Installation and Setup

Install the required packages:

```bash
pip install fastapi uvicorn python-multipart
```

Run the backend:

```bash
uvicorn main:app --reload
```

## 6. Access API Documentation

Open the following URL in your browser:

http://127.0.0.1:8000/docs

Swagger UI provides an interactive interface for testing backend APIs.

## 7. Current Implementation Status

The FastAPI backend, image upload, action handling, simulation controls, statistics, logging, and API testing have been implemented and tested.

Integration with the frontend and AI prediction model is a separate pending stage.

## 8. Project Objective

The objective of WorldForge is to build an interactive simulation system in which actions influence the predicted state of an environment using generative world models.