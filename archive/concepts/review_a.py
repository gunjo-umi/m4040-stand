"""A, 20 degrees. Rebuild panel.py first. All dimensions in mm, desk at Z=0."""
from itertools import combinations
import math as m
import json
from pathlib import Path
import sys

import cadquery as cq
from compact_check import HINGE, tray_position
from panel import OUT, GREY, ORANGE, GREEN, box, place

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
    return arch.fuse(*ribs).clean().cut(box(109.5, -39.5, 36.4, 24.4, 3.8, 1, 2.2))


def frame(open_top=False, raw=False, bare_seat=False):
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
        pad_z, pad_h, inlay_z = 89, 108, 114
        if open_top and s < 0:
            # Keep the lateral locating toe below the projecting hinge.
            wing = wing.cut(box(-128, 10, 14, 30, 49, 100))
        if open_top and s > 0:
            # Retain the tall outside return, but lower the hot-side faces.
            post = front(112, -19, 69, 24, 11, 78, 9)
            back = front(stop, 25.4+depth/2, 69, 19, depth, 78, 7)
            pad_z, pad_h, inlay_z = 69, 68, 76
        # Small guides on the bearing cradle the 8 mm fascia at its lower edge.
        lips = [box(s*87, y, 13, 2, 29, 5, .8) for y in (-14, -2.7)]
        if s < 0:
            heel = box(-88, 96, 68, 68, 4, 13, 9)
        else:
            heel = box(72, 101, 69, 58, 4, 11, 9).fuse(box(59, 90, 68, 78, 15, 4, 4))
        uprights = () if bare_seat else (post, wing, back)
        body = profile(rail, 4, 12.5).fuse(heel, seat, *uprights, *lips).clean()
        if raw:  # Manufacturing variant cuts its own pad seats and assembly holes.
            add(base, 'Cradle_'+end, body)
            continue
        body = body.cut(front(s*112, -24.2, inlay_z, 5.2, 1, 39.4, 2.2),
                        front(s*112, -13.8, pad_z, 16.4, 1, pad_h+.4, 7.2),
                        front(stop, 25.6, pad_z, 15.4, .8, pad_h-1.6, 7.2),
                        box(rear, 114, 38.4, 27.4, 3.8, 1, 2.2))
        add(base, 'Cradle_'+end, body)
        add(trim, 'Front_grip_'+end, box(109.5*s, -39.5, 36, 24, 0, 4.8, 2), RUBBER)
        add(trim, 'Rear_grip_'+end, box(rear, 114, 38, 27, 0, 4.8, 2), RUBBER)
        add(trim, 'Front_pad_'+end, front(112*s, -7.15, pad_z, 16, 14.3, pad_h, 7), RUBBER)
        add(trim, 'Rear_pad_'+end, front(stop, 25, pad_z, 15, 2, pad_h-2, 7), RUBBER)
        add(trim, 'Inlay_'+end, front(112*s, -24.1, inlay_z, 4.8, .8, 39, 2), ORANGE)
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
        jaw = box(202, 10.7*s, 24, 6, 25, 13.5, 2)
        jaw = jaw.cut(front(202, 7.9*s, 32, 21.4, .8, 11.4, 2.2))
        add(group, side+'_jaw', hinged(jaw))
        add(group, side+'_pad', hinged(front(202, 7.3*s, 32, 21, 2, 11, 2)), RUBBER)
    return group


# Measurements in mm. Locations of both cable entries are photo estimates.
BASE_Z, AC_Z = 65, 225
PLUG_Z, PLUG_X, PLUG_Y = 346, -177, 12
CORD, WIRE_R = 1740, 2.6
RAD, LOW, Y0, PITCH = 27.5, 85, 8.3, 6.6
BRICK_Y, EXIT_X = -11.75, 17
CABLE_COLOR = cq.Color(.12, .125, .13, 1, True)


def world(x, y, z):
    a = m.radians(ANGLE)
    tx, ty = tray_position(ANGLE)
    return cq.Vector(tx+x*m.cos(a)-y*m.sin(a), ty+x*m.sin(a)+y*m.cos(a), z)


def cable():
    # Build one uninterrupted wire from the brick to the computer bend.
    # First turn runs underneath the brick, outside the rear winding posts.
    start = world(EXIT_X, BRICK_Y, BASE_Z)
    p = world(EXIT_X, BRICK_Y, 49)
    q = world(-RAD, Y0, 49)
    mid = (p+q)*.5 + cq.Vector(0, 0, -(p-q).Length/2)
    bottom = world(-RAD, Y0, LOW)
    line, arc = cq.Edge.makeLine, cq.Edge.makeThreePointArc
    entry = [line(start,p), arc(p,mid,q), line(q,bottom)]
    # Last tangent travels up the outside of the spool. Leave a straight
    # run for the ferrite before the laptop end turns horizontally.
    end = world(-RAD, Y0+3*PITCH, LOW)
    turn = 30
    run = [end, cq.Vector(end.x,end.y,225), cq.Vector(-210,end.y,225),
           cq.Vector(-210,PLUG_Y,225), cq.Vector(-210,PLUG_Y,PLUG_Z),
           cq.Vector(PLUG_X,PLUG_Y,PLUG_Z)]
    tail = []
    last = end
    for a,b,c in zip(run,run[1:],run[2:]):
        u, v = (a-b).normalized(), (c-b).normalized()
        first, second = b+u*turn, b+v*turn
        center = b+(u+v)*turn
        tail += [line(last,first), arc(first,center-(u+v).normalized()*turn,second)]
        last = second
    tail.append(line(last,run[-1]))
    reserve = sum(e.Length() for e in entry+tail)
    lower_r = m.hypot(RAD,PITCH/2)
    high = LOW + (CORD-reserve-3*m.pi*(RAD+lower_r))/6
    assert 180 < high < 204, high
    turns = []
    for j in range(3):
        y = Y0+j*PITCH
        a, b = world(-RAD,y,LOW), world(-RAD,y,high)
        c, d = world(RAD,y,high), world(RAD,y,LOW)
        turns += [line(a,b), arc(b,world(0,y,high+RAD),c), line(c,d),
                  arc(d,world(0,y+PITCH/2,LOW-lower_r),world(-RAD,y+PITCH,LOW))]
    route = cq.Wire.assembleEdges(entry+turns+tail)
    assert abs(route.Length()-CORD) < .001
    wire = (cq.Workplane('XY', origin=start.toTuple()).circle(WIRE_R)
            .sweep(route, isFrenet=True).val())
    print('DC entry, stored, tail (mm)', [round(sum(e.Length() for e in seq),2)
          for seq in (entry,turns,tail)], 'upper axis', round(high,2),
          'first radius', round((p-q).Length/2,2))
    return wire, high


def power(ref):
    dock = cq.Assembly(name='05_Power_REVIEW')
    routing = cq.Assembly(name='07_Cable_REVIEW')
    wire, high = cable()

    def mounted(part):
        return place(part, *tray_position(ANGLE), ANGLE)

    # Tie the two feet together behind the lower cable turn.
    foundation = box(0, 10, 79, 12, 17, 5, 2)
    for s in (-1, 1):
        foot = box(32*s, -11.75, 16, 33.5, 17, 5, 2)
        riser = box(37*s, -11.75, 6, 32, 21, BASE_Z-22, 2)
        ledge = box(32*s, -11.75, 16, 33.5, BASE_Z-6, 6, 2)
        foundation = foundation.fuse(foot, riser, ledge)
    add(dock, 'Dock_U', mounted(foundation.clean()))
    # Open end and loose-fitting rails tolerate the irregular AC shoulder.
    cage = []
    for s in (-1, 1):
        cage.append(box(38.375*s, BRICK_Y, 3.25, 33.5, BASE_Z, 152, 1))
        for y in (-27, 3.5):
            for z in (BASE_Z, 195):
                cage.append(box(0,y,78,3,z,14,1))
            cage.append(box(26*s,y,5,3,69,137,1))
    for z in (LOW,high):
        cage.append(box(0,3.5,78,3,z-7,14,1))
    add(dock, 'Cage', mounted(cage[0].fuse(*cage[1:]).clean()))
    for z, tag in [(LOW,'Bottom'), (high,'Top')]:
        def drum(radius, y, depth):
            return cq.Solid.makeCylinder(radius, depth, (0,y,z), (0,1,0))
        hub = drum(24.4,5,27).cut(drum(20.8,4,29))
        add(routing, tag+'_guide', mounted(hub))
        lip = drum(32,32,3).cut(drum(20.8,31,5))
        add(routing, tag+'_retainer', mounted(lip))
    # Conservative maximum cuboid, actual housing has a narrower waist.
    add(ref,'Adapter_70x23p5x160_REF',mounted(box(0, BRICK_Y, 70, 23.5, BASE_Z, 160)),CASE)
    add(ref,'AC_REF',mounted(box(0, BRICK_Y, 26, 19, AC_Z, 44, 3)),RUBBER)
    add(ref,'AC_drop_REF',mounted(cq.Solid.makeCylinder(3.5,75,(0,BRICK_Y,AC_Z+44))),CABLE_COLOR)
    add(routing,'DC_1740_REF',wire,CABLE_COLOR)
    plug = cq.Solid.makeCylinder(6,55,(PLUG_X, PLUG_Y, PLUG_Z),(1,0,0))
    add(routing,'Laptop_plug_55_REF',plug,RUBBER)
    ring = cq.Solid.makeCylinder(8,36,(-210,PLUG_Y,268))
    add(routing,'Ferrite_REF',ring.cut(cq.Solid.makeCylinder(3,38,(-210,PLUG_Y,267))),RUBBER)
    return dock, routing


def make():
    full = cq.Assembly(name='M4040_A_20deg')
    ref = cq.Assembly(name='06_Equipment_REF')
    add(ref, 'Chassis_REF', front(0, 12, 201, 244, 24, 342, 14), CASE)
    add(ref, 'Lid_REF', hinged(front(121, 0, 201, 242, 11, 341, 13)), RED)
    dock, routing = power(ref)
    for group in (fascia(), *frame(), selector(), dock, ref, routing):
        full.add(group)
    return full


def parts(asm):
    out = {path.split('/')[-1]: (shape.moved(loc), color.toTuple())
           for shape, path, loc, color in asm}
    assert len(out) == len(list(asm))
    return out


def verify(source, target=TARGET, open_top=False):
    expected = parts(source)
    loaded = cq.Assembly.importStep(str(target))
    got = parts(loaded)
    assert got.keys() == expected.keys() and len(got) == (41 if open_top else 49)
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
    contact = shapes['Dock_U'].translate((0,0,-.05)).intersect(shapes['Cradle_L']).Volume()/.05
    assert contact > 850, contact
    print('Dock support, mm2:', round(contact,1))
    # Check the vertical insertion path with the full rectangular envelope.
    insertion = place(box(0,BRICK_Y,70,23.5,BASE_Z,330), *tray_position(ANGLE), ANGLE)
    assert insertion.distance(shapes['Cage']) > 1.74
    assert abs(shapes['DC_1740_REF'].Volume()/(m.pi*WIRE_R**2)-CORD) < .01
    sweep = cq.Solid.makeCylinder(9,110,(-232,PLUG_Y,PLUG_Z),(1,0,0))
    for name in ('Cradle_L','Cage','Lid_REF','P3' if open_top else 'P1','Top_guide','Top_retainer'):
        assert shapes[name].intersect(sweep).Volume() < .001, name
    checks = [('Cage','Lid_REF',6), ('Inner_pad','Lid_REF',.8), ('Outer_pad','Lid_REF',.8),
              ('P3','P4',.4), ('P3','Chassis_REF',4)]
    if not open_top:
        checks += [('S','Chassis_REF',4), ('P1','Chassis_REF',4), ('P1','P2',.4), ('P1','P3',.4)]
    for a, b, clearance in checks:
        gap = shapes[a].distance(shapes[b])
        assert abs(gap-clearance) < .001, (a,b,gap)
    hinge_clearance = shapes['Cradle_L'].distance(shapes['Lid_REF'])
    assert hinge_clearance > 3, hinge_clearance
    print('Lid to left cradle (mm):', round(hinge_clearance, 3))
    for tile in (('P3',) if open_top else ('P1', 'P3')):
        for width in (1, 2):
            overlay = shapes[f'A_{tile}_{width}']
            contact = overlay.translate((0, .1, 0)).intersect(shapes[tile]).Volume()
            assert abs(contact*8-overlay.Volume()) < .01, (tile, width)
    bb = loaded.toCompound().BoundingBox()
    print('Groups:', [(g.name,len(g.children)) for g in loaded.children])
    print('STEP:', len(got), 'named solids, no volumetric clashes, mm:',
          [round(v, 3) for v in (bb.xlen, bb.ylen, bb.zlen)])
    for node in loaded.objects.values():
        if node.name.startswith(('A_P','Inlay_')):
            node.color = GREEN
    green_file = target.with_name('M4040-A-green.step')
    loaded.export(str(green_file))
    recolored = parts(cq.Assembly.importStep(str(green_file)))
    assert recolored.keys() == got.keys()
    for name, (body, color) in recolored.items():
        assert body.isValid() and abs(body.Volume()-got[name][0].Volume()) < .02
        assert (body.Center()-got[name][0].Center()).Length < .001
        rgb = GREEN.toTuple() if name.startswith(('A_P','Inlay_')) else got[name][1]
        assert max(abs(a-b) for a,b in zip(color,rgb)) < .001, name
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
