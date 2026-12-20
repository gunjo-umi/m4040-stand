"""Green A2. Pass --large to compare edge-to-edge and inset marks, mm."""
from math import sqrt
import sys
from pathlib import Path
import cadquery as cq
from edge_study import design
from open_a import OUT, upright, a, p


def symbol(style, gap=0):
    if style in ('full','bold','inset'):
        weight = 17 if style == 'bold' else 10
        tip = 74 + weight / sqrt(2)
        # Long diagonal strokes are trimmed to the actual panel edges.
        # Widen the groove normal to the strokes, keeping both ends open.
        inside = tip - weight*sqrt(2)
        pts = [(tip-45,45),(tip,0),(tip-45,-45),
               (inside-45,-45),(inside,0),(inside-45,45)]
        profile = cq.Workplane('XY',origin=(0,35.5,-gap)).polyline(pts).close()
        if gap:
            profile = profile.offset2D(gap, kind='intersection')
        body = profile.extrude(.8+gap).edges('|Z').fillet(2+gap).val()
        height = 65+2*gap if style == 'inset' else 71+2*gap
        return upright(body.intersect(p.box(49,35.5,98,height,-1,3)).clean())
    if style in ('disc','halo'):
        plane = cq.Workplane('XY', origin=(58,35.5,-gap))
        profile = (plane.circle(19+gap) if style == 'disc' else
                   plane.circle(23+gap).circle(16-gap))
        return upright(profile.extrude(.8+gap).val())
    plane = cq.Workplane('XY', origin=(62, 35.5, -gap))
    if style == 'dot':
        profile = plane.circle(8.5 + gap)
    elif style == 'ring':
        profile = plane.circle(11.5 + gap).circle(7.5 - gap)
    else:
        # A 5 mm stroke with eased corners echoes the diagonal of the left panel.
        profile = plane.polyline([(-5.5,14.5),(9,0),(-5.5,-14.5),
                                  (-9,-11), (2,0),(-9,11)]).close()
        if gap:
            profile = profile.offset2D(gap, kind='intersection')
    part = profile.extrude(.8+gap)
    if style == 'chevron':
        part = part.edges('|Z').fillet(1.4+gap)
    return upright(part.val())


if __name__ == '__main__':
    large = '--large' in sys.argv
    folder = OUT/('arrows-large' if large else 'arrows')
    folder.mkdir(exist_ok=True)
    data = {}
    options = (('full','bold','disc','halo','chevron','inset') if large else
               ('dot','chevron','ring','plain'))
    for i, style in enumerate(options,1):
        assembly = cq.Assembly(name='A2_green_'+style)
        fascia = design(2)
        if style != 'plain':
            panel = fascia.objects['P4']
            recess = symbol(style,.2)
            panel.obj = panel.obj.cut(recess).clean()
            a.add(fascia,'A_P4_'+style,symbol(style),p.GREEN)
        assembly.add(fascia)
        for group in cq.Assembly.importStep(str(OUT/'M4040-A-green.step')).children:
            if group.name != '01_A_Fascia':
                assembly.add(group)
        path = folder/f'A2-green-{style}.step'
        assembly.export(str(path))
        loaded = a.parts(cq.Assembly.importStep(str(path)))
        expected = a.parts(assembly)
        assert expected.keys() == loaded.keys()
        for name,(body,color) in loaded.items():
            assert body.isValid() and len(body.Solids()) == 1, name
            assert abs(body.Volume()-expected[name][0].Volume()) < .02
            if name.startswith(('A_P','Inlay_')):
                assert max(abs(c-d) for c,d in zip(color,p.GREEN.toTuple())) < .001
            if name.startswith(('P4','A_P4')):
                if name.startswith('A_P4'):
                    bounds = body.BoundingBox()
                    print(style, 'z', round(bounds.zmin,2), round(bounds.zmax,2))
                    if style in ('full','bold'):
                        assert abs(bounds.zmin-30)<.001 and abs(bounds.zmax-101)<.001
                        for z in (30.01,100.0):
                            assert body.intersect(p.box(50,-12,100,5,z,.1)).Volume()>1
                for other,(obj,_) in loaded.items():
                    if name != other and body.BoundingBox().xmin < obj.BoundingBox().xmax:
                        assert body.intersect(obj).Volume() < .001, (name,other)
            data[f'{i}_{name}'] = body,color
        print(style, len(loaded), 'bodies')
    a.preview(data, Path(sys.argv[1]))
