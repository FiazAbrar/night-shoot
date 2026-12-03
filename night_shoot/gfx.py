"""gfx: shared base helpers and shared state (Member 1).

Everything that is drawn goes through col(), so colour grading, reflections,
ghost trails, flicker and time of day only ever change multipliers.

Also tracks a copy of the model matrix in Python (push/pop/translate/rotate/
scale) so draw_box() can skip faces turned away from the camera. That is how
boxes draw correctly with no depth test.

Shared state lives here so every module sees the same objects:
    world : every piece of simulation state (deep-copied by the recorder)
    cam   : camera state (deep-copied by the recorder)
    rng   : the one seeded random generator
"""
import math
import random

import OpenGL
OpenGL.ERROR_CHECKING = False  # PyOpenGL speed flag; not a GL call
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

rng = random.Random(423)
world = {}
cam = {}

_tint = [1.0, 1.0, 1.0]
_gk = [1.0]
_eye = [0.0, -800.0, 400.0]
_quadric = [None]

V = glVertex3f


def init():
    """Create the one quadric, once, after the window exists."""
    _quadric[0] = gluNewQuadric()


# ---------------------------------------------------------------- colour
def set_tint(rgb):
    _tint[0], _tint[1], _tint[2] = rgb


def set_global_k(k):
    _gk[0] = k


def set_eye(e):
    _eye[0], _eye[1], _eye[2] = e


def eye():
    return (_eye[0], _eye[1], _eye[2])


def col(r, g, b, k=1.0):
    """The only place a 3D colour is set: rgb x tint x global k x k."""
    m = _gk[0] * k
    r = r * _tint[0] * m
    g = g * _tint[1] * m
    b = b * _tint[2] * m
    glColor3f(r if r < 1.0 else 1.0, g if g < 1.0 else 1.0, b if b < 1.0 else 1.0)


def _raw(r, g, b):
    """Untinted colour, for the HUD only."""
    glColor3f(r, g, b)


def lerp3(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def mul3(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


# ---------------------------------------------------------------- tracked matrix
# Model-to-world affine transform: world = A * p + T (A is 3x3 row-major).
_A = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
_T = [0.0, 0.0, 0.0]
_stack = []


def reset_matrix():
    _A[:] = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
    _T[:] = [0.0, 0.0, 0.0]
    del _stack[:]


def push():
    glPushMatrix()
    _stack.append((_A[:], _T[:]))


def pop():
    glPopMatrix()
    a, t = _stack.pop()
    _A[:] = a
    _T[:] = t


def translate(x, y, z):
    glTranslatef(x, y, z)
    a = _A
    _T[0] += a[0] * x + a[1] * y + a[2] * z
    _T[1] += a[3] * x + a[4] * y + a[5] * z
    _T[2] += a[6] * x + a[7] * y + a[8] * z


def rotate(deg, ax, ay, az):
    glRotatef(deg, ax, ay, az)
    n = math.sqrt(ax * ax + ay * ay + az * az)
    ax, ay, az = ax / n, ay / n, az / n
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    C = 1.0 - c
    R = (c + ax * ax * C, ax * ay * C - az * s, ax * az * C + ay * s,
         ay * ax * C + az * s, c + ay * ay * C, ay * az * C - ax * s,
         az * ax * C - ay * s, az * ay * C + ax * s, c + az * az * C)
    a = _A[:]
    for i in range(3):
        a0, a1, a2 = a[i * 3], a[i * 3 + 1], a[i * 3 + 2]
        _A[i * 3] = a0 * R[0] + a1 * R[3] + a2 * R[6]
        _A[i * 3 + 1] = a0 * R[1] + a1 * R[4] + a2 * R[7]
        _A[i * 3 + 2] = a0 * R[2] + a1 * R[5] + a2 * R[8]


def scale(sx, sy, sz):
    glScalef(sx, sy, sz)
    _A[0] *= sx; _A[3] *= sx; _A[6] *= sx
    _A[1] *= sy; _A[4] *= sy; _A[7] *= sy
    _A[2] *= sz; _A[5] *= sz; _A[8] *= sz


def _faces(px, py, pz, nx, ny, nz):
    """True if the local face at p with normal n is turned toward the eye."""
    a = _A
    wx = a[0] * px + a[1] * py + a[2] * pz + _T[0]
    wy = a[3] * px + a[4] * py + a[5] * pz + _T[1]
    wz = a[6] * px + a[7] * py + a[8] * pz + _T[2]
    mx = a[0] * nx + a[1] * ny + a[2] * nz
    my = a[3] * nx + a[4] * ny + a[5] * nz
    mz = a[6] * nx + a[7] * ny + a[8] * nz
    return mx * (_eye[0] - wx) + my * (_eye[1] - wy) + mz * (_eye[2] - wz) > 0.0


# ---------------------------------------------------------------- primitives
def draw_box(w, d, h, top, front, side, k=1.0):
    """Box centred on x and y, from z=0 to z=h. Own colour per face:
    top (+z), front (+/-y), side (+/-x). Only camera-facing faces are drawn."""
    x0, x1 = -w * 0.5, w * 0.5
    y0, y1 = -d * 0.5, d * 0.5
    hz = h * 0.5
    glBegin(GL_QUADS)
    if _faces(0, 0, h, 0, 0, 1):
        col(top[0], top[1], top[2], k)
        V(x0, y0, h); V(x1, y0, h); V(x1, y1, h); V(x0, y1, h)
    elif _faces(0, 0, 0, 0, 0, -1):
        col(side[0] * 0.6, side[1] * 0.6, side[2] * 0.6, k)
        V(x0, y0, 0); V(x0, y1, 0); V(x1, y1, 0); V(x1, y0, 0)
    if _faces(0, y1, hz, 0, 1, 0):
        col(front[0], front[1], front[2], k)
        V(x0, y1, 0); V(x1, y1, 0); V(x1, y1, h); V(x0, y1, h)
    elif _faces(0, y0, hz, 0, -1, 0):
        col(front[0], front[1], front[2], k)
        V(x0, y0, 0); V(x0, y0, h); V(x1, y0, h); V(x1, y0, 0)
    if _faces(x1, 0, hz, 1, 0, 0):
        col(side[0], side[1], side[2], k)
        V(x1, y0, 0); V(x1, y0, h); V(x1, y1, h); V(x1, y1, 0)
    elif _faces(x0, 0, hz, -1, 0, 0):
        col(side[0], side[1], side[2], k)
        V(x0, y0, 0); V(x0, y1, 0); V(x0, y1, h); V(x0, y0, h)
    glEnd()


def box(w, d, h, rgb, k=1.0):
    """draw_box with the standard fake shading: top lightest, sides darkest."""
    r, g, b = rgb
    draw_box(w, d, h, (min(1, r * 1.25), min(1, g * 1.25), min(1, b * 1.25)),
             (r * 0.85, g * 0.85, b * 0.85), (r * 0.6, g * 0.6, b * 0.6), k)


def quad(p1, p2, p3, p4):
    glBegin(GL_QUADS)
    V(*p1); V(*p2); V(*p3); V(*p4)
    glEnd()


def points(lst, size):
    glPointSize(size)
    glBegin(GL_POINTS)
    for p in lst:
        V(p[0], p[1], p[2])
    glEnd()


def sphere(r, slices=10, stacks=8):
    gluSphere(_quadric[0], r, slices, stacks)


def cylinder(r1, r2, h, slices=10):
    gluCylinder(_quadric[0], r1, r2, h, slices, 1)


def capped_cylinder(r1, r2, h, slices=10):
    """gluCylinder has no ends, so cap it with two flattened spheres."""
    q = _quadric[0]
    gluCylinder(q, r1, r2, h, slices, 1)
    glPushMatrix()
    glScalef(1, 1, 0.01)
    gluSphere(q, r1, slices, 3)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(0, 0, h)
    glScalef(1, 1, 0.01)
    gluSphere(q, r2, slices, 3)
    glPopMatrix()


def billboard(cx, cy, cz, s, rot45=False):
    """Emit (inside glBegin(GL_QUADS)) a square of half-size s facing the eye
    in the xy-plane, with z as up. rot45 gives a diamond."""
    dx, dy = cx - _eye[0], cy - _eye[1]
    n = math.sqrt(dx * dx + dy * dy) or 1.0
    rx, ry = -dy / n, dx / n
    if rot45:
        V(cx - rx * s, cy - ry * s, cz); V(cx, cy, cz - s)
        V(cx + rx * s, cy + ry * s, cz); V(cx, cy, cz + s)
    else:
        V(cx - rx * s, cy - ry * s, cz - s); V(cx + rx * s, cy + ry * s, cz - s)
        V(cx + rx * s, cy + ry * s, cz + s); V(cx - rx * s, cy - ry * s, cz + s)


_OCT = [(math.cos(math.radians(22.5 + 45 * i)), math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]


def glow(cx, cy, cz, r):
    """Emit (inside glBegin(GL_QUADS)) an eye-facing octagon of radius r,
    built from three quads."""
    dx, dy = cx - _eye[0], cy - _eye[1]
    n = math.sqrt(dx * dx + dy * dy) or 1.0
    rx, ry = -dy / n * r, dx / n * r
    p = [(cx + rx * c, cy + ry * c, cz + r * s) for c, s in _OCT]
    for a, b, c, d in ((0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)):
        V(*p[a]); V(*p[b]); V(*p[c]); V(*p[d])


# ---------------------------------------------------------------- HUD
def draw_text(x, y, text, rgb=(1, 1, 1), font=GLUT_BITMAP_HELVETICA_18):
    """The template's draw_text, edited to take a colour."""
    _raw(*rgb)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def hud_begin():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()


def hud_end():
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def hud_rect(x0, y0, x1, y1, rgb):
    """Screen-space rectangle; call between hud_begin() and hud_end()."""
    _raw(*rgb)
    glBegin(GL_QUADS)
    V(x0, y0, 0); V(x1, y0, 0); V(x1, y1, 0); V(x0, y1, 0)
    glEnd()
