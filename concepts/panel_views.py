"""Rebuild A assembly from the STEP preview and joint details from actual STLs."""
import json
import math
import struct
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compact
from compact import b

folder = b.root/'panel-fit'
data = json.loads((folder/'parts.json').read_text())
graphite = b.material('Contrast for connectors', (.28, .31, .33))


def mesh(name, color, shift=(0, 0, 0), rotation=0):
    fid = (folder/f'{name}.stl').read_bytes()
    ox, oy, oz = data['parts'][name]['origin']
    dx, dy, dz = shift
    c, s = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
    vertices, faces = {}, []
    for tri in struct.iter_unpack('<12fH', fid[84:]):
        ids = []
        for i in (3, 6, 9):
            x, y, z = tri[i]+ox, tri[i+1]+oy, tri[i+2]+oz
            u, v, w = x*c-y*s+dx, y*c+x*s+dy, z+dz
            pos = (u, v, w)
            ids.append(vertices.setdefault(tuple(a/1000 for a in pos), len(vertices)))
        faces.append(ids)
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(list(vertices), [], faces)
    geometry.materials.append(color)
    return b.link(name, geometry)


def assembly(path):
    data = json.loads(path.read_text())
    finishes = {}
    green = b.material('Green A', (.135, .52, .365))
    for i, x, angle in [(1, -.153, -22), (2, .166, 142), (3, .245, -22),
                        (4, -.181, -22), (8, -.178, 126)]:
        b.group = b.link(f'Arch-{i}', None)
        b.group.location.x = x
        b.group.rotation_euler.z = math.radians(angle)
        for name, (rgb, vertices, triangles) in data.items():
            if i == 8 and not name.startswith(('Dock_', 'Cage', 'Bottom_', 'Top_',
                                               'Adapter_', 'AC_', 'DC_', 'Ferrite', 'Laptop_plug')):
                continue
            if tuple(rgb) not in finishes:
                finishes[tuple(rgb)] = b.material(name, rgb)
            geometry = bpy.data.meshes.new(name)
            geometry.from_pydata([tuple(a/1000 for a in p) for p in vertices], [], triangles)
            accent = name.startswith(('A_P', 'Inlay_'))
            geometry.materials.append(green if i in (3,4) and accent else finishes[tuple(rgb)])
            b.link(name, geometry)
        b.group = None


# Rear face up. Highlight only the planar lands in the exploded view.
def highlight(obj):
    obj.data.materials.append(b.orange)
    for poly in obj.data.polygons:
        if poly.normal.z > .99 and abs(poly.center.z*1000-data['key_z']) < .001:
            poly.material_index = 1


for j, spread in ((5, 23), (6, 0)):
    b.group = b.link(f'Arch-{j}', None)
    b.group.location.x = -.168 if spread else .168
    for i in range(1, 5):
        sx, sy = (1 if i % 2 else -1), (1 if i <= 2 else -1)
        tile = mesh(f'P{i}', b.grey, (sx*spread, sy*spread, 0))
        if spread:
            highlight(tile)
    for kind, (x, y, angle) in zip(data['key_types'], data['keys']):
        if spread:
            x += spread*(1 if x > 0 else -1) if angle else 0
            y += spread*(1 if y > 171 else -1) if not angle else 0
        mesh(kind, graphite, (x, y, 0 if spread else data['key_z']), angle)
    x, y, angle = data['splint']
    mesh('S', graphite, (x-spread, y, 0 if spread else data['splint_z']), angle)
    b.group = None

b.group = b.link('Arch-7', None)
for x, kind, half in [(-30, 'W', 'TestW'), (30, 'K', 'Test')]:
    for rotation in (0, 180):
        highlight(mesh(half, b.grey, (x, 0, 0), rotation))
    mesh(kind, graphite, (x, 24, 0))
b.group = None

if __name__ == '__main__':
    if '--' in sys.argv:
        assembly(Path(sys.argv[sys.argv.index('--')+1]))
        compact.render('A-review.png', (4, 2), 1920, 1110, .882,
                       (0, -2, .69), (0, .02, .185))
        compact.render('A-stripes.png', (1, 3), 1920, 1110, .834,
                       (0, -2, .55), (0, .02, .185))
        compact.render('A-cable.png', (8,), 1100, 1440, .4,
                       (-.24, -2, .45), (-.15, -.15, .184))
    compact.render('panel-joints.png', (5, 6), 1680, 1060, .69,
                   (0, .064, 2), (0, .171, 0))
    compact.render('panel-bond.png', (7,), 1560, 700, .130,
                   (.009, -.09, .18), (0, .008, .004))
    for obj in b.scene.objects:
        if obj.parent:
            obj.hide_render = False
