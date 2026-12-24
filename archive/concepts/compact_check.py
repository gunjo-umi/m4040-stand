"""B2 arch revision. Python 3, mm, kg and N. Screening only."""
from itertools import product
from math import radians, cos, sin, hypot

from stability import LAPTOP, STAND, TOP, RESERVE, FACTOR, TEST_FORCE, G

# All horizontal positions use the same origin as stability.py.
FEET = ((-127, -50), (127, -50), (100, 126), (-105, 126))
TRAY_GAP = 6
HINGE = (-118, 30)
HALF_LID = 5.5


def tray_position(angle):
    # Local cassette bounds +/-40.5 across, -28.5 to +30 in depth.
    # Keep its leftmost point at -132.5 and the front parallel to the lid.
    t = radians(angle)
    x = -132.5 + 40.5*cos(t) + 30*sin(t)
    y = HINGE[1]+((x-HINGE[0])*sin(t)+HALF_LID+28.5+TRAY_GAP)/cos(t)
    return x, y


def envelope(angle):
    a = radians(angle)
    x, y = tray_position(angle)
    points = [(x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a))
              for u, v in product((-40.5,40.5),(-28.5,30))]
    gap = min((py-HINGE[1])*cos(a)-(px-HINGE[0])*sin(a)-HALF_LID
              for px,py in points)
    assert abs(gap-TRAY_GAP)<1e-6 and min(p[0] for p in points)>=-133
    end = HINGE[1]+242*sin(a)+HALF_LID*cos(a)
    key = HINGE[1]+221*sin(a)+14*cos(a)
    rear = max(p[1] for p in points)
    print(f'{angle} deg: center ({x:.2f},{y:.2f}), rear {rear:.2f}, normal gap {gap:.2f}, '
          f'overall depth {54+max(130,rear,end,key):.2f} mm excluding leads')


def clearance(x, y, extension):
    feet = tuple((a, b-extension if b < 0 else b) for a, b in FEET)
    return min(((b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]))
               / hypot(b[0]-a[0], b[1]-a[1])
               for a, b in zip(feet, feet[1:]+feet[:1])) - RESERVE


def evaluate(*boxes, extension=0):
    # For a fixed edge, the resisting moment is multi-affine in each
    # independent mass and CG component. Its minimum occurs at a box corner.
    force, margin = float('inf'), float('inf')
    for count, parts in enumerate(product(*(product(*box) for box in boxes)), 1):
        mass = sum(p[0] for p in parts)
        x, y = [sum(p[0]*p[i] for p in parts)/mass for i in (1, 2)]
        d = clearance(x, y, extension)
        force = min(force, d*mass*G/TOP)
        margin = min(margin, d)
    print(f'{count} cases, margin {margin:.2f} mm, tip force {force:.3f} N')
    return force


if __name__ == '__main__':
    for a in (15, 20, 25):
        envelope(a)
    brick = ((.35, .65), (-95, -74), (70, 102), (110, 130))
    for load in ((LAPTOP, STAND), (LAPTOP, STAND, brick)):
        assert evaluate(*load) >= FACTOR*TEST_FORCE
    print('No stand mass credited:')
    evaluate(LAPTOP)
    print('With 11 mm longer toes, no stand mass credited:')
    assert evaluate(LAPTOP, extension=11) >= FACTOR*TEST_FORCE
    print('Min stand mass at y=16 mm',
          (TEST_FORCE*FACTOR*TOP/G-1.8*(50+10-RESERVE))/(50+16-RESERVE))
