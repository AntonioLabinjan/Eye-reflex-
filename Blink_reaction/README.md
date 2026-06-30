# Blink Trainer

A reflex training game that uses your webcam and MediaPipe Face Mesh to detect eye blinks. React to on-screen prompts by blinking the correct eye before the timer runs out.

## Requirements

- Python 3.10+
- Webcam

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Controls

| Key | Action |
|-----|--------|
| `ESC` | Quit |
| `R` | Restart (after Game Over) |

## How to Play

1. A 3-second countdown begins when the game starts.
2. A task appears: **BLINK LEFT EYE** or **BLINK RIGHT EYE**.
3. Blink the correct eye before the progress bar empties.
4. Each correct blink scores a point. Missing the timer costs a life.
5. You have 3 lives. The game ends when all lives are lost.

## Difficulty

The allowed time per task starts at **2.0 seconds** and decreases by 0.1 s every 10 points, down to a minimum of **0.6 seconds**.

| Score | Time per task |
|-------|--------------|
| 0–9   | 2.0 s        |
| 10–19 | 1.9 s        |
| 20–29 | 1.8 s        |
| …     | …            |
| 140+  | 0.6 s        |

## Architecture

```
main.py          — entry point
camera.py        — Camera: webcam capture, mirroring
face_tracker.py  — FaceTracker: MediaPipe Face Mesh wrapper
blink_detector.py— BlinkDetector + EyeBlinker: per-eye EAR state machine
task_manager.py  — TaskManager + Task: random task generation, difficulty scaling
ui_renderer.py   — UIRenderer: HUD, progress bar, game over screen
game.py          — Game: main loop, state machine (countdown / playing / gameover)
```
