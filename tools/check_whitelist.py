"""Fail if any gl/glu/glut function or constant outside PRD section 2 appears in night_shoot/,
or if glBegin is called with anything but GL_QUADS / GL_POINTS.

Usage:  python tools/check_whitelist.py [folder]
"""
import os
import re
import sys

FUNCS = {
    'glColor3f', 'glMatrixMode', 'glPushMatrix', 'glPopMatrix', 'glLoadIdentity', 'glRasterPos2f',
    'glTranslatef', 'glScalef', 'glRotatef', 'glClear', 'glViewport', 'glPointSize', 'glBegin',
    'glVertex3f', 'glEnd',
    'gluOrtho2D', 'gluPerspective', 'gluLookAt', 'gluNewQuadric', 'gluCylinder', 'gluSphere',
    'glutInit', 'glutInitDisplayMode', 'glutInitWindowSize', 'glutInitWindowPosition',
    'glutCreateWindow', 'glutDisplayFunc', 'glutKeyboardFunc', 'glutSpecialFunc', 'glutMouseFunc',
    'glutIdleFunc', 'glutMainLoop', 'glutPostRedisplay', 'glutSwapBuffers', 'glutSolidCube',
    'glutBitmapCharacter',
}
CONSTS = {
    'GL_PROJECTION', 'GL_MODELVIEW', 'GL_COLOR_BUFFER_BIT', 'GL_DEPTH_BUFFER_BIT', 'GL_QUADS',
    'GL_POINTS', 'GLUT_DOUBLE', 'GLUT_RGB', 'GLUT_DEPTH', 'GLUT_BITMAP_HELVETICA_18',
    'GLUT_KEY_UP', 'GLUT_KEY_DOWN', 'GLUT_KEY_LEFT', 'GLUT_KEY_RIGHT',
}
NAME = re.compile(r'\b(glu?t?[A-Z]\w*|GLU?T?_[A-Z0-9_]+)\b')
BEGIN = re.compile(r'\bglBegin\s*\(\s*([^)]*)\)')


def strip_comments(line):
    out, q = [], None
    for i, ch in enumerate(line):
        if q:
            if ch == q and line[i - 1] != '\\':
                q = None
        elif ch in '"\'':
            q = ch
        elif ch == '#':
            break
        out.append(ch)
    return ''.join(out)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'night_shoot')
    bad = []
    for dirpath, _, files in os.walk(root):
        for fn in sorted(files):
            if not fn.endswith('.py'):
                continue
            path = os.path.join(dirpath, fn)
            in_doc = False
            with open(path, encoding='utf-8') as f:
                for n, raw in enumerate(f, 1):
                    if raw.count('"""') % 2 == 1:
                        in_doc = not in_doc
                        continue
                    if in_doc:
                        continue
                    line = strip_comments(raw)
                    for m in NAME.finditer(line):
                        name = m.group(1)
                        if name not in FUNCS and name not in CONSTS:
                            bad.append('%s:%d: %s is not on the whitelist' % (path, n, name))
                    for m in BEGIN.finditer(line):
                        arg = m.group(1).strip()
                        if arg not in ('GL_QUADS', 'GL_POINTS'):
                            bad.append('%s:%d: glBegin(%s) - only GL_QUADS or GL_POINTS allowed' % (path, n, arg))
    if bad:
        print('\n'.join(bad))
        print('FAIL: %d problem(s)' % len(bad))
        sys.exit(1)
    print('OK: only whitelisted gl/glu/glut names used in', root)


if __name__ == '__main__':
    main()
