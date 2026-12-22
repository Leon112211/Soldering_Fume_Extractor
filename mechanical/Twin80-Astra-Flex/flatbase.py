"""Local coordinates: pin along X, +Z towards folded toes. All dimensions in mm."""
from Source.Rear.meshio80 import *
def block(x,X,y,Y,z,Z):
    return M.cube((X-x,Y-y,Z-z)).translate((x,y,z))
def ax(a,b,r,z=0):
    return M.cylinder(b-a,r,r,64).rotate((0,90,0)).translate((a,0,z))
def pair(m):return m+m.mirror((1,0,0))
def finish(m):return m.as_original().simplify(.00005)
def place(m,k):
    if k%2:m=m.mirror((0,0,1))
    return m.translate((-65 if k<2 else 65,-57.05,-19.5 if k%2==0 else 79.5))
def ball(x,z,r):return M.sphere(r,40).translate((x,0,z))
def out(m,k):
    return place(m.mirror((1,0,0)) if k<2 else m,k)
def cone(x,X,r,R):
    return M.cylinder(X-x,r,R,64).rotate((0,90,0)).translate((x,0,0))
def shoulders():
    # Sink the four annular lands 0.05 into the two fixed ears for a single printable solid.
    return pair((ax(9.08,9.35,2.8)+ax(13.65,13.92,2.8))-ax(8,15,2.0))
def pivot():
    # Plain, square-ended pin, one per corner. The lead-in is on the bore only.
    return ax(-20,20,1.75),None

# One cantilever per arm. Both ride the +X ear, on opposite faces.
# Coordinates below are for a folded rear arm. Only the cap reaches the ear.
TIP_Y,TIP_Z=4.60,-1.10
TIP_R,PROJECTION=1.10,.52
def cap(short):
    face,d=(9,1) if short else (14,-1)
    sphere=ball(face+d*(PROJECTION-TIP_R),TIP_Z,TIP_R).translate((0,TIP_Y,0))
    # Trim the buried half so it cannot project into the clearance slot.
    return sphere^block(8.98,14.02,3.85,6,-3,1)
def detents():
    # Blind spherical seats in the two faces of just one ear, 0.44 deep.
    cups=ball(9.3-.81,TIP_Z,1.25)+ball(13.7+.81,TIP_Z,1.25)
    cups=cups.translate((0,TIP_Y,0))
    return cups+cups.rotate((105,0,0))
def flexure(m,short):
    # Work in depth from the ear-facing journal surface. Open at top and side.
    # Extend the upper surface to support a full-depth root, then blend it
    # back below the original arm profile, clear of the finger relief.
    root=M.hull_points([(x,y,z) for x in (0,3.50) for y,z in
        [(2,7),(5.7,7),(5.7,10.8),(2.35,14.3),(2,14.3)]])
    # t=1.30, axial slot 1.00, underside slot 0.90. Round both slot ends.
    back=block(1.30,2.30,2.95,7,-3.2,10.3)
    back+=M.cylinder(4.05,.50,.50,40).rotate((-90,0,0)).translate((1.80,2.95,10.3))
    floor=block(-1,2.30,2.95,3.85,-3.2,10.3)
    floor+=ax(-1,2.30,.45,10.3).translate((0,3.40,0))
    end=block(-1,2.30,2.95,7,-3.2,-2.2)
    def on_arm(obj):
        return obj.mirror((1,0,0)).translate((9,0,0)) if short else obj.translate((14,0,0))
    return ((m+on_arm(root))-on_arm(back+floor+end))+cap(short)
def arm(n,short):
    m=cad(n).translate((65,57.05,19.5))
    if short:
        m+=ax(-9,9,2.50)
    else:
        m+=pair(ax(14,21,4.45))
        # Full-length journals replace the former clip access notches.
    m-=ax(-24,24,1.925)
    m=flexure(m,short)
    # Finger purchase on the inside of each toe, away from the contact rubber.
    c=18.4 if short else 37.25
    m-=M.sphere(1,64).scale((6.3 if short else 8.0,2.3,3.1)).translate((0,-5.95,c))
    return finish(m)
def revise(items,old):
    base=items[62]
    for z in [-19.5,79.5]:
        base+=block(-42.5,42.5,-55,-52.5,z-4.3,z+4.3)
    bush=pair(ax(9.3,13.7,2.55)-ax(9,14,1.925))
    cups=detents()
    pin,_=pivot()
    # One static press seat, 3.48 test target in a 3.85 running bore. Entrance faces outboard.
    seat=ax(-13.7,-9.3,2.35)-ax(-14,-9,1.74)-cone(-9.6,-9.3,1.74,1.94)
    rings=shoulders()
    long=arm(old[83],False)
    short=arm(old[87],True)
    for k in range(4):
        base=(base+place(bush,k))-place(cups,k)
        base=base+out(seat,k)+place(rings,k)
        items[71+k]=out(pin,k)
        for j,obj in [(83,long),(87,short)]:
            items[j+k]=place(obj,k)
    import onepad
    items[62]=finish(onepad.change(base,items,place,block))
    for i,m in items.items():
        assert m.volume()>0 and len(m.decompose())==(2 if i==63 else 1),(i,m.status(),len(m.decompose()))
    return {'Parts/Base/Pin-reference.stl':pin,'Parts/Base/Long.stl':long,'Parts/Base/Short.stl':short,
            'Parts/Base/Hinge-sample.stl':finish(items[62]^block(-92,-32,-66,-48,-40,-1))}
def appearance(updates):
    names=['整片圆角垫 · 40.4 × 9.4','纯圆柱销 Ø3.5 × 40','','','长脚 · 一体弹舌','短脚 · 一体弹舌']
    for i,n in list(updates.items()):
        name,info,mat,v,f=n
        if i==62:name='下壳 · 折脚轴耳与一体挡肩'
        if 67<=i<=90:name=name.split(' · ')[0]+' · '+names[(i-67)//4]
        if 83<=i<=90:info={**info,'c':updates[62][1]['c']};mat=updates[62][2]
        if 71<=i<=74:info={**info,'g':'footpin'}
        updates[i]=(name,info,mat,v,f)
