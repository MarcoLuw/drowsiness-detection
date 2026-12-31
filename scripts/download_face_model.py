"""Download MediaPipe's Face Landmarker model, used by the photo quality checks.

Run: uv run python -m scripts.download_face_model
"""

import hashlib
import sys

import httpx

from config.config import ROOT

URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)
SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"
TARGET = ROOT / "models" / "face_landmarker.task"
TIMEOUT_SECONDS = 60


def main() -> None:
    if TARGET.exists() and hashlib.sha256(TARGET.read_bytes()).hexdigest() == SHA256:
        print(f"Already there: {TARGET}")
        return
    content = (
        httpx.get(URL, timeout=TIMEOUT_SECONDS, follow_redirects=True).raise_for_status().content
    )
    if hashlib.sha256(content).hexdigest() != SHA256:
        sys.exit("The downloaded file is not the expected version. Nothing was saved.")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(content)
    print(f"Saved: {TARGET}")


if __name__ == "__main__":
    main()
