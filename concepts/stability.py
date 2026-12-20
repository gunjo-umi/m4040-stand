"""Quasi-static screening model. Coordinates in mm, mass in kg, force in N.

Run with Python 3. All masses and CG boxes are trial inputs, not measurements.
The four pads must be in simultaneous contact with a level rigid surface.
"""
from itertools import product
from math import cos, sin, radians, tan, ceil, atan, degrees

G = 9.81
TOP = 372
TEST_FORCE = 2.5
FACTOR = 1.25
PAD_INSET = 4
RESERVE = 5
# Each row contains ranges for mass, x, y, z. Y grows towards the wall.
LAPTOP = ((1.8, 2.2), (-35, 35), (10, 55), (150, 245))
STAND = ((.45, .95), (-40, 10), (16, 64), (50, 170))
ADAPTER = ((.35, .65), (-97, -87), (105, 117), (110, 130))


def support():
    # Minimize front projection without counting the stand or the adapter
    # as ballast. The other three outside edges follow component envelopes.
    required = TEST_FORCE*FACTOR*TOP/(G*LAPTOP[0][0]) + RESERVE
    front = ceil(required + PAD_INSET - LAPTOP[2][0])
    assert front == 65, 'Update the rendered frame to match the trial inputs'
    print(f'Frame: 266 x {145+front} mm. Front projection {front} mm')
    return -127, 127, -front+PAD_INSET, 145-PAD_INSET


def check(boxes, edges):
    left, right, front, rear = edges
    low, high = [1000]*3, [-1000]*3
    worst = [float('inf')]*4
    cases = 0
    for parts in product(*(product(*box) for box in boxes)):
        mass = sum(p[0] for p in parts)
        cg = [sum(p[0]*p[i] for p in parts)/mass for i in (1, 2, 3)]
        low, high = list(map(min, low, cg)), list(map(max, high, cg))
        x, y, z = cg
        d = min(x-left, right-x, y-front, rear-y) - RESERVE
        metrics = (d, d*mass*G/TOP, degrees(atan(d/z)), mass)
        worst = list(map(min, worst, metrics))
        cases += 1
    print(f'{cases} extreme cases, CG ranges', [(round(a, 2), round(b, 2)) for a, b in zip(low, high)])
    print('min margin %.2f mm, tip force %.2f N, tilt %.2f deg, mass %.2f kg' % tuple(worst))
    print('required static friction coefficient %.3f' % (TEST_FORCE*FACTOR/(G*worst[3])))
    assert worst[1] >= TEST_FORCE*FACTOR


if __name__ == '__main__':
    edges = support()
    for angle in (15, 20, 25):
        a = radians(angle)
        # Hinge (-118, 30). At the rightmost cassette edge, x = -52.
        gap = 83 - (30 + 66*tan(a) + 5.5/cos(a))
        back = 145 - (30 + 242*sin(a) + 5.5*cos(a))
        print('%d deg: lid to cassette %.2f, rear edge %.2f mm' % (angle, gap, back))
        assert min(gap, back) > 0
    check((LAPTOP, STAND), edges)
    check((LAPTOP, STAND, ADAPTER), edges)
