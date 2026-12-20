"""M4040 removable fascia fit study. CadQuery 2.8, mm. +Z points to laptop."""
import json
import math as m
from pathlib import Path
import struct
from collections import Counter

import cadquery as cq

OUT = Path(__file__).resolve().parents[1] / 'panel-fit'
OUT.mkdir(exist_ok=True)
SEAM = .4
THICK = 8
PILOT = 2.0
KEY = (26, 7, 3)
FIXINGS = [(0, 27, 0), (0, 108, 0), (0, 335.5, 0),
           (-105, 171, 90), (-82, 171, 90), (118, 171, 90)]
SPLINT = (76, 171, m.degrees(m.atan(.36)))


def box(x, y, w, h, z=0, t=THICK, r=0):
    p = cq.Workplane("XY").box(w, h, t, centered=(True, True, False))
    if r:
        p = p.edges('|Z').fillet(r)
    return p.val().translate((x, y, z))


def pin(x, y, d, z, t):
    return cq.Solid.makeCylinder(d/2, t, (x, y, z))


def place(part, x, y, angle):
    return part.rotate((0, 0, 0), (0, 0, 1), angle).translate((x, y, 0))


def inlet():
    # Affine image of the round-corner window in the rendering.
    def point(i, j, a):
        y = 51*j + 46*m.sin(a)
        return -17+22*i+46*m.cos(a)-.36*y, 232+y
    path = cq.Workplane("XY", origin=(0, 0, -1))
    for k, (i, j) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        arc = [point(i, j, m.pi*(k+n/20)/2) for n in range(21)]
        path = path.moveTo(*arc[0]) if not k else path.lineTo(*arc[0])
        path = path.spline(arc[1:], includeCurrent=True)
    return path.close().extrude(10).val()


def heat_window():
    a = m.pi+m.atan2(51, 142)
    dx, dy = 16*m.cos(a), 16*m.sin(a)
    return (cq.Workplane("XY", origin=(0, 0, -1)).moveTo(112, 307)
            .radiusArc((90, 329), -22).lineTo(45, 329)
            .threePointArc((29, 313), (45+dx, 313+dy)).lineTo(96+dx, 171+dy)
            .threePointArc((96, 155), (112, 171)).close().extrude(10).val())


def strip(center, width, slope=-.36):
    pts = [(center+sign*width/2+slope*(y-171), y)
           for y, sign in ((-10, -1), (-10, 1), (360, 1), (360, -1))]
    return cq.Workplane("XY").polyline(pts).close().extrude(.8).val()


def assembly():
    base = box(0, 171, 248, 342, r=17)
    windows = (inlet(), heat_window())
    base = base.cut(*windows, *(box(s*120, 54, 44, 140, -1, 10, 12) for s in (-1, 1)))
    link = box(0, 0, *KEY[:2], 0, KEY[2], 1.5)
    pocket = box(0, 0, 26.5, 7.5, 4.8, 4, 1.75)
    for d in (-8.5, 8.5):
        link = link.cut(pin(d, 0, 2.9, -1, 5))
        pocket = pocket.fuse(pin(d, 0, PILOT, .8, 5))
    for pos in FIXINGS:
        cut = place(pocket, *pos)
        # A pocket may not break into a window, notch or outer edge.
        covered = base.intersect(cut).Volume()
        expected = box(0, 0, 26.5, 7.5, 0, 3.2, 1.75).Volume()+8*m.pi*(PILOT/2)**2
        assert abs(covered-expected) < .02, (pos, covered, expected)
        base = base.cut(cut)
    panels = {}
    for name, sx, sy in [('P1', -1, 1), ('P2', 1, 1), ('P3', -1, -1), ('P4', 1, -1)]:
        tile = box(sx*(62+SEAM/4), 171+sy*(85.5+SEAM/4),
                   124-SEAM/2, 171-SEAM/2, -1, 10)
        panels[name] = base.intersect(tile).clean()
    joints = [place(link.translate((0, 0, 4.8)), *pos) for pos in FIXINGS]
    return panels, link, joints, windows, pocket


def accents(panels):
    # Thin overlays applied after the four structural tiles are assembled.
    disc = pin(-56, 34, 108, 0, .8)
    cut = box(-56, 16.68, 140, 6/m.hypot(1, .22), -1, 3)
    cut = cut.rotate((-56, 16.68, 0), (-56, 16.68, 1), m.degrees(m.atan(.22)))
    masks = dict(A=strip(-93, 23).fuse(strip(-74, 4)),
                 B=pin(-161, -69, 436, 0, .8), D=disc.cut(cut))
    out = {}
    for letter, mask in masks.items():
        for tile, panel in panels.items():
            parts = panel.intersect(mask).Solids()
            for i, part in enumerate(sorted(parts, key=lambda p: -p.Volume()), 1):
                out[f'{letter}_{tile}_{i}'] = part
    return out


def stl_check(file):
    raw = file.read_bytes()
    n = struct.unpack_from('<I', raw, 80)[0]
    assert len(raw) == 84+50*n
    edges = Counter()
    vertices = []
    volume = 0
    for tri in struct.iter_unpack('<12fH', raw[84:]):
        a, b, c = tri[3:6], tri[6:9], tri[9:12]
        assert len({a, b, c}) == 3, file
        vertices.extend((a, b, c))
        edges.update(((a, b), (b, c), (c, a)))
        volume += cq.Vector(a).dot(cq.Vector(b).cross(cq.Vector(c)))/6
    assert all(v == 1 and edges[b, a] == 1 for (a, b), v in edges.items()), file
    dims = [max(xs)-min(xs) for xs in zip(*vertices)]
    assert max(dims) <= 174 and min(v[2] for v in vertices) >= -.001, (file, dims)
    return dims, volume


def layouts(parts):
    """Keep the original Z-up orientation. Leave at least 4 mm between parts."""
    jobs = OUT/'plates'
    jobs.mkdir(exist_ok=True)

    def at(name, x, y, angle=0):
        body = place(parts[name], 0, 0, angle)
        dim = body.BoundingBox()
        return body.translate((x-dim.xmin, y-dim.ymin, -dim.zmin))

    plates = {
        '00_coupon': [at('Test', 0, 0, 180), at('Test', 23, 0), at('K', 8, 20)],
        '01_grey': [at('P1', 0, 0), at('S', 139, 90)]
                   + [at('K', 132, 10+12*j) for j in range(6)],
        '02_colour_if_C': [at('P2', 0, 0)],
        '03_grey': [at('P3', 0, 0)],
        '04_grey': [at('P4', 0, 0)],
        '05_A': [at('A_P1_1', 0, 0), at('A_P1_2', 0, 0),
                 at('A_P3_1', 60, 0), at('A_P3_2', 60+28.5, 0)],
        '05_B': [at('B_P3_1', 0, 0), at('B_P4_1', 128, 0)],
        '05_D': [at('D_P3_1', 0, 0), at('D_P3_2', 0, 85)],
    }
    for name, bodies in plates.items():
        for i, body in enumerate(bodies):
            for other in bodies[:i]:
                assert body.distance(other) > 3.99, (name, body.distance(other))
        target = jobs/f'{name}.stl'
        job = cq.Compound.makeCompound(bodies).mirror('YZ')
        job = job.translate((-job.BoundingBox().xmin, 0, 0))
        assert job.exportStl(str(target), tolerance=.025, angularTolerance=.24, relative=False)
        dims, volume = stl_check(target)
        assert abs(volume/job.Volume()-1) < .005, name
        print(name, len(bodies), [round(d, 2) for d in dims])


def run():
    panels, link, joints, windows, pocket = assembly()
    splint = box(0, 0, 3.6, 30, 0, 1.6, 1.4)
    pieces = dict(panels, K=link, S=splint, **accents(panels))
    # Single-joint coupon. Same nominal pocket, seam and pilot as the panels.
    unit = box(0, 0, 38, 15).cut(pocket)
    pieces['Test'] = unit.intersect(box(9.6, 0, 18.8, 20, -1, 10))
    brace = place(splint.translate((0, 0, 8)), *SPLINT)
    for window in windows:
        assert brace.distance(window) > .85
    for key in ('P2', 'P4'):
        assert brace.translate((0, 0, -.1)).intersect(panels[key]).Volume() > 4.8
    group = list(panels.values()) + joints + [brace]
    for i, part in enumerate(group):
        for other in group[:i]+list(windows):
            assert part.intersect(other).Volume() < 1e-4
    report = {}
    for name, part in pieces.items():
        # Design coordinates are read from the front. Printing with the
        # flat face at Z=0 shows the back, so flip X on every export.
        part = part.mirror('YZ')
        assert len(part.Solids()) == 1 and part.isValid(), name
        bb = part.BoundingBox()
        offset = (bb.xmin, bb.ymin, bb.zmin)
        path = OUT/f'{name}.stl'
        mesh = part.translate(tuple(-v for v in offset))
        assert mesh.exportStl(str(path), tolerance=.025, angularTolerance=.24, relative=False)
        dims, volume = stl_check(path)
        assert abs(volume/part.Volume()-1) < .005, (name, volume, part.Volume())
        report[name] = dict(size=[round(x, 3) for x in dims], origin=list(offset),
                            cm3=round(part.Volume()/1000, 3))
        print(name, report[name]['size'], report[name]['cm3'], flush=True)
    step = OUT/'display.step'
    cq.exporters.export(cq.Compound.makeCompound(group).mirror('YZ'), str(step))
    check = cq.importers.importStep(str(step)).val()
    assert len(check.Solids()) == 11 and check.isValid()
    assert abs(check.Volume()-sum(p.Volume() for p in group)) < .1
    for got, expected in zip((check.BoundingBox().xlen,check.BoundingBox().ylen,
                              check.BoundingBox().zlen), (248,342,9.6)):
        assert abs(got-expected) < .01
    for x, y, angle in FIXINGS:
        for d in (-8.5, 8.5):
            px, py = (x+d, y) if not angle else (x, y+d)
            assert check.intersect(pin(-px, py, 1.9, .81, 8)).Volume() < 1e-4
    for window in windows:
        assert check.intersect(window.mirror('YZ')).Volume() < 1e-4
    assert check.intersect(pin(80, 175, 2, 0, 8)).Volume() > 20
    assert check.intersect(pin(-90, 180, 2, 0, 8)).Volume() < 1e-4
    back = lambda p: (-p[0], p[1], -p[2])
    (OUT/'parts.json').write_text(json.dumps(dict(parts=report, keys=list(map(back, FIXINGS)),
                                                  splint=back(SPLINT)), indent=2)+'\n')
    layouts(pieces)
    print('Verified: 11 solids, 12 pilot paths, 2 open windows, watertight STLs.')


if __name__ == '__main__':
    run()
