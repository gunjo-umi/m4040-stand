"""Render the green arrow study from STEP-derived geometry."""
import sys
import json
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import open_views as v
from compact import b, render

root = Path(sys.argv[sys.argv.index('--')+1])
large = '--large' in sys.argv
all_parts = json.loads((root/('arrow-large.json' if large else 'arrow-preview.json')).read_text())
v.colors = {}
b.scene.cycles.samples = 24
folder = b.root/'review'/'A-open'/('arrows-large' if large else 'arrows')
count = 6 if large else 4
for i in range(1,count+1):
    v.data = {name[2:]:part for name,part in all_parts.items() if name.startswith(f'{i}_')}
    sign = -1 if i%2 else 1
    v.view(i, sign*.162,0)
    if i < 3:
        v.view(i+count, sign*.196+.017,-21)
rows = ([('arrows',(1,2)),('circles',(3,4)),('inset',(5,6))] if large else
        [('marks',(1,2)),('ring-plain',(3,4))])
for file, ids in rows:
    render(folder/(file+'.png'),ids,1840,648,.65,(0,-2,.355),(0,0,.092))
render(folder/'assembly.png',(count+1,count+2),1920,1130,.818,(0,-2,.56),(0,.016,.185))
for obj in b.scene.objects:
    if obj.parent:
        obj.hide_render = False
