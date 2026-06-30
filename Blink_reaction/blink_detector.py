import numpy as np
from enum import Enum, auto
from face_tracker import FaceData

LEFT_EYE_INDICES  = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_INDICES = [33,  160, 158, 133, 153, 144]

EAR_CLOSE_THRESHOLD = 0.20
EAR_OPEN_THRESHOLD  = 0.23


def _compute_ear(landmarks, indices: list[int], w: int, h: int) -> float:
    pts = np.array(
        [(landmarks[i].x * w, landmarks[i].y * h) for i in indices],
        dtype=np.float32,
    )
    A = np.linalg.norm(pts[1] - pts[5])
    B = np.linalg.norm(pts[2] - pts[4])
    C = np.linalg.norm(pts[0] - pts[3])
    return (A + B) / (2.0 * C + 1e-6)


class EyeState(Enum):
    OPEN   = auto()
    CLOSED = auto()


class EyeBlinker:
    def __init__(self, indices: list[int]):
        self._indices = indices
        self._state       = EyeState.OPEN
        self._blink_ready = False

    def update(self, face_data: FaceData) -> bool:
        ear = _compute_ear(
            face_data.landmarks, self._indices,
            face_data.image_w, face_data.image_h,
        )
        blinked = False
        if self._state == EyeState.OPEN and ear < EAR_CLOSE_THRESHOLD:
            self._state       = EyeState.CLOSED
            self._blink_ready = True
        elif self._state == EyeState.CLOSED and ear > EAR_OPEN_THRESHOLD:
            self._state = EyeState.OPEN
            if self._blink_ready:
                blinked           = True
                self._blink_ready = False
        return blinked

    def reset(self):
        self._state       = EyeState.OPEN
        self._blink_ready = False


class BlinkDetector:
    def __init__(self):
        self._left  = EyeBlinker(LEFT_EYE_INDICES)
        self._right = EyeBlinker(RIGHT_EYE_INDICES)

    def update(self, face_data: FaceData) -> dict[str, bool]:
        return {
            "left":  self._left.update(face_data),
            "right": self._right.update(face_data),
        }

    def reset(self):
        self._left.reset()
        self._right.reset()
