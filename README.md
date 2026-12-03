# Night Shoot

You are the cinematographer of one looping night on a neon street. Move the camera, change the
time and the weather, record a take, then play it back as a finished shot. There is no score and
no win state.

Night Shoot is a 3D scene written in Python with PyOpenGL. The look is neon on black, smeared
crowds and wet reflections, in the spirit of 90s Hong Kong night cinema. Every character, name and
sign in it is original.

It was built for **CSE423 Computer Graphics (BRAC University)** as the final lab project. The
assignment allows only a short list of OpenGL functions: no depth test, no lighting, no blending,
no textures and no timers. Every effect here is built from coloured quads, points, spheres and
cylinders, drawn back to front.

![Wide shot of the neon street at night](docs/screenshots/wide.png)

| | |
|---|---|
| ![Downpour with neon reflections in the wet street](docs/screenshots/rain.png) | ![Shot through the snack bar window, with cans on the counter](docs/screenshots/through-the-window.png) |
| ![Step-print: the crowd smears in a downpour](docs/screenshots/step-print.png) | ![A neon sign dies in a burst of sparks](docs/screenshots/sign-failure.png) |
| ![Dawn after the time-lapse, the shutter down and the signs off](docs/screenshots/dawn.png) | ![Playback of a recorded take, letterboxed](docs/screenshots/playback.png) |

## Quick start

You need Python 3 and PyOpenGL. Nothing else: the code uses only the standard library.

```bash
git clone https://github.com/FiazAbrar/night-shoot.git
cd night-shoot
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python night_shoot/main.py
```

PyOpenGL also needs a GLUT library on your system:

- **macOS:** GLUT ships with the OS, so nothing to install.
- **Linux:** install freeglut, e.g. `sudo apt install freeglut3-dev`.
- **Windows:** the plain `pip` package often has no GLUT. If you get a `NullFunctionError` for
  `glutInit`, install a freeglut DLL (for example from the freeglut binaries for MSVC) next to
  your Python, or use a PyOpenGL wheel that bundles it.

PyOpenGL may print `No numpy module present` at startup. That's harmless: the project doesn't use
numpy.

Tested on macOS with Python 3.15 and PyOpenGL 3.1.10.

## Controls

Every control is a single tap. GLUT only reports key presses, not releases, so for smooth moves
tap repeatedly instead of holding a key down.

| Key | What it does |
|---|---|
| **W / S** | Dolly the camera along the street |
| **← / →** | Orbit around the figure in the red coat (the "lead") |
| **↑ / ↓** | Crane the camera up or down |
| **1 2 3 4** | Cut to a framed shot: wide, close, low angle, through the window |
| **H** | Handheld camera wobble on or off |
| **Z** | Dolly zoom (the "Vertigo" shot) |
| **R** | Start or stop recording a take |
| **P** | Play the last take back (P again stops it) |
| **Space** | Step-print on or off |
| **F** | Freeze or unfreeze time |
| **T** | Time-lapse to dawn on or off |
| **0** | Reset the night to 23:00 |
| **C** | Rain: off → drizzle → downpour |
| **N** | Make the neon sign you're looking at fail |
| **X** | Open or close the snack bar |
| **K** | Show or hide the key hints |

### A two-minute tour

1. Press **X** twice to watch the shutter roll down and back up.
2. Press **C** twice for a downpour, then wait a few seconds for the street to get wet.
3. Press **2** for the close shot, then tap **W**, **←** and **↑** to move the camera.
4. Press **R** to start recording.
5. Press **Z** for the dolly zoom.
6. Press **Space**: the crowd smears past while the lead stays sharp.
7. Press **F** to freeze mid-downpour. Orbit around the frozen rain with **←/→**, then press **F** again.
8. Press **3** for the low angle, then **N** to make a sign flicker, spark, die and come back.
9. Press **T**: the night races to dawn, the signs go out one by one and the shutter comes down.
10. Press **R** to stop recording, then **P** to watch your take.

## Features

**Camera**
- **Camera rig and shot presets.** Gliding dolly, orbit and crane moves, four framed shots with
  their own colour grade, handheld wobble and a Dutch tilt on the low angle.
- **Dolly zoom.** Over 3 seconds the camera moves toward or away from the lead while the lens
  widens or narrows. The lead stays the same size on screen and the street behind stretches.
- **Record and replay.** Records every key you press. The simulation runs in fixed steps with one
  seeded random generator, so playback matches the original frame for frame. Takes stop
  automatically after 60 seconds.

**Time**
- **Step-print.** The crowd stutters forward and leaves a fading smear behind each person.
- **Slow motion into freeze.** The world slows over about 1.5 seconds and stops dead, raindrops
  included. The camera still moves.
- **Time-lapse to dawn.** The night runs 20× faster: the crowd thins out, the wall clock's hands
  sweep around, the sky turns to dawn, the signs and lamps switch off and the shutter closes on its own.

**Set and weather**
- **Rain and wet reflections.** Drizzle or downpour with splashes. As the street gets wet, the
  signs, lit windows, lamps and passers-by show up mirrored in it. They fade as it dries.
- **Neon sign failure.** The sign nearest the centre of the shot flickers, throws sparks, goes
  dark, then buzzes back to life one stroke at a time.
- **Snack bar.** The shutter rattles up in steps, the fluorescent tubes stutter on, the ceiling
  fan spins up and the cook starts tossing food. Press X again and it all shuts down in reverse.

## How it works

The assignment allows only a short list of functions, so the usual tools aren't available. These
are the workarounds:

- **No depth test, so painter's algorithm.** Each frame is drawn far to near in fixed layers: sky,
  ground, reflections, sorted objects, rain, foreground props, HUD. Objects are sorted by distance
  from the camera within draw groups. The groups keep, for example, the snack bar interior behind
  its own front wall.
- **Solid boxes without a depth buffer.** `gfx.py` keeps a copy of the model matrix in Python, so
  `draw_box()` draws only the faces turned toward the camera.
- **No lighting.** Every colour goes through one helper, `col(r, g, b, k)`. It multiplies by the
  shot's tint, a global brightness and a per-call factor. Boxes get a lighter top and darker
  sides; gradients come from per-vertex colours.
- **No blending.** On a black background, darker reads as fainter. Neon halos, ghost trails and
  reflections are just the same shapes drawn again, dimmer.
- **No timers.** The idle callback measures real time and advances the world in fixed 1/60 s
  steps. Keys are queued and handled at the start of a step, which is what makes replays exact.
- **Reflections.** The scene is drawn a second time, mirrored with `glScalef(1, 1, -1)` and dimmed
  by how wet the street is.

### Allowed OpenGL functions

| Library | Functions |
|---|---|
| GL | `glColor3f` `glMatrixMode` `glPushMatrix` `glPopMatrix` `glLoadIdentity` `glRasterPos2f` `glTranslatef` `glScalef` `glRotatef` `glClear` `glViewport` `glPointSize` `glBegin` `glVertex3f` `glEnd` |
| GLU | `gluOrtho2D` `gluPerspective` `gluLookAt` `gluNewQuadric` `gluCylinder` `gluSphere` |
| GLUT | `glutInit` `glutInitDisplayMode` `glutInitWindowSize` `glutInitWindowPosition` `glutCreateWindow` `glutDisplayFunc` `glutKeyboardFunc` `glutSpecialFunc` `glutMouseFunc` `glutIdleFunc` `glutMainLoop` `glutPostRedisplay` `glutSwapBuffers` `glutSolidCube` `glutBitmapCharacter` |

`glBegin` is used only with `GL_QUADS` and `GL_POINTS`. A line is a thin quad, and a triangle is
a quad with one vertex repeated. To check the code still follows the list:

```bash
python tools/check_whitelist.py
```

## Project layout

```
night_shoot/
  main.py        window, GLUT callbacks, fixed-timestep loop, key queue, render layers, HUD
  gfx.py         col(), draw_box(), quads, points, capped cylinder, coloured text, shared state
  camera.py      rig, shot presets, handheld, dolly zoom, recorder and playback
  timefx.py      in-world clock, time scale, step-print, freeze, time-lapse schedule
  crowd.py       pedestrians, walk cycle, step-print ghosts, the lead
  set_world.py   sky, ground, facades, snack bar, neon signs, lamps, carts
  weather.py     rain, splashes, wetness, reflection pass
tools/
  check_whitelist.py   fails if any gl/glu/glut name outside the allowed list is used
docs/screenshots/      images used in this README
```

All simulation state is plain data in two dicts, `world` and `cam`, plus the seeded `rng`. The
recorder can therefore snapshot a moment with `copy.deepcopy` and restore it exactly.

Set `NIGHT_SHOOT_FPS=1` to print the frame rate to the terminal every 2 seconds. In the heaviest
case tested (downpour, reflections and step-print together), a frame takes about 12 ms.

## Team

A three-person project, with three features each:

| Member | Area | Features |
|---|---|---|
| Member 1 | Camera, and the shared base (main loop, `gfx`, draw order, HUD) | Camera rig and presets, dolly zoom, record and replay |
| Member 2 | Time, and the crowd and clock | Step-print, freeze, time-lapse to dawn |
| Member 3 | Set and weather | Rain and reflections, neon sign failure, snack bar |
