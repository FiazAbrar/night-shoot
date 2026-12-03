"""timefx: in-world clock, time scale, step-print, freeze, time-lapse schedule, reset (Member 2).

The clock counts in-world minutes since 23:00 ('el'). One in-world minute
passes per second of world time, so 23:00 -> 06:00 (420 minutes) takes
7 minutes at 1x and 21 s at 20x.
"""
import set_world

from gfx import world

NIGHT_TOP, NIGHT_HOR = (0.02, 0.03, 0.08), (0.10, 0.06, 0.15)
DAWN_TOP, DAWN_HOR = (0.35, 0.45, 0.65), (0.95, 0.65, 0.45)

DAWN_START, DAWN_END = 330.0, 420.0          # 04:30 -> 06:00
SIGNS_OFF_START, SIGNS_OFF_END = 360.0, 405.0  # 05:00 -> 05:45
LAMPS_OFF = 390.0                            # 05:30
SHUTTER_CLOSE = 410.0                        # 05:50
SIGN_OFF_ORDER = (6, 2, 4, 1, 7, 3, 5, 0)   # the snack bar's own sign goes last


def init_state():
    world['time'] = {
        'el': 0.0, 'scale': 1.0, 'scale_t': 1.0, 'rate': 6.0,
        'frozen': False, 'lapse': False, 'sp': False, 'done': False,
        'signs_off': 0, 'lamps_off': False, 'shutter_closed': False,
    }


def handle_key(key, special):
    if special:
        return False
    t = world['time']
    if key == b' ':
        t['sp'] = not t['sp']
    elif key == b'f':
        if t['frozen']:
            t['frozen'] = False
            t['scale_t'] = 1.0
        else:
            t['frozen'] = True
            t['lapse'] = False
            t['scale_t'] = 0.0
        t['rate'] = 2.0
    elif key == b't':
        if t['frozen'] or not t['lapse']:
            t['frozen'] = False
            t['lapse'] = True
            t['scale_t'] = 20.0
        else:
            t['lapse'] = False
            t['scale_t'] = 1.0
        t['rate'] = 6.0
    else:
        return False
    return True


def update(dt_real):
    """Ease the time scale, advance the clock, fire the dawn schedule.
    Returns world dt."""
    t = world['time']
    a = t['rate'] * dt_real
    t['scale'] += (a if a < 1.0 else 1.0) * (t['scale_t'] - t['scale'])
    if t['scale_t'] == 0.0 and t['scale'] < 0.01:
        t['scale'] = 0.0
    dtw = dt_real * t['scale']

    if not t['done']:
        t['el'] += dtw
        if t['el'] >= DAWN_END:
            t['el'] = DAWN_END
            t['done'] = True
            t['lapse'] = False
            if not t['frozen']:
                t['scale_t'] = 1.0
                t['rate'] = 6.0

    el = t['el']
    n = len(SIGN_OFF_ORDER)
    while t['signs_off'] < n and el >= SIGNS_OFF_START + t['signs_off'] * (SIGNS_OFF_END - SIGNS_OFF_START) / (n - 1):
        set_world.sign_switch_off(SIGN_OFF_ORDER[t['signs_off']])
        t['signs_off'] += 1
    if not t['lamps_off'] and el >= LAMPS_OFF:
        t['lamps_off'] = True
        set_world.lamps_off()
    if not t['shutter_closed'] and el >= SHUTTER_CLOSE:
        t['shutter_closed'] = True
        set_world.shutter_close()
    return dtw


# ---------------------------------------------------------------- queries
def _clock_minutes():
    return (23 * 60 + world['time']['el']) % (24 * 60)


def clock_str():
    m = _clock_minutes()
    return '%02d:%02d' % (int(m // 60), int(m % 60))


def stamp_str():
    m = _clock_minutes()
    s = int(m * 60)
    return '%02d:%02d:%02d' % (s // 3600, (s // 60) % 60, s % 60)


def clock_hands():
    """(hour, minute) hand angles in degrees clockwise from 12."""
    m = _clock_minutes()
    return ((m / 60.0) % 12.0) * 30.0, (m % 60.0) * 6.0


def scale():
    return world['time']['scale']


def step_print_on():
    return world['time']['sp']


def frozen():
    return world['time']['frozen']


def dawn_f():
    f = (world['time']['el'] - DAWN_START) / (DAWN_END - DAWN_START)
    f = 0.0 if f < 0 else (1.0 if f > 1 else f)
    return f * f * (3 - 2 * f)


def sky_colors():
    f = dawn_f()
    return (tuple(NIGHT_TOP[i] + (DAWN_TOP[i] - NIGHT_TOP[i]) * f for i in range(3)),
            tuple(NIGHT_HOR[i] + (DAWN_HOR[i] - NIGHT_HOR[i]) * f for i in range(3)))


def reset():
    init_state()
