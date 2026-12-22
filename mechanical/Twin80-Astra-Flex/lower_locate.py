"""Integral downward pins and internal blind seats. Assembly mm, +Y up."""
from manifold3d import Manifold as M

XS = (-87., 87.)
# Part -> (axis Z, seat mouth Y, blind floor Y, root chamfer start Y, embedded end Y)
ROWS = {0: (67.5, -44.5, -48.5, -43.8, -41.5),
        7: (21.5, -47.4, -49.5, -47.4, -46.4)}
PIN_R, BORE_R, BOSS_R = 3., 3.4, 5.5
END_GAP, TIP_C, MOUTH_C = .35, .4, .3


def _ax(x, z, y0, y1, r, top=None):
    return (M.cylinder(y1-y0, r, r if top is None else top, 64)
            .rotate((-90, 0, 0)).translate((x, y0, z)))


def regions(i):
    """Tight regression masks for both additions and removals in assembly mm."""
    for part, (z, mouth, floor, root, end) in ROWS.items():
        for x in XS:
            if i == part:
                yield _ax(x, z, floor+END_GAP-.01, end+.01, 3.81)
            elif i == 62:
                yield _ax(x, z, -51.51, mouth+.01, BOSS_R+.01)


def apply(items):
    """Update 0, 7 and 62 in place after screw_mount.apply, retaining the outside skin."""
    shell = items[62]
    for part, (z, mouth, floor, root, end) in ROWS.items():
        wall = items[part]
        for x in XS:
            def ax(*args):
                return _ax(x, z, *args)

            tip = floor + END_GAP
            flare = .8 if part == 0 else .4
            pin = (ax(tip, tip+TIP_C, PIN_R-TIP_C, PIN_R)
                   + ax(tip+TIP_C, root, PIN_R)
                   + ax(root, root+flare, PIN_R, PIN_R+flare)
                   + ax(root+flare, end, PIN_R+flare))
            wall += pin

            # Each axis straddles a step in the inner skin. The continuous
            # original floor separates the interior fill from the foot recess.
            blank = (ax(-53., mouth-MOUTH_C, BOSS_R)
                     + ax(mouth-MOUTH_C, mouth, BOSS_R, BOSS_R-MOUTH_C))
            inside, = (p for p in (blank-shell).decompose()
                       if p.bounding_box()[4] > mouth-.001)
            bore = (ax(floor, mouth-MOUTH_C, BORE_R)
                    + ax(mouth-MOUTH_C, mouth+.1, BORE_R, BORE_R+MOUTH_C+.1))
            shell = (shell + inside) - bore
        items[part] = wall.as_original().simplify(1e-5)
    items[62] = shell
