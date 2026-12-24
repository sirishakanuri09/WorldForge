"""Procedural 3D-projected warehouse aisle renderer for dataset generation & UI demos.

Maintains strict geometric consistency and object permanence for:
- IDLE, MOVE_FORWARD, MOVE_BACKWARD, TURN_LEFT, TURN_RIGHT
- PICK_OBJECT (picks up the floor target crate into the robot's gripper)
- PLACE_OBJECT (places the held crate back onto the aisle floor ahead)
"""

from dataclasses import dataclass
from typing import Dict, Tuple
import cv2
import numpy as np


@dataclass
class WarehouseEnvState:
    x: float = 0.0             # Lateral offset within aisle [-0.85, 0.85]
    z: float = 0.5             # Forward position along aisle [0.2, 10.5]
    yaw: float = 0.0           # Heading angle in radians [-0.45, 0.45]
    crate_x: float = 0.0       # Target floor crate x position
    crate_z: float = 3.2       # Target floor crate z position
    holding_crate: int = 0     # 0 = crate on floor, 1 = crate held in gripper
    theme_id: int = 0          # Visual theme variant (shelf/crate color palette)
    step: int = 0

    def to_vector(self) -> np.ndarray:
        return np.array(
            [self.x, self.z, self.yaw, self.crate_x, self.crate_z, float(self.holding_crate), float(self.theme_id)],
            dtype=np.float32,
        )


THEMES = [
    {
        "name": "industrial_amber",
        "wall": (46, 52, 62),
        "floor": (78, 82, 88),
        "line": (220, 185, 50),
        "ceiling": (36, 40, 48),
        "rack": (40, 82, 148),
        "beam": (230, 118, 36),
        "crate": (218, 66, 58),
    },
    {
        "name": "cold_storage_teal",
        "wall": (44, 58, 68),
        "floor": (86, 98, 106),
        "line": (96, 210, 224),
        "ceiling": (32, 42, 50),
        "rack": (58, 114, 126),
        "beam": (228, 152, 48),
        "crate": (236, 194, 42),
    },
    {
        "name": "fulfillment_green",
        "wall": (50, 56, 54),
        "floor": (82, 86, 82),
        "line": (235, 235, 235),
        "ceiling": (38, 42, 40),
        "rack": (66, 98, 72),
        "beam": (220, 124, 38),
        "crate": (54, 152, 232),
    },
    {
        "name": "robotics_slate",
        "wall": (52, 48, 62),
        "floor": (84, 80, 92),
        "line": (244, 198, 66),
        "ceiling": (38, 35, 46),
        "rack": (96, 78, 136),
        "beam": (238, 110, 52),
        "crate": (68, 204, 112),
    },
]


def step_warehouse_state(state: WarehouseEnvState, action_name: str) -> WarehouseEnvState:
    """Applies a discrete robotics action to the warehouse state."""
    x, z, yaw = state.x, state.z, state.yaw
    crate_x, crate_z = state.crate_x, state.crate_z
    holding = state.holding_crate

    if action_name == "MOVE_FORWARD":
        z += 0.65 * np.cos(yaw)
        x += 0.65 * np.sin(yaw)
    elif action_name == "MOVE_BACKWARD":
        z -= 0.65 * np.cos(yaw)
        x -= 0.65 * np.sin(yaw)
    elif action_name == "TURN_LEFT":
        yaw -= 0.14
    elif action_name == "TURN_RIGHT":
        yaw += 0.14
    elif action_name == "PICK_OBJECT":
        # Pick up crate if nearby and not already holding
        dist = float(np.hypot(crate_x - x, crate_z - z))
        if holding == 0 and dist < 4.5:
            holding = 1
    elif action_name == "PLACE_OBJECT":
        if holding == 1:
            holding = 0
            crate_x = float(np.clip(x + 2.2 * np.sin(yaw), -0.7, 0.7))
            crate_z = float(np.clip(z + 2.2 * np.cos(yaw), 1.4, 11.5))

    x = float(np.clip(x, -0.82, 0.82))
    z = float(np.clip(z, 0.0, 9.8))
    yaw = float(np.clip(yaw, -0.42, 0.42))

    return WarehouseEnvState(
        x=x,
        z=z,
        yaw=yaw,
        crate_x=crate_x,
        crate_z=crate_z,
        holding_crate=holding,
        theme_id=state.theme_id,
        step=state.step + 1,
    )


def _project(px: float, py: float, pz: float, state: WarehouseEnvState, w: int, h: int, f: float):
    """Projects world coordinates (x, y, z) to 2D pixel coords using camera pose."""
    dx = px - state.x
    dz = pz - state.z
    cos_y = np.cos(-state.yaw)
    sin_y = np.sin(-state.yaw)
    cx = dx * cos_y - dz * sin_y
    cz = dx * sin_y + dz * cos_y
    if cz <= 0.25:
        return None
    u = int(round(w * 0.5 + (cx / cz) * f))
    v = int(round(h * 0.5 - (py / cz) * f))
    return (u, v, cz)


def render_warehouse_frame(
    state: WarehouseEnvState,
    size: int = 128,
    rng_seed: int = 0,
) -> np.ndarray:
    """Renders an RGB uint8 warehouse aisle image from WarehouseEnvState."""
    theme = THEMES[state.theme_id % len(THEMES)]
    h = w = size
    f = size * 0.82

    img = np.zeros((h, w, 3), dtype=np.uint8)
    horizon_y = h // 2

    # Background ceiling and floor with subtle depth gradient
    for y in range(horizon_y):
        t = y / max(1, horizon_y - 1)
        c = np.array(theme["ceiling"], dtype=np.float32) * (0.75 + 0.35 * t)
        img[y, :] = np.clip(c, 0, 255).astype(np.uint8)
    for y in range(horizon_y, h):
        t = (y - horizon_y) / max(1, h - horizon_y - 1)
        c = np.array(theme["floor"], dtype=np.float32) * (0.62 + 0.55 * t)
        img[y, :] = np.clip(c, 0, 255).astype(np.uint8)

    # Back wall vanishing rectangle
    back_z = 14.0
    bl = _project(-1.8, -0.9, back_z, state, w, h, f)
    br = _project(1.8, -0.9, back_z, state, w, h, f)
    tl = _project(-1.8, 1.5, back_z, state, w, h, f)
    tr = _project(1.8, 1.5, back_z, state, w, h, f)
    if all(p is not None for p in [bl, br, tl, tr]):
        pts = np.array([[tl[0], tl[1]], [tr[0], tr[1]], [br[0], br[1]], [bl[0], bl[1]]], dtype=np.int32)
        cv2.fillPoly(img, [pts], theme["wall"])

    # Overhead fluorescent light strips
    for lz in np.arange(1.2, 13.5, 2.2):
        p1 = _project(-0.32, 1.38, lz, state, w, h, f)
        p2 = _project(0.32, 1.38, lz, state, w, h, f)
        p3 = _project(0.32, 1.38, lz + 0.7, state, w, h, f)
        p4 = _project(-0.32, 1.38, lz + 0.7, state, w, h, f)
        if all(p is not None for p in [p1, p2, p3, p4]):
            pts = np.array([[p1[0], p1[1]], [p2[0], p2[1]], [p3[0], p3[1]], [p4[0], p4[1]]], dtype=np.int32)
            cv2.fillPoly(img, [pts], (238, 242, 224))

    # Floor safety aisle lines & cross expansion joints
    for side in (-1.05, 1.05):
        p_near = _project(side, -0.9, state.z + 0.4, state, w, h, f)
        p_far = _project(side, -0.9, back_z, state, w, h, f)
        if p_near and p_far:
            cv2.line(img, (p_near[0], p_near[1]), (p_far[0], p_far[1]), theme["line"], max(1, size // 64))

    for gz in np.arange(1.0, 14.0, 1.2):
        pl = _project(-1.55, -0.9, gz, state, w, h, f)
        pr = _project(1.55, -0.9, gz, state, w, h, f)
        if pl and pr:
            cv2.line(img, (pl[0], pl[1]), (pr[0], pr[1]), (60, 62, 68), 1)

    # Deterministic shelf boxes per episode seed
    rng = np.random.default_rng(rng_seed + state.theme_id * 101)
    box_palette = [
        (178, 134, 86),
        (146, 108, 72),
        (92, 134, 178),
        (166, 98, 78),
        (122, 152, 118),
    ]

    # Left and right industrial shelving bays (far-to-near painter's algorithm)
    bay_zs = np.arange(12.2, 0.4, -1.6)
    for bz in bay_zs:
        z0 = bz
        z1 = bz + 1.15
        for side in (-1, 1):
            x_face = side * 1.55
            # Draw shelf bay backing panel
            p_bl = _project(x_face, -0.9, z0, state, w, h, f)
            p_br = _project(x_face, -0.9, z1, state, w, h, f)
            p_tl = _project(x_face, 1.35, z0, state, w, h, f)
            p_tr = _project(x_face, 1.35, z1, state, w, h, f)
            if not all(p is not None for p in [p_bl, p_br, p_tl, p_tr]):
                continue

            pts = np.array([[p_tl[0], p_tl[1]], [p_tr[0], p_tr[1]], [p_br[0], p_br[1]], [p_bl[0], p_bl[1]]], dtype=np.int32)
            shade = float(np.clip(1.0 - (bz / 16.0) * 0.45, 0.45, 1.0))
            rack_col = tuple(int(c * shade * 0.55) for c in theme["rack"])
            cv2.fillPoly(img, [pts], rack_col)

            # Vertical uprights
            cv2.line(img, (p_bl[0], p_bl[1]), (p_tl[0], p_tl[1]), tuple(int(c * shade) for c in theme["rack"]), max(1, size // 56))
            cv2.line(img, (p_br[0], p_br[1]), (p_tr[0], p_tr[1]), tuple(int(c * shade) for c in theme["rack"]), max(1, size // 56))

            # Horizontal orange beams + boxes on 3 tiers
            for level_idx, ly in enumerate((-0.82, -0.08, 0.64)):
                bl0 = _project(x_face, ly, z0, state, w, h, f)
                bl1 = _project(x_face, ly, z1, state, w, h, f)
                if bl0 and bl1:
                    cv2.line(img, (bl0[0], bl0[1]), (bl1[0], bl1[1]), tuple(int(c * shade) for c in theme["beam"]), max(1, size // 52))
                # Boxes sitting on beam
                if rng.random() > 0.18:
                    box_col = box_palette[int(rng.integers(0, len(box_palette)))]
                    box_col = tuple(int(c * shade) for c in box_col)
                    x_in = side * 1.38
                    y_top = ly + 0.52
                    q1 = _project(x_in, ly + 0.04, z0 + 0.12, state, w, h, f)
                    q2 = _project(x_in, ly + 0.04, z1 - 0.12, state, w, h, f)
                    q3 = _project(x_in, y_top, z1 - 0.12, state, w, h, f)
                    q4 = _project(x_in, y_top, z0 + 0.12, state, w, h, f)
                    if all(p is not None for p in [q1, q2, q3, q4]):
                        bpts = np.array([[q1[0], q1[1]], [q2[0], q2[1]], [q3[0], q3[1]], [q4[0], q4[1]]], dtype=np.int32)
                        cv2.fillPoly(img, [bpts], box_col)
                        cv2.polylines(img, [bpts], True, (35, 35, 38), 1)

    # Interactive floor target crate (only visible on floor when NOT held!)
    if state.holding_crate == 0:
        cx, cz = state.crate_x, state.crate_z
        half = 0.28
        y0, y1 = -0.89, -0.34
        # Front face
        f1 = _project(cx - half, y0, cz - half, state, w, h, f)
        f2 = _project(cx + half, y0, cz - half, state, w, h, f)
        f3 = _project(cx + half, y1, cz - half, state, w, h, f)
        f4 = _project(cx - half, y1, cz - half, state, w, h, f)
        # Top face
        t3 = _project(cx + half, y1, cz + half, state, w, h, f)
        t4 = _project(cx - half, y1, cz + half, state, w, h, f)
        if all(p is not None for p in [f1, f2, f3, f4, t3, t4]):
            # Subtle contact shadow
            s_pts = np.array([[f1[0] - 2, f1[1] + 2], [f2[0] + 2, f2[1] + 2], [f2[0] + 1, f2[1] - 1], [f1[0] - 1, f1[1] - 1]], dtype=np.int32)
            cv2.fillPoly(img, [s_pts], (30, 32, 36))
            top_pts = np.array([[f4[0], f4[1]], [f3[0], f3[1]], [t3[0], t3[1]], [t4[0], t4[1]]], dtype=np.int32)
            top_col = tuple(min(255, int(c * 1.15)) for c in theme["crate"])
            cv2.fillPoly(img, [top_pts], top_col)
            front_pts = np.array([[f1[0], f1[1]], [f2[0], f2[1]], [f3[0], f3[1]], [f4[0], f4[1]]], dtype=np.int32)
            cv2.fillPoly(img, [front_pts], theme["crate"])
            cv2.polylines(img, [front_pts], True, (245, 245, 245), 1)
            cv2.polylines(img, [top_pts], True, (245, 245, 245), 1)
    else:
        # Robot gripper holding the target crate at bottom center (object permanence!)
        gw = int(w * 0.24)
        gh = int(h * 0.22)
        gx0 = w // 2 - gw // 2
        gy0 = h - gh - max(2, h // 32)
        cv2.rectangle(img, (gx0, gy0), (gx0 + gw, gy0 + gh), theme["crate"], -1)
        cv2.rectangle(img, (gx0, gy0), (gx0 + gw, gy0 + gh), (245, 245, 245), max(1, size // 64))
        # Robotic gripper arms
        arm_w = max(2, size // 28)
        cv2.rectangle(img, (gx0 - arm_w - 1, gy0 + gh // 3), (gx0, h), (160, 168, 178), -1)
        cv2.rectangle(img, (gx0 + gw, gy0 + gh // 3), (gx0 + gw + arm_w + 1, h), (160, 168, 178), -1)

    return img


def downsample_frame(img_rgb: np.ndarray, size: int) -> np.ndarray:
    """Resizes RGB uint8 frame to square (size, size, 3) with area interpolation."""
    if img_rgb.shape[0] == size and img_rgb.shape[1] == size:
        return img_rgb
    return cv2.resize(img_rgb, (size, size), interpolation=cv2.INTER_AREA)
