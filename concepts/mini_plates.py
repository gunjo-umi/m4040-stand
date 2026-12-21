"""Pack A1 mini plates without slicing. Independent mesh validation via VTK."""
import csv
import json
import numpy as np
import vtk
import mini as m
from mini import p, a, box, cq, pin, turn, local, ROOT, STEP, THRU, HEAD, SIDE, AF
from arrow_marks import symbol
from itertools import combinations
from PIL import Image, ImageDraw, ImageFont

def orient(name,part):
    if name.startswith('Spool'):
        return turn(local(part),0,-90)
    if name=='Cage':
        return turn(local(part),0,90)
    if name.startswith(('P','W_','A_','Inlay_')):
        # Decorative surface up on panels; flat back on bed for color inserts.
        return turn(part,0,-90)
    return part


def coupons():
    tests = {}
    for ln,t,w in [(8,6.5,24),(12,7.5,32)]:
        head = box(0,0,w,22,0,t).cut(pin(0,0,HEAD,-1,4.5),pin(0,0,THRU,-1,10))
        level = 3.5+ln-3.15-t
        tests['Head'+str(ln)] = head
        if ln==8:
            tests['Nut8'] = box(0,0,w,22,0,t).cut(m.hexagon(AF,level,10),pin(0,0,THRU,-1,10))
    # Print openings down like the cradles. Identify rows by edge scallops.
    block=box(0,0,32,24,0,m.PILOT_DEPTH+3)
    assert m.PILOT_D in m.TRIAL_DIAMETERS
    for row,(y,d) in enumerate(zip((-7,0,7),m.TRIAL_DIAMETERS,strict=True),1):
        for x in (-7.5,7.5):
            block=block.cut(m.pilot(0,d).translate((x,y,0)))
        for i in range(row):
            block=block.cut(pin(-16,y+(i-(row-1)/2)*2.3,1.6,-1,m.PILOT_DEPTH+5))
    tests['Pilot12']=block.clean()
    assert block.isValid() and len(block.Solids())==1
    tests['Brick'] = box(0,0,81.5,35.5,0,5,2).cut(box(0,0,73.5,27.5,-1,7))
    tests['Body'] = box(0,0,33,24,0,5).cut(box(0,-3,25,22,-1,7))
    tests['Slot'] = box(0,0,40.8,24,0,5).cut(box(0,-3,32.8,22,-1,7))
    tests['Lid'] = box(0,0,20.6,24,0,5).cut(box(0,-3,12.6,22,-1,7))
    tests['Sample_W'],pocket = p.joint(15)
    both = box(0,0,54,24).cut(pocket)
    for side,sign in [('L',-1),('R',1)]:
        tests['Tab_'+side] = turn(both.intersect(box(sign*13.6,0,26.8,26,-1,10)),0,180)
    tests['Mark_test'] = box(62,65.5,30,40,4,8).cut(turn(symbol('chevron',SIDE),0,-90))
    tests['Spare_mark'] = turn(symbol('chevron'),0,-90)
    return tests


def readback(file,n,analytical):
    dims,volume = p.stl_check(file)
    assert abs(volume/analytical-1)<.003,(file,volume,analytical)
    stl=np.fromfile(file,offset=84,dtype=[('n','3f4'),('v','(3,3)f4'),('attr','u2')])
    v=stl['v'].astype(float)
    vector=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    area=np.linalg.norm(vector,axis=1)*.5
    assert min(area)>1e-9 and ((vector*stl['n']).sum(axis=1)>0).all(),file
    reader=vtk.vtkSTLReader()
    reader.SetFileName(str(file))
    reader.Update()
    poly=reader.GetOutput()
    con=vtk.vtkPolyDataConnectivityFilter()
    con.SetInputData(poly)
    con.SetExtractionModeToAllRegions()
    con.Update()
    assert con.GetNumberOfExtractedRegions()==n,(file,con.GetNumberOfExtractedRegions(),n)
    edges=vtk.vtkFeatureEdges()
    edges.SetInputData(poly)
    edges.FeatureEdgesOff()
    edges.ManifoldEdgesOff()
    edges.BoundaryEdgesOn()
    edges.NonManifoldEdgesOn()
    edges.Update()
    assert edges.GetOutput().GetNumberOfCells()==0
    b=poly.GetBounds()
    assert min(b[0],b[2])>=5.99 and max(b[1],b[3])<=174.01 and abs(b[4])<.001
    assert all(abs(u-v)<.01 for u,v in zip(dims,[b[1]-b[0],b[3]-b[2],b[5]-b[4]]))
    return dict(count=n,size=[round(d,3) for d in dims],triangles=poly.GetNumberOfCells(),
                min_triangle_mm2=round(float(min(area)),8),reversed_normals=0,
                boundary_or_nonmanifold=0,volume_cm3=round(volume/1000,3),
                edge_margin=round(min(b[0],b[2],180-b[1],180-b[3]),2))


def mount_coupons(raw):
    # Crop CL1/CL2 from the delivered assembly and use production print axes.
    column=local(raw['Cradle_L'][0]).intersect(box(-32,-12.75,17,31.5,4,53)).clean()
    cap=local(raw['Cage'][0]).intersect(box(-32,-12.75,17,31.5,57,8)).clean()
    for body in (column,cap):
        assert body.isValid() and len(body.Solids())==1
    for y in m.C_ROWS:
        assert column.intersect(pin(-32,y,m.DRIVER_D,3,m.C_HEAD_Z-6)).Volume()<.001
        assert cap.intersect(m.hexagon(AF-.01,61,8).translate((-32,y,0))).Volume()<.001
    return dict(C_column=column.translate((32,12.75,-4)),
                C_foot=turn(cap.translate((32,12.75,-61)),0,90).translate((0,0,15.75)))


def plates():
    loaded=cq.Assembly.importStep(str(STEP))
    groups={g.name:a.parts(g) for g in loaded.children}
    raw=groups['01_PETG_gray'] | groups['02_green']
    shapes={key:orient(key,obj) for key,(obj,_) in raw.items()}
    shapes.update(coupons())
    samples=mount_coupons(raw)
    shapes.update(samples)
    path=ROOT/'spares'
    path.mkdir(exist_ok=True)
    sample=cq.Compound.makeCompound([samples['C_column'].translate((77,90,0)),
                                     samples['C_foot'].translate((103,90,0))])
    assert sample.exportStl(str(path/'C-mount.stl'),tolerance=.012,angularTolerance=.14,relative=False)
    readback(path/'C-mount.stl',2,sample.Volume())
    layouts={
      '00_fit_gray':[('Head8',0,0),('Nut8',32,0),('Head12',64,0),('Pilot12',104,0),
                     ('Tab_L',0,31),('Tab_R',34,31),('Sample_W',69,31),('Mark_test',118,31),
                     ('Brick',0,65),('C_column',90,64),('C_foot',118,82),
                     ('Body',0,109),('Slot',42,109),('Lid',92,109)],
      '01_green':[('A_P3_edge',0,0),('Inlay_L',85,0),('Inlay_R',100,0),
                  ('A_P4_chevron',85,53),('Spare_mark',85,91)],
      '02_left':[('Cradle_L',0,0)],
      '03_right':[('Cradle_R',0,0)],
      '04_front_L':[('Arch_L',0,0),('P3',0,62,90)],
      '05_front_R':[('Arch_R',0,0),('P4',0,63),('W_01',108,63),('W_02',108,90)],
      '06_power':[('Cage',0,0),('Spool_Bottom',92,9),('Spool_Top',92,87)]}
    book={}
    data=[]
    display={}
    for plate,instructions in layouts.items():
        name=plate[:2]
        pieces={}
        for key,x,y,*angle in instructions:
            shape=shapes[key]
            if angle: shape=turn(shape,2,angle[0])
            b=shape.BoundingBox()
            pieces[key]=shape.translate((x-b.xmin,y-b.ymin,-b.zmin))
        for i,j in combinations(pieces,2):
            a1,b1=pieces[i].BoundingBox(),pieces[j].BoundingBox()
            assert max(a1.xmin-b1.xmax,b1.xmin-a1.xmax,a1.ymin-b1.ymax,b1.ymin-a1.ymax)>6.9,(i,j)
        job=cq.Compound.makeCompound(list(pieces.values()))
        b=job.BoundingBox()
        off=(90-b.xlen/2,90-b.ylen/2,0)
        job=job.translate(off)
        path=ROOT/'plates'/plate
        path.mkdir(exist_ok=True,parents=True)
        file=path/(plate+'.stl')
        # Resolve the two 64 mm flanges finely enough for a 0.05 cm³ plate audit.
        assert job.exportStl(str(file),tolerance=.008 if name=='06' else .02,
                             angularTolerance=.11 if name=='06' else .18,relative=False)
        book[plate]=readback(file,len(pieces),job.Volume())
        print(plate,book[plate])
        book[plate]['parts']={}
        for key,shape in pieces.items():
            assert key not in display
            if key=='Pilot12':
                spare=ROOT/'spares'/'M3-pilot.stl'
                spare.parent.mkdir(exist_ok=True)
                part=cq.Compound.makeCompound([shapes[key].translate((110,90,0)),
                                               shapes['Head12'].translate((70,90,0))])
                assert part.exportStl(str(spare),tolerance=.02,angularTolerance=.18,relative=False)
                readback(spare,2,part.Volume())
            obj=shape.translate(off)
            display[key]=(name,obj)
            b=obj.BoundingBox()
            size=[round(x,2) for x in (b.xlen,b.ylen,b.zlen)]
            book[plate]['parts'][key]=dict(x=round(b.xmin,2),y=round(b.ymin,2),size=size)
            data.append(['正式打印件' if key in raw else '试片或备用',plate,key,1,
                         '绿色 PETG' if name=='01' else '灰色 PETG',' × '.join(map(str,size)),
                         round(obj.Volume()/1000,3),round(obj.Volume()*1.27/1000,2)])
    assert set(display)==set(shapes)
    (ROOT/'plates.json').write_text(json.dumps(book,indent=2),encoding='utf8')
    for key,(shape,_) in groups['03_pad'].items():
        if key.startswith(('Seat','Front_grip','Rear_grip')):
            b=shape.BoundingBox()
            dims=(b.xlen,b.ylen,b.zlen)
        elif key in ('Outer_pad','Inner_pad'):
            dims=(20,10,2)
        else:
            b=shape.BoundingBox()
            dims=(b.xlen,b.zlen,b.ylen)
        data.append(['外购裁切','-',key,1,'背胶防滑橡胶' if 'grip' in key else '背胶缓冲片',
                     ' × '.join(str(round(x)) for x in dims),'',''])
    hardware=groups['04_M3']
    for key,desc,spec in [('M3x8','内六角杯头','M3×8'),('M3x12','内六角杯头','M3×12'),
                          ('Nut','普通六角螺母','M3  对边5.5  高2.4')]:
        data.append(['外购','-',key,sum(k.startswith(key+'_') for k in hardware),desc,spec,'',''])
    data.append(['耗材','-','495',1,'瞬干胶','按手头实物说明  仅装饰件','',''])
    with (ROOT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as f:
        out=csv.writer(f)
        out.writerow(['用途','盘号','零件','数量','材料或品名','尺寸 mm 或规格','CAD净体积 cm³','实心折算 g 不含支撑'])
        out.writerows(data)
    print('production cm3',sum(row[6] for row in data if row[0]=='正式打印件'))
    overview(display,book)
    return book


def overview(items,book):
    # Orthographic silhouettes, drawn from the exact oriented part, one grid unit = 10 mm.
    canvas=Image.new('RGB',(2130,1170),'#eef1ef')
    d=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',28)
    small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    names=['试配与胶接','绿嵌片与备用件','左托座','右托座','左拱与左板','右拱、右板和连接片','立仓与绕线筒']
    d.text((38,32),'A2   /   M4040',font=font,fill='#176454')
    for j,line in enumerate(['A1 mini   ·   180 × 180 mm','每盘导入一个 STL','保留相对位置，整体居中','01 绿色，其余灰色','先用 00 验证配合','网格间距 10 mm','俯视示意，不含支撑与裙边']):
        d.text((38,114+j*49),line,font=small,fill='#34443f')
    for index,(plate,info) in enumerate(book.items(),1):
        x,y=index%4*530+36,index//4*580+66
        d.text((x,y-48),plate[:2]+'   '+names[index-1],font=font,fill='#1e433b')
        scale=2.55
        d.rectangle((x,y,x+459,y+459),fill='#ffffff')
        for j in range(19):
            u=j*10*scale
            d.line((x+u,y,x+u,y+459),fill='#dfe6e2')
            d.line((x,y+u,x+459,y+u),fill='#dfe6e2')
        for key in info['parts']:
            _,obj=items[key]
            h=obj.BoundingBox().zlen
            points,faces=obj.tessellate(.04,.25)
            pts=[(round(x+t.x*scale),round(y+459-t.y*scale)) for t in points]
            for tri in sorted(faces,key=lambda f:sum(points[i].z for i in f)):
                a0,b0,c0=[points[i] for i in tri]
                normal=(b0-a0).cross(c0-a0)
                if normal.z<=0: continue
                # Depth cue reveals counterbores and the shallow inlay pockets.
                light=(.65+.35*normal.normalized().z)*(.68+.32*(a0.z+b0.z+c0.z)/(3*h))
                color=(28,162,105) if index==2 else (94,114,119)
                d.polygon([pts[i] for i in tri],fill=tuple(int(t*light) for t in color))
        d.text((x,y+470),' × '.join('%g'%v for v in info['size'])+' mm     /     '+str(info['count'])+' 件',font=small,fill='#34443f')
    canvas.save(ROOT/'plates.png')

if __name__=='__main__':
    plates()
