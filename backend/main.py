import logging
import time
from pydantic import BaseModel
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pathlib import Path
import shutil
import uuid
logging.basicConfig(
    filename="worldforge.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("WorldForge")
class ActionRequest(BaseModel):
    action: str

app = FastAPI(
    title="WorldForge Backend",
    description="Action-Conditioned Generative World Model Simulator",
    version="1.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Folder to store uploaded images
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
simulation_running = False
current_environment = None
action_history = []


@app.get("/")
def home():
    return {
        "message": "Welcome to WorldForge Backend",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "project": "WorldForge",
        "backend": "FastAPI",
        "status": "Healthy"
    }


@app.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    global current_environment

    allowed_types = ["image/jpeg", "image/png"]

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG and PNG images are allowed"
        )

    file_extension = Path(file.filename or "").suffix.lower()

    if file_extension not in [".jpg", ".jpeg", ".png"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid image extension"
        )

    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image size must not exceed 5 MB"
        )

    unique_name = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_name

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    current_environment = unique_name
    logger.info(f"Environment image uploaded: {unique_name}")

    return {
        "message": "Environment image uploaded successfully",
        "filename": unique_name,
        "environment_ready": True,
        "status": "success"
    }

@app.post("/action")
def receive_action(request: ActionRequest):

    global simulation_running
    start_time = time.perf_counter()

    if not simulation_running:
        logger.warning("Action rejected: Simulation is not running")
        raise HTTPException(
            status_code=400,
            detail="Please start the simulation first."
        )

    action = request.action.upper()

    allowed_actions = ["W", "A", "S", "D"]

    if action not in allowed_actions:
        logger.warning(f"Invalid action received: {action}")
        raise HTTPException(
            status_code=400,
            detail="Invalid action. Use W, A, S, or D."
        )

    directions = {
        "W": "Forward",
        "A": "Left",
        "S": "Backward",
        "D": "Right"
    }

    action_history.append({
        "action": action,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    })

    logger.info(f"Action received: {action}")

    latency = (time.perf_counter() - start_time) * 1000

    return {
        "message": "Action received successfully",
        "action": action,
        "direction": directions[action],
        "latency_ms": round(latency, 4),
        "status": "success"
    }

@app.post("/simulation/start")
def start_simulation():

    global simulation_running

    if current_environment is None:
        raise HTTPException(
            status_code=400,
            detail="Please upload an environment image first."
        )

    simulation_running = True
    logger.info("Simulation started")

    return {
        "message": "Simulation started successfully",
        "status": "running",
        "environment": current_environment
    }
@app.post("/simulation/stop")
def stop_simulation():
    global simulation_running

    simulation_running = False
    logger.info("Simulation stopped")

    return {
        "message": "Simulation stopped successfully",
        "status": "stopped"
    }
@app.get("/simulation/status")
def get_simulation_status():

    return {
        "simulation_running": simulation_running,
        "status": "running" if simulation_running else "stopped"
    }
@app.get("/environment/image")
def get_environment_image():

    if current_environment is None:
        raise HTTPException(
            status_code=404,
            detail="No environment image uploaded"
        )

    image_path = UPLOAD_DIR / current_environment

    if not image_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Environment image not found"
        )

    return FileResponse(image_path)
@app.get("/action/history")
def get_action_history():
    return {
        "total_actions": len(action_history),
        "history": action_history,
        "status": "success"
    }
@app.get("/simulation/statistics")
def get_simulation_statistics():
    actions = [item["action"] for item in action_history]

    return {
        "total_actions": len(actions),
        "forward": actions.count("W"),
        "backward": actions.count("S"),
        "left": actions.count("A"),
        "right": actions.count("D"),
        "status": "success"
    }