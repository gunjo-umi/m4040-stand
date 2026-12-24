"""Independent A short-fascia design comparisons. No slicing or hardware changes."""
import sys
from pathlib import Path
import cadquery as cq
from open_a import OUT, HOT, upright, a, p


def design(number):
    if number == 1:
        top = (cq.Workplane('XY').moveTo(-98,0).lineTo(98,0).lineTo(98,61)
               .radiusArc((85,74),-13).lineTo(19,74)
               .bezier([(-35,74),(-40,130),(-84,130)],includeCurrent=True)
               .radiusArc((-98,116),-14).close().extrude(8).val())
        mask = top.cut(top.translate((0,-7,0)))
    elif number == 2:
        pts = [(-98,0),(98,0),(98,71),(-11,71),(-63,123),(-98,123)]
        top = cq.Workplane('XY').polyline(pts).close().extrude(8).edges('|Z').fillet(6).val()
        mask = a.profile([(-110,-2),(-59,-2),(-23,69),(-90,136),(-110,136)],-1,11)
    else:
        top = (cq.Workplane('XY').moveTo(-98,0).lineTo(98,0).lineTo(98,63)
               .radiusArc((86,75),-12).lineTo(80,75)
               .bezier([(50,75),(47,56),(18,56)],includeCurrent=True)
               .lineTo(-18,56).bezier([(-47,56),(-50,75),(-80,75)],includeCurrent=True)
               .lineTo(-86,75).radiusArc((-98,63),-12).close().extrude(8).val())
        mask = p.box(0,30,49,5,-1,10,2.4)
    for area in (a.profile(HOT,-1,10),p.inlet(),p.heat_window()):
        assert top.intersect(area).Volume() < .001
    edge = top.intersect(mask).intersect(p.box(0,70,220,160,0,.8))
    slab = top.cut(p.box(0,30,49.4,5.4,-.1,.9,2.6) if number==3 else edge)
    key, slot = p.joint(15)
    group = cq.Assembly(name='01_A_Fascia')
    for i,y in enumerate((14,42),1):
        slab = slab.cut(slot.translate((0,y,0)))
        a.add(group,f'W_0{i}',upright(key.translate((0,y,p.LAND))),p.LINK)
    for tile, sign in [('P3',-1),('P4',1)]:
        crop = p.box(50.2*sign,70,100,160,-1,10)
        a.add(group,tile,upright(slab.intersect(crop).clean()))
        insert = edge.intersect(crop)
        if insert.Solids():
            a.add(group,'A_'+tile+'_edge',upright(insert.clean()),p.GREEN)
    print(number, 'clearance mm',round(top.distance(a.profile(HOT,-1,10)),2))
    return group


if __name__ == '__main__':
    source = cq.Assembly.importStep(str(OUT/'M4040-A-green.step'))
    dest = OUT/'edges'
    dest.mkdir(exist_ok=True)
    small = {}
    for i in (1,2,3):
        model = cq.Assembly(name=f'A_edge_{i}')
        model.add(design(i))
        for g in source.children:
            if g.name != '01_A_Fascia':
                model.add(g)
        for color, rgb in [('green',p.GREEN),('orange',p.ORANGE)]:
            for node in model.objects.values():
                if node.name.startswith(('A_P','Inlay_')):
                    node.color = rgb
            file = dest/f'A-{i}-{color}.step'
            model.export(str(file))
            got = a.parts(cq.Assembly.importStep(str(file)))
            assert got.keys()==a.parts(model).keys()
            for name,(item,c) in got.items():
                assert item.isValid() and len(item.Solids()) == 1
                if name.startswith(('A_P','Inlay_')):
                    assert abs(c[1]-rgb.toTuple()[1]) < .001
            if color == 'green':
                for name,(item,c) in got.items():
                    if name.startswith(('A_P','P3','P4','W_')):
                        small[f'{i}_{name}'] = item,c
                        for other,(body,_) in got.items():
                            if other!=name and other != 'DC_1740_REF':
                                assert item.intersect(body).Volume() < .001, (name,other)
    a.preview(small,Path(sys.argv[1]))
