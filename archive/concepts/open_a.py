"""Photo-informed clearance study, dimensions in mm. Keep the old A for comparison."""
from pathlib import Path
import sys
import cadquery as cq
import panel as p
import review_a as a

OUT = a.TARGET.parent/'A-open'
STEP = OUT/'M4040-A-20deg.step'
HINGE_OUT = 16  # user's estimate relative to the chassis edge
HOT = [(-85,342),(-85,155),(-60,138),(-35,108),(15,88),(122,88),(122,342)]
EDGE = [(-98,0),(98,0),(98,73),(18,73),(-33,94),(-79,136),(-98,136)]


def upright(shape):
    return shape.mirror('XY').rotate((0,0,0),(1,0,0),90).translate((0,-12,30))


def export_part(name, part):
    body = part.mirror('YZ')
    bb = body.BoundingBox()
    body = body.translate((-bb.xmin,-bb.ymin,-bb.zmin))
    path = OUT/'panel'/f'{name}.stl'
    assert body.exportStl(str(path), tolerance=.025, angularTolerance=.24, relative=False)
    size, volume = p.stl_check(path)
    assert abs(volume/body.Volume()-1) < .005
    print(name, [round(x,2) for x in size])


def fascia():
    slab = (cq.Workplane('XY').polyline(EDGE).close().extrude(8)
            .edges('|Z').fillet(9).val())
    hot = a.profile(HOT, -1, 10)
    for area in (hot,p.inlet(),p.heat_window()):
        assert slab.intersect(area).Volume() < .001
    key, pocket = p.joint(15)
    pieces = {}
    for i,y in enumerate((19,59),1):
        slab = slab.cut(pocket.translate((0,y,0)))
        pieces[f'W_0{i}'] = key.translate((0,y,p.LAND))
    for name, sign in [('P3',-1),('P4',1)]:
        pieces[name] = slab.intersect(p.box(sign*50.2,70,100,150,-1,10)).clean()
    for i,(center,width) in enumerate(((-93,23),(-74,4)),1):
        pieces[f'A_P3_{i}'] = pieces['P3'].intersect(p.strip(center,width))
        pieces['P3'] = pieces['P3'].cut(p.strip(center,width,gap=.2)).clean()
    for name in ('W_01','W_02'):
        for tile in ('P3','P4'):
            area = pieces[name].translate((0,0,-.05)).intersect(pieces[tile]).Volume()/.05
            assert abs(area-p.land_area(15)) < .01
    group = cq.Assembly(name='01_A_Fascia')
    for name, part in pieces.items():
        color = p.ORANGE if name.startswith('A_') else p.LINK if name.startswith('W_') else p.GREY
        a.add(group, name, upright(part), color)
        if name != 'W_02':
            export_part('W' if name == 'W_01' else name, part)
    file = OUT/'A-open-panel.step'
    group.export(str(file))
    read = cq.Assembly.importStep(str(file)).toCompound()
    assert len(read.Solids()) == 6 and read.isValid()
    return group


def equipment():
    ref = cq.Assembly(name='06_Equipment_REF')
    a.add(ref,'Chassis_REF',a.front(0,12,201,244,24,342,14),a.CASE)
    lid = a.hinged(a.front(121,0,201,242,11,341,13))
    # Approximate the long shoulder with tapered ends. The portion on the
    # red cover replaces the matching band, flush with the outer lid plane.
    x = -122-HINGE_OUT
    side = [(-122,60),(x,86),(x,307),(-122,336)]
    shell = cq.Workplane('XZ', origin=(0,40,0)).polyline(side).close().extrude(40).val()
    shell = shell.cut(a.hinged(p.box(0,35.5,120,60,30,340)))
    insert = a.hinged(p.box(4,0,24,11,60,276)).cut(p.box(0,12,244,24,0,400))
    black = shell.fuse(insert).clean()
    a.add(ref,'Hinge_shroud_16_REF',black,a.CASE)
    a.add(ref,'Lid_REF',lid.cut(black).clean(),a.RED)
    return ref


def audit(data):
    s = {k:v[0] for k,v in data.items()}
    # Entire filled polygon, not just the highlighted strokes. Extrude toward
    # the room through the panel, trim, both pads and the outer uprights.
    keep = upright(a.profile(HOT,-20,32))
    for name,body in s.items():
        if not name.endswith('_REF'):
            assert body.intersect(keep).Volume() < .001, name
    hinge = s['Hinge_shroud_16_REF']
    for name in ('Cradle_L','Front_pad_L','Rear_pad_L','Cage','Dock_U',
                 'Laptop_plug_55_REF','P3','DC_1740_REF'):
        gap = hinge.distance(s[name])
        print('Shroud clearance',name,round(gap,3))
        assert gap > 1.9, (name,gap)
    old = a.parts(cq.Assembly.importStep(str(a.TARGET)))
    print('Prior left return overlap mm3', round(hinge.intersect(old['Cradle_L'][0]).Volume(),1))
    section = upright(a.profile(HOT,1.95,.1))
    area = sum(body.intersect(section).Volume()/.1 for name,(body,_) in old.items()
               if name in ('P1','P2','P3','P4'))
    print('Prior panel projected over estimated hot zone mm2',round(area,1))
    print('Approximate hot area mm2',round(section.Volume()/.1,1))
    print('Panel to heat zone gap',round(keep.distance(s['P3']),2),round(keep.distance(s['P4']),2))


def mark_heat():
    # Split the reference casing, preserving its exterior and total volume.
    # The coloured region is removable in CAD, never a printable overlay.
    asm = cq.Assembly.importStep(str(OUT/'M4040-A-green.step'))
    ref = next(g for g in asm.children if g.name == '06_Equipment_REF')
    case = next(n for n in ref.children if n.name == 'Chassis_REF')
    original = case.obj
    region = upright(a.profile(HOT,11,1.3))
    patch = original.intersect(region).clean()
    case.obj = original.cut(region).clean().Solids()[0]
    a.add(ref,'Hot_zone_REF',patch,cq.Color(.99,.71,.06,1,True))
    path = OUT/'M4040-A-heat.step'
    asm.export(str(path))
    loaded = a.parts(cq.Assembly.importStep(str(path)))
    assert len(loaded) == 42 and all(obj.isValid() for obj,_ in loaded.values())
    body, mark = (loaded[k][0] for k in ('Chassis_REF','Hot_zone_REF'))
    assert abs(body.Volume()+mark.Volume()-original.Volume()) < .001
    assert mark.intersect(body).Volume() < .001
    assert abs(loaded['Hot_zone_REF'][1][1]-.71) < .001
    print('Heat STEP, mm2:',round(mark.Volume()/.3,1))


if __name__ == '__main__':
    (OUT/'panel').mkdir(exist_ok=True,parents=True)
    model = cq.Assembly(name='M4040_A_open_20deg')
    ref = equipment()
    dock, cord = a.power(ref)
    for group in (fascia(),*a.frame(open_top=True),a.selector(),dock,ref,cord):
        model.add(group)
    model.export(str(STEP))
    data = a.verify(model, STEP, open_top=True)
    audit(data)
    mark_heat()
    if '--preview' in sys.argv:
        data['Heat_map'] = (upright(a.profile(HOT,11.7,.3)),(.99,.71,.06,1))
        a.preview(data,Path(sys.argv[sys.argv.index('--preview')+1]))
