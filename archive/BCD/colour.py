"""Colour studies on the B2 twin-aperture panel, in Blender 5.2 background mode.
Only material assignments change. The printed part split is a separate step.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'concepts'))
import compact
from compact import b


def tint(mat):
    node = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    return tuple(node.inputs['Base Color'].default_value)


def paint(index, pigment):
    mat = b.grey.copy()
    mat.name = 'Face ' + 'ABCD'[index-1]
    nt = mat.node_tree
    shader = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    coords = nt.nodes.new('ShaderNodeTexCoord')
    axes = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(coords.outputs['Object'], axes.inputs[0])

    def op(method, *args):
        node = nt.nodes.new('ShaderNodeMath')
        node.operation = method
        for socket, a in zip(node.inputs, args):
            if isinstance(a, (float, int)):
                socket.default_value = a
            else:
                nt.links.new(a, socket)
        return node.outputs[0]

    x = op('MULTIPLY', axes.outputs[0], 1000)
    z = op('MULTIPLY', axes.outputs[2], 1000)
    u = op('MULTIPLY_ADD', z, .36, x)

    def band(value, centre, width):
        return op('LESS_THAN', op('ABSOLUTE', op('SUBTRACT', value, centre)), width/2)

    def circle(cx, cz, r):
        dx, dz = op('SUBTRACT', x, cx), op('SUBTRACT', z, cz)
        return op('LESS_THAN', op('MULTIPLY_ADD', dx, dx, op('MULTIPLY', dz, dz)), r*r)

    if index == 1:
        # A: orange broad stripe plus pinstripe parallel with the inlet.
        mask = op('MAXIMUM', band(u, -93, 23), band(u, -74, 4))
    elif index == 2:
        # B: green field sweeping up the left flank, leaving the badge grey.
        mask = circle(-161, -240, 218)
    elif index == 3:
        # C: a yellow surround follows the smaller opening on the right.
        mask = op('GREATER_THAN', u, 61)
    else:
        # D: interrupted sun disc. The grey cut is a paint break, never a slot.
        disc = circle(-56, -137, 54)
        line = op('MULTIPLY_ADD', x, -.22, z)
        mask = op('MULTIPLY', disc, op('SUBTRACT', 1, band(line, -142, 6)))
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = tint(b.grey)
    mix.inputs[2].default_value = tint(pigment)
    nt.links.new(mask, mix.inputs[0])
    nt.links.new(mix.outputs[0], shader.inputs['Base Color'])
    return mat


pine = b.material('Pine green', (.125, .451, .332))
yellow = b.material('Golden yellow', (.99, .745, .045))
for i, accent in enumerate((b.orange, pine, yellow, b.orange), 1):
    compact.build(i, 'short', -.184 if i % 2 else .158, -17, True)
    for obj in b.bpy.data.objects[f'Arch-{i}'].children:
        if obj.name.startswith('Twin aperture panel'):
            obj.data.materials[0] = paint(i, accent)
        elif obj.type == 'MESH' and obj.data.materials[0] == b.orange:
            obj.data.materials[0] = accent

if __name__ == '__main__':
    for name, pair in [('colour-ab.png', (1, 2)), ('colour-cd.png', (3, 4))]:
        compact.render(Path(__file__).resolve().parent/name, pair, 1540, 1000, .704,
                       (0, -2, .563), (0, .022, .184))
    for obj in b.scene.objects:
        if obj.parent:
            obj.hide_render = obj.name.startswith('Opening')
