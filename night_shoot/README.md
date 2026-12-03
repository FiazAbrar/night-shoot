# Night Shoot

CSE423 final lab project: a neon night street that you film. Built on the Lab 03 template
using only the whitelisted GL / GLU / GLUT functions (PRD section 2).

## Run

```
423/bin/python night_shoot/main.py          # from the 423/ folder (uses the project venv)
423/bin/python tools/check_whitelist.py     # must print OK before submitting
```

Set `NIGHT_SHOOT_FPS=1` to print the frame rate to the terminal every 2 s.

## Keys (each is a single tap)

| Key | Action | Feature |
|---|---|---|
| W / S | Dolly along the street | 1.1 |
| ← / → | Orbit around the lead | 1.1 |
| ↑ / ↓ | Crane up / down | 1.1 |
| 1 2 3 4 | Jump-cut: wide, close, low angle, through the window | 1.1 |
| H | Handheld wobble | 1.1 |
| Z | Dolly zoom | 1.2 |
| R / P | Record a take / play it back (P again stops) | 1.3 |
| Space | Step-print | 2.1 |
| F | Freeze / unfreeze | 2.2 |
| T | Time-lapse to dawn | 2.3 |
| 0 | Reset the night to 23:00 | 2.3 |
| C | Rain: off → drizzle → downpour | 3.1 |
| N | Make the sign in view fail | 3.2 |
| X | Open / close the snack bar | 3.3 |
| K | Show / hide key hints | HUD |

## Who owns what

| File | Owner | Contents |
|---|---|---|
| `main.py` | Member 1 | window, callbacks, fixed 1/60 s timestep, key queue, render layers, HUD |
| `gfx.py` | Member 1 | `col()`, `draw_box()`, quads, points, capped cylinder, `draw_text` with colour, shared `world` / `cam` / `rng` |
| `camera.py` | Member 1 | rig, presets, handheld, dolly zoom, recorder and playback |
| `timefx.py` | Member 2 | clock, time scale, step-print, freeze, time-lapse schedule |
| `crowd.py` | Member 2 | pedestrians, walk cycle, ghosts, leaving, the lead |
| `set_world.py` | Member 3 | sky, ground, facades, snack bar, neon signs (failure), lamps, carts |
| `weather.py` | Member 3 | rain, splashes, wetness, reflection pass |

## Notes and deviations from the PRD

- **Shared state lives in `gfx.py`** (`world`, `cam`, `rng`), so all modules see the same objects and the
  recorder can `deepcopy` them.
- **Drawables carry a sixth field, `group`** (`street`, `facade`, `shell`, `interior`). Painter sorting
  runs per group, then by distance, so the snack bar interior always sits behind its facade from the
  street, and in front of it in preset 4. `reflective` may be a function that draws the reflection
  (for example a facade reflects only its lit windows).
- **`draw_box` culls back faces** using a Python copy of the model matrix (`gfx.push / translate /
  rotate / scale`), which is how boxes look solid without a depth test.
- `OpenGL.ERROR_CHECKING = False` is set in `gfx.py`. It is a PyOpenGL speed flag, not a GL call.
- Free camera moves are ignored in preset 4 (it is a fixed shot). Press 1–3 to leave it.
- HUD text uses ASCII (`SHOT 2 - CLOSE`, `x20`). The REC dot is a small red quad, because the bitmap
  font may not have `●` or `×`.
- In preset 4 the rain is drawn before the snack bar's own walls, so it doesn't fall indoors.

## Checked

- Whitelist check passes; `glBegin` is only used with `GL_QUADS` / `GL_POINTS`.
- A take with camera moves, dolly zoom, step-print, freeze, rain, sign failure, the snack bar and
  time-lapse replays with zero difference in world and camera state. Recording stops on its own at 60 s.
- Time-lapse from 23:00 reaches 06:00 in 21.1 s, with 4 people left, all signs off, lamps off and the
  shutter down. `0` restores the start state.
- Frame time is about 12 ms in the worst case (downpour + reflections + step-print), which is about 80 fps.
