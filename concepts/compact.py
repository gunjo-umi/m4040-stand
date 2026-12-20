"""Run as a separate Blender 5.2 background job, not in a working scene."""
import math as m
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import base_studies as forms
from base_studies import b, sweep, plate, deck, grey, rubber
from compact_check import tray_position
from mathutils import Matrix

# Set to 11 to show the longer front contacts for a lightweight print.
EXTENSION = 0


def base():
    forms.rails(3, compact=True)
    forms.arch(compact=True)
    # Left rail broadens for the power cassette. The opposite rail turns
    # inward to meet the angle selector. Leave the middle open for DC.
    left = [(-132, -27), (-88, -27), (-88, 11), (-92, 27),
            (-100, 46), (-102, 57), (-99, 71), (-87, 88), (-90, 112),
            (-122, 112), (-130, 92), (-129, 81), (-122, 60),
            (-122, 49), (-131, 22)]
    right = [(88, -27), (132, -27), (131, 14), (127, 30),
             (110, 51), (104, 65), (104, 100), (67, 101), (65, 76),
             (77, 56), (89, 39), (93, 26), (93, 15)]
    sweep('Hinge rail', left, (0, 0, 10), 13, 'XY', 3)
    sweep('Waisted rail', right, (0, 0, 10), 13, 'XY', 3)
    deck('Cassette foot', -88, 96, 10, 68, 68, 14, 9, 2.5)
    deck('Selector foot', 72, 101, 9, 69, 58, 12, 9, 2.5)
    # Recessed rear crossmember. DC lead exits to its left.
    link = [(-61, 88), (-20, 70), (-10, 68), (8, 68), (18, 70), (53, 87),
            (53, 109), (11, 90), (4, 89), (-8, 89), (-17, 91), (-61, 111)]
    sweep('Wishbone', link, (0, 0, 9), 11, 'XY', 2.4)
    for x in (-108, 108):
        if EXTENSION:
            deck('Removable toe', x, -45, 7, 46, 40, 7, 6, 2)
        plate('Front grip', x, -39.5-EXTENSION/2, 2, 42, 25+EXTENSION, 4, 1.5, rubber, .65)
    for x in (-88, 83):
        plate('Rear grip', x, 114, 2, 38, 27, 4, 1.5, rubber, .65)


def open_face():
    # Preserve the B2 inlet. Remove the full adjacent region in a single
    # through-cut. The two apertures contain no printed ribs or backing.
    panel = plate('Twin aperture panel', 0, -8, b.H+171, 248, 8, 342, 17, grey)
    b.opening(panel, -17, b.H+232, 136, 194, 46, -.36)
    for side in (-1, 1):
        b.opening(panel, side*120, b.H+54, 44, 140, 12)
    # A continuous rounded tapered opening parallel to the original diagonal.
    loop = forms.arc(90, 307, 22, 0, 90)
    loop += forms.arc(45, 313, 16, 90, 199.8)
    loop += forms.arc(96, 171, 16, 199.8, 360)
    cut = sweep('Opening', loop, (0, -8, b.H), 32, 'XZ', .2)
    cut.hide_render = True
    cut.hide_set(True)
    cut.display_type = 'WIRE'
    boolean = panel.modifiers.new('Open Ctrl area', 'BOOLEAN')
    boolean.operation, boolean.solver, boolean.object = 'DIFFERENCE', 'EXACT', cut
    panel.modifiers.new('Merge cut seams', 'WELD').merge_threshold = .00008
    b.soften(panel, 1.6)
    panel.modifiers.new('Flat caps', 'TRIANGULATE')
    b.badge()
    # Mock OEM details only. Positions need a measured photograph.
    for s in (-1, 1):
        plate('OEM rubber', s*100, -.85, b.H+321, 22, 2, 8, 3.9, rubber, .5)
    plate('OEM battery', -94, -.32, b.H+201, 34, .8, 192, 4, rubber, .28)
    plate('Latch', -94, -.85, b.H+266, 12, .7, 24, 3, b.slot, .22)


def power():
    # Rotate about the vertical axis, then locate on a matching pair of seats.
    before = set(bpy.data.objects)
    b.adapter()
    x, y = tray_position(b.ANGLE)
    origin = Vector((-.092, .111, 0))
    center = Vector((x/1000, y/1000, 0))
    rot = Matrix.Rotation(m.radians(b.ANGLE), 3, 'Z')
    for obj in set(bpy.data.objects)-before:
        if obj.name.startswith('Plug mockup'):
            continue
        if obj.type == 'CURVE':
            points = obj.data.splines[0].bezier_points
            if obj.name.startswith('DC path'):
                route = [(x,y,39), (x+4,y-9,30), (-70,58,24),
                         (-63,41,14), (-63,22,11), (-63,10,18)]
                for pt, xyz in zip(points, route):
                    pt.co = Vector(xyz)/1000
            else:
                for pt in points:
                    if pt.co.z > .20:
                        pt.co = center+rot@(pt.co-origin)
            continue
        obj.location = center+rot@(obj.location-origin)
        obj.rotation_euler = (rot@obj.rotation_euler.to_matrix()).to_euler()


def build(index, layout, x, angle, equipped, opening=20):
    b.ANGLE = opening
    b.group = b.link('Arch-%d' % index, None)
    b.group.location.x = x
    b.group.rotation_euler.z = m.radians(angle)
    if layout == 'short':
        base()
    else:
        forms.rails(3)
        forms.arch()
    if equipped:
        b.machine()
        open_face()
        power()
    b.group = None


scene = b.scene


def lineup():
    build(1, 'short', -.192, -24, True)
    build(2, 'short', .193, 138, True)
    build(3, 'original', -.175, 0, False)
    build(4, 'short', .175, 0, False)
    for i, angle in enumerate((15, 20, 25)):
        build(i+5, 'short', (i-1)*.315, 0, True, angle)


def render(name, groups, width, height, scale, eye, target):
    for obj in scene.objects:
        if obj.parent and obj.parent.name.startswith('Arch-'):
            obj.hide_render = (int(obj.parent.name.split('-')[1]) not in groups
                               or obj.name.startswith('Opening'))
    scene.camera.location = eye
    scene.camera.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    b.cam.ortho_scale = scale
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(b.root/'docs'/name)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    lineup()
    render('compact.png', (1, 2), 1890, 1120, .829, (0, -2, .72), (0, .025, .183))
    render('footprint.png', (3, 4), 1800, 720, .68, (0, .04, 2), (0, .04, 0))
    render('parallel.png', (5, 6, 7), 2130, 660, .95, (0, .06, 2), (0, .06, 0))
for obj in scene.objects:
    if obj.parent:
        obj.hide_render = obj.name.startswith('Opening')
