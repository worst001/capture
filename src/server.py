from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .camera import CameraError, CameraService
from .settings import load_settings


class CaptureRequest(BaseModel):
    label: str | None = Field(default=None, description="Optional label appended to the saved filename.")


settings = load_settings()
camera_service = CameraService(settings.camera, settings.capture)

app = FastAPI(
    title="Camera Capture Service",
    description="HTTP service for capturing USB camera images on demand.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    return camera_service.health()


@app.get("/config")
def config() -> dict:
    return {
        "camera": asdict(settings.camera),
        "capture": {
            **asdict(settings.capture),
            "output_dir": str(settings.capture.output_dir),
        },
    }


@app.post("/capture")
def capture(request: CaptureRequest | None = None) -> dict:
    try:
        result = camera_service.capture_image(label=request.label if request else None)
    except CameraError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(result)
