from dataclasses import dataclass
from enum import Enum, auto
from obstacle import Obstacle, NEAR_MISS_BAND, HIT_BAND


class CollisionResult(Enum):
    NONE = auto()
    HIT = auto()
    NEAR_MISS = auto()


@dataclass
class CollisionOutcome:
    obstacle: Obstacle
    result: CollisionResult


class CollisionSystem:
    @staticmethod
    def check(obstacle: Obstacle, head_cx: float, head_cy: float, head_radius: float) -> CollisionResult:
        dist = obstacle.distance_to(head_cx, head_cy)
        combined_hit = (obstacle.radius + head_radius) * HIT_BAND
        combined_near = (obstacle.radius + head_radius) * NEAR_MISS_BAND

        if dist <= combined_hit:
            return CollisionResult.HIT
        if dist <= combined_near and not obstacle.scored:
            return CollisionResult.NEAR_MISS
        return CollisionResult.NONE
