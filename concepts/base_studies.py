"""Blender -b --factory-startup -P concepts/base_studies.py
Three alternative visual envelopes for B2. Millimetres, not fabrication geometry.
"""
import math as m
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b2 as b

grey, orange, rubber = b.grey, b.orange, b.shell
plate = b.plate


def sweep(name, path, center, depth, plane, edge, finish=grey):
    # Counterclockwise profile. Orient local u,v to XZ, YZ or XY.
    n = len(path)
    verts = []
    for offset in (-depth/2, depth/2):
        for u, v in path:
            xyz = {'XZ': (u, -offset, v), 'YZ': (offset, u, v),
                   'XY': (u, v, offset)}[plane]
            verts.append(Vector(xyz)/1000)
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, n*2))]
    faces.extend((i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(finish)
    ob = b.link(name, mesh)
    ob.location = Vector(center)/1000
    b.soften(ob, edge)
    return ob


def deck(name, x, y, z, w, d, h, radius, edge, finish=grey):
    sweep(name, b.outline(w, d, radius), (x, y, z), h, 'XY', edge, finish)


def arc(x, z, r, start, end, count=12):
    angles = [m.radians(start+(end-start)*i/count) for i in range(count+1)]
    return [(x+r*m.cos(t), z+r*m.sin(t)) for t in angles]


def rails(style, compact=False):
    # Four contact patches stay inside the original 266 x 210 footprint.
    for s in (-1, 1):
        x = 108*s
        for y in (() if compact else (-48, 128)):
            narrow = style == 2 and y < 0
            plate('Grip', 115*s if narrow else x, y, 2, 28 if narrow else 42, 28, 4, 1.5, rubber, .75)
        if not compact:
            deck('Rear skid', x, 81, 10, 50, 128, 13, 10, 3)
        deck('Bearing', 103*s, 2, 21, 50, 69, 18, 7, 2)
        depth = 5 if s < 0 else 13
        stop_x = -81 if s < 0 else 87
        plate('Inner stop', stop_x, 25+depth/2, 83, 19, depth, 123, 8, grey, 1.6)
        plate('Stop pad', stop_x, 24.7, 89, 15, 1.4, 106, 7, rubber, .4)
        plate('Grip pad', s*112, -6.5, 89, 16, 13, 108, 7, rubber, 1)
        if style == 2:
            # The side silhouette turns continuously from the foot into the post.
            side = [(-61, 3.6), (16, 3.6), (16, 16), (-11, 16), (-11, 141)]
            side += arc(-17.75, 141, 6.75, 0, 180)[1:]
            side += [(-24.5, 49)] + arc(-54.5, 49, 30, 0, -90)[1:]
            side += arc(-57, 11, 8, 90, 180) + arc(-61, 7.6, 4, 180, 270)[:-1]
            sweep('Turned runner', side, (s*116.5, 0, 0), 33, 'YZ', 3.4)
            plate('Side return', s*128, 4, 81, 9, 33, 123, 4, grey, 3)
        else:
            plate('Post', s*112, -18, 84, 24, 13, 128, 10, grey, 3)
            plate('Side return', s*128, 1, 83, 10, 40, 122, 4, grey, 3)
        plate('Citrus inlay', s*(116.5 if style == 2 else 112), -24.4,
              114, 4.8, 2, 39, 2, orange, .65)
    if not compact:
        deck('Rear tie', 0, 127, 10, 174, 24, 12, 6, 2)
    b.angle_key(compact)


def plinth():
    # Low, rounded two-level plinth. Keep the DC route open below the computer.
    deck('Floating lip', 0, -40, 18.5, 266, 50, 21, 12, 4)
    deck('Shadow line', 0, -39, 6, 261, 47, 5, 10, 1.5, rubber)
    for s in (-1, 1):
        deck('Side continuation', 108*s, 2, 12, 49, 48, 16, 7, 3)
    plate('Flush accent', 0, -64.8, 18, 39, 1, 3, 1.2, orange, .35)


def blade():
    # Internal brace on the room side of the power inlet.
    deck('Underbody tie', 0, -18, 19, 175, 11, 12, 4, 1.8)


def arch(compact=False):
    # One uninterrupted bridge. The lower opening echoes the face cut-out.
    profile = [(-125, 3.5), (-94, 3.5)]
    profile += arc(-94, 19.5, 16, -90, -38)[1:]
    profile += arc(-68.9, -.1, 16, 142, 90)[1:]
    profile += arc(68.9, -.1, 16, 90, 38)[:-1]
    profile += arc(94, 19.5, 16, 218, 270)
    profile += [(125, 3.5)] + arc(125, 11.5, 8, -90, 0)[1:]
    profile += arc(118, 14, 15, 0, 90)
    profile += arc(-118, 14, 15, 90, 180)
    profile += arc(-125, 11.5, 8, 180, 270)[:-1]
    sweep('Soft arch', profile, (0, -37 if compact else -44, 0),
          31 if compact else 42, 'XZ', 3.2)
    for s in (-1, 1):
        if not compact:
            deck('Bridge heel', 108*s, 0, 12, 49, 54, 16, 7, 3)
        for k in range(4):
            plate('Short reed', s*(100+5*k), -53 if compact else -65.5, 16.5, 2.6, 2, 12, 1, grey, .6)


if __name__ == '__main__':
    for i, option in enumerate((plinth, blade, arch), 1):
        b.group = b.link('Study-%d' % i, None)
        b.group.location.x = (i-2)*.36-.014
        b.group.rotation_euler.z = m.radians(-22)
        b.machine()
        b.face()
        b.adapter()
        rails(i)
        option()
        b.group = None

    scene = b.scene
    scene.render.resolution_x, scene.render.resolution_y = 2280, 1090
    b.cam.ortho_scale = 1.105
    b.aim(scene.camera, (0, -2, .65))
    scene.render.filepath = str(b.root/'docs'/'base-lineup.png')
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)

    # Lower, near-front detail at the same scale for all three concepts.
    scene.render.resolution_y = 440
    scene.camera.location = (0, -2, .422)
    scene.camera.rotation_euler = (Vector((0, 0, .068))-scene.camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(b.root/'docs'/'base-detail.png')
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
