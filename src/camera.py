from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2

from .settings import CameraSettings, CaptureSettings


@dataclass(frozen=True)
class CaptureResult:
    ok: bool
    path: str
    width: int
    height: int
    timestamp: str
    metadata_path: str


class CameraError(RuntimeError):
    pass


class CameraService:
    def __init__(self, camera: CameraSettings, capture: CaptureSettings) -> None:
        self.camera = camera
        self.capture = capture
        self._lock = threading.Lock()

    def capture_image(self, label: str | None = None) -> CaptureResult:
        with self._lock:
            frame = self._read_frame()
            self.capture.output_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().astimezone()
            stem = self._build_filename(timestamp, label)
            image_path = self.capture.output_dir / f"{stem}.{self.capture.image_format}"
            metadata_path = self.capture.output_dir / f"{stem}.json"

            self._write_image(image_path, frame)
            height, width = frame.shape[:2]

            result = CaptureResult(
                ok=True,
                path=str(image_path),
                width=width,
                height=height,
                timestamp=timestamp.isoformat(timespec="seconds"),
                metadata_path=str(metadata_path),
            )

            metadata = {
                **asdict(result),
                "camera": asdict(self.camera),
                "capture": {
                    "output_dir": str(self.capture.output_dir),
                    "image_format": self.capture.image_format,
                    "jpeg_quality": self.capture.jpeg_quality,
                },
            }
            metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            return result

    def health(self) -> dict[str, Any]:
        opened = self._open_capture()
        try:
            return {
                "ok": opened.isOpened(),
                "camera_index": self.camera.index,
                "width": self.camera.width,
                "height": self.camera.height,
                "fps": self.camera.fps,
                "backend": self.camera.backend,
            }
        finally:
            opened.release()

    def _read_frame(self) -> Any:
        cap = self._open_capture()
        try:
            if not cap.isOpened():
                raise CameraError(f"Cannot open camera index {self.camera.index}")

            frame = None
            for _ in range(max(1, self.camera.warmup_frames)):
                ok, frame = cap.read()
                if not ok or frame is None:
                    raise CameraError("Camera opened, but no frame was returned")

            return frame
        finally:
            cap.release()

    def _open_capture(self) -> cv2.VideoCapture:
        backend = self._backend_code()
        if backend is None:
            cap = cv2.VideoCapture(self.camera.index)
        else:
            cap = cv2.VideoCapture(self.camera.index, backend)

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera.height)
        cap.set(cv2.CAP_PROP_FPS, self.camera.fps)
        return cap

    def _backend_code(self) -> int | None:
        if self.camera.backend in {"", "default", "auto"}:
            return None
        if self.camera.backend == "dshow":
            return cv2.CAP_DSHOW
        if self.camera.backend == "msmf":
            return cv2.CAP_MSMF
        raise CameraError(f"Unsupported camera backend: {self.camera.backend}")

    def _write_image(self, image_path: Path, frame: Any) -> None:
        params: list[int] = []
        if self.capture.image_format in {"jpg", "jpeg"}:
            quality = min(100, max(1, self.capture.jpeg_quality))
            params = [cv2.IMWRITE_JPEG_QUALITY, quality]

        ok = cv2.imwrite(str(image_path), frame, params)
        if not ok:
            raise CameraError(f"Failed to write image: {image_path}")

    @staticmethod
    def _build_filename(timestamp: datetime, label: str | None) -> str:
        base = timestamp.strftime("%Y%m%d_%H%M%S_%f")
        if not label:
            return base

        safe_label = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in label).strip("_")
        return f"{base}_{safe_label}" if safe_label else base
