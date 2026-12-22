#!/usr/bin/env python3
"""Read-only Twin80-Dual GLB geometry audit. Python 3.9+, standard library only.
Usage: python3 -B Source/check_border.py /path/to/Twin80-Dual
All distances in mm. Exit 0 only if both complete sets pass.
"""
import argparse
from collections import Counter, defaultdict
import json
from math import hypot, isfinite
from pathlib import Path
import struct
import sys

EPS = 0.001  # numerical tolerance, not a manufacturing allowance
FILES = ['Desktop-A.glb'] + [f'Duct-{d}-A.glb' for d in (75, 80, 100, 125)]
# Design -> mesh index, verified against both editions' Checks/Nodes.csv.
MESH = {3: 1, 4: 2, 63: 56, 64: 57}

def require(cond, msg):
    if not cond:
        raise ValueError(msg)

def read(path):
    data = path.read_bytes()
    require(struct.unpack_from('<4sII',data)==(b'glTF',2,len(data)), 'GLB header')
    n, kind = struct.unpack_from('<I4s',data,12)
    require(kind==b'JSON', 'JSON chunk')
    g = json.loads(data[20:20+n])
    size, kind = struct.unpack_from('<I4s',data,20+n)
    buf = memoryview(data)[28+n:]
    require(kind==b'BIN\x00' and size==len(buf), 'BIN chunk')
    def unpack(index, xyz):
        a = g['accessors'][index]
        v = g['bufferViews'][a['bufferView']]
        require(v['buffer']==0 and 'sparse' not in a and not a.get('normalized'), 'unexpected accessor')
        require(a['type']==('VEC3' if xyz else 'SCALAR'), 'accessor shape')
        fmt = struct.Struct('<'+({5126:'fff'} if xyz else {5121:'B',5123:'H',5125:'I'})[a['componentType']])
        stride = v.get('byteStride',fmt.size)
        start = a.get('byteOffset',0)
        require(0<a['count'] and stride>=fmt.size and start>=0 and
                start+(a['count']-1)*stride+fmt.size<=v['byteLength'], 'accessor length')
        for j in range(a['count']):
            yield fmt.unpack_from(buf,v.get('byteOffset',0)+start+j*stride)
    out = {}
    roots = [g['nodes'][i] for i in g['scenes'][g.get('scene',0)]['nodes']]
    for design, mi in MESH.items():
        node, = [x for x in roots if x.get('mesh')==mi]
        require(node['extras']['g']==('element' if design<5 else 'tray'), f'wrong group for {design}')
        require(not set(node).intersection(('matrix','translation','rotation','scale','skin')), 'unexpected transform')
        tris = []
        for p in g['meshes'][mi]['primitives']:
            require(p.get('mode',4)==4 and 'targets' not in p, 'expected plain triangles')
            points = [tuple(c*1000 for c in v) for v in unpack(p['attributes']['POSITION'],True)]
            ids = [i for i, in unpack(p['indices'],False)]
            require(len(ids)%3==0 and all(isfinite(c) for v in points for c in v), 'invalid geometry')
            tris.extend(tuple(points[k] for k in ids[j:j+3]) for j in range(0,len(ids),3))
        require(tris, f'empty design {design}')
        out[design] = tris
    return out

def edges(poly):
    return zip(poly, poly[1:]+poly[:1])

def bounds(points):
    return tuple(t for axis in zip(*points) for t in (min(axis),max(axis)))

def box(tris):
    return bounds(v for tri in tris for v in tri)

def fmt(seq):
    return '/'.join(f'{x:.3f}' for x in seq)

def cap(tris,z):
    # Interior triangulation edges cancel. The two boundary cycles give the
    # actual exterior and aperture, independent of vertex numbering.
    counts = Counter()
    for tri in tris:
        if all(abs(v[2]-z)<EPS for v in tri):
            for a,b in edges(tri):
                counts[tuple(sorted((a[:2],b[:2])))] += 1
    adj = defaultdict(set)
    for (a,b),n in counts.items():
        require(n<=2, 'nonmanifold cap')
        if n==1:
            adj[a].add(b)
            adj[b].add(a)
    require(all(len(v)==2 for v in adj.values()), 'open cap boundary')
    loops = []
    while adj:
        first = v = next(iter(adj))
        loop = []
        while v in adj:
            loop.append(v)
            nxt = adj.pop(v)
            v = next((x for x in nxt if x in adj),first)
        loops.append(loop)
    require(len(loops)==2, 'frame must have exactly one hole per face')
    outer, inner = sorted(loops,key=lambda p: bounds(p)[1]-bounds(p)[0],reverse=True)
    l,r,b,t = bounds(inner)
    area = abs(sum(x*Y-X*y for (x,y),(X,Y) in edges(inner)))/2
    require(abs(area-(r-l)*(t-b))<0.01, 'nonrectangular frame opening')
    return bounds(outer), (l,r,b,t)

def clip(poly,k,value,sign):
    result = []
    for a,b in edges(poly):
        da,db = sign*(a[k]-value),sign*(b[k]-value)
        if da>=0:
            result.append(a)
        if (da>=0)!=(db>=0):
            u = da/(da-db)
            result.append(tuple(x+u*(y-x) for x,y in zip(a,b)))
    return result

def intersects(tri,rect):
    for k,x in enumerate(rect):
        tri = clip(tri,k//2,x,1 if k%2==0 else -1)
        if not tri:
            return False
    return True

def projection_distance(tris,rect):
    # True minimum over every projected triangle, including edges and radii.
    # A rectangular envelope is conservative even if a pleat corner is missing.
    l,r,b,t = rect
    best = float('inf')
    corners = [(l,b),(l,t),(r,b),(r,t)]
    for tri in tris:
        x,X,y,Y = bounds(tri)[:4]
        if hypot(max(l-X,x-r,0),max(b-Y,y-t,0))>=best:
            continue
        if intersects(tri,rect):
            return 0.
        for (x,y,_),(X,Y,_) in edges(tri):
            best = min(best,hypot(max(l-x,x-r,0),max(b-y,y-t,0)))
            dx,dy = X-x,Y-y
            d = dx*dx+dy*dy
            if d:
                for u,v in corners:
                    q = min(1,max(0,((u-x)*dx+(v-y)*dy)/d))
                    best = min(best,hypot(x+q*dx-u,y+q*dy-v))
    return best

def section(tris,z):
    for tri in tris:
        cross = []
        for a,b in edges(tri):
            if (a[2]<=z)!=(b[2]<=z):
                u = (z-a[2])/(b[2]-a[2])
                cross.append(tuple(x+u*(y-x) for x,y in zip(a[:2],b[:2])))
        if len(cross)==2:
            yield cross

def rail(lines,axis,lo,hi,sign):
    # Measure the first edge seen from inside, then confirm the straight
    # edge spans the full active length without a break in this section.
    mid = (lo+hi)/2
    hits = []
    for a,b in lines:
        p,q = a[1-axis],b[1-axis]
        if (p<=mid)!=(q<=mid):
            x = a[axis]+(b[axis]-a[axis])*(mid-p)/(q-p)
            if x*sign>0:
                hits.append(x)
    require(hits, 'missing retaining lip')
    edge = min(hits,key=abs)
    spans = sorted(sorted((a[1-axis],b[1-axis])) for a,b in lines
                   if max(abs(a[axis]-edge),abs(b[axis]-edge))<=EPS)
    cursor = lo
    for start,end in spans:
        if start>cursor+EPS:
            break
        cursor = max(cursor,end)
    require(cursor>=hi-EPS, f'interrupted lip at {edge:.4f}, stops at {cursor:.4f}')
    return edge

def audit(path,depth):
    m = read(path)
    errors = []
    def expect(label,actual,want):
        if any(abs(a-b)>EPS for a,b in zip(actual,want)):
            errors.append(f'{label}={fmt(actual)} expected {fmt(want)}')
    frame,paper = box(m[3]),box(m[4])
    z0,z1 = 44.5-depth/2,44.5+depth/2
    outer = (-100,100,-42.25,47.75)
    hole = (-92,92,-34.25,39.75)
    expect('frame XYZ',frame,outer+(z0,z1))
    for face,z in [('rear',frame[4]),('front',frame[5])]:
        o,h = cap(m[3],z)
        widths = (h[0]-o[0],o[1]-h[1],h[2]-o[2],o[3]-h[3])
        expect(face+' outer',o,outer)
        expect(face+' opening',h,hole)
        expect(face+' widths',widths,(8,)*4)
    if any(intersects(tri,(h[0]+EPS,h[1]-EPS,h[2]+EPS,h[3]-EPS)) for tri in m[3]):
        errors.append('frame obstructs through opening')
    expect('paper XY',paper[:4],hole)
    expect('paper vs opening',paper[:4],h)
    if not frame[4]<paper[4]<paper[5]<frame[5]:
        errors.append('paper not recessed within frame depth')
    for design,y in [(63,box(m[63])[2]),(64,box(m[64])[3])]:
        expect(f'{design} seam',(y,),(0,))
    reports = []
    for face,z in [('rear',z0-1.5),('front',z1+1.5)]:
        upper,lower = [list(section(m[i],z)) for i in (63,64)]
        side = []
        for lines,lo,hi in [(upper,0,paper[3]),(lower,paper[2],0)]:
            side.append(tuple(rail(lines,0,lo,hi,s) for s in (-1,1)))
        expect(face+' 63/64 alignment',side[0],side[1])
        left,right = side[0]
        bottom = rail(lower,1,paper[0],paper[1],-1)
        overlap = (left-frame[0],frame[1]-right,bottom-frame[2])
        gaps = (paper[0]-left,right-paper[1],paper[2]-bottom)
        expect(face+' overlap L/R/B',overlap,(5.5,5.5,5.7))
        expect(face+' clearance L/R/B',gaps,(2.5,2.5,2.3))
        reports.append(f'{face} overlap {fmt(overlap)} gap {fmt(gaps)}')
    mins = tuple(projection_distance(m[i],paper[:4]) for i in (63,64))
    expect('projection minimum 63/64',mins,(2.5,2.3))
    summary = (f'outer {fmt((frame[1]-frame[0],frame[3]-frame[2],frame[5]-frame[4]))} '
               f'opening {fmt((h[1]-h[0],h[3]-h[2]))} widths {fmt(widths)} '
               f'paper XYZ {fmt(paper)} '+ ' '.join(reports)+f' min63/64 {fmt(mins)}')
    return summary,errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path,help='Twin80-Dual directory')
    args = parser.parse_args()
    passed = 0
    complete = True
    print('mm | bounds Xmin/Xmax/Ymin/Ymax/Zmin/Zmax | widths L/R/B/T | overlap and gap L/R/B')
    for depth in (20,30):
        directory = args.root/f'{depth}mm'/'GLB'
        names = {p.name for p in directory.glob('*') if p.suffix.lower()=='.glb'}
        if names!=set(FILES):
            complete = False
            print(f'FAIL {directory} missing={sorted(set(FILES)-names)} extra={sorted(names-set(FILES))}')
        for name in FILES:
            try:
                report,errors = audit(directory/name,depth)
            except Exception as exc:
                report,errors = '',[f'{type(exc).__name__}: {exc}']
            passed += not errors
            print('FAIL' if errors else 'PASS',f'T{depth}/{name}',report)
            if errors:
                print('  '+' | '.join(errors))
    ok = complete and passed==10
    print('PASS' if ok else 'FAIL',f'{passed}/10 GLBs passed')
    return 0 if ok else 1

if __name__=='__main__':
    sys.exit(main())
