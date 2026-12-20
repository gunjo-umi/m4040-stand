"""Functional checks on STEP read-back, dimensions mm."""
import json
import math
import mini as m
from mini import a, p, pin, box, cq, dock, ROOT, JOINTS, SOFT, GREEN, PARTS, METAL
from compact_check import evaluate, LAPTOP, STAND, TEST_FORCE, FACTOR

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
        path = at(pin(0,0,6.4,-240,240))
        for name in frame-{screw,nut}:
            if path.intersect(s[name]).Volume()>.001:
                raise ValueError(('driver',idx,name))
        bore = at(pin(0,0,3.58,0,grip))
        for name in (a1,a2):
            assert bore.intersect(s[name]).Volume()<.0001,idx
        if slot is not None:
            chase = m.turn(box(0,-9,5.6,24.6,grip+.15,2.55),2,slot)
        else:
            chase = m.hexagon(5.65,grip+.1,50)
        assert at(chase).intersect(s[a2]).Volume()<.001,idx
        # Bolt bore length and annular lands on both sides of the joint plane.
        z = {'F':3,'H':3,'B':5,'T':5,'C':4.4,'L':4,'R':4}[idx[0]]
        lands=[]
        for name,start,stop in ((a1,0,z),(a2,z,grip)):
            ring = pin(0,0,6,start,stop-start).cut(pin(0,0,3.61,-1,20))
            ratio = at(ring).intersect(s[name]).Volume()/ring.Volume()
            lands.append(round(ratio,4))
            assert ratio>.999,(idx,name,ratio)
        result['hardware'][idx] = dict(pair=[a1,a2],length=ln,grip=grip,
            tip_projection=round(ln-grip-2.4,2),seat=[round(ah,2),round(an,2)],bearing=lands)
    assert len(result['hardware'])==16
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
         ('nut_AF',.45,[.2,.1]),('nut_height',.65,[.2,.1]),('tongue_width',.8,[.2,.2]),
         ('lap_end',.4,[.15,.15]),('W_fit',.50,[.15,.15]),('mark_fit',.5,[.15,.15]),
         ('thread_projection',.75,[.25,.20,.1]),('front_pads',1,[.2,.2,.1,.1]),
         ('lid_pads',1.6,[.2,.2,.1,.1]),('brick_width',3.5,[.3,.5]),('brick_depth',4,[.3,.5])]:
        result['clearances_mm'][title] = dict(nominal=nominal,errors=errors,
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
