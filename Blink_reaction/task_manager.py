import random
from dataclasses import dataclass
from enum import Enum, auto


class TaskType(Enum):
    BLINK_LEFT = auto()
    BLINK_RIGHT = auto()


TASK_LABELS = {
    TaskType.BLINK_LEFT: "BLINK LEFT EYE",
    TaskType.BLINK_RIGHT: "BLINK RIGHT EYE",
}

TASK_EYE = {
    TaskType.BLINK_LEFT: "left",
    TaskType.BLINK_RIGHT: "right",
}

BASE_TIME = 2.0
MIN_TIME = 0.6
TIME_STEP = 0.1
SCORE_INTERVAL = 10


@dataclass
class Task:
    task_type: TaskType
    label: str
    eye: str
    allowed_time: float


class TaskManager:
    def __init__(self):
        self._last_type: TaskType | None = None

    def generate(self, score: int) -> Task:
        allowed = max(MIN_TIME, BASE_TIME - (score // SCORE_INTERVAL) * TIME_STEP)
        choices = [t for t in TaskType if t != self._last_type]
        task_type = random.choice(choices)
        self._last_type = task_type
        return Task(
            task_type=task_type,
            label=TASK_LABELS[task_type],
            eye=TASK_EYE[task_type],
            allowed_time=allowed,
        )
