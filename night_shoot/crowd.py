"""crowd: pedestrians, walk cycle, step-print ghosts, leaving, the lead (Member 2)."""
import math

import gfx
from gfx import world, rng

GHOST_KS = (0.12, 0.2, 0.3, 0.45, 0.65)   # oldest -> newest of the 5 older samples
SAMPLE_EVERY = 0.12                         # world seconds between step-print samples

COATS = [(0.16, 0.16, 0.18), (0.14, 0.12, 0.10), (0.10, 0.12, 0.17), (0.18, 0.17, 0.15),
         (0.12, 0.14, 0.12), (0.20, 0.18, 0.20), (0.13, 0.13, 0.13), (0.17, 0.14, 0.12)]
ACCENTS = [(0.40, 0.16, 0.18), (0.14, 0.34, 0.36), (0.42, 0.36, 0.14), (0.24, 0.24, 0.42),
           (0.36, 0.22, 0.10), (0.20, 0.36, 0.22), (0.38, 0.38, 0.40)]
SKIN = (0.42, 0.32, 0.26)
HAIR = (0.05, 0.045, 0.04)
LEGS = (0.07, 0.07, 0.08)

LEAD_POS = (410.0, 0.0, 15.0)
LEAD_COAT = (0.66, 0.07, 0.07)


def init_state():
    peds = []
    for i in range(20):
        side = 1 if i % 2 == 0 else -1
        x = side * rng.uniform(295, 355)
        y = rng.uniform(-900, 900)
        ph = rng.uniform(0, 6.283)
        peds.append({
            'x': x, 'y': y, 'dir': rng.choice((1, -1)), 'speed': rng.uniform(80, 140),
            'phase': ph, 'h': rng.uniform(0.94, 1.06),
            'coat': rng.choice(COATS), 'accent': rng.choice(ACCENTS),
            # four people never leave; the rest leave between 01:30 and 04:30
            'leave': None if i < 4 else rng.uniform(150, 330),
            'gone': False, 'hist': [(x, y, ph)], 'acc': 0.0,
        })
    world['crowd'] = {'peds': peds, 'lead_t': 0.0}


def update(dtw):
    c = world['crowd']
    c['lead_t'] += dtw
    if dtw <= 0.0:
        return
    el = world['time']['el']
    for p in c['peds']:
        if p['gone']:
            continue
        p['y'] += p['dir'] * p['speed'] * dtw
        p['phase'] += p['speed'] * dtw * 0.05
        wrapped = False
        if p['y'] > 900:
            p['y'] -= 1800
            wrapped = True
        elif p['y'] < -900:
            p['y'] += 1800
            wrapped = True
        if wrapped:
            if p['leave'] is not None and el >= p['leave']:
                p['gone'] = True
                continue
            p['hist'] = [(p['x'], p['y'], p['phase'])]
            p['acc'] = 0.0
        p['acc'] += dtw
        while p['acc'] >= SAMPLE_EVERY:
            p['acc'] -= SAMPLE_EVERY
            p['hist'].append((p['x'], p['y'], p['phase']))
            if len(p['hist']) > 6:
                p['hist'].pop(0)


def remaining():
    return sum(1 for p in world['crowd']['peds'] if not p['gone'])


# ---------------------------------------------------------------- drawing
def draw_figure(x, y, z, heading, phase, coat, accent, k=1.0, h=1.0, lod=False,
                arm_angles=None, swing=1.0, skirt=70, hat=None, skin=SKIN):
    """A ~170-unit hierarchical figure. Local +y is forward, +x is its right.
    Parts go back to front as seen from the camera: far limbs first."""
    ex, ey, _ = gfx.eye()
    th = math.radians(heading)
    rx, ry = math.cos(th), math.sin(th)          # world direction of local +x
    far = 1 if (rx * (ex - x) + ry * (ey - y)) < 0 else -1
    near = -far
    a = math.sin(phase) * 28.0 * swing
    legs = {1: a, -1: -a}
    arms = arm_angles if arm_angles else {1: -a * 0.8, -1: a * 0.8}
    bob = abs(math.sin(phase)) * 2.0 * swing

    gfx.push()
    gfx.translate(x, y, z + bob)
    gfx.rotate(heading, 0, 0, 1)
    if h != 1.0:
        gfx.scale(h, h, h)

    _leg(far, legs[far], k)
    _leg(near, legs[near], k)
    if not lod:
        _arm(far, arms[far], coat, k)
    gfx.push()
    gfx.translate(0, 0, skirt)
    gfx.box(44, 26, 147 - skirt, coat, k)
    gfx.pop()
    if not lod:
        gfx.push()
        gfx.translate(0, 0, 136)
        gfx.box(34, 29, 12, accent, k)
        gfx.pop()
    gfx.push()
    gfx.translate(0, 0, 158)
    gfx.col(skin[0], skin[1], skin[2], k)
    gfx.sphere(11, 8, 6)
    gfx.pop()
    if not lod:
        gfx.push()
        gfx.translate(0, -2, 162)
        gfx.scale(1.05, 1.05, 0.8)
        gfx.col(HAIR[0], HAIR[1], HAIR[2], k)
        gfx.sphere(11, 8, 5)
        gfx.pop()
        if hat:
            gfx.push()
            gfx.translate(0, 0, 164)
            gfx.col(hat[0], hat[1], hat[2], k)
            gfx.capped_cylinder(10, 11, 14, 8)
            gfx.pop()
        _arm(near, arms[near], coat, k)
    gfx.pop()


def _leg(s, ang, k):
    gfx.push()
    gfx.translate(s * 9, 0, 88)
    gfx.rotate(ang, 1, 0, 0)
    gfx.translate(0, 0, -86)
    gfx.box(13, 15, 86, LEGS, k)
    gfx.pop()


def _arm(s, ang, coat, k):
    gfx.push()
    gfx.translate(s * 26, 0, 142)
    gfx.rotate(ang, 1, 0, 0)
    gfx.translate(0, 0, -58)
    gfx.box(9, 10, 58, coat, k)
    gfx.pop()


def _draw_ped(p, ghosts):
    head = 0.0 if p['dir'] > 0 else 180.0
    hist = p['hist']
    if ghosts and hist:
        older = hist[:-1]
        ks = GHOST_KS[len(GHOST_KS) - len(older):]
        for (hx, hy, hph), k in zip(older, ks):
            draw_figure(hx, hy, 15, head, hph, p['coat'], p['accent'], k=k, h=p['h'], lod=True)
        hx, hy, hph = hist[-1]
        draw_figure(hx, hy, 15, head, hph, p['coat'], p['accent'], h=p['h'])
    else:
        draw_figure(p['x'], p['y'], 15, head, p['phase'], p['coat'], p['accent'], h=p['h'])


def draw_lead():
    t = world['crowd']['lead_t']
    x = LEAD_POS[0] + 1.2 * math.sin(t * 0.9)
    draw_figure(x, LEAD_POS[1], LEAD_POS[2], -90 + 2.0 * math.sin(t * 0.6), 0.0,
                LEAD_COAT, (0.12, 0.10, 0.09), skirt=48, swing=0.0,
                arm_angles={1: -28.0, -1: -12.0})


def drawables():
    """(x, y, z, draw_fn, reflective, group)"""
    sp = world['time']['sp']
    out = []
    for p in world['crowd']['peds']:
        if p['gone']:
            continue
        out.append((p['x'], p['y'], 90.0,
                    (lambda p=p, sp=sp: _draw_ped(p, sp)),
                    (lambda p=p, sp=sp: _draw_ped(p, False) if not sp else _draw_ped_newest(p)),
                    'street'))
    out.append((LEAD_POS[0], LEAD_POS[1], 90.0, draw_lead, draw_lead, 'street'))
    return out


def _draw_ped_newest(p):
    head = 0.0 if p['dir'] > 0 else 180.0
    hx, hy, hph = p['hist'][-1]
    draw_figure(hx, hy, 15, head, hph, p['coat'], p['accent'], h=p['h'])
