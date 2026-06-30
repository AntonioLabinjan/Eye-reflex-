import time
import cv2
from camera import Camera
from face_tracker import FaceTracker
from blink_detector import BlinkDetector
from task_manager import TaskManager
from ui_renderer import UIRenderer

INITIAL_LIVES = 3
FEEDBACK_DURATION = 0.2
COUNTDOWN_SECONDS = 3
WINDOW_NAME = "Blink Trainer"


class GameState:
    COUNTDOWN = "countdown"
    PLAYING = "playing"
    GAMEOVER = "gameover"


class Game:
    def __init__(self):
        self._camera = Camera()
        self._tracker = FaceTracker()
        self._blink_detector = BlinkDetector()
        self._task_manager = TaskManager()

        frame = self._camera.read()
        h, w = (frame.shape[:2] if frame is not None else (720, 1280))
        self._ui = UIRenderer(w, h)

        self._reset()

    def _reset(self):
        self._score = 0
        self._lives = INITIAL_LIVES
        self._state = GameState.COUNTDOWN
        self._countdown_start = time.monotonic()
        self._task = self._task_manager.generate(self._score)
        self._task_start = None
        self._feedback: str | None = None
        self._feedback_time: float | None = None
        self._blink_detector.reset()

    def run(self):
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW_NAME, self._ui.w, self._ui.h)

        while True:
            frame = self._camera.read()
            if frame is None:
                continue

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == ord("r") and self._state == GameState.GAMEOVER:
                self._reset()
                continue

            now = time.monotonic()

            if self._state == GameState.COUNTDOWN:
                self._run_countdown(frame, now)
            elif self._state == GameState.PLAYING:
                self._run_playing(frame, now)
            elif self._state == GameState.GAMEOVER:
                self._ui.draw_gameover(frame, self._score)

            cv2.imshow(WINDOW_NAME, frame)

        self._shutdown()

    def _run_countdown(self, frame, now: float):
        elapsed = now - self._countdown_start
        remaining = COUNTDOWN_SECONDS - int(elapsed)
        if remaining <= 0:
            self._state = GameState.PLAYING
            self._task_start = time.monotonic()
            return
        self._ui.draw_countdown(frame, remaining)

    def _run_playing(self, frame, now: float):
        face_data = self._tracker.process(frame)
        blinks = {"left": False, "right": False}
        face_detected = face_data is not None

        if face_data:
            blinks = self._blink_detector.update(face_data)

        if self._feedback_time and now - self._feedback_time > FEEDBACK_DURATION:
            self._feedback = None
            self._feedback_time = None

        elapsed = now - self._task_start
        time_up = elapsed >= self._task.allowed_time

        if blinks.get(self._task.eye):
            self._score += 1
            self._feedback = "GREAT!"
            self._feedback_time = now
            self._next_task()
        elif time_up:
            self._lives -= 1
            self._feedback = "TOO SLOW"
            self._feedback_time = now
            if self._lives <= 0:
                self._state = GameState.GAMEOVER
                return
            self._next_task()

        self._ui.draw_hud(
            frame,
            score=self._score,
            lives=self._lives,
            task=self._task,
            elapsed=elapsed,
            feedback=self._feedback,
            face_detected=face_detected,
        )

    def _next_task(self):
        self._task = self._task_manager.generate(self._score)
        self._task_start = time.monotonic()
        self._blink_detector.reset()

    def _shutdown(self):
        self._camera.release()
        self._tracker.close()
        cv2.destroyAllWindows()
