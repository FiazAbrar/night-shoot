"""set_world: sky, ground, facades, windows, snack bar, neon signs, lamps, carts (Member 3).

Also features 3.2 (neon sign failure) and 3.3 (snack bar opening and closing).
Static geometry is built once at import; everything that changes lives in
world['signs'], world['bar'], world['set'].
"""
import math

import gfx
import crowd
import timefx
from gfx import world, rng, col, V, GL_QUADS, GL_POINTS, glBegin, glEnd, glPointSize

# ================================================================ layout
EDGES = {1: [-900, -560, -200, 200, 560, 900], -1: [-900, -600, -300, 0, 300, 600, 900]}
OPEN_Y0, OPEN_Y1 = -150.0, 150.0      # snack bar opening on the +x facade
OPEN_Z0, OPEN_Z1 = 15.0, 265.0
BACK_X = 650.0
WARM = (0.9, 0.7, 0.4)
DARK_WIN = (0.035, 0.035, 0.05)
ROAD = (0.06, 0.06, 0.07)
WALK = (0.12, 0.12, 0.13)

PINK, CYAN, GREEN, AMBER, RED = (1.0, 0.2, 0.6), (0.2, 0.9, 1.0), (0.3, 1.0, 0.4), (1.0, 0.65, 0.15), (1.0, 0.15, 0.12)

LAMPS = [(262.0, -450.0), (262.0, 450.0), (-262.0, -150.0), (-262.0, 620.0)]
CARTS = [(-385.0, -420.0, (0.10, 0.27, 0.29)), (-385.0, 330.0, (0.32, 0.10, 0.10))]
STOOLS = [(428.0, -125.0), (428.0, -62.0), (428.0, 62.0), (428.0, 125.0)]

FONT = {
    'A': ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    'B': ('11110', '10001', '10001', '11110', '10001', '10001', '11110'),
    'C': ('01111', '10000', '10000', '10000', '10000', '10000', '01111'),
    'D': ('11110', '10001', '10001', '10001', '10001', '10001', '11110'),
    'E': ('11111', '10000', '10000', '11110', '10000', '10000', '11111'),
    'F': ('11111', '10000', '10000', '11110', '10000', '10000', '10000'),
    'H': ('10001', '10001', '10001', '11111', '10001', '10001', '10001'),
    'I': ('11111', '00100', '00100', '00100', '00100', '00100', '11111'),
    'K': ('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
    'L': ('10000', '10000', '10000', '10000', '10000', '10000', '11111'),
    'N': ('10001', '11001', '10101', '10011', '10001', '10001', '10001'),
    'O': ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
    'R': ('11110', '10001', '10001', '11110', '10100', '10010', '10001'),
    'S': ('01111', '10000', '10000', '01110', '00001', '00001', '11110'),
    'T': ('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
    'V': ('10001', '10001', '10001', '10001', '10001', '01010', '00100'),
    '2': ('01110', '10001', '00001', '00010', '00100', '01000', '11111'),
    '4': ('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
}


def _glyph_strokes(ch, ox, oy, cs):
    """5x7 glyph -> stroke rectangles (u0, v0, u1, v1). Horizontal runs of 2+
    cells become one stroke; leftover cells merge into vertical strokes.
    (ox, oy) is the glyph's top-left corner."""
    rows = FONT[ch]
    lit = {(r, c) for r in range(7) for c in range(5) if rows[r][c] == '1'}
    used = set()
    out = []
    g = cs * 0.18
    for r in range(7):
        c = 0
        while c < 5:
            if (r, c) in lit:
                c1 = c
                while (r, c1 + 1) in lit:
                    c1 += 1
                if c1 > c:
                    out.append((ox + c * cs, oy - (r + 1) * cs + g, ox + (c1 + 1) * cs, oy - r * cs - g))
                    used.update((r, cc) for cc in range(c, c1 + 1))
                c = c1 + 1
            else:
                c += 1
    for c in range(5):
        r = 0
        while r < 7:
            if (r, c) in lit and (r, c) not in used:
                r1 = r
                while (r1 + 1, c) in lit and (r1 + 1, c) not in used:
                    r1 += 1
                out.append((ox + c * cs + g, oy - (r1 + 1) * cs, ox + (c + 1) * cs - g, oy - r * cs))
                r = r1 + 1
            else:
                r += 1
    return out


def _make_sign(text, color, side, y, z, cs, blade):
    strokes = []
    if blade:   # letters stacked top to bottom
        n = len(text)
        pitch = 8 * cs
        top = n * pitch / 2.0 - cs * 0.5
        for i, ch in enumerate(text):
            strokes += _glyph_strokes(ch, -2.5 * cs, top - i * pitch, cs)
    else:
        n = len(text)
        width = n * 5 * cs + (n - 1) * cs
        for i, ch in enumerate(text):
            strokes += _glyph_strokes(ch, -width / 2.0 + i * 6 * cs, 3.5 * cs, cs)
    u0 = min(s[0] for s in strokes); v0 = min(s[1] for s in strokes)
    u1 = max(s[2] for s in strokes); v1 = max(s[3] for s in strokes)
    if blade:
        cx = side * (450.0 - 40.0)
    else:
        cx = side * (450.0 - 3.0)
    return {'text': text, 'color': color, 'side': side, 'blade': blade,
            'C': (cx, y, z), 'strokes': strokes, 'bounds': (u0, v0, u1, v1), 'cs': cs}


SIGNS = [
    _make_sign('SNACKS', AMBER, 1, 0.0, 350.0, 8.0, False),
    _make_sign('HOTEL', RED, 1, -560.0, 520.0, 9.0, True),
    _make_sign('CAFE', CYAN, 1, -730.0, 560.0, 10.0, False),
    _make_sign('BAR', GREEN, 1, 560.0, 560.0, 11.0, True),
    _make_sign('LIVE', PINK, 1, 730.0, 420.0, 10.0, False),
    _make_sign('NOODLE', GREEN, -1, -450.0, 380.0, 8.0, False),
    _make_sign('24H', PINK, -1, 0.0, 470.0, 10.0, True),
    _make_sign('VIDEO', CYAN, -1, 450.0, 600.0, 9.0, False),
]


def _make_buildings():
    out = []
    for side in (1, -1):
        e = EDGES[side]
        for i in range(len(e) - 1):
            y0, y1 = float(e[i]), float(e[i + 1])
            bar = side == 1 and y0 == -200.0
            H = 1000.0 if bar else float(int(rng.uniform(900, 1500)))
            g = rng.uniform(0.08, 0.15)
            base = (g * rng.uniform(0.9, 1.05), g * rng.uniform(0.9, 1.0), g * rng.uniform(0.95, 1.15))
            wins = []
            W = y1 - y0
            ncol = max(2, int((W - 40) // 80))
            pitch = W / ncol
            z = 340.0
            while z + 70 < H - 60:
                for c in range(ncol):
                    yc = y0 + pitch * (c + 0.5)
                    lit = rng.random() < 0.3
                    if lit:
                        f = rng.uniform(0.6, 1.0)
                        rgb = (WARM[0] * f, WARM[1] * f * rng.uniform(0.9, 1.05), WARM[2] * f * rng.uniform(0.8, 1.2))
                    else:
                        rgb = DARK_WIN
                    wins.append((yc - 20, yc + 20, z, z + 70, lit, rgb))
                z += 115.0
            shop = None if bar else rng.choice(('shutter', 'glass', 'lit'))
            out.append({'side': side, 'y0': y0, 'y1': y1, 'H': H, 'base': base,
                        'wins': wins, 'shop': shop, 'bar': bar})
    # side slabs: where a building is taller than its neighbour
    for b in out:
        b['slabs'] = []
        for o in out:
            if o['side'] != b['side'] or o['H'] >= b['H']:
                continue
            if o['y1'] == b['y0']:
                b['slabs'].append((b['y0'], o['H'], -1))
            elif o['y0'] == b['y1']:
                b['slabs'].append((b['y1'], o['H'], 1))
    return out


BUILDINGS = _make_buildings()
FLAT_SIGNS_ON = {}
for _i, _s in enumerate(SIGNS):
    if not _s['blade']:
        for _bi, _b in enumerate(BUILDINGS):
            if _b['side'] == _s['side'] and _b['y0'] <= _s['C'][1] < _b['y1']:
                FLAT_SIGNS_ON.setdefault(_bi, []).append(_i)


def _make_far_blocks():
    """Dim buildings beyond the cross streets at both ends of the block."""
    out = []
    for end in (1, -1):
        for side in (1, -1):
            for ya, yb in ((1000, 1400), (1400, 1900), (1900, 2400)):
                H = float(int(rng.uniform(700, 1600)))
                wins = []
                for _ in range(rng.randint(4, 9)):
                    wy = rng.uniform(ya + 30, yb - 30)
                    wz = rng.uniform(200, H - 100)
                    wins.append((wy, wz, rng.uniform(0.35, 0.6)))
                out.append((side, end * ya, end * yb, H, wins))
    return out


FAR_BLOCKS = _make_far_blocks()


# ================================================================ state
def _sign_state(i):
    n = len(SIGNS[i]['strokes'])
    return {'mode': 'on', 't': 0.0, 'on': [True] * n, 'b': [1.0] * n, 'tim': [0.0] * n, 'halo': True}


def init_state():
    world['signs'] = [_sign_state(i) for i in range(len(SIGNS))]
    world['sparks'] = []
    world['set'] = {'lamps_on': True, 'amb_next': rng.uniform(6, 12)}
    world['bar'] = {'state': 'open', 't': 0.0, 'level': 10, 'step_t': 0.0, 'bt': 9.0,
                    'tubes': 1.0, 'fan': 360.0, 'fan_t': 360.0, 'fan_ang': 0.0,
                    'cook': True, 'cook_t': 0.0, 'toss': 0.0, 'food': [], 'steam': [], 'steam_acc': 0.0}


def reset():
    init_state()


# ================================================================ keys
def handle_key(key, special):
    if special:
        return False
    if key == b'n':
        _fail_sign_in_view()
    elif key == b'x':
        b = world['bar']
        if b['state'] in ('open', 'opening', 'lights'):
            shutter_close()
        else:
            _shutter_open()
    else:
        return False
    return True


def _fail_sign_in_view():
    c = gfx.cam
    ex, ey, ez = c['eye']
    fx, fy, fz = c['look'][0] - ex, c['look'][1] - ey, c['look'][2] - ez
    fn = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    best, best_cos = None, -2.0
    for i, s in enumerate(world['signs']):
        if s['mode'] != 'on':
            continue
        cx, cy, cz = SIGNS[i]['C']
        dx, dy, dz = cx - ex, cy - ey, cz - ez
        dn = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        cs = (dx * fx + dy * fy + dz * fz) / (dn * fn)
        if cs > best_cos:
            best, best_cos = i, cs
    if best is not None:
        s = world['signs'][best]
        s['mode'], s['t'] = 'flicker', 0.0
        s['tim'] = [rng.uniform(0.05, 0.15) for _ in s['tim']]


def sign_switch_off(i):
    """One last flicker, then off until reset (dawn schedule)."""
    s = world['signs'][i]
    if s['mode'] in ('dying', 'off'):
        return
    s['mode'], s['t'] = 'dying', 0.0
    s['on'] = [True] * len(s['on'])
    s['b'] = [1.0] * len(s['b'])
    s['halo'] = True


def lamps_off():
    world['set']['lamps_on'] = False


def shutter_close():
    b = world['bar']
    if b['state'] in ('closing', 'closed'):
        return
    b['state'], b['t'], b['step_t'] = 'closing', 0.0, 0.0
    b['cook'] = False
    b['fan_t'] = 0.0


def _shutter_open():
    b = world['bar']
    b['state'], b['t'], b['step_t'] = 'opening', 0.0, 0.0


# ================================================================ update
def update(dtw):
    if dtw <= 0.0:
        return
    _update_signs(dtw)
    _update_sparks(dtw)
    _update_bar(dtw)


def _update_signs(dt):
    st = world['set']
    st['amb_next'] -= dt
    if st['amb_next'] <= 0:
        st['amb_next'] = rng.uniform(6, 12)
        cands = [i for i, s in enumerate(world['signs']) if s['mode'] == 'on']
        if cands:
            s = world['signs'][rng.choice(cands)]
            s['mode'], s['t'] = 'ambient', 0.0
    for i, s in enumerate(world['signs']):
        m = s['mode']
        if m == 'on' or m == 'off':
            continue
        s['t'] += dt
        n = len(s['on'])
        if m == 'flicker':
            for j in range(n):
                s['tim'][j] -= dt
                if s['tim'][j] <= 0:
                    s['tim'][j] = rng.uniform(0.05, 0.15)
                    s['b'][j] = 0.2 if s['b'][j] > 0.5 else 1.0
                    s['on'][j] = rng.random() > 0.15
            if s['t'] >= 1.5:
                _spawn_sparks(i)
                s['mode'], s['t'] = 'dark', 0.0
                s['on'] = [False] * n
                s['halo'] = False
        elif m == 'dark':
            if s['t'] >= 2.0:
                s['mode'], s['t'] = 'revive', 0.0
                s['b'] = [1.0] * n
        elif m == 'revive':
            t = s['t']
            for j in range(n):
                lt = t - j * 0.15
                s['on'][j] = lt >= 0 and not (0.03 <= lt < 0.06 or 0.09 <= lt < 0.11)
            if t >= (n - 1) * 0.15 + 0.12:
                s['mode'] = 'on'
                s['on'] = [True] * n
                s['halo'] = True
        elif m == 'ambient' or m == 'dying':
            for j in range(n):
                s['tim'][j] -= dt
                if s['tim'][j] <= 0:
                    s['tim'][j] = rng.uniform(0.02, 0.07)
                    s['on'][j] = rng.random() > 0.45
                    s['b'][j] = rng.uniform(0.3, 1.0)
            if m == 'ambient' and s['t'] >= 0.3:
                s['mode'] = 'on'
                s['on'] = [True] * n
                s['b'] = [1.0] * n
            elif m == 'dying' and s['t'] >= 0.5:
                s['mode'] = 'off'
                s['on'] = [False] * n
                s['halo'] = False


def _spawn_sparks(i):
    g = SIGNS[i]
    cx, cy, cz = g['C']
    u0, v0, u1, _ = g['bounds']
    ux, uy = ((1.0, 0.0) if g['blade'] else (0.0, -g['side']))
    for _ in range(20):
        u = rng.uniform(u0, u1)
        world['sparks'].append([cx + ux * u, cy + uy * u, cz + v0,
                                rng.uniform(-80, 80), rng.uniform(-80, 80), rng.uniform(0, 120), 0.0])


def _update_sparks(dt):
    keep = []
    for p in world['sparks']:
        p[6] += dt
        if p[6] >= 1.2:
            continue
        p[5] -= 980.0 * dt
        p[0] += p[3] * dt
        p[1] += p[4] * dt
        p[2] += p[5] * dt
        g = 0.0 if -250 < p[0] < 250 else 15.0
        if p[2] < g:
            p[2] = g
            p[5] = -p[5] * 0.3
        keep.append(p)
    world['sparks'] = keep


PAN = (548.0, -60.0, 103.0)


def _update_bar(dt):
    b = world['bar']
    b['t'] += dt
    b['bt'] += dt
    st = b['state']
    if st == 'opening':
        b['step_t'] += dt
        while b['step_t'] >= 0.17 and b['level'] < 10:
            b['step_t'] -= 0.17
            b['level'] += 1
            b['bt'] = 0.0
        if b['level'] >= 10 and b['bt'] > 0.3:
            b['state'], b['t'] = 'lights', 0.0
    elif st == 'lights':
        t = b['t']
        b['tubes'] = 1.0 if (t < 0.08 or 0.2 <= t < 0.3 or t >= 0.5) else 0.0
        if t >= 0.5:
            b['fan_t'] = 360.0
        if t >= 0.8:
            b['cook'] = True
            b['state'] = 'open'
    elif st == 'closing':
        t = b['t']
        if t >= 0.4:
            b['tubes'] = 0.0
        if t >= 0.8:
            b['step_t'] += dt
            while b['step_t'] >= 0.17 and b['level'] > 0:
                b['step_t'] -= 0.17
                b['level'] -= 1
                b['bt'] = 0.0
            if b['level'] <= 0:
                b['state'] = 'closed'

    a = 1.2 * dt
    b['fan'] += (a if a < 1 else 1) * (b['fan_t'] - b['fan'])
    if b['fan_t'] == 0.0 and b['fan'] < 2.0:
        b['fan'] = 0.0
    b['fan_ang'] = (b['fan_ang'] + b['fan'] * dt) % 360.0

    if b['cook']:
        b['cook_t'] += dt
        b['toss'] += dt
        if b['toss'] >= 1.5:
            b['toss'] -= 1.5
            for _ in range(5):
                b['food'].append([PAN[0], PAN[1] + rng.uniform(-6, 6), PAN[2] + 3,
                                  rng.uniform(-25, 15), rng.uniform(-20, 20), rng.uniform(170, 230)])
        b['steam_acc'] += dt
        while b['steam_acc'] >= 0.08:
            b['steam_acc'] -= 0.08
            b['steam'].append([PAN[0] + rng.uniform(-10, 10), PAN[1] + rng.uniform(-10, 10), PAN[2] + 5,
                               0.0, rng.uniform(-12, 12)])
    food = []
    for f in b['food']:
        f[5] -= 600.0 * dt
        f[0] += f[3] * dt; f[1] += f[4] * dt; f[2] += f[5] * dt
        if not (f[2] < PAN[2] + 3 and f[5] < 0):
            food.append(f)
    b['food'] = food
    steam = []
    for s in b['steam']:
        s[3] += dt
        if s[3] < 1.0:
            s[2] += 40.0 * dt
            s[1] += s[4] * dt
            steam.append(s)
    b['steam'] = steam


def _open_height():
    b = world['bar']
    h = b['level'] * 25.0
    bt = b['bt']
    if bt < 0.4:
        h += 5.0 * math.exp(-bt * 10) * math.sin(bt * 40)
    return max(0.0, min(250.0, h))


def interior_light():
    return world['bar']['tubes']


# ================================================================ drawing: sky, ground
def draw_sky(colors):
    top, hor = colors
    mid = gfx.lerp3(hor, top, 0.45)
    R, Z1, Z2 = 2500.0, 700.0, 3000.0
    glBegin(GL_QUADS)
    for (ax, ay), (bx, by) in (((-R, R), (R, R)), ((R, R), (R, -R)), ((R, -R), (-R, -R)), ((-R, -R), (-R, R))):
        col(*hor); V(ax, ay, -200); V(bx, by, -200)
        col(*mid); V(bx, by, Z1); V(ax, ay, Z1)
        col(*mid); V(ax, ay, Z1); V(bx, by, Z1)
        col(*top); V(bx, by, Z2); V(ax, ay, Z2)
    col(*top)
    V(-R, -R, Z2); V(R, -R, Z2); V(R, R, Z2); V(-R, R, Z2)
    glEnd()


def draw_ground(wetness):
    dawn = timefx.dawn_f()
    rd = gfx.mul3(gfx.lerp3(ROAD, (0.16, 0.16, 0.18), dawn * 0.6), 1.0 - 0.4 * wetness)
    wk = gfx.mul3(gfx.lerp3(WALK, (0.26, 0.26, 0.28), dawn * 0.6), 1.0 - 0.3 * wetness)
    L = 2400.0
    glBegin(GL_QUADS)
    col(0.025, 0.025, 0.03)
    V(-L, -L, 0); V(L, -L, 0); V(L, L, 0); V(-L, L, 0)
    col(*rd)
    V(-250, -L, 0); V(250, -L, 0); V(250, L, 0); V(-250, L, 0)
    # lamp light pools, clipped to the road
    if world['set']['lamps_on']:
        for lx, ly in LAMPS:
            s = 1 if lx > 0 else -1
            cx = lx - s * 55
            for k in range(8):
                a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
                x0 = max(-250.0, min(250.0, cx + math.cos(a0) * 150))
                x1 = max(-250.0, min(250.0, cx + math.cos(a1) * 150))
                col(rd[0] + 0.10, rd[1] + 0.075, rd[2] + 0.04)
                V(cx, ly, 0); V(cx, ly, 0)
                col(*rd)
                V(x0, ly + math.sin(a0) * 150, 0); V(x1, ly + math.sin(a1) * 150, 0)
    # lane markings
    col(0.30, 0.26, 0.10, 1.0 - 0.3 * wetness)
    y = -L
    while y < L:
        V(-4, y, 0); V(4, y, 0); V(4, y + 100, 0); V(-4, y + 100, 0)
        y += 220
    col(0.17, 0.17, 0.18, 1.0 - 0.3 * wetness)
    for x in (-236, 228):
        V(x, -L, 0); V(x + 8, -L, 0); V(x + 8, L, 0); V(x, L, 0)
    # kerbs and sidewalks
    for s in (1, -1):
        col(0.17, 0.17, 0.18)
        V(s * 250, -L, 0); V(s * 250, L, 0); V(s * 250, L, 15); V(s * 250, -L, 15)
        col(*wk)
        V(s * 250, -L, 15); V(s * 450, -L, 15); V(s * 450, L, 15); V(s * 250, L, 15)
        col(wk[0] * 0.7, wk[1] * 0.7, wk[2] * 0.7)
        y = -900
        while y <= 900:
            V(s * 252, y - 1.5, 15); V(s * 448, y - 1.5, 15); V(s * 448, y + 1.5, 15); V(s * 252, y + 1.5, 15)
            y += 100
    glEnd()
    _draw_far_blocks()


def _draw_far_blocks():
    glBegin(GL_QUADS)
    for side, ya, yb, H, wins in FAR_BLOCKS:
        x = side * 450.0
        col(0.035, 0.035, 0.045)
        V(x, ya, 0); V(x, yb, 0); V(x, yb, H); V(x, ya, H)
        x2 = x - side * 1.0
        for wy, wz, f in wins:
            col(WARM[0] * f, WARM[1] * f, WARM[2] * f)
            V(x2, wy - 18, wz); V(x2, wy + 18, wz); V(x2, wy + 18, wz + 60); V(x2, wy - 18, wz + 60)
    glEnd()


# ================================================================ drawing: facades
def _draw_facade(bi, reflect=False):
    b = BUILDINGS[bi]
    side, y0, y1, H = b['side'], b['y0'], b['y1'], b['H']
    x = side * 450.0
    xw = side * 449.0
    dawn = timefx.dawn_f()
    base = gfx.lerp3(b['base'], (0.24, 0.25, 0.30), dawn * 0.7)
    ex = gfx.eye()[0]
    glBegin(GL_QUADS)
    if not reflect:
        for (ys, zlow, dirn) in b['slabs']:
            col(base[0] * 0.55, base[1] * 0.55, base[2] * 0.6)
            V(x, ys, zlow); V(x + side * 250, ys, zlow); V(x + side * 250, ys, H); V(x, ys, H)
        lo, hi = gfx.mul3(base, 0.7), gfx.mul3(base, 1.15)
        if b['bar']:
            _facade_rect(x, y0, OPEN_Y0, 15, OPEN_Z1, lo, base, OPEN_Z1 / H)
            _facade_rect(x, OPEN_Y1, y1, 15, OPEN_Z1, lo, base, OPEN_Z1 / H)
            _facade_rect(x, y0, y1, OPEN_Z1, H, gfx.lerp3(lo, hi, OPEN_Z1 / H), hi, 1.0)
        else:
            _facade_rect(x, y0, y1, 15, H, lo, hi, 1.0)
        # cornice
        col(base[0] * 1.5, base[1] * 1.5, base[2] * 1.5)
        V(xw, y0, H - 18); V(xw, y1, H - 18); V(xw, y1, H); V(xw, y0, H)
        # ground-floor shopfront
        if b['shop']:
            sy0, sy1 = y0 + 30, y1 - 30
            if b['shop'] == 'shutter':
                for k in range(9):
                    z = 25 + k * 24
                    col(0.13 + 0.03 * (k % 2), 0.13 + 0.03 * (k % 2), 0.14 + 0.03 * (k % 2))
                    V(xw, sy0, z); V(xw, sy1, z); V(xw, sy1, z + 24); V(xw, sy0, z + 24)
            else:
                c = (0.03, 0.03, 0.04) if b['shop'] == 'glass' else (0.24, 0.18, 0.10)
                col(*c)
                V(xw, sy0, 25); V(xw, sy1, 25); V(xw, sy1, 240); V(xw, sy0, 240)
                col(base[0] * 0.5, base[1] * 0.5, base[2] * 0.5)
                ym = (sy0 + sy1) / 2
                V(xw - side, ym - 3, 25); V(xw - side, ym + 3, 25); V(xw - side, ym + 3, 240); V(xw - side, ym - 3, 240)
    # windows: all of them normally, only lit ones in the reflection pass
    for (wa, wb, za, zb, lit, rgb) in b['wins']:
        if reflect and not lit:
            continue
        col(*rgb)
        V(xw, wa, za); V(xw, wb, za); V(xw, wb, zb); V(xw, wa, zb)
        if lit and not reflect:
            col(rgb[0] * 0.55, rgb[1] * 0.5, rgb[2] * 0.45)
            V(xw - side * 0.5, wa, za + 40); V(xw - side * 0.5, wb, za + 40); V(xw - side * 0.5, wb, zb); V(xw - side * 0.5, wa, zb)
    glEnd()
    if b['bar'] and not reflect:
        _draw_shutter_and_box()
    for si in FLAT_SIGNS_ON.get(bi, ()):
        draw_sign(si)


def _facade_rect(x, ya, yb, za, zb, c0, c1, _f):
    col(*c0); V(x, ya, za); V(x, yb, za)
    col(*c1); V(x, yb, zb); V(x, ya, zb)


def _draw_shutter_and_box():
    h = _open_height()
    zb = OPEN_Z0 + h
    x = 447.0
    if zb < OPEN_Z1:
        glBegin(GL_QUADS)
        for i in range(12):
            z0 = zb + i * 25.0
            if z0 >= OPEN_Z1:
                break
            z1 = min(z0 + 25.0, OPEN_Z1)
            s = 0.30 if i % 2 == 0 else 0.22
            col(s * 0.8, s * 0.82, s * 0.86)
            V(x, OPEN_Y0, z0); V(x, OPEN_Y1, z0)
            col(s * 1.1, s * 1.12, s * 1.15)
            V(x, OPEN_Y1, z1); V(x, OPEN_Y0, z1)
        if zb > OPEN_Z0 + 0.5:
            col(0.10, 0.10, 0.11)
            V(x - 0.5, OPEN_Y0, zb); V(x - 0.5, OPEN_Y1, zb); V(x - 0.5, OPEN_Y1, zb + 5); V(x - 0.5, OPEN_Y0, zb + 5)
        glEnd()
    # roll box: a capped cylinder along y above the opening
    gfx.push()
    gfx.translate(428.0, OPEN_Y0 - 10, OPEN_Z1 + 22)
    gfx.rotate(-90, 1, 0, 0)
    col(0.20, 0.20, 0.22)
    gfx.capped_cylinder(25, 25, OPEN_Y1 - OPEN_Y0 + 20, 12)
    gfx.pop()


# ================================================================ drawing: signs
def _sign_frame(g):
    """Return (C, U, N) for the sign in world space, facing the eye."""
    cx, cy, cz = g['C']
    if g['blade']:
        if gfx.eye()[1] < cy:
            return (cx, cy - 1.0, cz), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)
        return (cx, cy + 1.0, cz), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    s = g['side']
    return (cx, cy, cz), (0.0, -s, 0.0), (-s, 0.0, 0.0)


def draw_sign(i):
    g = SIGNS[i]
    st = world['signs'][i]
    (cx, cy, cz), (ux, uy, _), (nx, ny, _) = _sign_frame(g)
    r, gg, bb = g['color']
    cr, cg, cb = r * 0.75 + 0.25, gg * 0.75 + 0.25, bb * 0.75 + 0.25
    u0, v0, u1, v1 = g['bounds']
    glBegin(GL_QUADS)
    if g['blade']:
        m = 14.0
        col(0.04, 0.04, 0.05)
        _rect(cx, cy, cz, ux, uy, nx, ny, u0 - m, v0 - m, u1 + m, v1 + m, 0.0)
        col(r * 0.35, gg * 0.35, bb * 0.35)
        _rect(cx, cy, cz, ux, uy, nx, ny, u0 - m, v1 + m - 3, u1 + m, v1 + m, 0.2)
        _rect(cx, cy, cz, ux, uy, nx, ny, u0 - m, v0 - m, u1 + m, v0 - m + 3, 0.2)
    n_on = sum(st['on'])
    if st['halo'] and n_on:
        col(r, gg, bb, 0.07)
        _rect(cx, cy, cz, ux, uy, nx, ny, u0 - 22, v0 - 22, u1 + 22, v1 + 22, 0.5)
        pad = g['cs'] * 0.55
        for j, (a0, b0, a1, b1) in enumerate(g['strokes']):
            if st['on'][j]:
                col(r, gg, bb, 0.25 * st['b'][j])
                _rect(cx, cy, cz, ux, uy, nx, ny, a0 - pad, b0 - pad, a1 + pad, b1 + pad, 1.0)
    if n_on:
        for j, (a0, b0, a1, b1) in enumerate(g['strokes']):
            if st['on'][j]:
                col(cr, cg, cb, st['b'][j])
                _rect(cx, cy, cz, ux, uy, nx, ny, a0, b0, a1, b1, 2.0)
    elif not g['blade']:
        col(0.07, 0.07, 0.075)           # dead tubes still show faintly
        for (a0, b0, a1, b1) in g['strokes']:
            _rect(cx, cy, cz, ux, uy, nx, ny, a0, b0, a1, b1, 2.0)
    glEnd()


def _rect(cx, cy, cz, ux, uy, nx, ny, a0, b0, a1, b1, off):
    bx, by = cx + nx * off, cy + ny * off
    V(bx + ux * a0, by + uy * a0, cz + b0)
    V(bx + ux * a1, by + uy * a1, cz + b0)
    V(bx + ux * a1, by + uy * a1, cz + b1)
    V(bx + ux * a0, by + uy * a0, cz + b1)


# ================================================================ drawing: street furniture
def _draw_lamp(i, reflect=False):
    lx, ly = LAMPS[i]
    s = 1 if lx > 0 else -1
    on = world['set']['lamps_on']
    gfx.push()
    gfx.translate(lx, ly, 15)
    col(0.13, 0.13, 0.14)
    gfx.capped_cylinder(6, 4, 440, 8)
    gfx.translate(-s * 30, 0, 436)
    gfx.box(64, 6, 6, (0.13, 0.13, 0.14))
    gfx.pop()
    hx, hz = lx - s * 58, 445.0
    if on:
        glBegin(GL_QUADS)
        col(1.0, 0.8, 0.5, 0.1)
        gfx.glow(hx, ly, hz - 4, 40)
        col(1.0, 0.8, 0.5, 0.22)
        gfx.glow(hx, ly, hz - 4, 24)
        glEnd()
    gfx.push()
    gfx.translate(hx, ly, hz)
    if on:
        col(1.0, 0.88, 0.62)
    else:
        col(0.16, 0.16, 0.17)
    gfx.scale(1, 1, 0.7)
    gfx.sphere(14, 10, 6)
    gfx.pop()


def _draw_cart(i):
    cx, cy, c = CARTS[i]
    gfx.push()
    gfx.translate(cx, cy, 15)
    for wy in (-45, 45):           # wheels
        gfx.push()
        gfx.translate(-34, wy, 18)
        gfx.scale(0.25, 1, 1)
        col(0.05, 0.05, 0.05)
        gfx.sphere(18, 10, 6)
        gfx.pop()
    gfx.push(); gfx.translate(0, 0, 18); gfx.box(62, 135, 75, c); gfx.pop()
    gfx.push(); gfx.translate(0, 0, 93); gfx.box(74, 148, 5, (0.22, 0.18, 0.14)); gfx.pop()
    for py in (-66, 66):
        gfx.push(); gfx.translate(28, py, 98); gfx.box(4, 4, 100, (0.12, 0.12, 0.12)); gfx.pop()
    gfx.push(); gfx.translate(5, 0, 198); gfx.box(92, 160, 7, gfx.mul3(c, 1.5)); gfx.pop()
    gfx.push()
    gfx.translate(-5, 30, 98)
    col(0.35, 0.35, 0.37)
    gfx.capped_cylinder(16, 15, 28, 10)
    gfx.pop()
    gfx.pop()
    # paper lantern
    lx, ly, lz = cx + 30, cy - 50, 15 + 170
    glBegin(GL_QUADS)
    col(1.0, 0.55, 0.25, 0.18)
    gfx.glow(lx, ly, lz, 20)
    glEnd()
    gfx.push()
    gfx.translate(lx, ly, lz)
    gfx.scale(1, 1, 1.3)
    col(1.0, 0.6, 0.3)
    gfx.sphere(9, 8, 6)
    gfx.pop()


def _draw_stool(i):
    x, y = STOOLS[i]
    gfx.push()
    gfx.translate(x, y, 15)
    col(0.18, 0.18, 0.19)
    gfx.cylinder(4, 4, 62, 6)
    gfx.translate(0, 0, 66)
    gfx.scale(1, 1, 0.35)
    col(0.42, 0.08, 0.07)
    gfx.sphere(16, 10, 6)
    gfx.pop()


# ================================================================ drawing: snack bar interior
def _lf():
    return 0.12 + 0.88 * world['bar']['tubes']


def _draw_shell():
    ex, ey, ez = gfx.eye()
    L = _lf()
    wall = gfx.mul3((0.42, 0.47, 0.38), L)
    glBegin(GL_QUADS)
    if ex < BACK_X:
        col(*wall)
        V(BACK_X, OPEN_Y0, OPEN_Z0); V(BACK_X, OPEN_Y1, OPEN_Z0)
        col(*gfx.mul3(wall, 1.15))
        V(BACK_X, OPEN_Y1, OPEN_Z1); V(BACK_X, OPEN_Y0, OPEN_Z1)
    if ey > OPEN_Y0:
        col(*gfx.mul3(wall, 0.8))
        V(450, OPEN_Y0, OPEN_Z0); V(BACK_X, OPEN_Y0, OPEN_Z0); V(BACK_X, OPEN_Y0, OPEN_Z1); V(450, OPEN_Y0, OPEN_Z1)
    if ey < OPEN_Y1:
        col(*gfx.mul3(wall, 0.8))
        V(450, OPEN_Y1, OPEN_Z0); V(BACK_X, OPEN_Y1, OPEN_Z0); V(BACK_X, OPEN_Y1, OPEN_Z1); V(450, OPEN_Y1, OPEN_Z1)
    if ez < OPEN_Z1:
        col(*gfx.mul3((0.36, 0.40, 0.34), L))
        V(450, OPEN_Y0, OPEN_Z1); V(BACK_X, OPEN_Y0, OPEN_Z1); V(BACK_X, OPEN_Y1, OPEN_Z1); V(450, OPEN_Y1, OPEN_Z1)
    if ez > OPEN_Z0:
        col(*gfx.mul3((0.26, 0.26, 0.24), L))
        V(450, OPEN_Y0, OPEN_Z0 + 0.5); V(BACK_X, OPEN_Y0, OPEN_Z0 + 0.5); V(BACK_X, OPEN_Y1, OPEN_Z0 + 0.5); V(450, OPEN_Y1, OPEN_Z0 + 0.5)
    if ex < BACK_X:
        # menu board with glowing lines
        x = BACK_X - 1
        col(0.05, 0.05, 0.05)
        V(x, -130, 150); V(x, 30, 150); V(x, 30, 240); V(x, -130, 240)
        col(*gfx.mul3(AMBER, 0.3 + 0.7 * world['bar']['tubes']))
        for k, w in enumerate((120, 90, 135, 70)):
            z = 225 - k * 19
            V(x - 1, -120, z); V(x - 1, -120 + w, z); V(x - 1, -120 + w, z + 6); V(x - 1, -120, z + 6)
    glEnd()
    if ex < BACK_X:
        _draw_wall_clock(L)


def _draw_wall_clock(L):
    cy, cz = 85.0, 200.0
    gfx.push()
    gfx.translate(BACK_X - 1, cy, cz)
    gfx.scale(0.05, 1, 1)
    col(0.85 * L + 0.1, 0.85 * L + 0.1, 0.8 * L + 0.1)
    gfx.sphere(30, 14, 8)
    gfx.pop()
    hour, minute = timefx.clock_hands()
    x = BACK_X - 3.5
    glBegin(GL_QUADS)
    col(0.05, 0.05, 0.05)
    for ang, ln, w in ((hour, 16.0, 2.4), (minute, 25.0, 1.5)):
        a = math.radians(ang)
        dy, dz = -math.sin(a), math.cos(a)       # clockwise as seen from the street
        py, pz = dz * w, -dy * w
        V(x, cy - py, cz - pz); V(x, cy + py, cz + pz)
        V(x, cy + dy * ln + py, cz + dz * ln + pz); V(x, cy + dy * ln - py, cz + dz * ln - pz)
    glEnd()


def _draw_tubes():
    on = world['bar']['tubes'] > 0.5
    z = OPEN_Z1 - 3
    glBegin(GL_QUADS)
    for x in (505.0, 590.0):
        if on:
            col(0.9, 1.0, 0.9, 0.25)
            V(x - 14, -125, z); V(x + 14, -125, z); V(x + 14, 125, z); V(x - 14, 125, z)
            col(0.9, 1.0, 0.9)
        else:
            col(0.15, 0.16, 0.15)
        V(x - 4, -115, z - 1); V(x + 4, -115, z - 1); V(x + 4, 115, z - 1); V(x - 4, 115, z - 1)
    glEnd()


def _draw_fan():
    b = world['bar']
    L = _lf()
    gfx.push()
    gfx.translate(560, 40, OPEN_Z1 - 30)
    col(0.2 * L, 0.2 * L, 0.2 * L)
    gfx.cylinder(3, 3, 30, 6)
    gfx.rotate(b['fan_ang'], 0, 0, 1)
    for k in range(4):
        gfx.push()
        gfx.rotate(k * 90, 0, 0, 1)
        gfx.translate(0, 38, -1)
        gfx.box(13, 64, 2, gfx.mul3((0.30, 0.28, 0.24), L))
        gfx.pop()
    gfx.translate(0, 0, -6)
    col(0.25 * L, 0.25 * L, 0.25 * L)
    gfx.scale(1, 1, 0.6)
    gfx.sphere(8, 8, 5)
    gfx.pop()


def _draw_stove():
    b = world['bar']
    L = _lf()
    gfx.push()
    gfx.translate(545, -60, 15)
    gfx.box(50, 90, 85, gfx.mul3((0.30, 0.31, 0.32), L))
    gfx.pop()
    jig = 4.0 * math.sin(b['cook_t'] * 6.0) if b['cook'] else 0.0
    gfx.push()
    gfx.translate(PAN[0] + jig, PAN[1], PAN[2] - 2)
    col(0.08, 0.08, 0.09)
    gfx.capped_cylinder(16, 18, 5, 10)
    gfx.translate(22, 0, 3)
    gfx.box(24, 4, 3, (0.08, 0.08, 0.09))
    gfx.pop()
    if b['food']:
        col(0.95, 0.75, 0.35)
        gfx.points(b['food'], 4)
    if b['steam']:
        glPointSize(3)
        glBegin(GL_POINTS)
        for s in b['steam']:
            col(0.8, 0.82, 0.8, 0.55 * (1.0 - s[3]))
            V(s[0], s[1], s[2])
        glEnd()


def _draw_cook():
    b = world['bar']
    L = _lf()
    t = b['cook_t']
    work = -55 + 18 * math.sin(t * 6.0) if b['cook'] else -10
    white = gfx.mul3((0.62, 0.62, 0.58), L)
    crowd.draw_figure(600, -60, 15, 90, 0.0, white, gfx.mul3((0.25, 0.30, 0.32), L),
                      swing=0.0, arm_angles={1: work, -1: -20}, hat=white,
                      skin=gfx.mul3(crowd.SKIN, 0.4 + 0.6 * L))


def _draw_prep():
    L = _lf()
    gfx.push()
    gfx.translate(560, 85, 15)
    gfx.box(60, 100, 95, gfx.mul3((0.32, 0.30, 0.27), L))
    gfx.pop()
    for k, (by, c) in enumerate(((60, (0.7, 0.68, 0.6)), (95, (0.55, 0.15, 0.12)), (118, (0.7, 0.68, 0.6)))):
        gfx.push()
        gfx.translate(560, by, 112)
        gfx.scale(1, 1, 0.5)
        col(*gfx.mul3(c, L))
        gfx.sphere(10, 8, 4)
        gfx.pop()


def _draw_counter():
    L = 0.45 + 0.55 * world['bar']['tubes']
    gfx.push()
    gfx.translate(480, 0, 15)
    gfx.box(50, 280, 88, gfx.mul3((0.30, 0.17, 0.10), L))
    gfx.translate(-4, 0, 88)
    gfx.box(62, 292, 5, gfx.mul3((0.55, 0.40, 0.26), L))
    gfx.pop()


def _reflect_opening():
    """Reflection of the snack bar's interior light in the wet sidewalk."""
    if _open_height() <= 0.5:
        return
    L = world['bar']['tubes']
    top = OPEN_Z0 + _open_height()
    glBegin(GL_QUADS)
    col(0.55 * L + 0.05, 0.6 * L + 0.05, 0.5 * L + 0.05)
    V(450, OPEN_Y0, OPEN_Z0); V(450, OPEN_Y1, OPEN_Z0); V(450, OPEN_Y1, top); V(450, OPEN_Y0, top)
    glEnd()


# ================================================================ drawables
def drawables():
    """(x, y, z, draw_fn, reflective, group). reflective may be a function that
    draws the reflected version (e.g. only the lit windows of a facade)."""
    out = []
    for bi, b in enumerate(BUILDINGS):
        out.append((b['side'] * 450.0, (b['y0'] + b['y1']) / 2, 300.0,
                    (lambda bi=bi: _draw_facade(bi)),
                    (lambda bi=bi: _draw_facade(bi, True)), 'facade'))
    for i, g in enumerate(SIGNS):
        if g['blade']:
            out.append((g['C'][0], g['C'][1], g['C'][2], (lambda i=i: draw_sign(i)), True, 'street'))
    for i in range(len(LAMPS)):
        out.append((LAMPS[i][0], LAMPS[i][1], 200.0, (lambda i=i: _draw_lamp(i)), True, 'street'))
    for i in range(len(CARTS)):
        out.append((CARTS[i][0], CARTS[i][1], 100.0, (lambda i=i: _draw_cart(i)), False, 'street'))
    for i in range(len(STOOLS)):
        out.append((STOOLS[i][0], STOOLS[i][1], 50.0, (lambda i=i: _draw_stool(i)), False, 'street'))
    if _open_height() > 0.5:
        out.append((640.0, 0.0, 140.0, _draw_shell, False, 'shell'))
        out.append((550.0, 0.0, 262.0, _draw_tubes, False, 'interior'))
        out.append((560.0, 40.0, 240.0, _draw_fan, False, 'interior'))
        out.append((545.0, -60.0, 60.0, _draw_stove, False, 'interior'))
        out.append((600.0, -60.0, 90.0, _draw_cook, False, 'interior'))
        out.append((560.0, 85.0, 60.0, _draw_prep, False, 'interior'))
        out.append((480.0, 0.0, 60.0, _draw_counter, _reflect_opening, 'interior'))
    else:
        out.append((480.0, 0.0, 60.0, (lambda: None), False, 'interior'))
    return out


def draw_particles():
    """Sparks from failing signs (drawn with the rain, layer 5)."""
    sp = world['sparks']
    if not sp:
        return
    glPointSize(3)
    glBegin(GL_POINTS)
    for p in sp:
        col(1.0, 0.8, 0.4, 1.0 - p[6] / 1.2)
        V(p[0], p[1], p[2])
    glEnd()
