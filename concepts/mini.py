"""A2 short chevron | first article, mm. CadQuery 2.8."""
from itertools import combinations
from pathlib import Path
import math
import cadquery as cq
import panel as p
import review_a as a
from compact_check import tray_position
from open_a import HOT, upright, equipment
from arrow_marks import symbol
from edge_study import design
from panel import box, place, pin
from review_a import front

ROOT = Path(__file__).resolve().parents[1]/'A2-mini'
ROOT.mkdir(exist_ok=True)
STEP = ROOT/'M4040-A2-mini.step'
XYZ = (0,0,0)
STEEL = cq.Color(.47,.49,.52,1,True)
THRU, HEAD, AF, SIDE = 3.6, 6.6, 5.95, .25
NUT_AF, NUT_H = 5.5, 2.4
FRONT_GRIP, PILOT_D, PILOT_DEPTH, LEAD = 4., 2.6, 11., .4
TRIAL_DIAMETERS = (2.6, 2.7, 2.8)  # Stable notch codes even when the production size changes.
DRIVER_D, DRIVER_REACH, ACCESS_D = 7.3, 82., 8.4
C_HEAD_Z = 52.15
C_ROWS = (-20,-5.5)  # keep 2.8 mm of wall at the narrow end of the driver bore
RIGHT_INLAY_RATIO = .8
METAL, JOINTS = {}, {}
PARTS, SOFT, GREEN = {}, {}, {}
AXIS = ((1,0,0),(0,1,0),(0,0,1))


def turn(s,axis,angle):
    return s.rotate(XYZ,AXIS[axis],angle)


def dock(s):
    return place(s,*tray_position(20),20)


def local(s):
    x,y = tray_position(20)
    return turn(s.translate((-x,-y,0)),2,-20)


def hexagon(af,z,h):
    return turn(cq.Workplane('XY',origin=(0,0,z)).polygon(6,2*af/math.sqrt(3))
                .extrude(h).val(),2,30)


def pilot(z,diameter=PILOT_D):
    """As-printed blind hole, 45 degree lead-in at the joint face."""
    lead = cq.Solid.makeCone(diameter/2+LEAD,diameter/2,LEAD,(0,0,z),(0,0,1))
    return lead.fuse(pin(0,0,diameter,z+LEAD,PILOT_DEPTH-LEAD)).clean()


def deep_counterbore():
    """45 degree lead into the last 1.6 mm of cup head register."""
    taper = (ACCESS_D-HEAD)/2
    start = -1.6-taper
    return pin(0,0,ACCESS_D,-80,80+start).fuse(
        cq.Solid.makeCone(ACCESS_D/2,HEAD/2,taper,(0,0,start),(0,0,1)),
        pin(0,0,HEAD,-1.6,1.6)).clean()


def fasten(idx, pair, base, length=12, direct=False, mount=False, spool=False):
    """+Z from the bearing face under the head."""
    assert idx not in JOINTS
    grip = FRONT_GRIP if direct else length-3.15
    def at(s):
        if spool:
            s = turn(s,0,90)
        s = s.translate(base)
        return dock(s) if mount else s
    shaft = pin(0,0,3,0,grip if direct else length)
    if direct:
        # Represent only the thread core in the pilot, so the STEP and STL
        # both keep the actual pre-forming hole without solid interpenetration.
        shaft = shaft.fuse(pin(0,0,2.45,grip,length-grip))
    else:
        nut = hexagon(NUT_AF,grip,NUT_H).cut(pin(0,0,3.04,grip-.1,NUT_H+.2))
        METAL['Nut_'+idx] = at(nut)
    bolt = pin(0,0,5.5,-3,3).fuse(shaft).cut(hexagon(2.5,-3.2,1.7))
    METAL['M3x%d_%s'%(length,idx)] = at(bolt)
    head = deep_counterbore() if mount else pin(0,0,HEAD,-50,50)
    shank = pin(0,0,THRU,-1,length+1.9)
    lo,hi = pair
    PARTS[lo] = PARTS[lo].cut(at(head),at(shank)).clean()
    cuts = (pilot(grip),) if direct else (shank,hexagon(AF,grip,12))
    PARTS[hi] = PARTS[hi].cut(*(at(c) for c in cuts)).clean()
    JOINTS[idx] = (pair,length,at,direct)


def lap(left,right,y,w,z):
    # 28 mm overlap, two diagonal fasteners; the end faces do not bottom out.
    center = box(0,y,40,w,z,13)
    low = center.intersect(box(-3,y,34,w+2,z,6.5)).fuse(box(-17.2,y,5.6,w,z,13))
    high = center.intersect(box(3,y,34,w+2,z+6.5,6.5)).fuse(box(17.2,y,5.6,w,z,13))
    for key,shape,sign in [(left,low,-1),(right,high,1)]:
        rest = PARTS[key].intersect(box(sign*110,y,180,500,-1,300))
        PARTS[key] = rest.fuse(shape).clean()
    for i,sign in enumerate((-1,1),1):
        fasten(('F' if z==16 else 'H')+str(i),(left,right),
               (sign*7,y+sign*7,z+3.5),8)


def upright_block(x,y,width,depth,bottom,top,radius):
    """Round the two top corners only. Keep the full section at the seat."""
    return (cq.Workplane('XY',origin=(x,y,bottom))
            .box(width,depth,top-bottom,centered=(True,True,False))
            .edges('|Y and >Z').fillet(radius).val())


def supports(s,pad_x,stop,top):
    # Bearing post and pad boss run into the seat. Bevel the exposed 3 mm
    # overhang above the arch, whose already printed crown ends at Z=29.
    post = upright_block(112*s,-19,24,11,23,top,9)
    bevel = (cq.Workplane('YZ',origin=(-140,0,0))
             .polyline([(-26,20),(-21.5,20),(-21.5,29.6),(-26,34.1)])
             .close().extrude(280).val())
    boss = upright_block(pad_x,-8.5,20,14,23,top-5,7)
    # Carry the side fence into the rail, preserving the left hinge cutout.
    wing = upright_block(128*s,1,10,40,12,144,4)
    slope = (cq.Workplane('XZ',origin=(0,23,0))
             .polyline([(127*s,11),(135*s,11),(135*s,20),(127*s,12)])
             .close().extrude(44).val())
    wing = wing.cut(slope)
    back = upright_block(stop,31.7,19,12.6,4,144 if s<0 else top,7)
    if s<0:
        wing = wing.cut(box(-128,10,14,30,49,100))
        # Thicken the formerly 4.6 mm rear stop along the 20 degree lid.
        y = lambda x: 31.2 + (x+90.5)*math.tan(math.radians(a.ANGLE))
        back = back.cut(a.profile([(-95,y(-95)),(-68,y(-68)),(-68,45),(-95,45)],3,150))
    # Tie the rear stop into the rail from its very first printed layer.
    web = box(90*s,30.5,24,13,4,12.5,2)
    return post.cut(bevel),boss,wing,back,web


def build_frame():
    base,_ = a.frame(open_top=True,raw=True,bare_seat=True)
    PARTS.update({name:obj for name,(obj,_) in a.parts(base).items() if name!='Rear_tie'})
    # The rear crossbar is integral with both heels, leaving only one scarf.
    tie = a.profile([(-65,84),(-20,66),(20,66),(50,80),(50,107),
                     (20,96),(-20,96),(-65,112)],4,13)
    # Use the actual rounded nose and finished height after the corner fillets.
    mark = symbol('chevron')
    tip = max((e.positionAt(.5) for e in mark.Edges() if e.geomType()=='CIRCLE'),
              key=lambda pt: pt.x)
    eye_z = tip.z
    eye_height = mark.BoundingBox().zlen*RIGHT_INLAY_RATIO
    for side,s,rear,stop,cz,h,iz,eye_h in [
            ('L',-1,-88,-81,89,108,114,39),('R',1,83,87,69,68,eye_z,eye_height)]:
        name,arch = 'Cradle_'+side,'Arch_'+side
        cradle = PARTS[name].fuse(tie.intersect(box(50*s,80,100,90,3,16)))
        # Replace the deep front foam with a rigid integral boss and 2 mm sheet.
        x = 112*s
        pad_x = x + (2 if s<0 else 0)
        cradle = cradle.fuse(*supports(s,pad_x,stop,cz+h/2+5))
        # Vertical glue lands for fascia; seat bears the mass, lips locate it.
        cradle = cradle.fuse(box(87*s,-2.25,14,3.5,29,29,1))
        cradle = cradle.cut(front(pad_x,-1.55,cz,14.6,1.9,h-15.4,.6),
                            front(stop,25.6,cz,12.6,1.8,h-17.4,.6),
                            front(x,-24.2,iz,4.8+2*SIDE,1,eye_h+2*SIDE,2+SIDE),
                            box(rear,114,38.6,27.6,3.8,1.2,2.3))
        # Seat pads sit proud by 0.6 mm; nominal underside stays at Z=30.
        # End the relief at the inside face of the wing, never slit its root.
        cradle = cradle.cut(box(100*s,12,46,24.8,29.4,1),
                            box(103*s,12,30.6,16.6,28,3,1.3))
        if s<0:
            # Drop the thin ledge below the swept square corner of the lid.
            # The seat pad pocket ends at Y=20.3 and the rear stop starts at 25.4.
            cradle = cradle.cut(box(-103,23.5,52,3,27,4))
        SOFT['Seat_'+side] = box(103*s,12,30,16,28,2,1)
        SOFT['Front_pad_'+side] = front(pad_x,-1.5,cz,14,2,h-16,.5)
        SOFT['Rear_pad_'+side] = front(stop,25.5,cz,12,2,h-18,.5)
        SOFT['Rear_grip_'+side] = box(rear,114,38,27,0,5,2)
        SOFT['Front_grip_'+side] = box(109.5*s,-39.5,36,24,0,5,2)
        GREEN['Inlay_'+side] = front(x,-24.1,iz,4.8,.8,eye_h,2)
        # Retain the already printed tongues, form threads only in the cradles.
        tongue = box(108.5*s,-12,32,20,4,7.5)
        PARTS[arch] = PARTS[arch].fuse(tongue).cut(
            box(109.5*s,-39.5,36.6,24.6,3.8,1.2,2.3)).clean()
        PARTS[name] = cradle.cut(box(108.5*s,-12,32.8,20.8,3.5,8)).clean()
        for i,u in enumerate((101,116),1):
            fasten(side+str(i),(arch,name),(u*s,-10,7.5),direct=True)
    lap('Arch_L','Arch_R',-37,31,16)
    lap('Cradle_L','Cradle_R',81,30,4)
    # Fixed 20 degree fork. Integrate the old loose shoe and jaws.
    fork = box(202,0,38,28,18,7,3)
    for s,tag in [(-1,'Inner'),(1,'Outer')]:
        jaw = box(202,10.7*s,24,6,24,14.5,2)
        jaw = jaw.cut(front(202,7.9*s,32,20.6,.8,10.6,1.3))
        fork = fork.fuse(jaw)
        SOFT[tag+'_pad'] = a.hinged(front(202,7.3*s,32,20,2,10,1))
    PARTS['Cradle_R'] = PARTS['Cradle_R'].fuse(a.hinged(fork)).clean()


def fascia():
    data = a.parts(design(2))
    for name, (obj,_) in data.items():
        (GREEN if name.startswith('A_') else PARTS)[name] = obj
    # Enlarge only the inside cut, not the panel silhouette.
    profile = (cq.Workplane('XY',origin=(0,0,-.2))
               .polyline([(-110,-2),(-59,-2),(-23,69),(-90,136),(-110,136)])
               .close().offset2D(SIDE,kind='intersection').extrude(1).val())
    PARTS['P3'] = PARTS['P3'].cut(upright(profile)).clean()
    PARTS['P4'] = PARTS['P4'].cut(symbol('chevron',SIDE)).clean()
    GREEN['A_P4_chevron'] = symbol('chevron')


def power(ref):
    # Retain the measured equipment, winding path and connector references.
    _,route = a.power(ref)
    cable = a.parts(route)
    for key,(shape,color) in cable.items():
        if key.endswith('_REF'):
            a.add(ref,key,shape,cq.Color(*color,True))
    high = local(cable['Top_guide'][0]).Center().z
    left = PARTS['Cradle_L']
    cage = []
    for s in (-1,1):
        # Extend the right bearing surface over the heel, away from the DC turn.
        foot = box(s*32,-11.75,18,33.5,4,13,2)
        riser = box(s*32,-13.5,17,30,15,42,2)
        left = left.fuse(dock(foot.fuse(riser)))
        cage += [box(s*32,-11.75,17,33.5,57,8,2),
                 box(38.375*s,-11.75,3.25,33.5,64,153,1)]
        for y in (-27,3.5):
            cage.append(box(26*s,y,5,3,65,144,1))
            for z in (65,195):
                cage.append(box(26*s,y,26,3,z,14,1))
    # Rear bars and raised pads taking nuts from the brick side.
    for z in (85,high):
        cage += [box(0,3.5,78,3,z-9,18,1),box(0,6.7,36,4.6,z-8,16,1)]
    PARTS['Cradle_L'] = left.clean()
    PARTS['Cage'] = dock(cage[0].fuse(*cage[1:]).clean())
    for s,side in [(-1,'L'),(1,'R')]:
        for i,y in enumerate(C_ROWS,1):
            # Open nut pockets in the cage floor. Drive from beneath the stand.
            fasten('C'+side+str(i),('Cradle_L','Cage'),(32*s,y,C_HEAD_Z),mount=True)
    for tag,z in [('Bottom',85),('Top',high)]:
        # Print flange down; through-tool counterbores. No separate retaining lip.
        cyl = lambda r,y,t: cq.Solid.makeCylinder(r,t,(0,y,z),(0,1,0))
        key = 'Spool_'+tag
        PARTS[key] = dock(cyl(23.7,9,23).fuse(cyl(32,32,3)).clean())
        # Nuts pass directly through the 26 mm opening on the opposite face.
        for i,x in enumerate((-9,9),1):
            fasten(tag[0]+str(i),(key,'Cage'),(x,14,z),mount=True,spool=True)


def make():
    for group in (PARTS,GREEN,SOFT,METAL,JOINTS):
        group.clear()
    ref = equipment()
    build_frame()
    fascia()
    power(ref)
    model = cq.Assembly(name='M4040_A2_mini_20deg')
    for title, parts, color in [('01_PETG_gray',PARTS,p.GREY),('02_green',GREEN,p.GREEN),
                                 ('03_pad',SOFT,a.RUBBER),('04_M3',METAL,STEEL)]:
        group = cq.Assembly(name=title)
        for name,body in parts.items():
            a.add(group,name,body,color)
        model.add(group)
    model.add(ref)
    return model


def validate(model):
    model.export(str(STEP))
    before = a.parts(model)
    data = a.parts(cq.Assembly.importStep(str(STEP)))
    assert before.keys()==data.keys()
    shapes = {k:s for k,(s,_) in data.items()}
    bounds = {k:s.BoundingBox() for k,s in shapes.items()}
    for k,s in shapes.items():
        other,col = before[k]
        assert s.isValid() and len(s.Solids())==1 and abs(s.Volume()-other.Volume())<.02,k
        assert (s.Center()-other.Center()).Length<.001,k
        assert max(abs(x-y) for x,y in zip(data[k][1],col))<.001,k
        assert max(abs(getattr(bounds[k],d)-getattr(other.BoundingBox(),d))
                   for d in ('xmin','xmax','ymin','ymax','zmin','zmax'))<.001,k
    clashes = []
    for i,j in combinations(shapes,2):
        if any(getattr(bounds[u],d+'min')>=getattr(bounds[v],d+'max')-1e-5
               for d in 'xyz' for u,v in ((i,j),(j,i))):
            continue
        volume = shapes[i].intersect(shapes[j]).Volume()
        if volume>.001:
            print('Clash',i,j,volume)
            clashes.append((i,j,volume))
    print('readback',len(shapes),'clashes',clashes)
    assert not clashes
    return shapes


if __name__=='__main__':
    validate(make())
