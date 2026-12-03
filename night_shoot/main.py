"""Night Shoot: main loop, GLUT callbacks, fixed timestep, key dispatch, render pipeline, HUD (Member 1).

Run:  python night_shoot/main.py
"""
import copy
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gfx                      # noqa: E402  (must load first: sets the PyOpenGL flag)
from gfx import world, cam      # noqa: E402
from OpenGL.GL import *         # noqa: E402,F401
from OpenGL.GLU import *        # noqa: E402,F401
from OpenGL.GLUT import *       # noqa: E402,F401
import set_world                # noqa: E402
import weather                  # noqa: E402
import crowd                    # noqa: E402
import timefx                   # noqa: E402
import camera                   # noqa: E402

DT = 1.0 / 60.0

key_queue = []
state = {'hints': True, 'step': 0, 'last': None, 'acc': 0.0,
         'fps_t': 0.0, 'fps_n': 0, 'fps': 0.0}
PRISTINE = {}


# ---------------------------------------------------------------- world setup
def build_world():
    timefx.init_state()
    crowd.init_state()
    set_world.init_state()
    weather.init_state()
    PRISTINE.clear()
    PRISTINE.update(copy.deepcopy(dict(world)))


def reset_world():
    """0: back to the start state of section 5 (camera untouched)."""
    world.clear()
    world.update(copy.deepcopy(PRISTINE))


# ---------------------------------------------------------------- input
def keyboardListener(key, x, y):
    key_queue.append((key.lower(), False))


def specialKeyListener(key, x, y):
    key_queue.append((key, True))


def dispatch(key, special):
    if not special and key == b'0':
        reset_world()
        return
    if camera.handle_key(key, special):
        return
    if timefx.handle_key(key, special):
        return
    if weather.handle_key(key, special):
        return
    set_world.handle_key(key, special)


def sim_step():
    q = key_queue[:]
    del key_queue[:]
    for key, special in q:
        if not special and key in (b'r', b'p'):
            camera.handle_take_key(key)
            continue
        if not special and key == b'k':            # HUD only: not part of the take
            state['hints'] = not state['hints']
            continue
        if camera.playing():                       # live keys ignored during playback
            continue
        if camera.recording():
            camera.log_event(key, special)
        dispatch(key, special)
    for key, special in camera.events_for_step():
        dispatch(key, special)
    camera.update(DT)
    dtw = timefx.update(DT)
    crowd.update(dtw)
    set_world.update(dtw)
    weather.update(dtw)
    camera.after_step()
    state['step'] += 1


def idle():
    now = time.perf_counter()
    if state['last'] is None:
        state['last'] = now
    dt = min(0.05, now - state['last'])
    state['last'] = now
    state['acc'] += dt
    while state['acc'] >= DT:
        sim_step()
        state['acc'] -= DT
    state['fps_t'] += dt
    if state['fps_t'] >= 2.0:
        state['fps'] = state['fps_n'] / state['fps_t']
        state['fps_t'], state['fps_n'] = 0.0, 0
        if os.environ.get('NIGHT_SHOOT_FPS'):
            print('fps %.1f' % state['fps'])
    glutPostRedisplay()


# ---------------------------------------------------------------- render
GROUP_RANK_STREET = {'shell': 0, 'interior': 1, 'facade': 2, 'street': 3}


def _sorted_drawables():
    ds = crowd.drawables() + set_world.drawables()
    ex, ey, ez = gfx.eye()
    inside = ex > 450.0      # preset 4: the camera is inside the snack bar

    def rank(d):
        g = d[5]
        if not inside:
            return GROUP_RANK_STREET[g]
        if g == 'facade':
            return 0 if d[0] < 0 else 2
        return {'street': 1, 'shell': 3, 'interior': 4}[g]

    def key(d):
        dx, dy, dz = d[0] - ex, d[1] - ey, d[2] - ez
        return (d[6], -(dx * dx + dy * dy + dz * dz))
    ds = [d + (rank(d),) for d in ds]                  # d[6] = draw-group rank
    ds.sort(key=key)
    return ds


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, 1000, 800)
    camera.apply()

    set_world.draw_sky(timefx.sky_colors())            # 1 sky
    set_world.draw_ground(weather.wetness())           # 2 ground
    ds = _sorted_drawables()
    weather.draw_reflections(ds)                       # 3 reflections
    inside = gfx.eye()[0] > 450.0
    rain_done = False
    for d in ds:                                       # 4 sorted objects
        if inside and not rain_done and d[6] >= 2:
            # preset 4: the rain is outside, so it goes before the snack bar's own walls
            weather.draw_rain()
            set_world.draw_particles()
            rain_done = True
        d[3]()
    if not rain_done:
        weather.draw_rain()                            # 5 rain, splashes, sparks
        set_world.draw_particles()
    camera.draw_foreground()                           # 6 foreground props
    draw_hud()                                         # 7 HUD

    glutSwapBuffers()
    state['fps_n'] += 1


def draw_hud():
    gfx.set_tint((1.0, 1.0, 1.0))
    playing = camera.playing()
    if playing:
        gfx.hud_begin()
        gfx.hud_rect(0, 0, 1000, 100, (0, 0, 0))
        gfx.hud_rect(0, 700, 1000, 800, (0, 0, 0))
        gfx.hud_end()
        if camera.rec['pb'] < 72:
            gfx.draw_text(450, 400, 'TAKE %d' % camera.rec['take']['no'])
        gfx.draw_text(820, 115, timefx.stamp_str())
    else:
        s = timefx.clock_str()
        if timefx.scale() > 1.05:
            s += '   x%d' % max(2, round(timefx.scale()))
        gfx.draw_text(20, 770, s, (0.9, 0.9, 0.85))
        if timefx.frozen():
            gfx.draw_text(20, 745, 'FROZEN', (0.6, 0.85, 1.0))
        if camera.recording():
            secs = camera.rec['step'] // 60
            gfx.hud_begin()
            gfx.hud_rect(830, 770, 842, 782, (1.0, 0.1, 0.1))
            gfx.hud_end()
            gfx.draw_text(850, 770, 'REC %02d:%02d' % (secs // 60, secs % 60), (1.0, 0.15, 0.15))
        if state['hints']:
            gfx.draw_text(20, 80, 'Cam: W/S  arrows  1-4  H  Z    Take: R  P', (0.6, 0.6, 0.6))
            gfx.draw_text(20, 50, 'Time: Space  F  T  0', (0.6, 0.6, 0.6))
            gfx.draw_text(20, 20, 'Set: C rain  N sign  X bar   K keys', (0.6, 0.6, 0.6))
    if cam['cap_t'] > 0 and not playing:
        gfx.draw_text(400, 40, cam['caption'], (1.0, 0.95, 0.8))


# ---------------------------------------------------------------- main
def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"Night Shoot")
    gfx.init()
    build_world()
    camera.init_state()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutIdleFunc(idle)
    glutMainLoop()


if __name__ == "__main__":
    main()
