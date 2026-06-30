import os
import urllib.request
from dataclasses import dataclass
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)
MODEL_PATH = os.path.join(os.path.expanduser("~"), ".cache", "mediapipe", "face_landmarker.task")

NOSE_TIP = 1
LEFT_CHEEK = 234
RIGHT_CHEEK = 454
FOREHEAD = 10
CHIN = 152


def _ensure_model() -> str:
    if not os.path.exists(MODEL_PATH):
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        print(f"Downloading face landmark model to {MODEL_PATH} ...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("Download complete.")
    return MODEL_PATH


@dataclass
class HeadPose:
    cx: float
    cy: float
    radius: float


class FaceTracker:
    def __init__(self):
        model_path = _ensure_model()
        opts = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(opts)

    def process(self, frame: np.ndarray) -> Optional[HeadPose]:
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(mp_image)

        if not result.face_landmarks:
            return None

        lms = result.face_landmarks[0]
        nose = lms[NOSE_TIP]
        cx, cy = nose.x * w, nose.y * h

        lc = lms[LEFT_CHEEK]
        rc = lms[RIGHT_CHEEK]
        face_width = abs((rc.x - lc.x) * w)
        radius = max(30.0, face_width * 0.9)

        return HeadPose(cx=cx, cy=cy, radius=radius)

    def close(self):
        self._landmarker.close()
