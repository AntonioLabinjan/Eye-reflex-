import time
import cv2
from camera import Camera
from face_tracker import FaceTracker
from obstacle import Obstacle, ObstacleSpawner
from collision import CollisionSystem, CollisionResult
from ui_renderer import UIRenderer

INITIAL_LIVES = 3
COUNTDOWN_SECONDS = 3
HIT_FLASH_DURATION = 0.25
NEAR_MISS_SCORE = 5
HIT_INVULNERABILITY = 0.6
WINDOW_NAME = "Head Dodge"


class GameState:
    COUNTDOWN = "countdown"
    PLAYING = "playing"
    GAMEOVER = "gameover"


class NearMissPopup:
    __slots__ = ("x", "y", "age")

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.age = 0.0


class Game:
    def __init__(self):
        self._camera = Camera()
        self._tracker = FaceTracker()

        frame = self._camera.read()
        h, w = (frame.shape[:2] if frame is not None else (720, 1280))
        self._w, self._h = w, h
        self._ui = UIRenderer(w, h)
        self._spawner = ObstacleSpawner(w, h)

        self._best_score = 0
        self._reset()

    def _reset(self):
        self._score = 0
        self._lives = INITIAL_LIVES
        self._state = GameState.COUNTDOWN
        self._countdown_start = time.monotonic()
        self._survival_start = None
        self._survival_time = 0.0

        self._obstacles: list[Obstacle] = []
        self._popups: list[NearMissPopup] = []
        self._spawner.reset()

        self._head_cx = self._w / 2
        self._head_cy = self._h / 2
        self._head_radius = 80.0

        self._hit_flash_timer = 0.0
        self._invuln_timer = 0.0

    def run(self):
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW_NAME, self._w, self._h)

        last_time = time.monotonic()

        while True:
            frame = self._camera.read()
            if frame is None:
                continue

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == ord("r") and self._state == GameState.GAMEOVER:
                self._reset()
                last_time = time.monotonic()
                continue

            now = time.monotonic()
            dt = min(now - last_time, 0.05)
            last_time = now

            if self._state == GameState.COUNTDOWN:
                self._run_countdown(frame, now)
            elif self._state == GameState.PLAYING:
                self._run_playing(frame, dt, now)
            elif self._state == GameState.GAMEOVER:
                self._ui.draw_gameover(frame, self._score, self._survival_time, self._best_score)

            cv2.imshow(WINDOW_NAME, frame)

        self._shutdown()

    def _run_countdown(self, frame, now: float):
        elapsed = now - self._countdown_start
        remaining = COUNTDOWN_SECONDS - int(elapsed)
        if remaining <= 0:
            self._state = GameState.PLAYING
            self._survival_start = time.monotonic()
            return
        self._ui.draw_countdown(frame, remaining)

    def _run_playing(self, frame, dt: float, now: float):
        head_pose = self._tracker.process(frame)
        face_detected = head_pose is not None

        if head_pose:
            self._head_cx = head_pose.cx
            self._head_cy = head_pose.cy
            self._head_radius = head_pose.radius

        self._survival_time = time.monotonic() - self._survival_start

        spawned = self._spawner.update(dt, self._head_cx, self._head_cy)
        self._obstacles.extend(spawned)

        self._invuln_timer = max(0.0, self._invuln_timer - dt)
        self._hit_flash_timer = max(0.0, self._hit_flash_timer - dt)

        alive_obstacles = []
        for ob in self._obstacles:
            ob.step(dt)

            out_of_bounds = (
                ob.x < -150 or ob.x > self._w + 150 or
                ob.y < -150 or ob.y > self._h + 150
            )
            if out_of_bounds:
                continue

            result = CollisionSystem.check(ob, self._head_cx, self._head_cy, self._head_radius)

            if result == CollisionResult.HIT and self._invuln_timer <= 0:
                self._on_hit()
                continue
            elif result == CollisionResult.NEAR_MISS:
                ob.scored = True
                self._on_near_miss(ob)

            alive_obstacles.append(ob)

        self._obstacles = alive_obstacles

        if self._lives <= 0:
            self._best_score = max(self._best_score, self._score)
            self._state = GameState.GAMEOVER
            return

        for p in self._popups:
            p.age += dt
        self._popups = [p for p in self._popups if p.age < 0.4]

        self._ui.draw_obstacles(frame, self._obstacles)
        self._ui.draw_head_marker(frame, self._head_cx, self._head_cy, self._head_radius, self._invuln_timer)
        for p in self._popups:
            self._ui.draw_near_miss_pop(frame, p.x, p.y, p.age)

        if self._hit_flash_timer > 0:
            self._ui.draw_hit_flash(frame, self._hit_flash_timer / HIT_FLASH_DURATION * 0.4)

        self._ui.draw_hud(frame, self._score, self._lives, self._survival_time, face_detected)

    def _on_hit(self):
        self._lives -= 1
        self._hit_flash_timer = HIT_FLASH_DURATION
        self._invuln_timer = HIT_INVULNERABILITY

    def _on_near_miss(self, ob: Obstacle):
        self._score += NEAR_MISS_SCORE
        self._popups.append(NearMissPopup(ob.x, ob.y))

    def _shutdown(self):
        self._camera.release()
        self._tracker.close()
        cv2.destroyAllWindows()
