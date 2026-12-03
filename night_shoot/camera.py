"""camera: rig, shot presets, handheld wobble, dolly zoom, record and playback (Member 1)."""
import copy
import math

import gfx
from gfx import world, cam, rng, col
from OpenGL.GL import glMatrixMode, glLoadIdentity, GL_PROJECTION, GL_MODELVIEW
from OpenGL.GLU import gluPerspective, gluLookAt
from OpenGL.GLUT import GLUT_KEY_UP, GLUT_KEY_DOWN, GLUT_KEY_LEFT, GLUT_KEY_RIGHT

LEAD_HEAD = (410.0, 0.0, 160.0)
EASE = 6.0
DT = 1.0 / 60.0
MAX_TAKE_STEPS = 3600

PRESETS = {
    1: {'name': 'WIDE', 'eye': (-200.0, -850.0, 450.0), 'look': (300.0, 0.0, 150.0), 'fov': 70.0, 'tilt': 0.0, 'tint': (1.0, 1.0, 1.0)},
    2: {'name': 'CLOSE', 'eye': (250.0, -120.0, 165.0), 'look': (410.0, 0.0, 160.0), 'fov': 40.0, 'tilt': 0.0, 'tint': (1.05, 0.95, 0.85)},
    3: {'name': 'LOW ANGLE', 'eye': (150.0, -300.0, 30.0), 'look': (420.0, 100.0, 450.0), 'fov': 75.0, 'tilt': 8.0, 'tint': (0.9, 0.95, 1.1)},
    4: {'name': 'THROUGH THE WINDOW', 'eye': (620.0, 60.0, 140.0), 'look': (300.0, -100.0, 150.0), 'fov': 60.0, 'tilt': 0.0, 'tint': (0.85, 1.1, 0.85)},
}

# recorder state: deliberately NOT inside cam/world, so a snapshot never holds it
rec = {'on': False, 'step': 0, 'events': [], 'snap': None,
       'take': None, 'take_no': 0, 'play': False, 'pb': 0, 'by_step': {}}


def init_state():
    cam.clear()
    cam.update({'eye': [0.0] * 3, 'eye_t': [0.0] * 3, 'look': [0.0] * 3, 'look_t': [0.0] * 3,
                'fov': 70.0, 'fov_t': 70.0, 'tilt': 0.0, 'tilt_t': 0.0,
                'tint': [1.0] * 3, 'tint_t': [1.0] * 3,
                'hh': False, 'hh_t': 0.0, 'preset': 1, 'caption': '', 'cap_t': 0.0,
                'dz': None, 'eye_w': [0.0] * 3})
    _cut(1, caption=False)


def _cut(n, caption=True):
    p = PRESETS[n]
    for k_live, k_t, v in (('eye', 'eye_t', p['eye']), ('look', 'look_t', p['look']), ('tint', 'tint_t', p['tint'])):
        cam[k_live] = list(v)
        cam[k_t] = list(v)
    cam['fov'] = cam['fov_t'] = p['fov']
    cam['tilt'] = cam['tilt_t'] = p['tilt']
    cam['preset'] = n
    if caption:
        cam['caption'] = 'SHOT %d - %s' % (n, p['name'])
        cam['cap_t'] = 1.5


def _street_ok(x, y, z):
    return -400.0 <= x <= 380.0 and -850.0 <= y <= 850.0


# ---------------------------------------------------------------- keys
def handle_key(key, special):
    if not special and key == b'h':
        cam['hh'] = not cam['hh']
        return True
    if cam['dz'] is not None:                      # camera keys ignored during dolly zoom
        return special or key in (b'w', b's', b'z', b'1', b'2', b'3', b'4')
    if not special and key in (b'1', b'2', b'3', b'4'):
        _cut(int(key))
        return True
    moving = special or key in (b'w', b's', b'z')
    if not moving:
        return False
    if cam['preset'] == 4:                         # preset 4 is a fixed shot
        return True
    e = cam['eye_t']
    if not special and key == b'z':
        _start_dolly_zoom()
        return True
    if special and key in (GLUT_KEY_LEFT, GLUT_KEY_RIGHT):
        lx, ly = cam['look_t'][0], cam['look_t'][1]
        a = math.radians(10.0 if key == GLUT_KEY_LEFT else -10.0)
        dx, dy = e[0] - lx, e[1] - ly
        nx = lx + dx * math.cos(a) - dy * math.sin(a)
        ny = ly + dx * math.sin(a) + dy * math.cos(a)
        if not _street_ok(nx, ny, e[2]):
            return True                            # blocked: would go behind a facade
        e[0], e[1] = nx, ny
    elif special and key in (GLUT_KEY_UP, GLUT_KEY_DOWN):
        e[2] = max(40.0, min(900.0, e[2] + (40.0 if key == GLUT_KEY_UP else -40.0)))
    elif not special and key in (b'w', b's'):
        e[1] = max(-800.0, min(800.0, e[1] + (60.0 if key == b'w' else -60.0)))
    else:
        return False
    cam['look_t'] = list(LEAD_HEAD)                 # the free camera keeps the lead framed
    return True


def _start_dolly_zoom():
    hx, hy, hz = LEAD_HEAD
    ex, ey, ez = cam['eye']
    dx, dy, dz = ex - hx, ey - hy, ez - hz
    d0 = math.sqrt(dx * dx + dy * dy + dz * dz)
    if d0 < 1.0:
        return
    ux, uy, uz = dx / d0, dy / d0, dz / d0
    fov0 = math.radians(cam['fov'])
    h = 2.0 * d0 * math.tan(fov0 / 2.0)             # framed height, held constant
    d1 = 150.0 if d0 > 400.0 else 700.0
    # clamp fovY to 15..120 degrees by shortening the move
    d_min = h / (2.0 * math.tan(math.radians(60.0)))
    d_max = h / (2.0 * math.tan(math.radians(7.5)))
    d1 = max(d_min, min(d_max, d1))
    # stay on the street side: shorten until the end point is legal
    for _ in range(200):
        if _street_ok(hx + ux * d1, hy + uy * d1, hz + uz * d1) and 20.0 <= hz + uz * d1 <= 900.0:
            break
        d1 += (d0 - d1) * 0.05
    cam['dz'] = {'t': 0.0, 'd0': d0, 'd1': d1, 'h': h, 'u': (ux, uy, uz)}
    cam['look'] = list(LEAD_HEAD)
    cam['look_t'] = list(LEAD_HEAD)


# ---------------------------------------------------------------- update / apply
def update(dt):
    if cam['hh']:
        cam['hh_t'] += dt
    if cam['cap_t'] > 0:
        cam['cap_t'] -= dt
    dz = cam['dz']
    if dz is not None:
        dz['t'] += dt
        s = min(1.0, dz['t'] / 3.0)
        s = s * s * (3.0 - 2.0 * s)
        d = dz['d0'] + (dz['d1'] - dz['d0']) * s
        ux, uy, uz = dz['u']
        e = [LEAD_HEAD[0] + ux * d, LEAD_HEAD[1] + uy * d, LEAD_HEAD[2] + uz * d]
        cam['eye'] = e
        cam['eye_t'] = list(e)
        f = math.degrees(2.0 * math.atan(dz['h'] / (2.0 * d)))
        cam['fov'] = cam['fov_t'] = f
        if dz['t'] >= 3.0:
            cam['dz'] = None
    a = EASE * dt
    a = a if a < 1.0 else 1.0
    for live, tgt in (('eye', 'eye_t'), ('look', 'look_t'), ('tint', 'tint_t')):
        L, T = cam[live], cam[tgt]
        for i in range(3):
            L[i] += a * (T[i] - L[i])
    cam['fov'] += a * (cam['fov_t'] - cam['fov'])
    cam['tilt'] += a * (cam['tilt_t'] - cam['tilt'])


def apply():
    e = cam['eye']
    ex, ey, ez = e
    if cam['hh']:
        t = cam['hh_t']
        tp = 2.0 * math.pi
        ex += 3.0 * math.sin(tp * 0.7 * t)
        ey += 2.0 * math.sin(tp * 1.3 * t + 1.0)
        ez += 2.0 * math.sin(tp * 0.9 * t + 2.0)
    lx, ly, lz = cam['look']
    fx, fy, fz = lx - ex, ly - ey, lz - ez
    n = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry = fy, -fx                     # forward x (0,0,1)
    rn = math.sqrt(rx * rx + ry * ry) or 1.0
    rx, ry = rx / rn, ry / rn
    th = math.radians(cam['tilt'])
    ux, uy, uz = math.sin(th) * rx, math.sin(th) * ry, math.cos(th)

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(cam['fov'], 1.25, 5, 4000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(ex, ey, ez, lx, ly, lz, ux, uy, uz)
    cam['eye_w'] = [ex, ey, ez]
    gfx.set_eye((ex, ey, ez))
    gfx.set_tint(cam['tint'])
    gfx.reset_matrix()


def eye():
    return tuple(cam['eye_w'])


def draw_foreground():
    """Layer 6: cans on the counter, close to the lens, in preset 4 only."""
    if cam['preset'] != 4:
        return
    for (y, body, band) in ((22.0, (0.55, 0.06, 0.06), (0.85, 0.82, 0.75)),
                            (40.0, (0.08, 0.35, 0.36), (0.9, 0.9, 0.9)),
                            (58.0, (0.55, 0.45, 0.08), (0.15, 0.15, 0.15))):
        gfx.push()
        gfx.translate(493.0, y, 108.0)
        col(*body)
        gfx.capped_cylinder(7.5, 7.5, 28, 12)
        gfx.translate(0, 0, 9)
        col(*band)
        gfx.cylinder(7.7, 7.7, 9, 12)
        gfx.translate(0, 0, 19)
        gfx.scale(1, 1, 0.01)
        col(0.6, 0.6, 0.62)
        gfx.sphere(7.5, 12, 3)
        gfx.pop()


# ---------------------------------------------------------------- record / playback
def recording():
    return rec['on']


def playing():
    return rec['play']


def start_recording():
    rec['snap'] = (copy.deepcopy(dict(world)), copy.deepcopy(dict(cam)), rng.getstate())
    rec['events'] = []
    rec['step'] = 0
    rec['on'] = True
    rec['take_no'] += 1


def stop_recording():
    if not rec['on']:
        return
    rec['on'] = False
    by_step = {}
    for (s, key, special) in rec['events']:
        by_step.setdefault(s, []).append((key, special))
    rec['take'] = {'snap': rec['snap'], 'events': rec['events'], 'len': rec['step'],
                   'no': rec['take_no'], 'by_step': by_step}


def log_event(key, special):
    rec['events'].append((rec['step'], key, special))


def play():
    take = rec['take']
    if take is None:
        return
    sw, sc, rs = take['snap']
    world.clear()
    world.update(copy.deepcopy(sw))
    cam.clear()
    cam.update(copy.deepcopy(sc))
    rng.setstate(rs)
    rec['play'] = True
    rec['pb'] = 0


def stop_play():
    rec['play'] = False


def events_for_step(step=None):
    if not rec['play']:
        return ()
    return rec['take']['by_step'].get(rec['pb'] if step is None else step, ())


def after_step():
    if rec['on']:
        rec['step'] += 1
        if rec['step'] >= MAX_TAKE_STEPS:
            stop_recording()
    if rec['play']:
        rec['pb'] += 1
        if rec['pb'] >= rec['take']['len']:
            rec['play'] = False


def handle_take_key(key):
    """R and P. Never recorded themselves."""
    if key == b'r':
        if rec['play']:
            return
        if rec['on']:
            stop_recording()
        else:
            start_recording()
    elif key == b'p':
        if rec['play']:
            stop_play()
        else:
            if rec['on']:
                stop_recording()
            play()
