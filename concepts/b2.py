"""Blender 5.2: blender -b --factory-startup -P concepts/b2.py
Visual study only. All design dimensions in mm. No printable parts.
"""
import math as m
from pathlib import Path
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
scene.unit_settings.length_unit = 'MILLIMETERS'
H = 30  # desktop to underside
ARM = 118  # restraint above the underside
ANGLE = 20
RADIUS = 202
group = None


def material(name, rgb, rough=.46):
    mat = bpy.data.materials.new(name)
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = [v ** 2.2 for v in rgb] + [1]
    shader.inputs['Roughness'].default_value = rough
    return mat


grey = material('Stone grey', (.55, .57, .58))
orange = material('Orange', (.99, .39, .07))
shell = material('Existing case', (.155, .16, .17))
slot = material('Vent shadow', (.036, .04, .045))
lid = material('Original lid', (.60, .08, .11), .28)
table = material('Studio', (.79, .78, .75))


def link(name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.parent = group
    return obj


def outline(w, h, r):
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    if not r:
        return [(a*w/2, b*h/2) for a, b in corners]
    n = 12 if r > 5 else 5
    points = []
    for i, (a, b) in enumerate(corners):
        for k in range(n+1):
            t = (i+k/n)*m.pi/2
            points.append((a*(w/2-r)+r*m.cos(t), b*(h/2-r)+r*m.sin(t)))
    return points


def plate(name, x, y, z, w, depth, h, r, mat, edge=0, slope=0):
    pts = outline(w, h, r)
    n = len(pts)
    verts = [((a+b*slope)/1000, d/2000, b/1000)
             for d in (-depth, depth) for a, b in pts]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    faces.extend((i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    obj = link(name, mesh)
    obj.location = Vector((x, y, z))/1000
    if edge:
        soften(obj, edge)
    return obj


def soften(obj, size):
    b = obj.modifiers.new('Edge radius', 'BEVEL')
    b.width, b.segments, b.harden_normals = size/1000, 4, True
    b.angle_limit = .55
    obj.modifiers.new('Flat faces', 'WEIGHTED_NORMAL')


def opening(panel, x, z, w, h, radius, slope=0):
    cutter = plate('Opening', x, -9, z, w, 30, h, radius, shell, slope=slope)
    cutter.display_type = 'WIRE'
    cutter.hide_render = True
    cutter.hide_set(True)
    mod = panel.modifiers.new('Air inlet', 'BOOLEAN')
    mod.operation, mod.solver, mod.object = 'DIFFERENCE', 'EXACT', cutter


def machine():
    plate('M4040 base', 0, 12, H+171, 244, 24, 342, 14, shell, 3)
    a = m.radians(ANGLE)
    for dy, thickness, finish in [(.95, 9, lid), (-4.5, 2, slot)]:
        obj = plate('Display', -118+121*m.cos(a)-dy*m.sin(a), 30+121*m.sin(a)+dy*m.cos(a),
                    H+171, 242, thickness, 341, 13, finish, .8)
        obj.rotation_euler.z = a
    for z in [H+33, H+309]:
        plate('Hinge', -115, 26, z, 9, 12, 34, 3, shell, 2)
    # Placeholder underside inlets and exposed side exhaust.
    for x, z, count, rows in [(-35, H+279, 13, 4), (4, H+182, 10, 2)]:
        for i in range(count):
            for j in range(rows):
                plate('OEM intake', x+(i-(count-1)/2)*5.8, -.23,
                      z+(j-(rows-1)/2)*15, 3.5, .6, 13, 1.65, slot, .15)
    for i in range(14):
        plate('OEM exhaust', -97+4.3*i, 12, H+342, 2.5, 14, .7, 0, slot, .3)
    for x, w in [(-12, 17), (28, 26), (71, 16), (99, 13)]:
        plate('Port', x, 11, H+342, w, 7, .6, 0, slot, .2)


def stand():
    # Front posts and rear stops straddle the body, leaving the lid unloaded.
    for side in (-1, 1):
        x = side*108
        for end in (-1, 1):
            plate('Runner', x, 40+52.75*end, 10, 50, 104.5, 14, 5, grey, 2)
            plate('Foot trim', x, 40+88*end, 2, 42, 28, 4, 1.5, orange, 1)
        plate('Splice', x, 40, 14, 36, 52, 7, 2, grey, 1)
        plate('Saddle', x-6*side, -3, (H+12)/2, 49, 80, H-12, 6, grey, 2)
        # Outer wrap around the front and side of the lower chassis.
        plate('Front post', x+side*4, -18, H+ARM/2-3, 24, 13, ARM+6, 10, grey, 3)
        plate('Front pad', x+side*4, -7, H+ARM/2, 16, 14, ARM-10, 7, shell, 1)
        plate('Side return', side*128, 1, H+ARM/2-5, 10, 40, ARM+4, 4, grey, 3)
        plate('Post inlay', x+side*4, -25, H+ARM-34, 5, 2, 42, 2, orange, .65)
        # Slim stop at hinge end, deeper at open end.
        depth = 5 if side < 0 else 13
        stop_x = -81 if side < 0 else 87
        plate('Inner stop', stop_x, 25+depth/2, H+ARM/2-6, 19, depth, ARM+5, 8, grey, 1.6)
        plate('Stop pad', stop_x, 24.7, H+ARM/2, 15, 1.4, ARM-12, 7, shell, .4)
        # Triangular gusset between post and runner.
        plate('Buttress', side*107, -37, H+15, 12, 63, 15, 4, grey, 2).rotation_euler.x = m.radians(53)
    for y in (-48, 127):
        plate('Tie', 0, y, 10, 174, 24, 12, 4, grey, 2)
    angle_key()


def angle_key(compact=False):
    plate('Index shelf', 59, 90 if compact else 93, 15,
          68, 78 if compact else 84, 8, 3, grey, 1)
    for angle in (15, 20, 25):
        a = m.radians(angle)
        for radius in (RADIUS-14, RADIUS+14):
            # Visible centers represent pin and screw axes, not machined holes.
            plate('Index position', -118+radius*m.cos(a), 30+radius*m.sin(a),
                  19.1, 4, 4, 1, 0, shell, .45)
    a = m.radians(ANGLE)

    def stop(name, offset, z, w, d, h, mat, edge):
        obj = plate(name, -118+RADIUS*m.cos(a)-offset*m.sin(a),
                    30+RADIUS*m.sin(a)+offset*m.cos(a), z, w, d, h, 2, mat, edge)
        obj.rotation_euler.z = a

    stop('Angle key', 0, 22, 38, 28, 6, orange, 1)
    for side in (-1, 1):
        stop('Lid guard', side*10.5, 30, 24, 6, 17, grey, 1)
        stop('Edge cushion', side*7, 32, 21, 1.4, 11, shell, .35)


def adapter(cy=111):
    # Vertical cassette behind the hinge, inside the rear left corner.
    cx = -92
    plate('Dock', cx, cy, 18, 81, 57, 6, 2, grey, 1)
    for side in (-1, 1):
        x = cx+side*37.5
        plate('Riser', x, cy, 33, 5, 50, 31, 2, grey, 1)
        plate('Shoulder', cx+side*26, cy, 46, 24, 53, 8, 3, grey, 1)
        plate('Side spine', x, cy, 123, 4, 40, 152, 1.8, grey, 1)
        for j in range(4):
            plate('Vertical slat', cx+side*(12+6.5*j), cy+25, 125,
                  4, 4, 140, 1.8, grey, 1)
        for end in (-1, 1):
            plate('Corner post', x, cy+end*23, 123, 5, 10, 154, 2, grey, 1)
    for z in (56, 193):
        for end in (-1, 1):
            plate('Retainer', cx, cy+end*25.5, z, 78, 6, 13, 4, grey, 1)
    for j in range(8):
        plate('Front slat', cx-28+8*j, cy-25, 125, 4, 4, 140, 1.8, grey, 1)
    plate('Adapter envelope', cx, cy, 115, 62, 31, 130, 6, shell, 3)
    for side in (-1, 1):
        plate('Removable keeper', cx+26*side, cy, 202, 12, 56, 5, 2, grey, 1)
        plate('Keeper latch', cx+26*side, cy+28, 196, 11, 4, 16, 3, orange, .9)
    plate('AC plug', cx, cy, 196, 22, 16, 33, 4, slot, 1)
    plate('DC sleeve', cx, cy, 44, 11, 10, 15, 4, slot, 1)

    def cord(name, points, radius):
        curve = bpy.data.curves.new(name, 'CURVE')
        curve.dimensions, curve.bevel_depth = '3D', radius/1000
        curve.use_fill_caps = True
        line = curve.splines.new('BEZIER')
        line.bezier_points.add(len(points)-1)
        for p, xyz in zip(line.bezier_points, points):
            p.co = Vector(xyz)/1000
            p.handle_left_type = p.handle_right_type = 'AUTO'
        curve.materials.append(slot)
        link(name, curve)

    cord('AC out', [(cx, cy, 211), (cx, cy, 227), (-80, cy, 243),
                    (-46, cy, 243), (-30, cy, 217), (-30, 123, 82),
                    (-30, 144, 34), (-30, 187, 4)], 3.5)
    cord('DC path', [(cx, cy, 39), (cx, 103, 30), (-87, 76, 25),
                     (-67, 53, 14), (-63, 22, 11), (-63, 10, 18)], 2.6)
    plate('Plug mockup', -63, 9, 23, 11, 12, 15, 4, slot, 1)


def face():
    panel = plate('Face study', 0, -8, H+171, 248, 8, 342, 17, grey)
    opening(panel, -17, H+232, 136, 194, 46, -.36)
    for side in (-1, 1):
        opening(panel, side*120, H+54, 44, 140, 12)
    for i in range(21):
        plate('Flute', -87+6*i, -13, H+61, 3.3, 3, 76, 1.4, grey, 1)
    plate('Tab', 87, -14, H+281, 7, 5, 64, 3, orange, 1.6)
    soften(panel, 2.2)
    badge()


def badge():
    x = 65
    text = bpy.data.curves.new('Type', 'FONT')
    text.body, text.size, text.extrude = 'M 4 0 4 0', .012, .0009
    text.align_x, text.align_y = 'CENTER', 'CENTER'
    text.materials.append(grey)
    tag = link('Mark', text)
    tag.location, tag.rotation_euler.x = (x/1000, -.012, (H+46)/1000), m.pi/2


if __name__ == '__main__':
    for i, x, angle in [(1, -.193, -19), (2, .195, 144)]:
        group = link('B2-%d' % i, None)
        group.location.x = x
        group.rotation_euler.z = m.radians(angle)
        machine()
        stand()
        adapter()
        face()
        group = None

plate('Stage', 0, 0, -11, 6000, 6000, 22, 0, table)


def aim(obj, position):
    obj.location = position
    obj.rotation_euler = (Vector((0, .025, .184))-obj.location).to_track_quat('-Z', 'Y').to_euler()


for pos, watts, size in [((-.65, -.68, 1), 24, .8), ((1, -.58, .62), 13, .7),
                         ((.25, .65, 1.1), 24, .7)]:
    light = bpy.data.lights.new('Softbox', 'AREA')
    light.energy, light.size = watts, size
    aim(link('Studio light', light), pos)
world = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
world.inputs[0].default_value = (.35, .35, .35, 1)
cam = bpy.data.cameras.new('Lineup')
cam.type, cam.ortho_scale = 'ORTHO', .875
scene.camera = link('Camera', cam)
aim(scene.camera, (0, -2, .75))
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    if any(d.use for d in prefs.devices):
        scene.cycles.device = 'GPU'
except (TypeError, RuntimeError):
    scene.cycles.device = 'CPU'
scene.cycles.samples, scene.cycles.use_denoising = 36, True
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = str(root/'docs'/'b2.png')
bpy.context.view_layer.update()
if __name__ == '__main__':
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    # Second sheet: overhead with device fitted, then bare stand.
    hidden = []
    for obj in scene.objects:
        if obj.parent and obj.parent.name == 'B2-2' and not obj.hide_render and (
                obj.name.startswith(('M4040', 'Display', 'OEM', 'Port', 'Hinge',
                                     'Mark', 'Face study', 'Flute', 'Tab'))):
            obj.hide_render = True
            hidden.append(obj)
    for i in (1, 2):
        inst = bpy.data.objects['B2-%d' % i]
        inst.rotation_euler.z = 0
        inst.location.x = -.17 if i == 1 else .17
    cam.ortho_scale = .7
    scene.camera.location = (0, .054, 2)
    scene.camera.rotation_euler = (0, 0, 0)
    scene.render.resolution_y = 830
    scene.render.filepath = str(root/'docs'/'b2-plan.png')
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    for obj in hidden:
        obj.hide_render = False
