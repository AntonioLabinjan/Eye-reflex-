import math
import cv2
import numpy as np
from obstacle import Obstacle, ObstacleKind

FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX

C_WHITE = (255, 255, 255)
C_ACCENT = (80, 220, 160)
C_DANGER = (80, 100, 240)
C_WARN = (60, 180, 240)
C_DIM = (130, 130, 130)
C_OVERLAY = (15, 15, 20)
C_ORB = (240, 180, 80)
C_SHARD = (90, 90, 240)
C_NEARMISS = (60, 220, 255)
C_LIFE = (80, 100, 240)


def _alpha_rect(frame, x1, y1, x2, y2, color, alpha):
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)
    if x2 <= x1 or y2 <= y1:
        return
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

    def draw_head_marker(self, frame: np.ndarray, cx: float, cy: float, radius: float, flash: float):
        color = C_DANGER if flash > 0 else C_ACCENT
        thickness = 3 if flash > 0 else 2
        cv2.circle(frame, (int(cx), int(cy)), int(radius), color, thickness, cv2.LINE_AA)
        cv2.circle(frame, (int(cx), int(cy)), 4, color, -1, cv2.LINE_AA)

    def draw_obstacles(self, frame: np.ndarray, obstacles: list[Obstacle]):
        for ob in obstacles:
            color = C_ORB if ob.kind == ObstacleKind.ORB else C_SHARD
            center = (int(ob.x), int(ob.y))
            r = int(ob.radius)

            if ob.kind == ObstacleKind.ORB:
                cv2.circle(frame, center, r, color, -1, cv2.LINE_AA)
                cv2.circle(frame, center, r, (255, 255, 255), 1, cv2.LINE_AA)
            else:
                angle = math.atan2(ob.vy, ob.vx)
                pts = []
                for off_angle, off_r in [(0, r * 1.4), (2.5, r * 0.8), (-2.5, r * 0.8)]:
                    a = angle + off_angle
                    pts.append((
                        int(ob.x + math.cos(a) * off_r),
                        int(ob.y + math.sin(a) * off_r),
                    ))
                pts_arr = np.array(pts, dtype=np.int32)
                cv2.fillConvexPoly(frame, pts_arr, color, cv2.LINE_AA)
                cv2.polylines(frame, [pts_arr], True, (255, 255, 255), 1, cv2.LINE_AA)

    def draw_near_miss_pop(self, frame: np.ndarray, x: float, y: float, t: float):
        alpha = max(0.0, 1.0 - t / 0.4)
        if alpha <= 0:
            return
        offset_y = int(-30 * (t / 0.4))
        text = "+5"
        scale = 0.7
        (tw, th), _ = cv2.getTextSize(text, FONT_BOLD, scale, 2)
        pos = (int(x - tw / 2), int(y + offset_y))
        overlay_color = tuple(int(c * alpha + 0 * (1 - alpha)) for c in C_NEARMISS)
        cv2.putText(frame, text, pos, FONT_BOLD, scale, overlay_color, 2, cv2.LINE_AA)

    def draw_hud(self, frame: np.ndarray, score: int, lives: int, survival_time: float, face_detected: bool):
        _alpha_rect(frame, 0, 0, self.w, 80, C_OVERLAY, 0.7)

        cv2.putText(frame, f"SCORE  {score:05d}", (30, 52), FONT_BOLD, 1.0, C_ACCENT, 2, cv2.LINE_AA)

        mins, secs = divmod(int(survival_time), 60)
        time_str = f"{mins:02d}:{secs:02d}"
        _text_centered(frame, time_str, 40, FONT_BOLD, 0.9, C_WHITE, 2)

        life_str = "  ".join(["●"] * lives + ["○"] * (3 - lives))
        (lw, _), _ = cv2.getTextSize(life_str, FONT_BOLD, 0.9, 2)
        cv2.putText(frame, life_str, (self.w - lw - 30, 52), FONT_BOLD, 0.9, C_LIFE, 2, cv2.LINE_AA)

        if not face_detected:
            _alpha_rect(frame, 0, self.h // 2 - 50, self.w, self.h // 2 + 10, C_OVERLAY, 0.6)
            _text_centered(frame, "NO FACE DETECTED — MOVE INTO VIEW", self.h // 2 - 20, FONT_BOLD, 1.0, C_WARN, 2)

    def draw_hit_flash(self, frame: np.ndarray, alpha: float):
        if alpha <= 0:
            return
        overlay = np.full_like(frame, C_DANGER, dtype=np.uint8)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    def draw_countdown(self, frame: np.ndarray, count: int):
        _alpha_rect(frame, 0, 0, self.w, self.h, C_OVERLAY, 0.55)
        label = str(count) if count > 0 else "DODGE!"
        color = C_WHITE if count > 0 else C_ACCENT
        scale = 4.0 if count > 0 else 2.2
        _text_centered(frame, label, self.h // 2, FONT_BOLD, scale, color, 5)
        _text_centered(frame, "Move your head to dodge incoming obstacles", self.h // 2 + 90, FONT, 0.8, C_DIM, 1)

    def draw_gameover(self, frame: np.ndarray, score: int, survival_time: float, best: int):
        overlay = np.zeros_like(frame)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        cy = self.h // 2 - 100
        _text_centered(frame, "GAME OVER", cy, FONT_BOLD, 2.4, C_DANGER, 3)
        _text_centered(frame, f"SCORE  {score:05d}", cy + 90, FONT_BOLD, 1.4, C_WHITE, 2)
        mins, secs = divmod(int(survival_time), 60)
        _text_centered(frame, f"SURVIVED  {mins:02d}:{secs:02d}", cy + 135, FONT, 0.8, C_DIM, 1)
        if score >= best:
            _text_centered(frame, "NEW BEST!", cy + 175, FONT_BOLD, 0.9, C_ACCENT, 2)
        else:
            _text_centered(frame, f"BEST  {best:05d}", cy + 175, FONT, 0.8, C_DIM, 1)
        _text_centered(frame, "R  —  RESTART", cy + 230, FONT, 0.9, C_DIM, 1)
        _text_centered(frame, "ESC  —  QUIT", cy + 263, FONT, 0.9, C_DIM, 1)
