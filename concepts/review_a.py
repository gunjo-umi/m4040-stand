"""A, 20 degrees. Rebuild panel.py first. All dimensions in mm, desk at Z=0."""
from itertools import combinations
import json
from pathlib import Path
import sys

import cadquery as cq
from compact_check import HINGE, tray_position
from panel import OUT, GREY, ORANGE, box, place

TARGET = OUT.parent / 'review' / 'M4040-A-20deg.step'
RUBBER = cq.Color(.23, .24, .25, 1, True)
CASE = cq.Color(.16, .17, .18, 1, True)
RED = cq.Color(.63, .09, .13, 1, True)
ANGLE = 20


def front(x, y, z, w, depth, h, r=0):
    return (box(0, 0, w, h, -depth/2, depth, r)
            .rotate((0, 0, 0), (1, 0, 0), 90).translate((x, y, z)))


def profile(points, z, t):
    return cq.Workplane('XY', origin=(0, 0, z)).polyline(points).close().extrude(t).val()


def add(group, name, body, color=GREY):
    assert len(body.Solids()) == 1 and body.isValid(), (name, len(body.Solids()))
    group.add(body.Solids()[0], name=name, color=color)


def fascia():
    # Rear-facing local coordinates to room-facing XZ, without changing handedness.
    panel = cq.Assembly(name='01_A_Fascia')
    for part, path, loc, color in cq.Assembly.importStep(str(OUT/'display.step')):
        solid = part.moved(loc).rotate((0, 0, 0), (0, 1, 1), 180)
        add(panel, path.split('/')[-1], solid.translate((0, -12, 30)), color)
    return panel


def arch_half():
    # A split on the crown keeps each half within the 180 mm bed.
    radius = (12.5**2 + 6**2)/12
    arch = (cq.Workplane('XZ', origin=(0, -21.5, 0)).moveTo(0, 16)
            .lineTo(69, 16).radiusArc((81.5, 10), radius)
            .radiusArc((94, 4), -radius).lineTo(125, 4)
            .radiusArc((133, 12), -8).lineTo(133, 14)
            .radiusArc((118, 29), -15).lineTo(0, 29).close().extrude(31).val())
    ribs = [front(x, -53, 16.5, 2.6, 2, 12, 1) for x in (100, 105, 110, 115)]
    return arch.fuse(*ribs).clean()


def frame():
    base = cq.Assembly(name='02_Frame_REVIEW')
    trim = cq.Assembly(name='03_Pads_and_inlays_REVIEW')
    arch = arch_half()
    left = [(-132,-21.5),(-88,-21.5),(-88,11),(-92,27),(-100,46),(-102,57),
            (-99,71),(-87,88),(-90,112),(-122,112),(-130,92),(-129,81),
            (-122,60),(-122,49),(-131,22)]
    right = [(88,-21.5),(132,-21.5),(131,14),(127,30),(110,51),(104,65),
             (104,100),(67,101),(65,76),(77,56),(89,39),(93,26),(93,15)]
    for s, end, rail, rear, stop in [(-1,'L',left,-88,-81),(1,'R',right,83,87)]:
        add(base, 'Arch_'+end, arch.mirror('YZ') if s < 0 else arch)
        seat = box(103*s, 7.5, 50, 58, 12, 18, 6)
        post = front(s*112, -19, 89, 24, 11, 118, 9)
        wing = front(s*128, 1, 87, 10, 40, 114, 4)
        depth = 4.6 if s < 0 else 12.6
        back = front(stop, 25.4+depth/2, 87, 19, depth, 114, 7)
        if s < 0:
            # Drop the ledge behind the chassis. Otherwise the lower lid
            # edge has only 0.5 mm over the bearing near the hinge.
            seat = seat.cut(box(-103, 34.5, 55, 20, 27, 5))
            back = front(stop, 25.4+depth/2, 85.5, 19, depth, 117, 7)
        # Small guides on the bearing cradle the 8 mm fascia at its lower edge.
        lips = [box(s*87, y, 13, 2, 29, 5, .8) for y in (-14, -2.7)]
        if s < 0:
            heel = box(-88, 96, 68, 68, 4, 13, 9)
        else:
            heel = box(72, 101, 69, 58, 4, 11, 9).fuse(box(59, 90, 68, 78, 15, 4, 4))
        body = profile(rail, 4, 12.5).fuse(heel, seat, post, wing, back, *lips).clean()
        add(base, 'Cradle_'+end, body)
        add(trim, 'Front_grip_'+end, box(108*s, -39.5, 42, 25, 0, 4, 2), RUBBER)
        add(trim, 'Rear_grip_'+end, box(rear, 114, 38, 27, 0, 4, 2), RUBBER)
        add(trim, 'Front_pad_'+end, front(112*s, -6.75, 89, 16, 13.5, 108, 7), RUBBER)
        add(trim, 'Rear_pad_'+end, front(stop, 24.7, 89, 15, 1.4, 106, 7), RUBBER)
        add(trim, 'Inlay_'+end, front(112*s, -24.9, 114, 4.8, .8, 39, 2), ORANGE)
    tie = [(-54,85),(-20,70),(-10,68),(8,68),(18,70),(37.5,79.5),
           (37.5,102),(11,90),(4,89),(-8,89),(-17,91),(-54,108)]
    add(base, 'Rear_tie', profile(tie, 4, 11))
    return base, trim


def hinged(body):
    return place(body, *HINGE, ANGLE)


def selector():
    group = cq.Assembly(name='04_Lid_stop_20deg_REVIEW')
    add(group, 'Shoe', hinged(box(202, 0, 38, 28, 19, 6, 3)), ORANGE)
    for s, side in [(-1, 'Inner'), (1, 'Outer')]:
        add(group, side+'_jaw', hinged(box(202, 10.7*s, 24, 6, 25, 13.5, 2)))
        add(group, side+'_pad', hinged(front(202, 7*s, 32, 21, 1.4, 11, 2)), RUBBER)
    return group


def power(ref):
    dock = cq.Assembly(name='05_Power_REVIEW')

    def mounted(part):
        return place(part, *tray_position(ANGLE), ANGLE)

    shoe = box(0, 0, 81, 57, 17, 5, 3)
    for s in (-1, 1):
        shoe = shoe.fuse(box(37.5*s, 0, 5, 50, 22, 23, 2),
                         box(26*s, 0, 24, 53, 42, 8, 3))
    add(dock, 'Dock', mounted(shoe.clean()))
    # Open cage with 70 x 45 mm clear section and separate top keepers.
    cage = []
    for s in (-1, 1):
        cage.append(box(s*37.5, 0, 5, 54, 50, 150, 2))
        for z in (50, 187):
            cage.append(box(0, 25.5*s, 78, 6, z, 13, 2))
        add(dock, 'Keeper_'+('L' if s < 0 else 'R'),
            mounted(box(26*s, 0, 12, 56, 200, 5, 2)), ORANGE)
    for x in (-28,-20,-12,-4,4,12,20,28):
        cage.append(box(x, -25, 4, 4, 60, 130, 1.6))
        cage.append(box(x, 25, 4, 4, 60, 130, 1.6))
    add(dock, 'Cage', mounted(cage[0].fuse(*cage[1:]).clean()))
    add(ref, 'Adapter_62x31x130_REF', mounted(front(0, 0, 115, 62, 31, 130, 6)), CASE)
    add(ref, 'AC_REF', mounted(box(0, 0, 22, 16, 180, 33, 3)), RUBBER)
    add(ref, 'DC_REF', mounted(box(0, 0, 11, 10, 36, 14, 2)), RUBBER)
    return dock


def make():
    full = cq.Assembly(name='M4040_A_20deg')
    ref = cq.Assembly(name='06_Equipment_REF')
    add(ref, 'Chassis_REF', front(0, 12, 201, 244, 24, 342, 14), CASE)
    add(ref, 'Lid_REF', hinged(front(121, 0, 201, 242, 11, 341, 13)), RED)
    for group in (fascia(), *frame(), selector(), power(ref), ref):
        full.add(group)
    return full


def parts(asm):
    out = {path.split('/')[-1]: (shape.moved(loc), color.toTuple())
           for shape, path, loc, color in asm}
    assert len(out) == len(list(asm))
    return out


def verify(source):
    expected = parts(source)
    loaded = cq.Assembly.importStep(str(TARGET))
    got = parts(loaded)
    assert got.keys() == expected.keys() and len(got) == 44
    assert {n.name for n in source.children} == {n.name for n in loaded.children}
    for name, (obj, color) in got.items():
        orig, rgb = expected[name]
        assert obj.isValid() and len(obj.Solids()) == 1, name
        assert (obj.Center()-orig.Center()).Length < .001, name
        assert abs(obj.Volume()-orig.Volume()) < .02, name
        assert max(abs(a-b) for a,b in zip(color, rgb)) < .001, name
    shapes = {name: pair[0] for name,pair in got.items()}
    limits = {k: v.BoundingBox() for k,v in shapes.items()}
    clashes = []
    for a,b in combinations(shapes, 2):
        if any(getattr(limits[x], axis+'min') >= getattr(limits[y], axis+'max')-1e-5
               for axis in 'xyz' for x,y in ((a,b),(b,a))):
            continue
        volume = shapes[a].intersect(shapes[b]).Volume()
        if volume > .001:
            clashes.append((a,b,round(volume, 4)))
    assert not clashes, clashes
    for a, b, clearance in [('Cage','Lid_REF',6), ('S','Chassis_REF',2.4),
                            ('Inner_pad','Lid_REF',.8), ('Outer_pad','Lid_REF',.8),
                            ('P1','Chassis_REF',4),
                            ('P1','P2',.4), ('P1','P3',.4)]:
        gap = shapes[a].distance(shapes[b])
        assert abs(gap-clearance) < .001, (a,b,gap)
    hinge_clearance = shapes['Cradle_L'].distance(shapes['Lid_REF'])
    assert hinge_clearance > 3, hinge_clearance
    print('Lid to left cradle (mm):', round(hinge_clearance, 3))
    for tile in ('P1', 'P3'):
        for width in (1, 2):
            overlay = shapes[f'A_{tile}_{width}']
            contact = overlay.translate((0, .1, 0)).intersect(shapes[tile]).Volume()
            assert abs(contact*8-overlay.Volume()) < .01, (tile, width)
    bb = loaded.toCompound().BoundingBox()
    print('Groups:', [(g.name,len(g.children)) for g in loaded.children])
    print('STEP:', len(got), 'named solids, no volumetric clashes, mm:',
          [round(v, 3) for v in (bb.xlen, bb.ylen, bb.zlen)])
    return got


def preview(parts, path):
    # The Blender preview is derived from the re-imported STEP, in millimetres.
    data = {}
    for name, (solid, rgba) in parts.items():
        points, tris = solid.tessellate(.02, .16)
        vertices = {}
        ids = [vertices.setdefault(tuple(round(v, 5) for v in p.toTuple()), len(vertices))
               for p in points]
        faces = [[ids[i] for i in tri] for tri in tris]
        assert all(len(set(f)) == 3 for f in faces), name
        data[name] = [rgba[:3], list(vertices), faces]
    path.write_text(json.dumps(data))


if __name__ == '__main__':
    model = make()
    TARGET.parent.mkdir(exist_ok=True)
    model.export(str(TARGET))
    geometry = verify(model)
    if '--preview' in sys.argv:
        preview(geometry, Path(sys.argv[sys.argv.index('--preview')+1]))
