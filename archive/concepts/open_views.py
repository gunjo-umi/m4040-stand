"""Blender background job. Read the preview mesh exported by open_a.py."""
from pathlib import Path
import json
import math
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact import b, render


def view(index, x, angle, heat=False, orange=False):
    b.group = b.link('Arch-%s' % index, None)
    b.group.location.x = x
    b.group.rotation_euler.z = math.radians(angle)
    for name, (rgb, vertices, faces) in data.items():
        if name == 'Heat_map' and not heat:
            continue
        if not orange and name.startswith(('A_P','Inlay_')):
            rgb = (.135,.52,.365)
        mat = tuple(rgb)
        if mat not in colors:
            colors[mat] = b.material(name, rgb)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(t/1000 for t in v) for v in vertices],[],faces)
        mesh.materials.append(colors[mat])
        b.link(name,mesh)
    b.group = None


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    colors = {}
    view(1,-.161,-22)
    view(2,.174,142)
    view(3,.042,0,heat=True)
    view(4,0,0)
    view(5,.242,-22,orange=True)
    folder = b.root/'review'/'A-open'
    render(folder/'A-open.png',(1,2),1760,1020,.87,(0,-2,.56),(0,.016,.185))
    render(folder/'A-heat.png',(3,),1080,1160,.424,(0,-2,.186),(0,0,.186))
    render(folder/'A-hinge.png',(4,),1260,1000,.248,(-1.3,.63,.51),(-.109,.032,.111))
    render(folder/'A-options.png',(1,5),1640,930,.844,(0,-2,.55),(0,.02,.185))
    for obj in b.scene.objects:
        if obj.parent:
            obj.hide_render = False
