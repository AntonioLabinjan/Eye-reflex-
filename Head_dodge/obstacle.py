import math
import random
from dataclasses import dataclass, field
from enum import Enum, auto

BASE_SPAWN_INTERVAL = 1.4
MIN_SPAWN_INTERVAL = 0.45
SPAWN_RAMP_DURATION = 60.0

BASE_SPEED = 220.0
MAX_SPEED = 520.0
SPEED_RAMP_DURATION = 75.0

NEAR_MISS_BAND = 1.6
HIT_BAND = 1.0


class ObstacleKind(Enum):
    ORB = auto()
    SHARD = auto()


@dataclass
class Obstacle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    kind: ObstacleKind
    scored: bool = False
    age: float = 0.0

    def step(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.age += dt

    def distance_to(self, cx: float, cy: float) -> float:
        return math.hypot(self.x - cx, self.y - cy)


class ObstacleSpawner:
    def __init__(self, width: int, height: int):
        self._w = width
        self._h = height
        self._elapsed = 0.0
        self._spawn_timer = 0.0

    def difficulty_progress(self, key: str) -> float:
        duration = SPAWN_RAMP_DURATION if key == "spawn" else SPEED_RAMP_DURATION
        return min(1.0, self._elapsed / duration)

    def current_spawn_interval(self) -> float:
        t = self.difficulty_progress("spawn")
        return BASE_SPAWN_INTERVAL + (MIN_SPAWN_INTERVAL - BASE_SPAWN_INTERVAL) * t

    def current_speed_range(self) -> tuple[float, float]:
        t = self.difficulty_progress("speed")
        speed = BASE_SPEED + (MAX_SPEED - BASE_SPEED) * t
        return speed * 0.85, speed * 1.15

    def update(self, dt: float, target_x: float, target_y: float) -> list[Obstacle]:
        self._elapsed += dt
        self._spawn_timer += dt
        spawned = []

        interval = self.current_spawn_interval()
        if self._spawn_timer >= interval:
            self._spawn_timer = 0.0
            spawned.append(self._spawn_one(target_x, target_y))

        return spawned

    def _spawn_one(self, target_x: float, target_y: float) -> Obstacle:
        edge = random.choice(["top", "bottom", "left", "right"])
        margin = 60

        if edge == "top":
            x, y = random.uniform(0, self._w), -margin
        elif edge == "bottom":
            x, y = random.uniform(0, self._w), self._h + margin
        elif edge == "left":
            x, y = -margin, random.uniform(0, self._h)
        else:
            x, y = self._w + margin, random.uniform(0, self._h)

        dx, dy = target_x - x, target_y - y
        dist = math.hypot(dx, dy) or 1.0
        speed_lo, speed_hi = self.current_speed_range()
        speed = random.uniform(speed_lo, speed_hi)

        jitter = random.uniform(-0.18, 0.18)
        angle = math.atan2(dy, dx) + jitter
        vx, vy = math.cos(angle) * speed, math.sin(angle) * speed

        radius = random.uniform(18, 30)
        kind = random.choice([ObstacleKind.ORB, ObstacleKind.SHARD])

        return Obstacle(x=x, y=y, vx=vx, vy=vy, radius=radius, kind=kind)

    def reset(self):
        self._elapsed = 0.0
        self._spawn_timer = 0.0
