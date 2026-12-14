"""One-off: build_street.py = head of v1 (helpers, imports, pavement) + street_tail.py, with new constants."""
import sys
d = sys.argv[1]
v1 = open(f'{d}/build_street_v1.py', encoding='utf-8').read().splitlines(keepends=True)
head = ''.join(v1[:239])
tail = open(f'{d}/street_tail.py', encoding='utf-8').read()
old = head[head.index('STREET_W = 6.4'):head.index('# palette')]
head = head.replace(old, '''STREET_W = 6.4          # wall to wall
HALF = STREET_W / 2
STREET_END = 62.0
# the poster hangs off the right-hand building, close to the camera; 3:4 like the HTML board
PX, PY, PZ = 1.45, 3.4, 2.35
PW, PH = 1.5, 2.0
CAM = (0.4, 0.0, 1.65)

''')
for a, b in [('PH = ROOT + "/polyhaven"', 'PHV = ROOT + "/polyhaven"'),
             ('f"{PH}/{asset}', 'f"{PHV}/{asset}'),
             ("    near_c = coll('NEAR')\n", ''),
             ("    m_pillar = mat_pbr('pillar', (0.02, 0.022, 0.026), 0.28, 0.85)\n", ''),
             ("m_board = mat_emit('board_light', (1, 1, 1), 9.0)", "m_board = mat_emit('board_light', (1, 1, 1), 7.0)"),
             ('The billboard (pure white light box) stands at y = BOARD_Y, centred.',
              'The poster (pure white light box) hangs off the right-hand building near the camera.'),
             ('plate (final background), near (foreground layer), save', 'plate (final background), save')]:
    assert a in head, a
    head = head.replace(a, b)
assert '{PH}' not in head
open(f'{d}/build_street.py', 'w', encoding='utf-8').write(head + tail)
print('assembled', (head + tail).count('\n'), 'lines')
