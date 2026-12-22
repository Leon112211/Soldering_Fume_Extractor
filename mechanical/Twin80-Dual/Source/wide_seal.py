"""A10, 3 mm top and bottom, 1 mm free, 0.7 mm clamped. Coordinates in mm."""
from build import M, CS, box, quad, slab, save_cut, save_stl, stl_check, entry, Path
import magnetic as rear
def ring(e=0.):
    # Keep 45-degree lower corners parallel to the existing bevel.
    outer=rear.octagon([(93.3+.41421356237*e,-50.2-e),(102.4+e,-41.1-.41421356237*e),
                        (102.4+e,43.35+.41421356237*e),(101.4+.41421356237*e,44.35+e)])
    seal=outer-quad(-89+e,-47.2+e,89-e,41.35-e)
    for x,y in rear.POST:seal-=CS.circle(3.8-e,96).translate((x,y))
    return seal
A10=ring()
pocket=ring(.15)
def ledge(z0,z1):
    # Flat sealing land followed by a chamfer back to the 42.30 mm ceiling.
    return M.hull_points([(x,y,z) for x in (-88.55,88.55) for y,z in
          [(42.42,z0),(40.70,z0),(40.70,z0+(z1-z0)*.32),(42.30,z1),(42.42,z1)]])
def top(m):
    return (m+ledge(-51.,-47.24)).as_original().simplify(.00001)
def build_set():
    save_cut(A10,Path('Parts/Rear/A10.svg'),'A10 x 1','204.8 C1 / 3 mm')
    foam=slab(A10,-51.70,-51.)
    parts={}
    for d in rear.SIZES:
        # Start from the original unrounded loft; the new pocket contains the old one.
        assert (rear.RECESS-pocket).area()<.00001
        plate=((rear.hood(d)+ledge(-51.,-54.76))-slab(pocket,-51.7,-50.99)).as_original().simplify(.00001)
        dest=Path(f'Parts/Rear/03-duct-{d}.stl')
        save_stl(plate,dest)
        print('A10',d,'STL',stl_check(dest)[1:])
        if d==80:
            save_stl((plate^box(80,104,20,43,-60,-46)).simplify(.00001),Path('Parts/Samples/03-duct-sample.stl'))
        parts[f'Duct-{d}-A.glb']=plate
    return foam,parts
def set_nodes(data,name,foam,parts):
    if name in parts:
        data[144]=entry(data[144],foam,'A10 外排罩 EVA · 204.8 × 94.55 · 上 C1 · 孔外 2 mm · 上下各 3 mm · 闭合 0.70 mm（30%）')
        data[145]=entry(data[145],rear.duct_magnets(),'外排罩 Ø5×2 · 磁面下沉 0.80 mm')
        data[147]=entry(data[147],parts[name],data[147][0])
