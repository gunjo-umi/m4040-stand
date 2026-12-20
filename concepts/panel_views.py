"""Rebuild visual checks from the validated STL set in panel-fit."""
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
yellow = b.material('Yellow', (.99, .745, .045))
green = b.material('Green', (.125, .451, .332))
graphite = b.material('Contrast for connectors', (.28, .31, .33))


def mesh(name, color, shift=(0, 0, 0), rotation=0, fitted=False):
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
            pos = (-u, w-12, v+b.H) if fitted else (u, v, w)
            ids.append(vertices.setdefault(tuple(a/1000 for a in pos), len(vertices)))
        faces.append(ids)
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(list(vertices), [], faces)
    geometry.materials.append(color)
    return b.link(name, geometry)


def assembly(letter, color):
    for i in range(1, 5):
        mesh(f'P{i}', color if letter == 'C' and i == 2 else b.grey, fitted=True)
    for kind, (x, y, angle) in zip(data['key_types'], data['keys']):
        mesh(kind, b.grey, (x, y, data['key_z']), angle, True)
    x, y, angle = data['splint']
    mesh('S', b.grey, (x, y, 8), angle, True)
    for name in data['parts']:
        if name.startswith(letter+'_'):
            mesh(name, color, (0, 0, -.8), fitted=True)


for i, accent in enumerate((b.orange, green, yellow, b.orange), 1):
    b.group = b.link(f'Arch-{i}', None)
    b.group.location.x = (i-2.5)*.338-.013
    b.group.rotation_euler.z = math.radians(-16)
    b.machine()
    compact.base()
    compact.power()
    for obj in b.group.children:
        if obj.type == 'MESH' and obj.data.materials[0] == b.orange:
            obj.data.materials[0] = accent
    assembly('ABCD'[i-1], accent)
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
        tile = mesh(f'P{i}', yellow if i == 2 else b.grey, (sx*spread, sy*spread, 0))
        if spread:
            highlight(tile)
    for kind, (x, y, angle) in zip(data['key_types'], data['keys']):
        if spread:
            x += spread*(1 if x > 0 else -1) if angle else 0
            y += spread*(1 if y > 171 else -1) if not angle else 0
        mesh(kind, graphite, (x, y, 0 if spread else data['key_z']), angle)
    x, y, angle = data['splint']
    mesh('S', graphite, (x-spread, y, 0 if spread else 8), angle)
    b.group = None

b.group = b.link('Arch-7', None)
for x, kind, half in [(-30, 'W', 'TestW'), (30, 'K', 'Test')]:
    for rotation in (0, 180):
        highlight(mesh(half, b.grey, (x, 0, 0), rotation))
    mesh(kind, graphite, (x, 24, 0))
b.group = None

if __name__ == '__main__':
    compact.render('panel-colours.png', (1, 2, 3, 4), 2620, 910, 1.37,
                   (0, -2, .53), (0, .02, .184))
    compact.render('panel-joints.png', (5, 6), 1680, 1060, .69,
                   (0, .064, 2), (0, .171, 0))
    compact.render('panel-bond.png', (7,), 1560, 700, .130,
                   (.009, -.09, .18), (0, .008, .004))
    for obj in b.scene.objects:
        if obj.parent:
            obj.hide_render = False
