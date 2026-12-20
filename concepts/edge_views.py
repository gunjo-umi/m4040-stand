"""Blender preview of the three lower edge profiles at a common scale."""
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import open_views as v
from compact import b, render

root = Path(sys.argv[sys.argv.index('--')+1])
base = json.loads((root/'open-preview.json').read_text())
edges = json.loads((root/'edge-preview.json').read_text())
v.colors = {}
b.scene.cycles.samples = 16
folder = b.root/'review'/'A-open'
for i in (1,2,3):
    v.data = {n:g for n,g in base.items() if not n.startswith(('A_P','P3','P4','W_'))}
    v.data.update({n[2:]:g for n,g in edges.items() if n.startswith(f'{i}_')})
    v.view(i,(i-2)*.324,0)
    for part, (rgb, vertices, faces) in list(v.data.items()):
        if part.startswith(('A_P','Inlay_')):
            v.data[part] = [(.99,.39,.07),vertices,faces]
    v.view(i+3,(i-2)*.324,0,orange=True)
for name,ids in [('green',(1,2,3)),('orange',(4,5,6))]:
    render(folder/f'edge-{name}.png', ids,1980,445,.974,(0,-2,.38),(0,0,.093))
for obj in b.scene.objects:
    if obj.parent:
        obj.hide_render = False
