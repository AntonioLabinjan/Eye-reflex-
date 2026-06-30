# Head Dodge

A reflex and spatial-awareness game. Obstacles fly in from the edges of the screen toward your head — move to dodge them using nothing but your webcam and MediaPipe Face Mesh tracking.

## Requirements

- Python 3.10+
- Webcam

## Setup

```bash
pip install -r requirements.txt
```

The first launch downloads a small (~7 MB) face landmark model to `~/.cache/mediapipe/`. Subsequent launches are instant.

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
2. Obstacles (orange orbs and blue shards) spawn from screen edges and home in on your head's last known position.
3. Move your head to dodge — getting clipped costs a life and grants 0.6s of invulnerability to avoid unfair double-hits.
4. Letting an obstacle pass close without being hit scores a **near miss bonus (+5)**. Skillful, tight dodges are the core scoring loop.
5. You have 3 lives. The game ends when all lives are lost. Your best score is tracked for the session.

## Difficulty Scaling

Two independent ramps, both easing in over the first ~60–75 seconds of survival:

- **Spawn rate**: starts at one obstacle every 1.4s, ramps to one every 0.45s.
- **Obstacle speed**: starts around 220 px/s, ramps up to 520 px/s.

The longer you survive, the denser and faster the obstacle field becomes.

## Architecture

```
main.py        — entry point
camera.py      — Camera: webcam capture, mirroring
face_tracker.py— FaceTracker: MediaPipe FaceLandmarker wrapper, returns head position + radius
obstacle.py    — Obstacle, ObstacleSpawner: homing projectile entities, difficulty scaling
collision.py   — CollisionSystem: hit / near-miss detection between head and obstacles
ui_renderer.py — UIRenderer: HUD, obstacle rendering, hit flash, countdown, game over screen
game.py        — Game: main loop, state machine (countdown / playing / gameover)
```

## Design Notes

Unlike a binary state-machine input (e.g. blink detection), this game tracks **continuous head position** every frame via the nose tip landmark, with head radius estimated from cheek-to-cheek distance. Obstacles compute their initial trajectory toward the player's head position at spawn time, then travel in a straight line — so the skill expression comes from anticipating spawn points and committing to dodges early, not constant micro-adjustment.
