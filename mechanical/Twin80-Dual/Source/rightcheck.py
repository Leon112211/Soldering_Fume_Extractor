"""Right exhaust acceptance in assembly mm. No builds, writes or CAD generator imports.
From twenty run
  PYTHONPATH=. uv run --offline --no-project --with-requirements requirements.txt python -B ../rightcheck.py
Optional arguments are nominal sizes. verify(m,d) prints and returns measurements or
raises ValueError. The example hose and band can be changed below. They are gauges,
not specifications for purchased parts. Sweep distances are conservative lower bounds.
"""
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from manifold3d import Manifold as M, Error
from Source.Rear.meshio80 import read_glb, cad, stl_check

ROOT = Path.cwd().parent
SIZES = (75, 80, 100, 125)
DESK, TRAVEL, LIFT = -64.2, 226., 96.
EPS, VOL = .002, .001  # numerical checks only, mm and mm³
HOSE_WALL, BAND_RADIAL, BAND_WIDTH = 2., 2., 12.


def require(ok, why):
    if not ok:
        raise ValueError(why)


def valid(m, name):
    require(m.status() == Error.NoError and not m.is_empty() and m.volume() > 0,
            f'{name} 不是有效正体积实体')
    return m


def volume(m):
    require(m.status() == Error.NoError, f'布尔失败 {m.status()}')
    return abs(m.volume())


def bounds(m):
    return np.array(m.bounding_box()).reshape(2, 3)


def box(lo, hi):
    return M.cube(tuple(np.subtract(hi, lo))).translate(tuple(lo))


def sweep_box(parts, travel):
    b = np.array([bounds(p) for p in parts])
    return box(b[:, 0].min(0), b[:, 1].max(0) + travel)


def tube(x0, x1, y, z, inner, outer):
    def cylinder(r):
        return M.cylinder(x1-x0, r, r, 256).rotate((0, 90, 0)).translate((x0, y, z))
    return cylinder(outer) - cylinder(inner)


def measure_neck(m, d):
    # Rotation maps XYZ to (-Z,Y,X). Recover centre and radii from the actual mesh.
    r = m.rotate((0, -90, 0))
    tip = m.bounding_box()[3]
    ref = r.slice(tip-.002).simplify(.00005)
    rings = sorted(ref.to_polygons(), key=lambda q: -np.ptp(q[:, 0]))
    require(len(rings) == 2 and len(ref.decompose()) == 1, '+X 端面应为单环')
    centre = (rings[0].min(0)+rings[0].max(0))/2
    for ring, dia in zip(rings, (d-.8, d-5.6)):
        diam = np.ptp(ring, axis=0)
        err = np.abs(np.linalg.norm(ring-centre, axis=1)-dia/2).max()
        # Chords of a faceted circle also lie near the nominal radius.
        mids = (ring + np.roll(ring, 1, axis=0))/2
        sag = dia/2-np.linalg.norm(mids-centre, axis=1).min()
        require(np.allclose(diam, dia, atol=EPS, rtol=0) and err < EPS and sag < .05,
                f'端环尺寸或同心度不符 {diam}，预期 Ø{dia:g}，径向偏差 {err:.5f}')
    od, bore = [float(np.ptp(p, axis=0).mean()) for p in rings]
    # Comparing entire solids catches hidden obstructions between slices.
    last = r.trim_by_plane((0, 0, 1), tip-30)
    gauge = ref.extrude(30).translate((0, 0, tip-30))
    delta = volume(last-gauge)+volume(gauge-last)
    require(delta < .01, f'末端 30 mm 非等截面，双向差 {delta:.5f} mm³')
    # Trace axial wall triangles back to the first bend, even if subdivided.
    mesh = m.to_mesh64()
    pts = mesh.vert_properties[:, :3]
    faces = mesh.tri_verts.astype(int)
    t = pts[faces]
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    walls = faces[np.abs(n[:, 0]) <= 1e-6*np.linalg.norm(n, axis=1)]
    seen = pts[:, 0] > tip-.0001
    while True:
        old = seen.sum()
        seen[walls[seen[walls].any(1)].ravel()] = True
        if seen.sum() == old:
            break
    run = float(tip-pts[seen, 0].min())
    y, z = float(centre[1]), float(-centre[0])
    return dict(tip=(tip, y, z), od=od, bore=bore, wall=(od-bore)/2,
                axial_mesh_run=run, end30_delta_mm3=delta, lip_y=float(rings[0][:, 1].min()))


@lru_cache(None)
def fixture(thickness, d):
    folder = 'twenty' if thickness == 20 else 'test'
    base = ROOT/folder/'GLB'
    file = f'Duct-{d}-A.glb'
    direct = base/'Right'/file
    nodes = read_glb(direct if direct.exists() else base/file)
    groups = {}
    for node in nodes:
        name = node[1]['g']
        if name in ('tray', 'axis', 'trayMag', 'ring', 'element', 'filterFoam',
                    'upper', 'lower', 'lid', 'ductSeal', 'moduleMag', 'railMag',
                    'inlet', 'chamber', 'gasket', 'footheel'):
            groups.setdefault(name, []).append(valid(cad(node), name))
    def one(key):
        part, = groups[key]
        return part
    require(abs(min(bounds(k)[0, 1] for k in groups['footheel'])-DESK)<EPS, '桌面基准不符')
    tray = valid(sum(groups['tray'][1:], groups['tray'][0]), '抽屉')
    core = groups['element'] + groups['filterFoam']
    b = bounds(sweep_box(core, (0, 0, 0)))
    require(abs(np.diff(b[:, 2]).item()-thickness)<EPS, '滤芯厚度不符')
    # Include the complete 90° grip rotation via its enclosing circle.
    ring = one('ring')
    p = np.array([108.5, 15., 0.])
    radius = np.linalg.norm((ring.to_mesh64().vert_properties[:, :3]-p)[:, :2], axis=1).max()
    lo, hi = bounds(ring)
    grip = box((p[0]-radius, p[1]-radius, lo[2]), (p[0]+radius, p[1]+radius, hi[2]))
    slide = sweep_box([tray, grip, one('axis'), *groups['trayMag'], *core], (TRAVEL, 0, 0))
    # Generous lift box allows 1 mm of axial play and 0.3 mm of foam recovery.
    lift = box(b[0]+[TRAVEL-.3, -.3, -1], b[1]+[TRAVEL+.3, LIFT+.3, 1])
    upper, lower = one('upper'), one('lower')
    # Isolate the sliding profile. Exclude designed stop and cover contacts.
    gasket = one('gasket')
    stop, cover = -103., bounds(gasket)[1, 0]
    moving = tray.trim_by_plane((1, 0, 0), stop+.0002).trim_by_plane((-1, 0, 0), -cover+.0002)
    profile = moving.rotate((0, 90, 0)).project().simplify(.00001)
    sweep = profile.extrude(cover+TRAVEL-stop).translate((0, 0, -cover-TRAVEL)).rotate((0, -90, 0))
    rails = dict(upper=upper, lower=lower, inlet=one('inlet'), chamber=one('chamber'))
    gaps = {k: sweep.min_gap(v, 2.) for k, v in rails.items()}
    for k, target in zip(rails, (.35, .30, .25, .25)):
        require(gaps[k] >= target-EPS, f'T{thickness} 抽屉至 {k} 仅 {gaps[k]:.4f}')
    fixed = {k: one(k) for k in ('upper', 'lower', 'lid', 'ductSeal', 'moduleMag')}
    return fixed, gaps, slide, lift, groups['railMag']


def verify(m, d):
    """Verify a single manifold3d right outlet against both assembled drawer sizes."""
    require(d in SIZES, f'不支持 Ø{d}')
    valid(m, '右排罩')
    require(len(m.decompose()) == 1, '罩体分离')
    result = measure_neck(m, d)
    tip, y, z = result['tip']
    lowest = bounds(m)[0, 1]
    # Separate the adapter plate (nominal mating contact) from the duct itself.
    duct = valid(m.trim_by_plane((0, 0, -1), 54.761), '罩身')
    plug_z = min(-340., bounds(m)[0, 2]-10)
    plug = M.cylinder(-47-plug_z, 6, 6, 256).translate((-61, 56.073, plug_z))
    dc = m.min_gap(plug, 10.)
    require(dc > 1 and volume(m ^ plug) < VOL, f'Ø12 DC 净距 {dc:.4f}，须 >1')
    hose_r = d/2 + HOSE_WALL
    band_r = hose_r + BAND_RADIAL
    start = tip-30
    clamp = tube(tip-15-BAND_WIDTH/2, tip-15+BAND_WIDTH/2, y, z, hose_r, band_r)
    # A straight hose extending beyond all swept parts. Clamp screw above the hose.
    screw = box((tip-24, y+hose_r-1, z-6), (tip-6, y+band_r+10, z+6))
    clamp = valid(clamp+screw, '管夹量规')
    hose = valid(tube(start, max(420, tip+10), y, z, d/2, hose_r), '软管量规')
    clear = dict(hood=float(lowest-DESK), body=float(bounds(duct)[0, 1]-DESK),
                 lip=result['lip_y']-DESK, hose=y-hose_r-DESK, clamp=y-band_r-DESK)
    require(min(clear.values())>0, f'桌面净距不足 {clear}')
    for name, part in [('软管', hose), ('管夹', clamp)]:
        require(volume(m ^ part)<VOL and volume(plug ^ part)<VOL, f'{name}干涉罩体或 DC')
    # For X >= start the 30 mm solid comparison rules out any shoulder.
    # If other geometry lies in this half-space, additionally limit OD by
    # its conservative projected YZ distance to the axis.
    limits = {'desk': y-DESK}
    def limit(name, obstacle):
        lo, hi = bounds(obstacle)
        if hi[0] >= start:
            yz = np.array([y, z])
            limits[name] = float(np.linalg.norm(yz-np.clip(yz, lo[1:], hi[1:])))
    limit('DC', plug)
    result.update(lowest_y=float(lowest), desk=clear, dc=dc, hose_od=2*hose_r,
                  clamp_od=2*band_r, clamp_to_neck=clamp.min_gap(m, 10),
                  hose_to_neck=hose.min_gap(m, 10))
    print(f'Ø{d} +X 端心 ({tip:.3f}, {y:.3f}, {z:.3f})，外径 {result["od"]:.4f}，'
          f'内径 {result["bore"]:.4f}，壁 {result["wall"]:.4f}，轴向网格直段 {result["axial_mesh_run"]:.3f}，'
          f'末 30 双向差 {result["end30_delta_mm3"]:.6g} mm³')
    print(f'  最下缘 Y {lowest:.3f}，口底 Y {result["lip_y"]:.3f}，离桌 罩/去座/口/管/夹 '
          + '/'.join(f'{v:.3f}' for v in clear.values()) + f'，Ø12 DC 净距 {dc:.4f}')
    for thickness in (20, 30):
        fixed, gaps, slide, lift, mags = fixture(thickness, d)
        key = f'T{thickness}'
        overlaps = {k: volume(m ^ obj) for k, obj in fixed.items()}
        require(max(overlaps.values())<VOL, f'{key} 安装干涉 mm³ {overlaps}')
        shell = [fixed['upper'], fixed['lower']]
        body_gap = min(duct.min_gap(s, 10.) for s in shell)
        require(body_gap>0, f'{key} 去座罩身碰壳')
        require(all(m.min_gap(s, 1)<EPS for s in shell), f'{key} 未贴合上下壳')
        paths = {'slide': slide, 'lift': lift}
        distances = {k: m.min_gap(obj, 500.) for k, obj in paths.items()}
        require(min(distances.values())>0, f'{key} 罩与换芯扫掠重叠 {distances}')
        for name, obj in [*fixed.items(), *paths.items(), *[(f'mag{i}', q) for i, q in enumerate(mags)]]:
            limit(key+name, obj)
            for gauge in (hose, clamp):
                require(volume(gauge ^ obj)<VOL, f'{key} 管夹或软管干涉 {name}')
        # Projected Z separations are lower bounds valid at every instant.
        zmargin = {name: float(min(bounds(s)[0, 2] for s in paths.values())-bounds(q)[1, 2])
                   for name, q in [('hose', hose), ('clamp', clamp)]}
        shell_x = max(bounds(s)[1, 0] for s in shell)
        end_gap, clamp_gap = float(start-shell_x), float(bounds(clamp)[0, 0]-shell_x)
        result[key] = dict(rails=gaps, overlap_mm3=overlaps, body_shell=body_gap,
                           hood_sweep=distances, accessory_sweep_z=zmargin,
                           end30_shell_x=end_gap, clamp_shell_x=clamp_gap)
        print(f'  {key} 罩至抽出 0–226 / 换芯上提 0–96 外包 ≥ {distances["slide"]:.3f} / '
              f'{distances["lift"]:.3f}，管/夹至扫掠 Z ≥ {zmargin["hose"]:.3f}/{zmargin["clamp"]:.3f}，'
              f'安装交集峰值 {max(overlaps.values()):.6g} mm³，去座罩身至壳 {body_gap:.3f}，'
              f'末 30 与夹至壳 X ≥ {end_gap:.3f}/{clamp_gap:.3f}，滑动段至上轨/下轨/进风/负压腔 ' + '/'.join(f'{v:.4f}' for v in gaps.values()))
    limiting = min(limits, key=limits.get)
    max_od = limits[limiting]*2
    result.update(limit=limiting, max_envelope_od=max_od, max_hose_od_with_band=max_od-2*BAND_RADIAL)
    print(f'  量规 内径 {d} / 管外径 {2*hose_r:g} / 夹外径 {2*band_r:g}，'
          f'夹宽 {BAND_WIDTH:g} 居中，螺头向上。直管含夹外径须 < {max_od:.3f} ({limiting})，'
          f'按夹径向厚 {BAND_RADIAL:g} 管外径须 < {max_od-2*BAND_RADIAL:.3f}，另留公差和下垂量。')
    return result


if __name__ == '__main__':
    failed = []
    for nominal in (list(map(int, sys.argv[1:])) or SIZES):
        try:
            verify(stl_check(ROOT/'twenty'/f'Parts/Rear/Right{nominal}.stl')[0], nominal)
        except Exception as exc:
            failed.append(nominal)
            print(f'FAIL Ø{nominal} {type(exc).__name__} {exc}')
    if not failed:
        print("PASS 指定右排罩与名义装配。软管为直线量规，未计载荷、弹性和制造偏差。")
    sys.exit(int(bool(failed)))
