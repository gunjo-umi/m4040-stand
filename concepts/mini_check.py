"""Functional checks on STEP read-back, dimensions mm."""
import json
import math
import mini as m
from mini import a, p, pin, box, cq, dock, ROOT, JOINTS, SOFT, GREEN, PARTS, METAL
from compact_check import evaluate, LAPTOP, STAND, TEST_FORCE, FACTOR

def check_side_seat(body, nut, grip, at, slot):
    """Check the printed geometry in the screw's frame after STEP read-back."""
    def locate(shape):
        return at(m.turn(shape,2,slot))
    def clash(probe):
        return locate(probe).intersect(body).Volume()
    level = grip+m.STEP_DEPTH
    # Sweep the nut along the open channel, then down into the smaller socket.
    assert clash(box(0,-9,5.6,24.6,level+.15,2.55))<.001
    assert clash(m.hexagon(m.SEAT_AF-.01,grip,m.STEP_DEPTH+m.NUT_H+.15))<.001
    # Probe the step on the entry side and the ceiling just beyond the slot.
    for z in (level-.05,level+m.CHANNEL_H):
        assert clash(box(0,-4,1,1,z,.05))>.049
    def point(x,y):
        return locate(cq.Vertex.makeVertex(x,y,grip)).Center()
    origin = point(0,0)
    retreat = point(0,-.5)-origin
    assert nut.translate(retreat).intersect(body).Volume()>.1
    axis = locate(cq.Vertex.makeVertex(0,0,grip+1)).Center()
    def free_angle(width):
        return 30-math.degrees(math.acos(width*math.sqrt(3)/(2*m.NUT_AF)))
    angle = free_angle(m.SEAT_AF)
    for sign in (-1,1):
        def overlap(deg):
            return nut.rotate(origin,axis,sign*deg).intersect(body).Volume()
        assert overlap(angle-.1)<1e-6 and overlap(angle+.5)>.0001
    return dict(channel_width=m.AF, channel_height=m.CHANNEL_H,
                seat_AF=m.SEAT_AF, depth=m.STEP_DEPTH,
                play_deg_each_way=round(angle,3), previous_deg=round(free_angle(m.AF),3),
                blocked_retreat_mm=.5)

def check(s):
    result = {'bodies':len(s),'interference_threshold_mm3':.001,'hardware':{},'lands_mm2':{},
              'distances_mm':{},'clearances_mm':{}}
    frame = PARTS.keys() | GREEN.keys() | SOFT.keys() | METAL.keys()
    def contact(i,j,v):
        depth = .025
        area = s[i].translate(tuple(depth*t for t in v)).intersect(s[j]).Volume()/depth
        result['lands_mm2'][i+' / '+j+' '+str(tuple(round(t,3) for t in v))]=round(area,3)
        assert area>1,(i,j,area)
        return area
    for idx,((a1,a2),ln,at,slot) in JOINTS.items():
        screw = 'M3x%d_%s'%(ln,idx)
        nut = 'Nut_'+idx
        grip = ln-3.15
        # Full bearing rings underneath the cap and nut; check the physical seats.
        vec = (at(pin(0,0,1,1,1)).Center()-at(pin(0,0,1,0,1)).Center()).toTuple()
        ah = contact(screw,a1,vec)
        an = contact(nut,a2,tuple(-q for q in vec))
        assert ah>13.4 and an>15.6,(idx,ah,an)
        # Axial paths include cap, socket driver, and straight insertion of screw.
        deep = idx[0] in 'CTB'
        # Full shaft down to the top of the cup head in the deep bores.
        # The shallow seats need 2.2 mm of exposed hex bit including engagement.
        stop = -3 if deep else -3.7
        path = at(pin(0,0,6.4,-240,240).fuse(pin(0,0,m.DRIVER_D,-240,240+stop)))
        for name in frame-{screw,nut}:
            if path.intersect(s[name]).Volume()>.001:
                raise ValueError(('driver',idx,name))
        bore = at(pin(0,0,3.58,0,grip))
        for name in (a1,a2):
            assert bore.intersect(s[name]).Volume()<.0001,idx
        if slot is None:
            chase = m.hexagon(5.65,grip+.1,50)
            assert at(chase).intersect(s[a2]).Volume()<.001,idx
        else:
            result.setdefault('side_seats',{})[idx]=check_side_seat(s[a2],s[nut],grip,at,slot)
        # Bolt bore length and annular lands on both sides of the joint plane.
        z = {'F':3,'H':3,'B':5,'T':5,'C':57-m.C_HEAD_Z,'L':4,'R':4}[idx[0]]
        lands=[]
        for name,start,stop in ((a1,0,z),(a2,z,grip)):
            ring = pin(0,0,6,start,stop-start).cut(pin(0,0,3.61,-1,20))
            ratio = at(ring).intersect(s[name]).Volume()/ring.Volume()
            lands.append(round(ratio,4))
            assert ratio>.999,(idx,name,ratio)
        result['hardware'][idx] = dict(pair=[a1,a2],length=ln,grip=grip,
            tip_projection=round(ln-grip-2.4,2),seat=[round(ah,2),round(an,2)],bearing=lands)
        if deep:
            reach = (m.C_HEAD_Z if idx[0]=='C' else 21)-1.5
            assert reach<m.DRIVER_REACH
            assert at(pin(0,0,m.ACCESS_D-.02,-60,57.5)).intersect(s[a1]).Volume()<.001
            result['hardware'][idx].update(driver_reach_mm=round(reach,2),access_D=m.ACCESS_D)
        if idx[0]=='C':
            chase=at(m.hexagon(m.AF-.02,grip,180))
            for name in frame-{screw,nut}:
                assert chase.intersect(s[name]).Volume()<.001,(idx,name)
            gap=s[screw].distance(s['Adapter_70x23p5x160_REF'])
            assert gap>.84 and s[nut].BoundingBox().zmax<64
            result['hardware'][idx]['adapter_gap_mm']=round(gap,3)
    assert len(result['hardware'])==16
    assert set(result['side_seats'])=={k+i for k in ('L','R') for i in ('1','2')}
    result['driver_mm']=dict(diameter=m.DRIVER_D,reach=m.DRIVER_REACH,hex=2.5,min_bit=2.2)
    print('Head/nut seats and driver corridors OK')
    for link in ('W_01','W_02'):
        for panel in ('P3','P4'):
            assert abs(contact(link,panel,(0,-1,0))-p.land_area(15))<.01
    for i,sign in [('L',-1),('R',1)]:
        arm = 'Cradle_'+i
        panel = 'P3' if sign==-1 else 'P4'
        assert contact(panel,arm,(0,1,0))>235
        assert contact(panel,arm,(0,0,-1))>100
        for k,v in [('Front_pad_',(0,-1,0)),('Rear_pad_',(0,1,0)),
                    ('Seat_',(0,0,-1)),('Rear_grip_',(0,0,1)),('Front_grip_',(0,0,1))]:
            contact(k+i,arm if k!='Front_grip_' else 'Arch_'+i,v)
        contact('Chassis_REF','Seat_'+i,(0,0,-1))
    for i,sign in [('Inner',-1),('Outer',1)]:
        contact(i+'_pad','Cradle_R',(-sign*math.sin(math.radians(20)),sign*math.cos(math.radians(20)),0))
    for name in GREEN:
        base = 'Cradle_'+name[-1] if name.startswith('Inlay_') else name[2:4]
        area = contact(name,base,(0,1,0))
        assert abs(area-s[name].Volume()/.8)<.05,(name,area)
    eye=s['Inlay_R'].BoundingBox()
    chevron=s['A_P4_chevron']
    mark=chevron.BoundingBox()
    nose=next(e.positionAt(.5) for e in chevron.Edges()
              if e.geomType()=='CIRCLE' and abs(e.BoundingBox().xmax-mark.xmax)<.001)
    assert abs(nose.x-mark.xmax)<.001 and abs(eye.center.z-nose.z)<.001
    assert abs(eye.zlen/mark.zlen-.8)<1e-6 and abs(s['Inlay_L'].BoundingBox().zlen-39)<.001
    assert abs(eye.xlen-4.8)<.001 and abs(eye.center.x-112)<.001
    result['wink_mm']=dict(chevron_height=mark.zlen,tip_z=nose.z,inlay_z=eye.center.z,
                           inlay_height=eye.zlen,inlay_width=eye.xlen,inlay_x=eye.center.x)
    # Check both boundaries inside the recess and solid material just beyond.
    for end,sign in ((eye.zmin,-1),(eye.zmax,1)):
        for offset,solid in [(.23,False),(.27,True)]:
            probe=box(112,-24.1,.1,.2,end+sign*offset-.005,.01)
            assert (probe.intersect(s['Cradle_R']).Volume()>.0001)==solid
    print('Bond faces',result['lands_mm2'])
    keep = m.upright(a.profile(m.HOT,-21,33))
    for key in frame:
        assert keep.intersect(s[key]).Volume()<.001,key
    # Larger-than-reference straight approach envelopes for body/lid/shroud.
    body = box(0,12,244,24,30,450)
    cover = a.hinged(box(121,0,242,11,30.5,450))
    hood = box(-130,20,16,40,60,420)
    brick = dock(box(0,a.BRICK_Y,70,23.5,65,400))
    jack = cq.Solid.makeCylinder(9,110,(-232,a.PLUG_Y,a.PLUG_Z),(1,0,0))
    for title,path in [('case',body),('lid',cover),('hinge',hood),('brick',brick),('plug',jack)]:
        for k in frame:
            clash = s[k].intersect(path).Volume()
            assert clash<.001,(title,k,clash)
    print('Computer, hinge, adapter and plug approach OK')
    # Exclude the shelf where the adapter is intended to sit.
    rails = s['Cage'].intersect(box(-80,75,180,180,66,200))
    result['brick_rails_mm']=round(brick.distance(rails),4)
    assert result['brick_rails_mm']>1.74
    for name,obj,k,limit in [('hot',keep,'P3',9),
                              ('lid',cover,'Cage',5.99),('lid',cover,'Inner_pad',.79),
                              ('lid',cover,'Outer_pad',.79),('hinge',hood,'Cradle_L',1.5),
                              ('hinge',hood,'Front_pad_L',1.5),
                              ('panel',s['P3'],'P4',.39),('panel',s['P3'],'Chassis_REF',3.99),
                              ('DC',s['DC_1740_REF'],'Cradle_L',.5),
                              ('DC',s['DC_1740_REF'],'Cage',.45),
                              ('DC',s['DC_1740_REF'],'Spool_Top',.45),
                              ('DC',s['DC_1740_REF'],'Spool_Bottom',.45)]:
        gap = obj.distance(s[k])
        print(name,k,round(gap,3))
        assert gap>limit,(name,k,gap)
        result['distances_mm'][name+' / '+k] = round(gap,4)
    assert abs(s['DC_1740_REF'].Volume()/(math.pi*a.WIRE_R**2)-1740)<.01
    # Trial error budgets on finished dimensions, not measured distributions.
    for title,nominal,errors in [('bore_diam',.6,[.2,.05]),('head_diam',1.1,[.2,.1]),
         ('driver_diam',m.ACCESS_D-m.DRIVER_D,[.2,.1]),('mount_tip',.85,[.25,.2,.2]),
         ('nut_AF',m.AF-m.NUT_AF,[.2,.1]),('side_seat_AF',m.SEAT_AF-m.NUT_AF,[.2,.1]),
         ('nut_height',m.CHANNEL_H-m.NUT_H,[.2,.1]),('tongue_width',.8,[.2,.2]),
         ('lap_end',.4,[.15,.15]),('W_fit',.50,[.15,.15]),('mark_fit',.5,[.15,.15]),
         ('thread_projection',.75,[.25,.20,.1]),('front_pads',1,[.2,.2,.1,.1]),
         ('lid_pads',1.6,[.2,.2,.1,.1]),('brick_width',3.5,[.3,.5]),('brick_depth',4,[.3,.5])]:
        result['clearances_mm'][title] = dict(nominal=round(nominal,3),errors=errors,
            lower=round(nominal-sum(errors),3),upper=round(nominal+sum(errors),3))
    # Conservative rectangle inset in the rounded actual 5 mm pads.
    # Front (-127,-50),(127,-50), back (100,126),(-105,126).
    brick_box = ((.35,.65),(-95,-74),(70,102),(110,130))
    result['tip_screen_N']={}
    for key,inputs in [('laptop',(LAPTOP,)),('frame',(LAPTOP,STAND)),('loaded',(LAPTOP,STAND,brick_box))]:
        result['tip_screen_N'][key] = round(evaluate(*inputs),4)
    result['target_N']=FACTOR*TEST_FORCE
    (ROOT/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    return result

if __name__=='__main__':
    import sys
    check(m.validate(m.make()))
    if '--preview' in sys.argv:
        output=m.Path(sys.argv[sys.argv.index('--preview')+1])
        output.parent.mkdir(exist_ok=True,parents=True)
        a.preview(a.parts(cq.Assembly.importStep(str(m.STEP))),output)
