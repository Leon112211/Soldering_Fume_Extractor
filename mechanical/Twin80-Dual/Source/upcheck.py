"""Independent Twin80 Up check in assembly millimetres. No model imports or writes.

From twenty:
PYTHONPATH=. uv run --offline --no-project --with-requirements requirements.txt python -B ../upcheck.py
Optional arguments are binary STL paths named Up75.stl etc. verify(m, d) returns
a JSON-ready dict, raising ValueError for a failed geometry check. The nominal
2.4 mm radial wall is checked at the pipe. True minimum loft wall, ventilation
shadow and cross-section changes are reported separately, not treated as flow
or strength specifications.
"""
import json
import re
import sys
from pathlib import Path
from math import cos, sin, radians, sqrt

import numpy as np
import shapely as sh
from manifold3d import Manifold as M, Mesh, CrossSection as CS, Error

SIZES = (75, 80, 100, 125)
DC = (-61., 56.073)
B = -54.76
TOL = .003  # mm, including STL float32 and GLB assembly roundtrip


def check(ok, why):
    if not ok:
        raise ValueError(why)


def load_stl(path):
    raw = Path(path).read_bytes()
    n = int.from_bytes(raw[80:84], "little")
    check(n and len(raw) == 84 + n*50, "Expected binary STL in mm")
    tri = np.ndarray((n, 3, 3), "<f4", raw, 96, (50, 12, 4))
    check(np.isfinite(tri).all(), "Nonfinite STL")
    v, idx = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    f = idx.reshape(-1, 3).astype("uint32")
    edges = np.column_stack([f.ravel(), np.roll(f, 1, axis=1).ravel()])
    _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    check((counts == 2).all(), "Open or multiply shared STL edge")
    return M(Mesh(v, f))


def neck(m, v, f, tip, d):
    # A +90 X rotation maps (X,Y,Z) to (X,-Z,Y).
    along = m.rotate((90, 0, 0))
    od, bore = d-.8, d-5.6
    cap = v[f[np.all(abs(v[f, 1]-tip) < .0002, axis=1)]]
    normals = np.cross(cap[:, 1]-cap[:, 0], cap[:, 2]-cap[:, 0])
    check(len(cap) and (normals[:, 1] > 0).all(), "Missing flat +Y end face")
    face_area = normals[:, 1].sum()/2
    centers, sizes, walls = [], [], []
    for depth in (.01, 7.5, 15., 22.5, 29.99):
        sec = along.slice(tip-depth)
        loops = sorted(map(sh.Polygon, sec.to_polygons()), key=lambda p: -p.area)
        check(len(loops) == 2 and loops[0].contains(loops[1]), f"Not an annulus at depth {depth}")
        check(abs(sec.area()-face_area) < .05, f"End area mismatch at {depth}")
        for loop, diameter in zip(loops, (od, bore)):
            lo, hi = np.reshape(loop.bounds, (2, 2))
            center = (lo+hi)/2
            centers.append(center)
            sizes.append((hi-lo).tolist())
            check(max(abs(hi-lo-diameter)) < TOL, f"Diameter {hi-lo} at {depth}")
            # Inscribed polygon chords are slightly inside the design circle.
            r = np.linalg.norm(np.asarray(loop.exterior.coords)-center, axis=1)
            check(r.max() < diameter/2+TOL and
                  loop.exterior.distance(sh.Point(center)) > diameter/2-.05,
                  f"Noncircular profile at {depth}")
        walls.append(loops[0].exterior.distance(loops[1].exterior))
    check(np.ptp(centers, axis=0).max() < TOL, "Neck not coaxial with Y")
    check(min(walls) > 2.39, "Neck planar wall too thin")
    # Every facet that enters the last 30 mm must be axial or on the tip.
    tri = v[f[np.max(v[f, 1], axis=1) > tip-30+TOL]]
    side = tri[np.min(tri[:, :, 1], axis=1) < tip-.0002]
    n = np.cross(side[:, 1]-side[:, 0], side[:, 2]-side[:, 0])
    check(len(side) and (abs(n[:, 1]) <= .0001*np.linalg.norm(n, axis=1)).all(),
          "Taper, blockage or bend in last 30 mm")
    x, nz = centers[0]
    # Recover the last circular ring before the extrusion and the first
    # circular ring after the loft from the actual mesh, not the generator.
    tube = v[v[:, 2] < B-.01]
    def tangent(axis, p, radius):
        levels, counts = np.unique(tube[:, axis], return_counts=True)
        for h in levels[counts >= 32]:
            if axis == 1 and h >= tip-TOL:
                continue
            q = tube[tube[:, axis] == h][:, (0, 2 if axis == 1 else 1)]
            mid = (q.min(0)+q.max(0))/2
            if np.max(abs(np.ptp(q, axis=0)-2*radius)) > TOL:
                continue
            if abs(mid[0]-p) > TOL:
                continue
            r = np.linalg.norm(q-mid, axis=1)
            if np.max(np.minimum(abs(r-radius), abs(r-radius+2.4))) < TOL:
                return h, mid[1]
        raise ValueError("Cannot identify circular elbow tangent ring")
    y0, z_end = tangent(1, x, od/2)
    z0, y_in = tangent(2, x, od/2)
    check(abs(z_end+nz) < TOL and abs((y0-y_in)-(z0-z_end)) < TOL,
          "Tangent rings inconsistent with quarter bend")
    check(tip-y0 >= 30-TOL and z0-z_end > od/2, "Short pipe or folded bend")
    outer, inner = np.mean(np.array(sizes).reshape(-1, 2, 2), axis=(0, 2))
    return dict(axis="+Y", center=[x, tip, -nz], od=outer, id=inner,
                radial_wall=(outer-inner)/2, straight=tip-y0,
                bend_radius=z0-z_end, inside_wall_radius=z0-z_end-od/2), y0, z0


def clearance(m, b):
    # Distance to the analytic R6 cylinder along the full -Z insertion path.
    # The whole solid is behind Z=-47, hence XY projection suffices.
    check(b[5] < -47., "Unexpected geometry in front of DC reference")
    hood = m.trim_by_plane((0, 0, -1), -B+.001)
    def dc_gap(proj):
        check((proj ^ CS.circle(6., 128).translate(DC)).area() < 1e-7, "DC interference")
        return min(sh.LinearRing(q).distance(sh.Point(DC)) for q in proj.to_polygons())-6.
    full = m.project()
    gap = dc_gap(full)
    hood_gap = dc_gap(hood.project())
    check(gap > 1., f"DC clearance {gap:.4f} mm below previous 1 mm margin")

    # Independent reconstruction of the 4 rows, including the DC exclusion.
    a = np.radians(np.arange(30, 390, 60))
    unit = 2.48*np.column_stack((np.cos(a), np.sin(a)))
    holes = []
    for j in range(4):
        for i in range(-17, 18):
            q = unit + [(i+.5*((j+1)%2))*5.5, 47.65+j*5.5*sqrt(3)/2]
            if abs(q[:, 0]).max() <= 91 and sh.Polygon(q).distance(sh.Point(DC)) >= 8.8:
                holes.append(q)
    cells = CS(holes)
    check(len(holes) == 117, "Reference pattern")
    # Separate genuine blockage at the plate from shadow at larger distances.
    plate = m.trim_by_plane((0, 0, 1), B-.001)
    blocked = (cells ^ plate.project()).area()
    check(blocked < .1, f"Honeycomb through-area lost {blocked:.4f} mm²")
    region = CS.square((184., 21.9)).translate((-92., 44.9))
    check(len((m.slice(B+.56) ^ region).to_polygons()) == 119, "Expected 117 holes and DC")
    # A clear slab over the entire vent band is also open sideways to ambient.
    over = hood.trim_by_plane((0, 1, 0), 45.17)
    free = None if over.is_empty() else B-over.bounding_box()[5]
    check(free is None or free > TOL, "No free space behind vent band")
    shadow = (cells ^ full).area()
    return dict(dc_gap=gap, dc_hood_gap=hood_gap, vent_count=len(holes),
                vent_area=cells.area()-blocked, vent_band_free_depth=free,
                vent_straight_view_pct=100*(1-shadow/cells.area()))


def passage(m, b, y0, z0, d):
    # Cap the two open faces with a box. A through cavity must be separate
    # from the ambient and must reach BOTH caps. Reject leaks and partitions.
    window = CS.square((176.8, 87.3)).translate((-88.4, -46.6))
    plate = m.trim_by_plane((0, 0, 1), B+.001)
    check((window ^ plate.project()).area() < .05, "Inlet ledge or flange obstruction")
    lo = np.array(b[:3])-5
    hi = np.array([b[3]+5, b[4], B-.01])
    box = M.cube(hi-lo).translate(lo)
    parts = (box-m).decompose()
    check(len(parts) == 2, f"Leak, sealed pocket or blocked passage ({len(parts)} air volumes)")
    ext, air = sorted(parts, key=lambda p: p.bounding_box()[0])
    a = air.bounding_box()
    check(abs(a[4]-hi[1]) < TOL and abs(a[5]-hi[2]) < TOL and air.genus() == 0,
          "Inlet and +Y outlet not joined by one simple cavity")
    check((window.offset(-TOL)-air.slice(B-.011)).area() < .05, "Inlet disconnected")
    def rear(p):
        return p.trim_by_plane((0, 0, -1), -z0)
    wall = ext.min_gap(air, 3.)
    bend_wall = rear(ext).min_gap(rear(air), 3.)
    check(bend_wall > 2.39, f"Bend wall {bend_wall:.4f}")
    seat = air.rotate((90, 0, 0)).slice(b[4]-.01).area()
    def measure(sec):
        check(len(sec.to_polygons()) == 1, "Split, absent or perforated passage")
        x, y, X, Y = sec.bounds()
        return sec.area(), X-x, Y-y
    loft = np.array([measure(air.slice(z)) for z in np.linspace(B-.011, z0, 101)])
    bend = []
    # Planes normal to the local tangent. Include the midpoints between
    # angular tessellation stations to catch inward chord sag.
    for deg in np.linspace(0, 90, 97):
        angle = radians(deg)
        offset = y0*sin(angle)-z0*cos(angle)
        bend.append(measure(air.rotate((180-deg, 0, 0)).slice(offset)))
    amin, dx, dy = np.min(bend, axis=0)
    check(min(dx, dy) > d-5.6-.05 and amin >= .999*seat,
          f"Elbow constriction {dx:.4f} x {dy:.4f}, area {amin:.3f}")
    return dict(through=True, outlet_area=seat, min_bend_area=amin,
                min_bend_spans=[dx, dy], min_bend_wall=bend_wall,
                min_shell_wall=wall, min_loft_area=loft[:, 0].min(),
                loft_to_outlet_pct=100*loft[:, 0].min()/seat)


def verify(m, d):
    """Return measured mm, mm² and percentages. Float tolerances are for CAD only."""
    check(d in SIZES, f"Unsupported diameter {d}")
    check(m.status() == Error.NoError and m.volume() > 0 and len(m.decompose()) == 1,
          "Expected one valid solid")
    b = m.bounding_box()
    mesh = m.to_mesh64()
    neck_info, y0, z0 = neck(m, mesh.vert_properties[:, :3], mesh.tri_verts, b[4], d)
    report = dict(d=int(d), **neck_info, **clearance(m, b), **passage(m, b, y0, z0, d))
    report["warnings"] = []
    if report["min_shell_wall"] < 2.39:
        report["warnings"].append("Loft thinner than nominal 2.4 mm pipe wall")
    if report["vent_straight_view_pct"] < 99.99:
        report["warnings"].append("Partial -Z shadow beyond open vent band, airflow untested")
    if report["loft_to_outlet_pct"] < 99.9:
        report["warnings"].append("Loft cross section smaller than outlet")
    return json.loads(json.dumps(report), parse_float=lambda x: round(float(x), 5))


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[1:])) or [Path(f"Parts/Rear/Up{d}.stl") for d in SIZES]
    failed = False
    for path in paths:
        try:
            d = int(re.search(r"(75|80|100|125)$", path.stem).group())
            print(json.dumps(verify(load_stl(path), d), ensure_ascii=False), flush=True)
        except Exception as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failed = True
    sys.exit(int(failed))
