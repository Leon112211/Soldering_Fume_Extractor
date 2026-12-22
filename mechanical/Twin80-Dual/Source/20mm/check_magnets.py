#!/usr/bin/env python3
"""Independent Twin80 socket audit. python3 check_magnets.py [project-root] [-v]
Reads only exported binary STL and GLB. No generator imports, manifests or third-party
packages. All coordinates in mm from the pre-change assemblies. Exit 1 on mismatch.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct

EPS = .001  # mesh coordinate tolerance in mm, not a print allowance
R, C, T = 2.55, .30, 2.0
SIZES = (75, 80, 100, 125)


@dataclass(frozen=True)
class Site:
    axis: int
    sign: int  # depth positive into the part
    face: float
    u: float
    v: float
    depth: float
    mag: str

    def local(self, p):
        a = self.axis
        x, y = p[:a] + p[a+1:]
        return x-self.u, y-self.v, (p[a]-self.face)*self.sign

    def label(self):
        return f'{self.mag} {("YZ","XZ","XY")[self.axis]}=({self.u:g},{self.v:g})'


TOP = [(x,z) for z in (7.,87.) for x in (-90.5,90.5)]
SIDE = [(-32.825,60.75),(37.175,28.25)]
BACK = [(x,y) for x in (-96.6,96.6) for y in (-37.5,-8.,8.,37.5)]
lid = [Site(1,1,61.55,x,z,2.10,'topMoving') for x,z in TOP]
fixed = [Site(1,-1,61.25,x,z,2.10,'topFixed') for x,z in TOP]
drawer = [Site(0,1,106.00,y,z,2.,'trayMag') for y,z in SIDE]
rail = [Site(0,-1,105.25,y,z,2.,'railMag') for y,z in SIDE]
rear = [Site(2,1,-51.,x,y,2.30,'upperMag' if y>0 else 'lowerMag') for x,y in BACK]
upper = fixed + rail[1:] + [s for s in rear if s.v>0]
lower = rail[:1] + [s for s in rear if s.v<0]
screen = [Site(2,-1,-51.,x,y,2.30,'moduleMag') for x,y in BACK]
duct = [Site(2,-1,-51.70,x,y,2.10,'moduleMag') for x,y in BACK]
STLS = {
    'Rear/01-upper': upper, 'Rear/01-lower': lower, 'Drawer/DRW-001J': drawer,
    'Control/A-Trial': lid, 'Rear/02-screen': screen,
    **{f'Rear/03-duct-{n}':duct for n in SIZES},
    'Control/Lid-Print': lid, 'Samples/Lid-61':[fixed[1]], 'Samples/Lid-99':[lid[1]],
    'Samples/01-upper-sample':[rear[-1]], 'Samples/02-screen-sample':[screen[-1]],
    'Samples/03-duct-sample':[duct[-1]]
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stl(path):
    data = path.read_bytes()
    n, = struct.unpack_from('<I',data,80)
    require(len(data)==84+50*n, 'binary STL length mismatch')
    out = []
    for t in struct.iter_unpack('<12x9f2x', memoryview(data)[84:]):
        tri = (t[:3], t[3:6], t[6:])
        if path.stem == 'Lid-Print':
            tri = tuple((x,z+59.2,-y) for x,y,z in tri)
        out.append(tri)
    return out


def glb(path, groups):
    data = path.read_bytes()
    magic,ver,size,n,kind = struct.unpack_from('<4sIII4s',data)
    require((magic,ver,size,kind)==(b'glTF',2,len(data),b'JSON'),'bad GLB header')
    d = json.loads(data[20:20+n])
    length,tag = struct.unpack_from('<I4s',data,20+n)
    require(tag==b'BIN\0' and length+n+28==size,'bad BIN chunk')

    def read(index, position):
        a = d['accessors'][index]
        view = d['bufferViews'][a['bufferView']]
        start = view.get('byteOffset',0)+a.get('byteOffset',0)+28+n
        fmt = struct.Struct('<'+('3f' if position else {5121:'B',5123:'H',5125:'I'}[a['componentType']]))
        if position:
            require(a['componentType']==5126 and a['type']=='VEC3','bad position format')
        stride = view.get('byteStride',fmt.size)
        return [fmt.unpack_from(data,start+k*stride) for k in range(a['count'])]

    meshes = defaultdict(list)
    for i in d['scenes'][d.get('scene',0)]['nodes']:
        node = d['nodes'][i]
        g = node.get('extras',{}).get('g','')
        if g not in groups:
            continue
        require(not {'matrix','translation','rotation','scale','children'}.intersection(node),
                f'{g} expected assembly coordinates and flat scene')
        for prim in d['meshes'][node['mesh']]['primitives']:
            require(prim.get('mode',4)==4,'expected triangles')
            v = [(x*1000,y*1000,z*1000) for x,y,z in read(prim['attributes']['POSITION'],True)]
            idx = [j for j, in read(prim['indices'],False)]
            require(len(idx)%3==0, 'index count')
            meshes[g].extend((v[a],v[b],v[c]) for a,b,c in zip(idx[::3],idx[1::3],idx[2::3]))
    return meshes


def radius(p):
    return math.hypot(p[0],p[1])


def ring(edges, r, z, title):
    degree = Counter(p for edge in edges for p in edge)
    require(degree and all(d==2 for d in degree.values()),f'{title} missing/open boundary')
    radii = [radius(p) for p in degree]
    require(max(abs(p[2]-z) for p in degree)<EPS and max(abs(q-r) for q in radii)<EPS,
            f'{title} expected Ø{2*r:.2f} at {z:.2f}, measured Ø{2*min(radii):.4f}..{2*max(radii):.4f}')
    angles = [math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1]) for a,b in edges]
    require(abs(sum(map(abs,angles))-2*math.pi)<.0001 and max(map(abs,angles))<.20,
            f'{title} incomplete or irregular circumference')
    return max(radii)*2


def area2(tri):
    (x,y,_),(u,v,_),(a,b,_) = tri
    return (u-x)*(b-y)-(v-y)*(a-x)


def profile(points):
    hist = Counter((round(p[2],3), round(2*radius(p),3)) for p in points)
    return ' '.join(f'{z:g}/Ø{d:g}×{n}' for (z,d),n in sorted(hist.most_common(9)))


def socket(tris, s):
    # Extract the entire pocket up to its junction with the planar land.
    loc = {p:s.local(p) for p in set(p for t in tris for p in t)
           if -.01 <= (p[s.axis]-s.face)*s.sign <= 2.5}
    loc = {p:q for p,q in loc.items() if radius(q)<3.33}
    faces = defaultdict(list)
    for t in tris:
        if not any(p in loc for p in t):
            continue
        a,b,c = tri = tuple(s.local(p) for p in t)
        z = [p[2] for p in tri]
        if all(abs(h)<EPS for h in z):
            kind = 'land'
        elif not all(p in loc for p in t):
            kind = 'other'
        elif all(abs(h-s.depth)<EPS for h in z) and all(radius(p)<=R+EPS for p in tri):
            kind = 'floor'
        elif min(z)>=C-EPS and max(z)<=s.depth+EPS and all(abs(radius(p)-R)<EPS for p in tri):
            kind = 'wall'
        elif min(z)>=-EPS and max(z)<=C+EPS and all(abs(radius(p)+p[2]-R-C)<EPS for p in tri):
            kind = 'bevel'
        else:
            kind = 'unexpected'
        faces[kind].append(tri)
    try:
        require(not faces['unexpected'], 'wrong profile or undercut')
        edges = defaultdict(list)
        for kind in ('floor','wall','bevel','land','other'):
            for a,b,c in faces[kind]:
                for p,q in ((a,b),(b,c),(c,a)):
                    edges[tuple(sorted((p,q)))].append((kind,p<q))
        boundaries = defaultdict(list)
        for edge, adj in edges.items():
            kinds = {k for k,_ in adj}
            if not kinds.intersection(('floor','wall','bevel')):
                continue
            require(len(adj)==2 and adj[0][1]!=adj[1][1], 'non-manifold or misoriented edge')
            if len(kinds)>1:
                boundaries[frozenset(kinds)].append(edge)
        def transition(a,b,r,z):
            return ring(boundaries.pop(frozenset((a,b)),[]),r,z,a+'/'+b)
        lip = transition('land','bevel',R+C,0)
        bore = transition('bevel','wall',R,C)
        transition('wall','floor',R,s.depth)
        require(not boundaries,'unexpected boundary')
        # Disk projected area and orientation reject open bottoms and inverted material.
        orient = s.sign * (-1 if s.axis==1 else 1)
        areas = [-orient*area2(t)/2 for t in faces['floor']]
        require(min(areas)>0 and .993<sum(areas)/(math.pi*R*R)<1.001,'bad flat floor')
        for kind in ('wall','bevel'):
            for tri in faces[kind]:
                x,y,z = map(lambda k:sum(p[k] for p in tri)/3,range(3))
                require(abs(math.hypot(x,y)-(R+max(0,C-z)))<.016,'wall or bevel crosses bore')
        return f'Ø{bore:.3f} lip Ø{lip:.3f} C0.30 depth {s.depth:.2f} flat'
    except ValueError as exc:
        raise ValueError(f'{exc}, depth/Ø×vertices: {profile(loc.values())}') from None


def magnets(tris, sites):
    banks = defaultdict(list)
    for t in tris:
        local = [(s,tuple(s.local(p) for p in t)) for s in sites]
        hits = [(s,tri) for s,tri in local if all(radius(p)<2.51 for p in tri)]
        require(len(hits)==1,'magnet off centre or extra geometry')
        s,tri = hits[0]
        banks[s].append(tri)
    for s in sites:
        group = banks[s]
        require(group,f'missing magnet at {s.label()}')
        front = s.depth-T
        for h in (front,s.depth):
            area = sum(abs(area2(t))/2 for t in group if all(abs(p[2]-h)<EPS for p in t))
            require(.993<area/(math.pi*2.5**2)<1.001,f'{s.label()} wrong magnet face at {"XYZ"[s.axis]}={s.face+s.sign*h:.3f}')
        points = {p for t in group for p in t}
        require(all(front-EPS<=p[2]<=s.depth+EPS for p in points)
                and abs(max(map(radius,points))-2.5)<EPS,f'{s.label()} wrong Ø5×2 envelope')


def main():
    default = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path,nargs='?',default=Path.cwd() if Path('Parts/Rear').is_dir() else default)
    parser.add_argument('-v','--verbose',action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stl-only', action='store_true')
    mode.add_argument('--glb-only', action='store_true')
    args = parser.parse_args()
    errors = []
    passed = Counter()
    totals = Counter()

    def check(kind, label, fn, *values, count=1):
        totals[kind]+=count
        try:
            result = fn(*values)
        except (ValueError,KeyError,IndexError,struct.error,OSError) as exc:
            errors.append(f'{label}: {exc}')
            return
        passed[kind]+=count
        if args.verbose and not kind.endswith("files"):
            print('OK', label, result or '')
        return result

    def audit(label, meshes, mapping, kind):
        for key,sites in mapping.items():
            for site in sites:
                check(kind,label+' '+site.label(),socket,meshes.get(key,[]),site)
    if not args.glb_only:
        for name,sites in STLS.items():
            mesh = check('STL files',name,stl,args.root/'Parts'/(name+'.stl'))
            if mesh:
                audit(name,{name:mesh},{name:sites},'STL sockets')
            else:
                errors.append(f'{name}: no triangles')
    if not args.stl_only:
        for size in (0,*SIZES):
            name = (f'Duct-{size}' if size else 'Desktop')+'-A.glb'
            mapping = {'upper':upper,'lower':lower,'lid':lid,'tray':drawer,
                       'hood'+str(size) if size else 'screen':duct if size else screen}
            groups = defaultdict(list)
            for sites in mapping.values():
                for s in sites:
                    groups[s.mag].append(s)
            resin = {'upperCap','lowerCap','moduleCap'}
            meshes = check('GLB files', name,glb,args.root/'GLB'/name,set(mapping)|set(groups)|resin|{'ductSeal'})
            if meshes is None:
                continue
            audit(name,meshes,mapping,'GLB sockets')
            for g,sites in groups.items():
                check('GLB magnets',name+' '+g,magnets,meshes[g],sites,count=len(sites))
            for g in sorted(resin):
                if meshes[g]:
                    errors.append(f'{name}: residual potting mesh {g}')
            if size:
                zs = [p[2] for t in meshes['ductSeal'] for p in t]
                if not zs or abs(min(zs)+51.7)>EPS or abs(max(zs)+51)>EPS:
                    errors.append(f'{name}: wrong EVA datum or thickness')
    for message in errors:
        print('FAIL',message)
    print('FAIL' if errors else 'PASS', ' | '.join(f'{k} {passed[k]}/{n}' for k,n in totals.items()),
          f'| {len(errors)} errors')
    return int(bool(errors))


if __name__=='__main__':
    raise SystemExit(main())
