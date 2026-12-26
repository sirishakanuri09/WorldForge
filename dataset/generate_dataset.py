"""Generates the WorldForge Warehouse Navigation Dataset.

Outputs:
- dataset/warehouse_dataset.npz: Packed train/val transitions (prev_frame, action, next_frame, state)
- dataset/episodes_manifest.csv: Episode-level metadata & action summaries
- dataset/sample_episodes/episode_00*_strip.png: Visual contact sheets of trajectories
- dataset/sample_episodes/starting_aisles/aisle_*.png: Ready-to-upload starting images for the Web UI
"""

import csv
import json
import os
import sys
from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import ACTIONS, ACTION_TO_ID, WorldForgeConfig
from worldforge.warehouse_renderer import (
    THEMES,
    WarehouseEnvState,
    downsample_frame,
    render_warehouse_frame,
    step_warehouse_state,
)


def choose_realistic_action(state: WarehouseEnvState, step: int, rng: np.random.Generator) -> str:
    """Samples balanced, physically realistic robotics navigation & pick/place sequences."""
    dist_to_crate = float(np.hypot(state.crate_x - state.x, state.crate_z - state.z))

    # Encourage clear PICK_OBJECT and PLACE_OBJECT demonstrations during each episode
    if state.holding_crate == 0 and dist_to_crate < 3.4 and rng.random() < 0.32:
        return "PICK_OBJECT"
    if state.holding_crate == 1 and rng.random() < 0.25:
        return "PLACE_OBJECT"

    probs = np.array([
        0.08,  # IDLE
        0.34,  # MOVE_FORWARD
        0.14,  # MOVE_BACKWARD
        0.18,  # TURN_LEFT
        0.18,  # TURN_RIGHT
        0.04,  # PICK_OBJECT
        0.04,  # PLACE_OBJECT
    ], dtype=np.float64)

    # Keep robot from staying pinned at aisle ends
    if state.z > 8.2:
        probs[1] = 0.05
        probs[2] = 0.45
    elif state.z < 1.0:
        probs[1] = 0.48
        probs[2] = 0.04

    probs /= probs.sum()
    return str(rng.choice(ACTIONS, p=probs))


def make_episode_strip(frames_hi: list[np.ndarray], actions_ep: list[str], out_path: Path, max_cols: int = 8):
    """Saves an annotated horizontal strip showing keyframes and their actions."""
    n = min(max_cols, len(frames_hi) - 1)
    h, w, _ = frames_hi[0].shape
    pad = 4
    label_h = 22
    canvas = np.full((h + label_h + pad * 2, n * (w + pad) + pad, 3), 24, dtype=np.uint8)

    for i in range(n):
        x0 = pad + i * (w + pad)
        y0 = pad
        frame_rgb = frames_hi[i + 1]
        canvas[y0:y0 + h, x0:x0 + w] = frame_rgb
        short_act = actions_ep[i].replace("MOVE_", "").replace("_OBJECT", "")
        cv2.putText(
            canvas,
            f"t={i+1}:{short_act}",
            (x0 + 3, y0 + h + 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.34,
            (235, 240, 245),
            1,
            cv2.LINE_AA,
        )
    # cv2 expects BGR
    cv2.imwrite(str(out_path), cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))


def generate_dataset(cfg: WorldForgeConfig | None = None):
    if cfg is None:
        cfg = WorldForgeConfig()

    rng = np.random.default_rng(cfg.seed)
    dataset_dir = PROJECT_ROOT / "dataset"
    samples_dir = dataset_dir / "sample_episodes"
    starts_dir = samples_dir / "starting_aisles"
    starts_dir.mkdir(parents=True, exist_ok=True)

    prev_frames = []
    next_frames = []
    actions_list = []
    states_list = []
    next_states_list = []
    episode_ids = []
    manifest_rows = []
    action_counts = {a: 0 for a in ACTIONS}

    print(f"Generating {cfg.num_episodes} warehouse episodes ({cfg.steps_per_episode} steps/ep)...")
    for ep in range(cfg.num_episodes):
        theme_id = ep % len(THEMES)
        state = WarehouseEnvState(
            x=float(rng.uniform(-0.35, 0.35)),
            z=float(rng.uniform(0.3, 2.2)),
            yaw=float(rng.uniform(-0.15, 0.15)),
            crate_x=float(rng.uniform(-0.45, 0.45)),
            crate_z=float(rng.uniform(2.8, 5.8)),
            holding_crate=0,
            theme_id=theme_id,
            step=0,
        )
        ep_seed = int(1000 + ep * 17)
        frames_hi = [render_warehouse_frame(state, size=cfg.render_size, rng_seed=ep_seed)]
        ep_actions = []

        # Save one clean starting aisle image per theme for Web UI upload
        if ep < len(THEMES):
            start_img = frames_hi[0]
            theme_name = THEMES[theme_id]["name"]
            cv2.imwrite(
                str(starts_dir / f"aisle_{ep}_{theme_name}.png"),
                cv2.cvtColor(start_img, cv2.COLOR_RGB2BGR),
            )

        for step in range(cfg.steps_per_episode):
            act_name = choose_realistic_action(state, step, rng)
            act_id = ACTION_TO_ID[act_name]
            next_state = step_warehouse_state(state, act_name)

            f_prev = downsample_frame(frames_hi[-1], cfg.model_size)
            f_next_hi = render_warehouse_frame(next_state, size=cfg.render_size, rng_seed=ep_seed)
            f_next = downsample_frame(f_next_hi, cfg.model_size)

            prev_frames.append(f_prev)
            next_frames.append(f_next)
            actions_list.append(act_id)
            states_list.append(state.to_vector())
            next_states_list.append(next_state.to_vector())
            episode_ids.append(ep)

            frames_hi.append(f_next_hi)
            ep_actions.append(act_name)
            action_counts[act_name] += 1
            state = next_state

        if ep < 4:
            make_episode_strip(frames_hi, ep_actions, samples_dir / f"episode_{ep:03d}_strip.png")

        manifest_rows.append({
            "episode_id": ep,
            "theme": THEMES[theme_id]["name"],
            "num_steps": cfg.steps_per_episode,
            "picks": ep_actions.count("PICK_OBJECT"),
            "places": ep_actions.count("PLACE_OBJECT"),
            "forwards": ep_actions.count("MOVE_FORWARD"),
            "turns": ep_actions.count("TURN_LEFT") + ep_actions.count("TURN_RIGHT"),
            "final_holding_crate": state.holding_crate,
            "actions_preview": " -> ".join(ep_actions[:6]),
        })

    prev_arr = np.stack(prev_frames, axis=0).astype(np.uint8)
    next_arr = np.stack(next_frames, axis=0).astype(np.uint8)
    act_arr = np.array(actions_list, dtype=np.int64)
    state_arr = np.stack(states_list, axis=0).astype(np.float32)
    next_state_arr = np.stack(next_states_list, axis=0).astype(np.float32)
    ep_arr = np.array(episode_ids, dtype=np.int64)

    # Episode-level train/val split (prevents temporal leakage between train & val!)
    num_val_eps = max(4, int(round(cfg.num_episodes * cfg.val_split)))
    val_eps = set(range(cfg.num_episodes - num_val_eps, cfg.num_episodes))
    is_val = np.array([e in val_eps for e in ep_arr], dtype=bool)
    is_train = ~is_val

    out_npz = dataset_dir / "warehouse_dataset.npz"
    np.savez_compressed(
        out_npz,
        prev_frames_train=prev_arr[is_train],
        next_frames_train=next_arr[is_train],
        actions_train=act_arr[is_train],
        states_train=state_arr[is_train],
        next_states_train=next_state_arr[is_train],
        episode_ids_train=ep_arr[is_train],
        prev_frames_val=prev_arr[is_val],
        next_frames_val=next_arr[is_val],
        actions_val=act_arr[is_val],
        states_val=state_arr[is_val],
        next_states_val=next_state_arr[is_val],
        episode_ids_val=ep_arr[is_val],
        action_names=np.array(ACTIONS),
    )

    manifest_csv = dataset_dir / "episodes_manifest.csv"
    with open(manifest_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
        writer.writeheader()
        writer.writerows(manifest_rows)

    stats = {
        "total_transitions": int(len(act_arr)),
        "train_transitions": int(is_train.sum()),
        "val_transitions": int(is_val.sum()),
        "num_episodes": cfg.num_episodes,
        "train_episodes": cfg.num_episodes - num_val_eps,
        "val_episodes": num_val_eps,
        "model_resolution": [cfg.model_size, cfg.model_size, cfg.channels],
        "preview_resolution": [cfg.render_size, cfg.render_size, cfg.channels],
        "action_distribution": action_counts,
        "npz_size_mb": round(out_npz.stat().st_size / (1024 * 1024), 3),
    }
    with open(dataset_dir / "dataset_stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"Saved dataset to {out_npz} ({stats['npz_size_mb']} MB)")
    print(f"Train transitions: {stats['train_transitions']} | Val transitions: {stats['val_transitions']}")
    print(f"Action distribution: {action_counts}")
    return stats


if __name__ == "__main__":
    generate_dataset()
