from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.settings import load_settings  # noqa: E402


def backend_code(name: str) -> int | None:
    normalized = name.lower()
    if normalized in {"", "default", "auto"}:
        return None
    if normalized == "dshow":
        return cv2.CAP_DSHOW
    if normalized == "msmf":
        return cv2.CAP_MSMF
    raise ValueError(f"Unsupported backend: {name}")


def main() -> int:
    settings = load_settings()

    parser = argparse.ArgumentParser(description="Preview a USB camera feed.")
    parser.add_argument("--index", type=int, default=settings.camera.index, help="Camera index, usually 0.")
    parser.add_argument("--width", type=int, default=settings.camera.width, help="Capture width.")
    parser.add_argument("--height", type=int, default=settings.camera.height, help="Capture height.")
    parser.add_argument("--fps", type=int, default=settings.camera.fps, help="Capture FPS.")
    parser.add_argument("--backend", default=settings.camera.backend, help="Backend: dshow, msmf, or auto.")
    args = parser.parse_args()

    backend = backend_code(args.backend)
    cap = cv2.VideoCapture(args.index) if backend is None else cv2.VideoCapture(args.index, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_FPS, args.fps)

    if not cap.isOpened():
        print(f"Cannot open camera index {args.index}")
        return 1

    print("Preview started. Press q or Esc to exit.")
    print("Press s to save a quick test image to captures/preview.jpg.")

    captures_dir = ROOT / "captures"
    captures_dir.mkdir(parents=True, exist_ok=True)

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("Failed to read frame.")
                return 1

            cv2.imshow("Camera Preview", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in {27, ord("q")}:
                break
            if key == ord("s"):
                output = captures_dir / "preview.jpg"
                cv2.imwrite(str(output), frame)
                print(f"Saved {output}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
