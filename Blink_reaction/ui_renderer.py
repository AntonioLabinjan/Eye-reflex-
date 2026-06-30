import cv2
import numpy as np
from task_manager import Task

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX

C_WHITE = (255, 255, 255)
C_BLACK = (0, 0, 0)
C_ACCENT = (80, 220, 160)
C_DANGER = (80, 100, 240)
C_WARN = (60, 180, 240)
C_DIM = (120, 120, 120)
C_OVERLAY = (15, 15, 20)
C_SUCCESS = (80, 220, 160)
C_LIFE = (80, 100, 240)


def _alpha_rect(frame, x1, y1, x2, y2, color, alpha):
    roi = frame[y1:y2, x1:x2]
    overlay = np.full_like(roi, color, dtype=np.uint8)
    cv2.addWeighted(overlay, alpha, roi, 1 - alpha, 0, roi)
    frame[y1:y2, x1:x2] = roi


def _text_centered(frame, text, cy, font, scale, color, thickness=1):
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    x = (frame.shape[1] - tw) // 2
    y = cy + th // 2
    cv2.putText(frame, text, (x, y), font, scale, color, thickness, cv2.LINE_AA)


class UIRenderer:
    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h

    def draw_hud(
        self,
        frame: np.ndarray,
        score: int,
        lives: int,
        task: Task,
        elapsed: float,
        feedback: str | None,
        face_detected: bool,
    ):
        _alpha_rect(frame, 0, 0, self.w, 80, C_OVERLAY, 0.75)

        cv2.putText(
            frame, f"SCORE  {score:04d}", (30, 52),
            FONT_BOLD, 1.0, C_ACCENT, 2, cv2.LINE_AA,
        )

        life_str = "  ".join(["●"] * lives + ["○"] * (3 - lives))
        (lw, _), _ = cv2.getTextSize(life_str, FONT_BOLD, 0.9, 2)
        cv2.putText(
            frame, life_str, (self.w - lw - 30, 52),
            FONT_BOLD, 0.9, C_LIFE, 2, cv2.LINE_AA,
        )

        progress = max(0.0, 1.0 - elapsed / task.allowed_time)
        self._draw_progress_bar(frame, progress)

        if not face_detected:
            _text_centered(frame, "NO FACE DETECTED", self.h // 2 - 60, FONT_BOLD, 1.0, C_WARN, 2)

        label = task.label
        scale = 1.8 if len(label) <= 16 else 1.4
        _alpha_rect(
            frame,
            self.w // 2 - 320, self.h // 2 - 10,
            self.w // 2 + 320, self.h // 2 + 80,
            C_OVERLAY, 0.5,
        )
        _text_centered(frame, label, self.h // 2 + 30, FONT_BOLD, scale, C_WHITE, 2)

        if feedback:
            _text_centered(frame, feedback, self.h // 2 + 120, FONT_BOLD, 1.4, C_SUCCESS, 2)

    def _draw_progress_bar(self, frame: np.ndarray, progress: float):
        bx, by = 30, 95
        bw, bh = self.w - 60, 14
        r = 7

        _alpha_rect(frame, bx, by, bx + bw, by + bh, (40, 40, 50), 0.9)

        fill_w = int(bw * progress)
        if fill_w > 0:
            if progress > 0.5:
                color = C_ACCENT
            elif progress > 0.25:
                color = C_WARN
            else:
                color = C_DANGER
            _alpha_rect(frame, bx, by, bx + fill_w, by + bh, color, 0.95)

        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (60, 60, 70), 1, cv2.LINE_AA)

    def draw_gameover(self, frame: np.ndarray, score: int):
        overlay = np.zeros_like(frame)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        cy = self.h // 2 - 80
        _text_centered(frame, "GAME OVER", cy, FONT_BOLD, 2.4, C_DANGER, 3)
        _text_centered(frame, f"FINAL SCORE  {score:04d}", cy + 90, FONT_BOLD, 1.4, C_WHITE, 2)
        _text_centered(frame, "R  —  RESTART", cy + 160, FONT, 0.9, C_DIM, 1)
        _text_centered(frame, "ESC  —  QUIT", cy + 195, FONT, 0.9, C_DIM, 1)

    def draw_countdown(self, frame: np.ndarray, count: int):
        _alpha_rect(frame, 0, 0, self.w, self.h, C_OVERLAY, 0.55)
        label = str(count) if count > 0 else "GO!"
        color = C_WHITE if count > 0 else C_ACCENT
        _text_centered(frame, label, self.h // 2, FONT_BOLD, 4.0, color, 5)
