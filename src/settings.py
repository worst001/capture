from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class CameraSettings:
    index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 30
    backend: str = "dshow"
    warmup_frames: int = 5


@dataclass(frozen=True)
class CaptureSettings:
    output_dir: Path = Path("captures")
    image_format: str = "jpg"
    jpeg_quality: int = 95


@dataclass(frozen=True)
class Settings:
    camera: CameraSettings
    capture: CaptureSettings


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_settings(config_path: str | Path = "config.yaml") -> Settings:
    path = Path(config_path)
    if not path.is_absolute():
        path = _project_root() / path

    raw: dict[str, Any] = {}
    if path.exists():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            raw = loaded

    camera_raw = raw.get("camera", {})
    capture_raw = raw.get("capture", {})

    camera = CameraSettings(
        index=int(camera_raw.get("index", CameraSettings.index)),
        width=int(camera_raw.get("width", CameraSettings.width)),
        height=int(camera_raw.get("height", CameraSettings.height)),
        fps=int(camera_raw.get("fps", CameraSettings.fps)),
        backend=str(camera_raw.get("backend", CameraSettings.backend)).lower(),
        warmup_frames=int(camera_raw.get("warmup_frames", CameraSettings.warmup_frames)),
    )

    output_dir = Path(capture_raw.get("output_dir", CaptureSettings.output_dir))
    if not output_dir.is_absolute():
        output_dir = _project_root() / output_dir

    capture = CaptureSettings(
        output_dir=output_dir,
        image_format=str(capture_raw.get("image_format", CaptureSettings.image_format)).lower().lstrip("."),
        jpeg_quality=int(capture_raw.get("jpeg_quality", CaptureSettings.jpeg_quality)),
    )

    return Settings(camera=camera, capture=capture)
