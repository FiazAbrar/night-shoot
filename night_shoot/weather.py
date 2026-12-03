"""weather: rain, splashes, wetness and the reflection pass (Member 3)."""
import math

import gfx
from gfx import world, rng, col, V, GL_POINTS, GL_QUADS, glBegin, glEnd, glPointSize

COUNTS = (0, 300, 1200)          # off, drizzle, downpour
NAMES = ('DRY', 'DRIZZLE', 'DOWNPOUR')
FALL, DRIFT = 900.0, 60.0
TOP = 1200.0
DROP_RGB = (0.6, 0.7, 0.85)


def init_state():
    world['weather'] = {'mode': 0, 'drops': [], 'splashes': [], 'wet': 0.0}


def _ground(x):
    return 0.0 if -250.0 < x < 250.0 else 15.0


def _new_drop(z):
    return [rng.uniform(-450, 450), rng.uniform(-900, 900), z]


def handle_key(key, special):
    if special or key != b'c':
        return False
    w = world['weather']
    w['mode'] = (w['mode'] + 1) % 3
    want = COUNTS[w['mode']]
    while len(w['drops']) < want:          # new rain fills the whole column at once
        w['drops'].append(_new_drop(rng.uniform(0, TOP)))
    return True


def update(dtw):
    w = world['weather']
    raining = w['mode'] > 0
    if raining:
        w['wet'] = min(1.0, w['wet'] + dtw / 3.0)
    else:
        w['wet'] = max(0.0, w['wet'] - dtw / 10.0)
    if dtw <= 0.0:
        return
    quota = COUNTS[w['mode']]
    drops = w['drops']
    splashes = w['splashes']
    fz, fx = FALL * dtw, DRIFT * dtw
    i = 0
    while i < len(drops):
        d = drops[i]
        d[2] -= fz
        d[0] += fx
        if d[0] > 450:
            d[0] -= 900
        g = _ground(d[0])
        if d[2] <= g:
            for _ in range(4):
                a = rng.uniform(0, 6.283)
                splashes.append([d[0], d[1], g + 1, math.cos(a) * 40, math.sin(a) * 40, 0.0])
            if len(drops) > quota:          # rain easing off: this drop is not reborn
                drops[i] = drops[-1]
                drops.pop()
                continue
            d[0], d[1], d[2] = rng.uniform(-450, 450), rng.uniform(-900, 900), TOP + rng.uniform(0, 60)
        i += 1
    keep = []
    for s in splashes:
        s[5] += dtw
        if s[5] < 0.15:
            s[0] += s[3] * dtw
            s[1] += s[4] * dtw
            s[2] += 60 * dtw * (1 - s[5] / 0.075)
            keep.append(s)
    w['splashes'] = keep


def wetness():
    return world['weather']['wet']


def mode_name():
    return NAMES[world['weather']['mode']]


def draw_rain():
    w = world['weather']
    drops = w['drops']
    r, g, b = DROP_RGB
    if drops:
        col(r, g, b)
        if world['time']['sp']:
            # step-print: each drop becomes a thin vertical streak facing the camera
            ex, ey, _ = gfx.eye()
            lx, ly = gfx.cam['look'][0] - ex, gfx.cam['look'][1] - ey
            n = math.sqrt(lx * lx + ly * ly) or 1.0
            rx, ry = -ly / n * 0.6, lx / n * 0.6
            glBegin(GL_QUADS)
            for x, y, z in drops:
                V(x - rx, y - ry, z); V(x + rx, y + ry, z)
                V(x + rx, y + ry, z + 30); V(x - rx, y - ry, z + 30)
            glEnd()
        else:
            glPointSize(2)
            glBegin(GL_POINTS)
            for x, y, z in drops:
                V(x, y, z)
            glEnd()
    if w['splashes']:
        col(r, g, b, 0.85)
        glPointSize(2)
        glBegin(GL_POINTS)
        for s in w['splashes']:
            V(s[0], s[1], s[2])
        glEnd()


def draw_reflections(drawables):
    """Layer 3: reflective drawables mirrored in the wet street, dimmed."""
    wet = world['weather']['wet']
    if wet <= 0.02:
        return
    gfx.push()
    gfx.scale(1, 1, -1)
    gfx.set_global_k(0.35 * wet)
    for d in drawables:
        r = d[4]
        if r:
            (r if callable(r) else d[3])()
    gfx.set_global_k(1.0)
    gfx.pop()
