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
    pin=ax(-21,21,1.75)
    # Two trapped elastomer capsules per hinge, 0.20 travel per tip.
    plug=ax(9.8,13.2,1,-4.05)+ball(9.8,-4.05,1)+ball(13.2,-4.05,1)
    return pin,pair(plug)
def arm(n,short):
    m=cad(n).translate((65,57.05,19.5))
    if short:
        m+=ax(-9,9,2.50)
    else:
        m+=pair(ax(14,21,4.45))
        # Full-length journals replace the former clip access notches.
    m-=ax(-24,24,1.925)
    # Dimple positions in coordinates of the moving arms at 0 and 105 degrees.
    bump=pair(ball(9.83 if short else 13.17,-4.05,1.15))
    m-=bump+bump.rotate((-105,0,0))
    # Finger purchase on the inside of each toe, away from the contact rubber.
    c=18.4 if short else 37.25
    m-=M.sphere(1,64).scale((6.3 if short else 8.0,2.3,3.1)).translate((0,-5.95,c))
    return finish(m)
def revise(items,old):
    base=items[62]
    for z in [-19.5,79.5]:
        base+=block(-42.5,42.5,-55,-52.5,z-4.3,z+4.3)
    bush=pair(ax(9.3,13.7,2.55)-ax(9,14,1.925))
    bore=pair(ax(9,14,1.025,-4.05))
    pin,plungers=pivot()
    # One static press seat, 3.48 test target in a 3.85 running bore. Entrance faces outboard.
    seat=ax(-13.7,-9.3,2.35)-ax(-14,-9,1.74)-cone(-9.6,-9.3,1.74,1.94)
    rings=shoulders()
    long=arm(old[83],False)
    short=arm(old[87],True)
    for k in range(4):
        base=(base+place(bush,k))-place(bore,k)
        base=base+out(seat,k)+place(rings,k)
        items[71+k]=out(pin,k)
        for j,obj in [(79,plungers),(83,long),(87,short)]:
            items[j+k]=place(obj,k)
    import onepad
    items[62]=finish(onepad.change(base,items,place,block))
    for i,m in items.items():
        expected=2 if 79<=i<83 else 1
        assert m.volume()>0 and len(m.decompose())==expected,(i,m.status(),len(m.decompose()))
    return {'Parts/Base/Pin-reference.stl':pin,'Parts/Base/Long.stl':long,'Parts/Base/Short.stl':short,
            'Parts/Base/Hinge-sample.stl':finish(items[62]^block(-92,-32,-66,-48,-40,-1))}
def appearance(updates):
    names=['整片圆角垫 · 40.4 × 9.4','纯圆柱销 Ø3.5 × 42','','双头弹性定位柱','长脚 · 弧口','短脚 · 弧口']
    for i,n in list(updates.items()):
        name,info,mat,v,f=n
        if i==62:name='下壳 · 折脚轴耳与一体挡肩'
        if 67<=i<=90:name=name.split(' · ')[0]+' · '+names[(i-67)//4]
        if 83<=i<=90:info={**info,'c':updates[62][1]['c']};mat=updates[62][2]
        if 71<=i<=82:info={**info,'g':['footpin','','footdetents'][(i-71)//4]}
        updates[i]=(name,info,mat,v,f)
