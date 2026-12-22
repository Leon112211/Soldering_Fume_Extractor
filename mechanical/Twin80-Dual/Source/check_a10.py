#!/usr/bin/env python3
"""Read-only Twin80-Dual A10/144 audit. Pass Twin80-Dual as the sole argument.
All coordinates in mm. All 24 exported duct GLBs are read.
"""
import json
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh

EPS = .001  # mesh tolerance in mm
FACE, BED = -51., -51.7
POSTS = [(x,y) for x in (-96.6,96.6) for y in (-26.,26.)]
MAGS = [(x,y) for x in (-96.6,96.6) for y in (-37.5,-8.,8.,37.5)]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def meshes(path, hood):
    raw = path.read_bytes()
    tag, ver, length, n, kind = struct.unpack_from('<4sIII4s', raw)
    require((tag,ver,length,kind) == (b'glTF',2,len(raw),b'JSON'), 'invalid GLB')
    g = json.loads(raw[20:20+n])
    size, kind = struct.unpack_from('<I4s', raw, 20+n)
    buf = memoryview(raw)[28+n:]
    require(kind == b'BIN\0' and len(buf)==size, 'invalid BIN')

    def read(i, xyz):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        require(v['buffer']==0 and 'sparse' not in a and not a.get('normalized'), 'unsupported accessor')
        require(a['type']==('VEC3' if xyz else 'SCALAR'), 'accessor shape')
        dtype = np.dtype(({5126:'<f4'} if xyz else {5121:'u1',5123:'<u2',5125:'<u4'})[a['componentType']])
        width = 3 if xyz else 1
        off, count = a.get('byteOffset',0), a['count']
        stride = v.get('byteStride',width*dtype.itemsize)
        require(count>0 and stride>=width*dtype.itemsize and off>=0 and
                off+(count-1)*stride+width*dtype.itemsize<=v['byteLength'], 'invalid accessor size')
        return np.ndarray((count,width),dtype,buf,v.get('byteOffset',0)+off,(stride,dtype.itemsize))

    wanted = {'upper','lower','upperMag','lowerMag','moduleMag','ductSeal',hood}
    result = {}
    for i in g['scenes'][g.get('scene',0)]['nodes']:
        node = g['nodes'][i]
        key = node.get('extras',{}).get('g')
        if key not in wanted:
            continue
        require(key not in result and not node.keys() & {'matrix','translation','rotation','scale','skin','children'},
                f'{key} duplicate or transformed node')
        tris = []
        for p in g['meshes'][node['mesh']]['primitives']:
            require(p.get('mode',4)==4 and 'targets' not in p, f'{key} expected triangles')
            pos = read(p['attributes']['POSITION'],True).astype(float)*1000
            ids = read(p['indices'],False).reshape(-1,3)
            require(np.isfinite(pos).all(),f'{key} nonfinite geometry')
            tris.append(pos[ids])
        result[key] = np.concatenate(tris)
    require(wanted==result.keys(),f'missing {wanted-result.keys()}')
    return result


def cap(tris,z,sign):
    t = tris[np.max(abs(tris[:,:,2]-z),axis=1)<EPS]
    t = t[np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]*sign>0]
    return sh.coverage_union_all(sh.polygons(t[:,:,:2]))


def plane_z(tris,lo,hi):
    """Dominant +Z planar face in an interval, weighted by projected area."""
    z = tris[:,:,2]
    flat = tris[(np.ptp(z,axis=1)<EPS) & (z[:,0]>lo) & (z[:,0]<hi)]
    area = np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0])[:,2]
    require(np.any(area>0), f'no upward plane in {lo}..{hi}')
    levels,ids = np.unique(flat[:,0,2].round(4),return_inverse=True)
    return levels[np.argmax(np.bincount(ids,weights=np.maximum(area,0)))]


def solid(t):
    import manifold3d as md
    v,f = np.unique(t.reshape(-1,3), axis=0, return_inverse=True)
    obj = md.Manifold(md.Mesh64(v.copy(),f.reshape(-1,3).astype('uint64')))
    require(obj.status()==md.Error.NoError and obj.volume()>0,'invalid or open solid')
    return obj


def section(obj,z):
    rings = [sh.LinearRing(r) for r in obj.slice(z).to_polygons()]
    return sh.build_area(sh.MultiLineString(rings))


def disk(xy,r):
    return sh.Point(xy).buffer(r,quad_segs=24)


def group(sites,r):
    return sh.union_all([disk(xy,r) for xy in sites])


def close(a,b):
    return bool(np.allclose(a,b,rtol=0,atol=EPS))


def fmt(seq):
    return '/'.join(f'{x:.3f}' for x in seq)


def audit(path,d):
    hood = f'hood{d}'
    mesh = meshes(path,hood)
    objs = {k:solid(t) for k,t in mesh.items()}
    errors = []

    def check(ok,msg):
        if not ok:
            errors.append(msg)

    def compare(a,b,name,tol=.02):
        delta = a.symmetric_difference(b).area
        check(delta<tol, f'{name} mismatch {delta:.5f} mm²')

    shell = objs['upper'] + objs['lower']
    plate = objs[hood]
    eva = objs['ductSeal']
    for k in ('upper','lower','ductSeal',hood):
        check(len(objs[k].decompose())==1, f'split {k}')
    face = cap(mesh['upper'],FACE,-1) | cap(mesh['lower'],FACE,-1)
    floor_z = plane_z(mesh[hood],-52.5,-51.1)
    land_z = plane_z(mesh[hood],-51.1,-50.9)
    depth = land_z-floor_z
    check(close([land_z,floor_z,depth],[FACE,BED,.7]), f'groove Z {land_z:.4f}/{floor_z:.4f} depth {depth:.4f}')
    floor = cap(mesh[hood],floor_z,1)
    land = cap(mesh[hood],land_z,1)
    pad = cap(mesh['ductSeal'],FACE,1)
    require(pad.geom_type=='Polygon' and pad.is_valid and len(pad.interiors)==5,
            'expected one EVA face with one opening and four post holes')
    opening,*holes = sorted(map(sh.Polygon,pad.interiors),key=lambda p:-p.area)
    outside = sh.Polygon(pad.exterior)
    check(close(pad.bounds,(-102.4,-50.2,102.4,44.35)), f'outer {fmt(pad.bounds)}')
    corners=[(93.3,-50.2),(102.4,-41.1),(102.4,43.35),(101.4,44.35)]
    compare(outside,sh.Polygon(corners+[(-x,y) for x,y in corners[::-1]]),'upper C1 and lower C9.1')
    web=min(outside.exterior.distance(p) for p in holes)
    check(close(web,2.),'hole web')
    corner_gap=min(outside.distance(cap(mesh['upper'],FACE,-1).exterior.intersection(
        sh.box(97,42,106,48) if side>0 else sh.box(-106,42,-97,48))) for side in (-1,1))
    check(corner_gap>.69,'corner support')
    check(close(opening.bounds,(-89,-47.2,89,41.35)), f'aperture {fmt(opening.bounds)}')
    compare(opening,sh.box(*opening.bounds),'rectangular opening')
    compare(sh.union_all(holes),group(POSTS,3.8),'4 × Ø7.60 relief holes')
    check(outside.covers(sh.box(-89,pad.bounds[1]+EPS,89,pad.bounds[3]-EPS)), 'interrupted top/bottom edge')
    check(close(np.array(eva.bounding_box())[[2,5]],(BED,FACE)), 'EVA Z limits')
    compare(cap(mesh['ductSeal'],BED,-1),pad,'EVA rear face')
    compare(section(eva,-51.4),pad,'EVA midsection')
    check(abs(eva.volume()-.7*pad.area)<.03, 'EVA thickness/volume')

    # Compare the full polygons, not just their areas. Only the lead-ins
    # to the eight measured magnet seats may interrupt either bearing face.
    mouths = group(MAGS,2.85)
    check(pad.covers(group(MAGS,3.2)), 'insufficient magnet coverage')
    support = []
    for label,surface,near in [('shell',face,section(shell,FACE+.002)),
                               ('duct',floor,section(plate,BED-.002))]:
        gap = pad-surface
        compare(gap,mouths,label+' unsupported footprint')
        compare(pad-near,group(MAGS,2.848),label+' 0.002 inset')
        support.append((pad & surface).area)
        support.append((pad & near).area)
        if (gap-mouths).area>.02:
            errors.append(f'{label} extra unsupported area {(gap-mouths).area:.4f} mm²')
    both = (pad & face & floor).area

    # Reconstruct the groove from the actual flat bottom and the duct land.
    # The existing seats leave 0.15 mm per side including the post collars.
    recess = outside.buffer(.15,join_style='mitre') - opening.buffer(-.15,join_style='mitre') - group(POSTS,3.65)
    compare(floor,recess-mouths,'groove floor at Z=-51.700',.04)
    compare(land & recess,sh.Polygon(),'recess blocked at mating plane')
    mid = section(plate,-51.4)
    compare(mid & recess,sh.Polygon(),'recess obstructed at mid-depth')
    band = recess.buffer(.05,join_style='mitre')
    compare(mid & band,land & band,'vertical recess walls',.04)
    floor_outline = max(sh.get_parts(floor),key=lambda p:p.area).exterior
    rim = min((p.exterior.distance(floor_outline) for p in sh.get_parts(land)
               if sh.Polygon(p.exterior).covers(floor_outline)),default=0.)
    sidewall=min(max(sh.get_parts(land),key=lambda p:p.area).exterior.distance(sh.Point(x,y))
                 for x in (floor.bounds[0],floor.bounds[2]) for y in (-26.,26.))
    check(close([sidewall,rim],[.80,.65]),'side or bottom rim')

    # Check the two banks independently, including their flat blind bottoms.
    fixed = objs['upperMag'] + objs['lowerMag']
    moving = objs['moduleMag']
    for key,z0,z1,sites in [('upperMag',-50.7,-48.7,[xy for xy in MAGS if xy[1]>0]),
                            ('lowerMag',-50.7,-48.7,[xy for xy in MAGS if xy[1]<0]),
                            ('moduleMag',-53.8,-51.8,MAGS)]:
        parts = objs[key].decompose()
        check(len(parts)==len(sites),key+' count')
        for z,sign in [(z0,-1),(z1,1)]:
            compare(cap(mesh[key],z,sign),group(sites,2.5),key+' Ø5 end faces')
        for x,y in sites:
            check(any(close(p.bounding_box(),[x-2.5,y-2.5,z0,x+2.5,y+2.5,z1]) for p in parts),
                  f'{key} off-centre at {x},{y}')
    magnet_gap = fixed.min_gap(moving,2)
    eva_gap = moving.min_gap(eva,1)
    check(close([magnet_gap,eva_gap,fixed.min_gap(eva,1)],[1.1,.1,.3]),'magnet axial clearance')
    for label,obj,base,sign,z in [('shell',shell,FACE,1,-48.7),('duct',plate,BED,-1,-53.8)]:
        walls = group(MAGS,3.1)
        t = mesh[hood] if label=='duct' else np.concatenate([mesh['upper'],mesh['lower']])
        compare(cap(t,z,-sign) & walls,group(MAGS,2.55),label+' magnet pocket bottoms')
        for level,r in [(base+sign*.15,2.70),(base+sign*.31,2.55),(z-sign*.01,2.55)]:
            compare(walls-section(obj,level),group(MAGS,r),f'{label} magnet bores at {level:g}')

    # Four 2 mm posts with tapered tips enter 2.35 mm blind pockets.
    windows = group(POSTS,3.5)
    compare(cap(mesh[hood],-53.35,1) & windows,group(POSTS,3.1),'post pocket bottoms')
    compare(windows-land,group(POSTS,3.1),'Ø6.2 post sockets')
    compare(windows-section(plate,-53.34),group(POSTS,3.1),'post socket depth')
    for z,r in [(-51.01,2.8),(-52.49,2.8),(-52.99,2.31)]:
        cut = section(shell,z) & windows
        for xy in POSTS:
            shape = cut & disk(xy,3.5)
            check(close(shape.bounds,disk(xy,r).bounds) and abs(shape.area-np.pi*r*r)<.05,
                  f'post {xy} at Z={z}')
    tips = cap(mesh['upper'],-53,-1) | cap(mesh['lower'],-53,-1)
    compare(tips & windows,sh.union_all([sh.Point(xy).buffer(2.3,quad_segs=16) for xy in POSTS]),'post tips')
    for name,a,b in [('shell/EVA',shell,eva),('duct/EVA',plate,eva),('shell/duct',shell,plate),
                     ('shell/magnets',shell,fixed),('duct/magnets',plate,moving)]:
        overlap = (a^b).volume()
        check(abs(overlap)<.005,f'{name} interference {overlap:.5f} mm³')

    report = (f'outer {fmt(pad.bounds)} inner {fmt(opening.bounds)} A10 {pad.area:.3f} mm² '
              f'shell/duct {fmt(support[::2])} common {both:.3f} inset0.002 {fmt(support[1::2])} mm² '
              f'hole web {web:.3f} sidewall {sidewall:.3f} corner {corner_gap:.3f} depth {depth:.3f} rim {rim:.3f} magnet gap {magnet_gap:.3f} ductMag/EVA {eva_gap:.3f} mm')
    return report,errors,pad


def main(root):
    passed = 0
    first = None
    for thickness in (20,30):
        for prefix in ('','Up/','Right/'):
          for d in (75,80,100,125):
            name = f'{thickness}mm/GLB/{prefix}Duct-{d}-A.glb'
            try:
                report,errors,pad = audit(root/name,d)
                if first is None:
                    first = pad
                elif first.symmetric_difference(pad).area>.02:
                    errors.append('different A10 across variants')
                print('FAIL' if errors else 'PASS',name,report)
                for e in errors:
                    print('  -',e)
                passed += not errors
            except Exception as exc:
                print('FAIL',name,type(exc).__name__,exc)
    print(f'{passed}/24 passed | bounds xmin/ymin/xmax/ymax | 8 magnet pairs, 4 posts per assembly')
    return int(passed!=24)


if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('usage: python -B audit83.py /path/to/Twin80-Dual')
    sys.exit(main(Path(sys.argv[1])))
