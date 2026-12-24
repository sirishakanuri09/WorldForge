"""Shared configuration for WorldForge Action-Conditioned DiT."""

from dataclasses import dataclass, asdict
from typing import Dict, List

# Discrete action vocabulary shared across dataset, DiT model, server, and UI
ACTIONS: List[str] = [
    "IDLE",
    "MOVE_FORWARD",
    "MOVE_BACKWARD",
    "TURN_LEFT",
    "TURN_RIGHT",
    "PICK_OBJECT",
    "PLACE_OBJECT",
]

ACTION_TO_ID: Dict[str, int] = {name: idx for idx, name in enumerate(ACTIONS)}
ID_TO_ACTION: Dict[int, str] = {idx: name for idx, name in enumerate(ACTIONS)}
NUM_ACTIONS: int = len(ACTIONS)


@dataclass
class WorldForgeConfig:
    # Spatial resolution
    model_size: int = 32            # DiT operates on 32x32x3 frames (fast CPU training + clean patches)
    render_size: int = 128          # High-res preview frames for dataset inspection & WebRTC display
    channels: int = 3
    patch_size: int = 4             # 32 / 4 = 8x8 -> 64 spatial tokens

    # Action-Conditioned DiT architecture
    d_model: int = 64               # Transformer hidden dimension
    num_heads: int = 4              # Attention heads (d_head = 16)
    num_layers: int = 2             # DiT blocks with AdaLN-Zero conditioning
    mlp_ratio: int = 2              # FFN hidden dim = d_model * mlp_ratio
    num_actions: int = NUM_ACTIONS

    # Diffusion schedule
    num_timesteps: int = 100        # Training noise schedule steps (cosine)
    ddim_steps: int = 10            # Fast inference steps for interactive rollout
    schedule: str = "cosine"
    prediction_type: str = "residual_x0"  # Predict clean frame delta Δx = x_{t+1} - x_t from noisy Δx

    # Training defaults (NumPy CPU trainer)
    seed: int = 42
    batch_size: int = 32
    epochs: int = 35
    learning_rate: float = 2.5e-3
    weight_decay: float = 1e-4

    # Dataset defaults
    num_episodes: int = 48
    steps_per_episode: int = 24
    val_split: float = 0.2

    def to_dict(self) -> Dict:
        return asdict(self)
