"""Inspect the final printed meshes and the push-fit assembly path."""
from pathlib import Path
import numpy as np
from build import byid, cad, stl_check, box, cyl, M, I, read_glb
import panel_mount as mount

def flex(delta):
    """Bend the section, including rotation of the nose, then extrude it.

    Point-loaded cantilever to the shoulder. Continue along the tangent
    past the load and shorten axially by the small-slope arc correction.
    """
    section = mount.spring().rotate((0, -90, 0)).slice(0).simplify(.00001)
    pts, = section.to_polygons()
    yz = np.column_stack((pts[:, 1], -pts[:, 0]))
    contour = []
    for start, stop in zip(yz, np.roll(yz, -1, axis=0)):
        contour.extend(np.linspace(start, stop, 1+int(abs(start[1]-stop[1])/.24),
                                   endpoint=False))
    y, z = np.asarray(contour).T
    length = mount.SHOULDER
    t = np.clip(-z/length, 0, 1)
    u = np.maximum(-z-length, 0)
    slope = 1.5*delta/length*t*(2-t)
    shift = delta*t*t*(3-t)/2 + slope*u
    axial = (1.125*delta**2/length*(4*t**3/3-t**4+t**5/5)
             + .5*slope**2*u)
    cosine = (1+slope**2)**-.5
    Y = y-shift+(y-12.13)*(cosine-1)
    Z = z+axial-(y-12.13)*slope*cosine
    return mount._rail(mount.LEFT, mount.RIGHT, np.column_stack((Y, Z)))


def installation(cover, panel):
    # The rear face was skimmed to +0.0004, outside the mouth at all s.
    body = panel - box(-48, 27, -14, 14, -18, .00035)
    assert body.bounding_box()[2] > cover.bounding_box()[5]
    assert abs(flex(0).volume()-mount.spring().volume()) < .001
    assert (mount.twin(flex(0)).translate((0, 0, 2)) ^ cover).volume() > 1
    assert (mount.twin(flex(0)).translate((0, 0, 10)) ^ cover).volume() > 1

    def displacement(s):
        return np.clip((15.85-s)*.42, 0, .63)

    count = 0
    def check(stand, top, bottom):
        nonlocal count
        pair = flex(top) + flex(bottom).mirror((0, 1, 0))
        clash = pair.translate((0, 0, stand)) ^ cover
        assert clash.is_empty(), (stand, top, bottom, clash.volume(), clash.bounding_box())
        count += 1
    for s in np.linspace(18, .18, 397):
        check(s, displacement(s), displacement(s+10))
    for delta in np.linspace(.63, 0, 64):
        check(.18, delta, delta)
    for s in np.linspace(.18, 0, 19):
        check(s, 0, 0)
    print(count, 'positions, axial stroke 18, peak shoulder deflection 0.63')


def dimensions(cover, panel):
    # Intersect the horizontal bed plane with the 10-degree panel frame.
    def floor(z):
        theta = np.deg2rad(10)
        return (59.20-(z+mount.ORIGIN[2])*np.sin(theta))/np.cos(theta)-mount.ORIGIN[1]
    def edges(part, z, x):
        return [r.position[1] for r in part.ray_cast((x, -20, z), (x, 20, z))]
    for x in (-47.4, -14.5, -1.5, 26.4):
        for part, z, values in (
                (cover, -12, [floor(-12), -12.73, 12.73, 14.5]),
                (cover, -15, [floor(-15), -13.65, 13.50, 14.5]),
                (cover, -1, [-14.5, -13.55, 12.73, 14.5]),
                (panel, -6, [-12.53, -11.73, 11.73, 12.53]),
                (panel, -14.4, [-13.31, -11.73, 11.73, 13.31])):
            assert np.allclose(edges(part, z, x), values, atol=.0002)
    assert (cover ^ panel).is_empty()
    assert (cover ^ panel.translate((0, 0, .19))).is_empty()
    hits = (cover ^ panel.translate((0, 0, .25))).decompose()
    assert len(hits) == 2
    for hit in hits:
        assert abs(hit.volume()-74*.58*.05) < .001
    for offset in ((.35, 0, 0), (-.35, 0, 0), (0, -.28, 0), (0, .28, 0)):
        assert (cover ^ panel.translate(offset)).volume() > .02, offset
    print('roof 1.00, retention 2 x .58, withdrawal .25 blocked by',
          [round(h.volume(), 4) for h in hits])


def sweep(part, vector):
    return (part + part.translate(vector)).hull()


def controls(data, cover, panel, upper):
    parts = {i: mount.local(cad(data[i])) for i in range(100, 142)}
    for i in range(101, 142):
        assert (cover ^ parts[i]).is_empty(), i
        contact = abs((panel ^ parts[i]).volume())
        baseline = abs((parts[100] ^ parts[i]).volume())
        assert contact < .002 and contact <= baseline+.00002, (i, contact, baseline)
    switches = (-40.5, -14.5, 11.5)
    up_gaps, axial_gaps, drive_gaps = [], [], []
    for j, x in enumerate(switches):
        # Thin-wall nut driver, open at both ends. Include the pre-loaded
        # washer in the head envelope. Retreat 23.50 before lowering.
        head = cyl(x, 0, 11.45, -6, 0)
        tail = cyl(x, 0, 9.6, -21, -6)
        up = sweep((head + tail).translate((0, 0, -23.50)), (0, -45, 0))
        # Sweep each diameter separately so the back of the smaller tail
        # can pass the radius of the lid. Only the washer touches the face.
        axial = cyl(x, 0, 11.45, -29.50, -.2) + cyl(x, 0, 9.6, -44.50, -6)
        # Ø2 radial pin, r7.8 to r60 at +/-15 degrees, including the
        # complete 10.3 mm thread travel at z=-29.6 to -19.3.
        drive = (box(x-18, x+18, -61, -60, -30.6, -18.3)
                 + box(x-3.1, x+3.1, -7, -6.5, -30.6, -18.3)).hull()
        for part in (cover, panel):
            up_gaps.append(part.min_gap(up, 2))
            axial_gaps.append(part.min_gap(axial, 2))
            drive_gaps.append(part.min_gap(drive, 2))
            assert part.min_gap(cyl(x, 0, 8, -22.5, 28), 1) > .09
        # Check the actual nut against an AF19.1 cavity with clipped
        # corners, and the studs and terminals against a Ø16.5 bore.
        nut = parts[102+11*j].to_mesh().vert_properties[:, :2] - [x, 0]
        assert np.linalg.norm(nut, axis=1).max() < 10.85
        for angle in np.radians([30, 90, 150]):
            assert np.abs(nut @ [np.cos(angle), np.sin(angle)]).max() < 9.55
        for index in (101, 104, 108, 109, 110, 111):
            v = parts[index+11*j].to_mesh().vert_properties[:, :2]
            assert np.linalg.norm(v-[x, 0], axis=1).max() < 8.01
            assert parts[index+11*j].min_gap(drive, 5) > .9
        for index in (102, 103):
            v = parts[index+11*j].to_mesh().vert_properties[:, :2]
            radius = np.linalg.norm(v-[x, 0], axis=1)
            assert radius.min() > 8.09 and radius.max() < 10.76
        for i in range(101, 101+11*j):
            for path in (up, axial, drive):
                assert parts[i].min_gap(path, 3) > .9
    print('socket up / axial / pin', *[round(min(g), 5)
          for g in (up_gaps, axial_gaps, drive_gaps)])
    assert min(up_gaps) > .24 and min(axial_gaps) > .19 and min(drive_gaps) > .89
    # Pot goes up the open underside after the three switches, then forward.
    for i in (138, 139, 140):
        moved = parts[i].translate((0, 0, -19))
        for obstacle in (cover, panel, *[parts[k] for k in range(123, 134)]):
            assert obstacle.min_gap(sweep(moved, (0, -45, 0)), 2) > .4
            # Stop .001 short of the rounded GLB contact plane.
            assert (obstacle ^ sweep(moved, (0, 0, 18.999))).is_empty()
    for x in (*switches, 41.5):
        # 13x13 termination zone and a possible flattened lead corridor
        # to the rear deck. No connector, strain relief or PCB routing implied.
        end = -23 if x == 41.5 else -22.5
        wiring = box(x-6.5, x+6.5, -6.5, 6.5, end-10, end-.01)
        wiring += box(x-4, x+4, -2, 2, -46, end-8)
        wiring += sweep(box(x-4, x+4, -2, 2, -46, -44), (0, -8, -14))
        for part in (cover, panel, upper):
            assert part.min_gap(wiring, 12) > .5, (x, part.min_gap(wiring, 12))
    print('button shanks, pot insertion, terminal and lead envelopes OK')

def closure(data, upper, cover, panel):
    shell, lid, fixed, moving = upper,cover,cad(data[210]),cad(data[211])
    assert abs(fixed.min_gap(moving, 2)-.5) < .0001
    assert (cad(read_glb(I/"Rounded.glb")[1]) ^ panel).volume() > .7
    assert (shell ^ panel).is_empty()
    assert panel.min_gap(shell, 2) > .619
    assert abs((shell ^ lid).volume())<.001
    # Exact vertical sweeps of conservative rectangular envelopes for the
    # added bridge, lower beam and its tooth against the revised shell.
    for bounds in [(-53.8, 30, -17.3, -9, -17.4, -10),
                   (-47.5, 26.5, -12.53, -11.73, -14.2, 0),
                   (-47.5, 26.5, -12.93, -11.6, -.4, 0),
                   (-47.5, 26.5, -13.31, -11.73, -16.9, -14.2)]:
        envelope = sweep(mount.world(box(*bounds)), (0, 32, 0))
        gap = shell.min_gap(envelope, 4)
        assert gap > .6, (bounds, gap)
        print('vertical sweep', bounds, round(gap, 5))
    # All controls move with the lid. The original seating stops touch.
    moving_parts = [lid, panel, moving, *(cad(data[i]) for i in range(101, 142))]
    stationary = [shell, fixed, cad(data[0])]
    for height in np.r_[np.linspace(0, 2, 21), np.linspace(2.5, 32, 60)]:
        for q in moving_parts:
            translated = q.translate((0, height, 0))
            for obstacle in stationary:
                assert abs((translated ^ obstacle).volume()) < .00001, height
    print('81 vertical positions with lid_mount, controls and intake')


def run():
    data=byid('Desktop-A.glb')
    cover,panel=(stl_check(Path('Parts/Control')/f)[0] for f in ['A-Trial.stl','Trim-Snap.stl'])
    installed=cad(data[100])
    data[100]=read_glb(I/'Rounded.glb')[4]
    a,b=map(mount.local,(cover,panel))
    dimensions(a,b)
    installation(a,b)
    controls(data,a,b,mount.local(stl_check(Path("Parts/Rear/01-upper.stl"))[0]))
    closure(data,cad(data[61]),cad(data[99]),installed)
if __name__=='__main__':run()
