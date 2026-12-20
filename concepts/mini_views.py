"""Run Blender -b -P concepts/mini_views.py -- <path to mini-preview.json>."""
from pathlib import Path
import sys
import json
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import open_views as v
from compact import b,render

raw = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
v.colors = {}
b.scene.cycles.samples = 20
folder = b.root/'A2-mini'
v.data = {k:o for k,o in raw.items() if not k.endswith('_REF')}
v.view(1,-.158,-24)
v.view(2,.157,146)
render(folder/'stand.png',(1,2),1920,1040,.752,(0,-1.4,.79),(0,.032,.102))
v.data = raw
v.view(3,-.17,-23)
v.view(4,.17,144)
render(folder/'review.png',(3,4),1840,1020,.858,(0,-2,.59),(0,.016,.186))
v.view(6,0,-12)
render(folder/'wink.png',(6,),1536,880,.327,(0,-2,.357),(0,0,.088))
v.data = {}
for key,(col,verts,faces) in raw.items():
    if key.endswith('_REF'): continue
    side = -1 if key.endswith('_L') else 1
    dx,dy,dz=0,0,0
    if key.startswith(('M3','Nut')):
        continue
    if key.startswith(('P3','P4','A_','W_')):
        dy = -110
        dx = -12 if 'P3' in key else 12 if 'P4' in key else 0
        if key.startswith('A_'): dy -= 18
        if key.startswith('W_'): dy += 25
    if key.startswith(('Arch','Front_grip')):
        dx,dy = 31*side,-49
    elif key=='Cage':
        dx,dz=-31,53
    elif key.startswith('Spool'):
        dx,dy,dz=-53,60,53
    elif key.startswith(('Inner','Outer')):
        dx=31
    elif key.startswith(('Cradle','Rear_grip','Seat','Front_pad','Rear_pad','Inlay')):
        dx=31*side
        if key.startswith('Inlay'):dy=-15
    v.data[key]=(col,[[x+dx,y+dy,z+dz] for x,y,z in verts],faces)
v.view(5,0,-29)
render(folder/'exploded.png',(5,),1680,1380,.653,(0,-1.3,1.14),(0,0,.157))
for obj in b.scene.objects:
    if obj.parent:
        obj.hide_render=False
