"""Same rounded contact for four stowed supports and four long legs. Local pin frame, mm."""
import numpy as np
from Source.Rear.meshio80 import M, CS
from pathlib import Path
C=12.95
def outline(t):
    # 9 chords per quadrant, as on the original long-arm pad.
    r=2.85+t
    points=[(x+r*np.cos(a),z+r*np.sin(a)) for x,z,start in
        [(17.35,C-1.85,-90),(17.35,C+1.85,0),(-17.35,C+1.85,90),(-17.35,C-1.85,180)]
        for a in np.radians(np.linspace(start,start+90,10))]
    return CS([np.array(points)])
def extrude(section,y,Y):
    return section.extrude(Y-y).rotate((-90,0,0)).translate((0,y,0))
def change(base,items,place,block):
    pad=extrude(outline(0),-6.65,-5.15)
    seat=extrude(outline(.60),-5.15,4.12)
    # Tie rear shelf into the shallow rear bevel. Front returns to the steep front face
    # on a sloping web, leaving the outer front face unchanged.
    slope=M.hull_points([(x,y,-u) for x in (-22,22) for u,y in
        [(7,-6),(19,-6),(19,-2.65),(11.5,4.85),(7,4.85)]])
    trim=block(-22,22,-7,-5.15,-19,-5.5)
    for k in range(4):
        base=(base-place(trim,k))+place(seat if k%2==0 else seat^slope,k)
        items[67+k]=place(pad,k)
    return base

def cut():
    paths=''.join(f'<rect x="{6+45*(i%2)}" y="{6+14*(i//2)}" width="40.4" height="9.4" rx="2.85" ry="2.85"/>\n' for i in range(8))
    Path('Parts/Cut-1to1.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="98mm" height="64mm" viewBox="0 0 98 64">
<title>PAD-003 | 8 × 40.4 × 9.4 mm | R2.85 | 1.50 mm incl. adhesive</title>
<g id="cut" fill="none" stroke="black" stroke-width="0.08">{paths}</g></svg>''')
    # Single blank for a supplier, DXF LWPOLYLINE with tangent circular arcs.
    header=[(0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),(70,4),
            (0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES'),(0,'LWPOLYLINE'),(5,'100'),
            (100,'AcDbEntity'),(8,0),(100,'AcDbPolyline'),(90,8),(70,1)]
    xy=[(2.85,0),(37.55,0),(40.4,2.85),(40.4,6.55),(37.55,9.4),(2.85,9.4),(0,6.55),(0,2.85)]
    for k,(x,y) in enumerate(xy):
        header.extend([(10,x),(20,y),(42,0 if k%2==0 else .414213562373095)])
    header.extend([(0,'ENDSEC'),(0,'EOF')])
    Path('Parts/PAD-003.dxf').write_bytes(''.join(f'{code}\r\n{v}\r\n' for code,v in header).encode('ascii'))
