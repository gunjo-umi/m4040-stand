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
WIDTH = {'W': 15, 'K': 7}
KEY_TYPES = ('W', 'W', 'K', 'W', 'W', 'K')
FLOOR, LAND, LINK_T = 4.8, 5.4, 2.4
FIXINGS = [(0, 27, 0), (0, 108, 0), (0, 335.5, 0),
           (-105, 171, 90), (-82, 171, 90), (118, 171, 90)]
SPLINT = (76, 171, m.degrees(m.atan(.36)))
GREY = cq.Color(.55, .57, .58, 1, True)
ORANGE = cq.Color(.99, .39, .07, 1, True)
GREEN = cq.Color(.135, .52, .365, 1, True)
LINK = cq.Color(.32, .35, .37, 1, True)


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


def strip(center, width, slope=-.36, gap=0):
    width += 2*gap*m.hypot(1, slope)
    pts = [(center+sign*width/2+slope*(y-171), y)
           for y, sign in ((-10, -1), (-10, 1), (360, 1), (360, -1))]
    return cq.Workplane("XY", origin=(0, 0, -.1 if gap else 0)).polyline(pts).close().extrude(.9 if gap else .8).val()


def joint(w):
    # The dry link seats directly on two flat lands. Keep the 4 mm
    # centre strip and a perimeter channel clear of adhesive.
    link = box(0, 0, 40, w, 0, LINK_T, 1.5)
    pocket = box(0, 0, 40.5, w+.5, FLOOR, 4, 1.75)
    return link, pocket.cut(*(box(d, 0, 17, w-2, FLOOR-.1, LAND-FLOOR+.1, 1)
                              for d in (-10.5, 10.5)))


def land_area(w):
    return 17*(w-2)-(4-m.pi)


def assembly():
    base = box(0, 171, 248, 342, r=17)
    windows = (inlet(), heat_window())
    base = base.cut(*windows, *(box(s*120, 54, 44, 140, -1, 10, 12) for s in (-1, 1)))
    links, pockets, joints = {}, {}, []
    for kind, w in WIDTH.items():
        links[kind], pockets[kind] = joint(w)
    for pos, kind in zip(FIXINGS, KEY_TYPES, strict=True):
        w, pocket = WIDTH[kind], pockets[kind]
        joints.append(place(links[kind].translate((0, 0, LAND)), *pos))
        cut = place(pocket, *pos)
        # A pocket may not break into a window, notch or outer edge.
        covered = base.intersect(cut).Volume()
        expected = (box(0, 0, 40.5, w+.5, FLOOR, THICK-FLOOR, 1.75).Volume()
                    - 2*land_area(w)*(LAND-FLOOR))
        assert abs(covered-expected) < .02, (pos, covered, expected)
        base = base.cut(cut)
    panels = {}
    for name, sx, sy in [('P1', -1, 1), ('P2', 1, 1), ('P3', -1, -1), ('P4', 1, -1)]:
        tile = box(sx*(62+SEAM/4), 171+sy*(85.5+SEAM/4),
                   124-SEAM/2, 171-SEAM/2, -1, 10)
        panels[name] = base.intersect(tile).clean()
    return panels, links, joints, windows, pockets


def accents(panels):
    # Trim to the outside edge, with normal clearance on the two long sides.
    bands = {}
    for tile in ('P1', 'P3'):
        for i, (center, width) in enumerate(((-93, 23), (-74, 4)), 1):
            part = panels[tile].intersect(strip(center, width))
            assert len(part.Solids()) == 1
            bands[f'A_{tile}_{i}'] = part.Solids()[0]
            panels[tile] = panels[tile].cut(strip(center, width, gap=.2)).clean()
    return bands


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
        '00_coupon': [at('Test', 0, 0, 180), at('Test', 32, 0), at('K', 9, 21),
                      at('TestW', 0, 34, 180), at('TestW', 32, 34), at('W', 9, 64)],
        '01_grey': [at('P1', 0, 0), at('S', 139, 120)]
                   + [at('W', 132, 6+20*j) for j in range(4)]
                   + [at('K', 132, 90+12*j) for j in range(2)],
        '02_grey': [at('P2', 0, 0)],
        '03_grey': [at('P3', 0, 0)],
        '04_grey': [at('P4', 0, 0)],
        '05_A': [at('A_P1_1', 0, 0), at('A_P1_2', 0, 0),
                 at('A_P3_1', 60, 0), at('A_P3_2', 60+28.5, 0)],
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
    panels, links, joints, windows, pockets = assembly()
    splint = box(0, 0, 3.6, 30, 0, 1.6, 1.4)
    bands = accents(panels)
    pocket = place(box(0, 0, 4, 30.4, 6.4, 2, 1.6), *SPLINT)
    brace = place(splint.translate((0, 0, 6.4)), *SPLINT)
    for key in ('P2', 'P4'):
        panels[key] = panels[key].cut(pocket).clean()
        assert brace.translate((0, 0, -.1)).intersect(panels[key]).Volume() > 4.8
    pieces = dict(panels, **links, S=splint, **bands)
    for kind, name in [('K', 'Test'), ('W', 'TestW')]:
        unit = box(0, 0, 54, WIDTH[kind]+9).cut(pockets[kind])
        pieces[name] = unit.intersect(box(13.5+SEAM/4, 0, 27-SEAM/2, 30, -1, 10))
    for window in windows:
        assert brace.distance(window) > .85
        assert pocket.distance(window) > .60
    group = list(panels.values()) + joints + [brace] + list(bands.values())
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
    display = cq.Assembly(name='A_Fascia')
    for name, part in panels.items():
        display.add(part.mirror('YZ'), name=name, color=GREY)
    for i, (kind, part) in enumerate(zip(KEY_TYPES, joints), 1):
        display.add(part.mirror('YZ'), name=f'{kind}_{i:02}', color=LINK)
    display.add(brace.mirror('YZ'), name='S', color=LINK)
    for name, part in bands.items():
        display.add(part.mirror('YZ'), name=name, color=ORANGE)
    display.export(str(step))
    check = cq.importers.importStep(str(step)).val()
    assert len(check.Solids()) == 15 and check.isValid()
    assert abs(check.Volume()-sum(p.Volume() for p in group)) < .1
    for got, expected in zip((check.BoundingBox().xlen,check.BoundingBox().ylen,
                              check.BoundingBox().zlen), (248,342,8)):
        assert abs(got-expected) < .01
    # Re-measure both contact patches below each key in the exported STEP.
    surface = 0
    for pos, kind, link in zip(FIXINGS, KEY_TYPES, joints, strict=True):
        footprint = link.mirror('YZ')
        assert abs(check.intersect(footprint).Volume()-link.Volume()) < 1e-4
        for side in (-1, 1):
            probe = place(box(side*9.75, 0, 19.5, WIDTH[kind]-1, LAND-.05, .05), *pos)
            area = check.intersect(probe.mirror('YZ')).Volume()/.05
            assert abs(area-land_area(WIDTH[kind])) < .01, (pos, area)
            surface += area
            dry = place(pin(side*1.2, 0, .4, FLOOR+.1, LAND-FLOOR-.2), *pos)
            assert check.intersect(dry.mirror('YZ')).Volume() < 1e-4
    for window in windows:
        assert check.intersect(window.mirror('YZ')).Volume() < 1e-4
    assert check.intersect(pin(80, 175, 2, 0, 8)).Volume() > 20
    assert check.intersect(pin(-90, 180, 2, 0, 8)).Volume() < 1e-4
    back = lambda p: (-p[0], p[1], -p[2])
    (OUT/'parts.json').write_text(json.dumps(dict(parts=report, keys=list(map(back, FIXINGS)),
                                                  key_types=KEY_TYPES, key_z=LAND,
                                                  land_area_mm2=round(surface, 2),
                                                  splint=back(SPLINT), splint_z=6.4), indent=2)+'\n')
    layouts(pieces)
    print(f'Verified: 15 solids, 12 lands ({surface:.2f} mm2), 2 open windows, watertight STLs.')


if __name__ == '__main__':
    run()
