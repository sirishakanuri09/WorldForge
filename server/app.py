"""FastAPI + WebRTC (optional) / WebSocket interactive streaming backend for WorldForge."""

from __future__ import annotations
import asyncio
import base64
import fractions
import json
import sys
import time
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

try:
    import av
    from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
    WEBRTC_AVAILABLE = True
except Exception as exc:
    WEBRTC_AVAILABLE = False
    av = None
    RTCPeerConnection = Any
    RTCSessionDescription = None
    VideoStreamTrack = object
    print(f"[WorldForge] WebRTC unavailable ({exc}). Using real-time WebSocket streaming.")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import ACTIONS
from worldforge.rollout import WorldForgeRolloutEngine, from_model_tensor, to_model_tensor
from worldforge.warehouse_renderer import (
    THEMES,
    WarehouseEnvState,
    render_warehouse_frame,
    step_warehouse_state,
)

CHECKPOINT_PATH = PROJECT_ROOT / "models" / "worldforge_dit_trained.npz"
WEB_DIR = PROJECT_ROOT / "web"
STARTS_DIR = PROJECT_ROOT / "dataset" / "sample_episodes" / "starting_aisles"

app = FastAPI(title="WorldForge Action-Conditioned DiT Server", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def encode_rgb_jpeg_b64(rgb: np.ndarray, quality: int = 86) -> str:
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Failed to encode frame")
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


class SessionState:
    def __init__(self) -> None:
        self.engine = WorldForgeRolloutEngine(CHECKPOINT_PATH, ddim_steps=20)
        self.model_size = int(self.engine.model.image_size)
        self.display_size = 256
        self.env_state = WarehouseEnvState(theme_id=0, crate_x=0.0, crate_z=3.4)
        self.sim_seed = 1000
        init_hi = render_warehouse_frame(self.env_state, size=self.display_size, rng_seed=self.sim_seed)
        self.current_dit_f32 = to_model_tensor(init_hi, self.model_size)
        self.current_display_rgb = init_hi.copy()
        self.current_sim_rgb = init_hi.copy()
        self.mode = "dit"
        self.step_count = 0
        self.last_action = "IDLE"
        self.last_latency_ms = 0.0
        self.history: list[dict[str, Any]] = []

    def reset_theme(self, theme_id: int = 0) -> None:
        theme_id = int(theme_id) % len(THEMES)
        self.env_state = WarehouseEnvState(theme_id=theme_id, crate_x=0.0, crate_z=3.4)
        self.sim_seed = 1000 + theme_id * 17
        init_hi = render_warehouse_frame(self.env_state, size=self.display_size, rng_seed=self.sim_seed)
        self.current_dit_f32 = to_model_tensor(init_hi, self.model_size)
        self.current_display_rgb = init_hi.copy()
        self.current_sim_rgb = init_hi.copy()
        self.step_count = 0
        self.last_action = "IDLE"
        self.last_latency_ms = 0.0
        self.history.clear()

    def set_uploaded_image(self, rgb_img: np.ndarray) -> None:
        self.current_display_rgb = cv2.resize(
            rgb_img, (self.display_size, self.display_size), interpolation=cv2.INTER_AREA
        )
        self.current_dit_f32 = to_model_tensor(self.current_display_rgb, self.model_size)
        self.current_sim_rgb = self.current_display_rgb.copy()
        self.step_count = 0
        self.last_action = "UPLOAD_START"
        self.last_latency_ms = 0.0
        self.history.clear()

    def step(self, action_name: str, mode: Optional[str] = None, ddim_steps: int = 20) -> dict[str, Any]:
        if action_name not in ACTIONS:
            action_name = "IDLE"
        if mode in ("dit", "sim"):
            self.mode = mode

        t0 = time.perf_counter()
        self.env_state = step_warehouse_state(self.env_state, action_name)
        sim_hi = render_warehouse_frame(self.env_state, size=self.display_size, rng_seed=self.sim_seed)
        self.current_sim_rgb = sim_hi

        if self.mode == "dit":
            next_f32, _ = self.engine.predict_next_frame(
                self.current_dit_f32, action_name, ddim_steps=ddim_steps
            )
            self.current_dit_f32 = next_f32
            out_rgb = from_model_tensor(next_f32, out_size=self.display_size)
        else:
            self.current_dit_f32 = to_model_tensor(sim_hi, self.model_size)
            out_rgb = sim_hi

        latency_ms = (time.perf_counter() - t0) * 1000.0
        self.current_display_rgb = out_rgb
        self.step_count += 1
        self.last_action = action_name
        self.last_latency_ms = latency_ms
        self.history.append({
            "step": self.step_count,
            "action": action_name,
            "mode": self.mode,
            "latency_ms": round(latency_ms, 1),
            "holding_crate": bool(self.env_state.holding_crate),
        })
        if len(self.history) > 40:
            self.history.pop(0)

        return {
            "step": self.step_count,
            "action": action_name,
            "mode": self.mode,
            "latency_ms": round(latency_ms, 1),
            "fps": round(1000.0 / max(1.0, latency_ms), 1),
            "holding_crate": bool(self.env_state.holding_crate),
            "frame_b64": encode_rgb_jpeg_b64(out_rgb),
            "sim_b64": encode_rgb_jpeg_b64(sim_hi),
        }


session = SessionState()
peer_connections: set[Any] = set()


class WorldForgeVideoTrack(VideoStreamTrack):  # type: ignore[misc,valid-type]
    kind = "video"

    def __init__(self, target_fps: int = 15) -> None:
        super().__init__()
        self.target_fps = target_fps
        self._frame_idx = 0
        self._time_base = fractions.Fraction(1, 90000)

    async def recv(self) -> Any:
        pts = int(self._frame_idx * (90000 / self.target_fps))
        self._frame_idx += 1
        await asyncio.sleep(1.0 / self.target_fps)
        video_frame = av.VideoFrame.from_ndarray(session.current_display_rgb, format="rgb24")
        video_frame.pts = pts
        video_frame.time_base = self._time_base
        return video_frame


class ActionRequest(BaseModel):
    action: str
    mode: Optional[str] = "dit"
    ddim_steps: int = 20


class ResetRequest(BaseModel):
    theme_id: int = 0


class WebRTCOffer(BaseModel):
    sdp: str
    type: str


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(WEB_DIR / "index.html"))


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "checkpoint": str(CHECKPOINT_PATH.name),
        "model_metadata": session.engine.metadata,
        "actions": ACTIONS,
        "webrtc_enabled": WEBRTC_AVAILABLE,
        "themes": [t["name"] for t in THEMES],
    }


@app.get("/api/starting-aisles")
async def starting_aisles() -> dict[str, Any]:
    items = []
    if STARTS_DIR.exists():
        for idx, p in enumerate(sorted(STARTS_DIR.glob("*.png"))):
            bgr = cv2.imread(str(p))
            if bgr is not None:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                items.append({
                    "theme_id": idx,
                    "name": p.stem,
                    "preview_b64": encode_rgb_jpeg_b64(rgb, quality=85),
                })
    return {"aisles": items}


@app.post("/api/reset")
async def reset_env(req: ResetRequest) -> dict[str, Any]:
    session.reset_theme(req.theme_id)
    return {
        "status": "reset",
        "theme_id": req.theme_id,
        "frame_b64": encode_rgb_jpeg_b64(session.current_display_rgb),
        "sim_b64": encode_rgb_jpeg_b64(session.current_sim_rgb),
    }


@app.post("/api/upload-start")
async def upload_start(file: UploadFile = File(...)):
    raw = await file.read()
    arr = np.frombuffer(raw, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        return JSONResponse({"error": "Invalid image file"}, status_code=400)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    session.set_uploaded_image(rgb)
    return {
        "status": "uploaded",
        "filename": file.filename,
        "frame_b64": encode_rgb_jpeg_b64(session.current_display_rgb),
        "sim_b64": encode_rgb_jpeg_b64(session.current_sim_rgb),
    }


@app.post("/api/action")
async def perform_action(req: ActionRequest) -> dict[str, Any]:
    return session.step(req.action, mode=req.mode, ddim_steps=max(2, min(50, req.ddim_steps)))


@app.post("/webrtc/offer")
async def webrtc_offer(offer: WebRTCOffer):
    if not WEBRTC_AVAILABLE:
        return JSONResponse(
            {"error": "WebRTC is blocked on this machine; use the live WebSocket stream."},
            status_code=503,
        )
    pc = RTCPeerConnection()
    peer_connections.add(pc)
    pc.addTrack(WorldForgeVideoTrack(target_fps=15))

    @pc.on("connectionstatechange")
    async def on_state_change() -> None:
        if pc.connectionState in ("failed", "closed", "disconnected"):
            await pc.close()
            peer_connections.discard(pc)

    await pc.setRemoteDescription(RTCSessionDescription(sdp=offer.sdp, type=offer.type))
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)
    return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}


@app.websocket("/ws/stream")
async def websocket_stream(ws: WebSocket) -> None:
    await ws.accept()
    await ws.send_json({
        "type": "init",
        "frame_b64": encode_rgb_jpeg_b64(session.current_display_rgb),
        "sim_b64": encode_rgb_jpeg_b64(session.current_sim_rgb),
        "metadata": session.engine.metadata,
    })
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            if msg.get("type") == "action":
                out = session.step(
                    msg.get("action", "IDLE"),
                    mode=msg.get("mode", "dit"),
                    ddim_steps=int(msg.get("ddim_steps", 20)),
                )
                out["type"] = "frame"
                await ws.send_json(out)
            elif msg.get("type") == "reset":
                session.reset_theme(int(msg.get("theme_id", 0)))
                await ws.send_json({
                    "type": "init",
                    "frame_b64": encode_rgb_jpeg_b64(session.current_display_rgb),
                    "sim_b64": encode_rgb_jpeg_b64(session.current_sim_rgb),
                })
    except WebSocketDisconnect:
        pass


@app.on_event("shutdown")
async def on_shutdown() -> None:
    coros = [pc.close() for pc in peer_connections]
    await asyncio.gather(*coros, return_exceptions=True)
    peer_connections.clear()