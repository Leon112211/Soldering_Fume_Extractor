"""Twin80 Flex design 0, assembly mm. Use after cob.revise in build.export.

    import edge_rim
    items[0] = edge_rim.apply(items[0])

Read-only Flex baseline check (Inlet-D.stl and five GLB variants)
The 58 outside edges total 580.038 mm. On an in-memory STL exported from
the post-COB build, circle fits to the arc interior in normal sections at
all 58 segment midpoints gave R0.7989 to R0.8007 mm. Corner sections are
interpolated across the original triangular bevel. One watertight body,
unchanged bounds and genus, 9.59105 mm³ removed, empty added volume.
Removed vertices lie within 0.484 mm of the original outside edge and
Z95.350 to 122.590 mm. Minimum gap to the lamp channel is 6.16 mm.
"""
import numpy as np
from manifold3d import Manifold, Mesh64

R = 0.8
STEPS = 12


def _unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def _rim(m):
    # Both lips lie on this oblique datum. Follow only the outer connected
    # cycle, starting on the upper long edge. Preserve the actual STL facets.
    mesh = m.to_mesh64()
    v, f = mesh.vert_properties[:, :3], mesh.tri_verts
    lip = np.abs(v[:, 2] - 109 - .29 * v[:, 1]) < .001
    a, b, c = f.ravel(), np.roll(f, -1, axis=1).ravel(), np.roll(f, 1, axis=1).ravel()
    pick = lip[a] & lip[b]
    third = dict(zip(zip(a[pick], b[pick]), c[pick]))
    adj = {}
    for i, j in third:
        adj.setdefault(i, []).append(j)
    if not adj or any(len(row) != 2 for row in adj.values()):
        raise ValueError('Missing Twin80 inlet rim')
    loop = [max(adj, key=lambda i: v[i, 1])]
    while True:
        i, j = adj[loop[-1]]
        k = j if len(loop) > 1 and i == loop[-2] else i
        if k == loop[0]:
            break
        loop.append(k)
    if len(loop) != 58:
        raise ValueError('Unexpected outer lip topology')
    loop.sort(key=lambda i: np.arctan2(v[i, 1], v[i, 0]))
    p = v[loop]
    pairs = list(zip(loop, np.roll(loop, -1)))
    t = _unit(np.roll(p, -1, axis=0) - p)
    wall = _unit(np.cross(v[[third[j, i] for i, j in pairs]] - p, t))
    bevel = _unit(np.cross(t, v[[third[i, j] for i, j in pairs]] - p))
    if np.max(abs(wall[:, 2])) > .001 or np.min(bevel[:, 2]) < .5:
        raise ValueError('Unexpected inlet wall or bevel')
    return p, t, wall, bevel


def _tool(m):
    p, t, wall, _ = _rim(m)
    # Slice vertically across the rim. Scale the vertical coordinate to
    # measure in the true normal plane even on the sloping sides.
    stations = []
    for i, origin in enumerate(p):
        stations.append((origin, t[i] + t[i - 1], wall[i] + wall[i - 1]))
        end = p[(i + 1) % len(p)]
        length = np.linalg.norm(end - origin)
        # The long flats and straight sides already have matching normals.
        # Add close stations around the four turning regions, including the
        # short transitions from the sides and the nearly flat return ends.
        if length > 15 or max(abs(origin[1]), abs(end[1])) < 30:
            continue
        if min(abs(origin[1]), abs(end[1])) < 30:
            distances = [.32 if abs(origin[1]) > 30 else length - .32]
        elif length > 10:
            distances = np.r_[.32, .64, length - .64, length - .32]
        else:
            distances = np.linspace(0, length, int(np.ceil(length / .32)) + 1)[1:-1]
        for d in distances:
            stations.append((origin + d * t[i], t[i], wall[i]))
    pos, tangent, out = np.array(stations).transpose(1, 0, 2)
    out = _unit(out)
    scale = np.linalg.norm(_unit(tangent)[:, :2], axis=1)

    def height(i, x):
        q = pos[i] - x * out[i]
        a = m.ray_cast(q + (0, 0, 2), q - (0, 0, 1))[0]
        return (a.position[2] - pos[i, 2]) * scale[i]

    # In the normal plane the circle center is (R, -R*tan(theta/2)).
    # Solve for the stop angle on the actual bevel. Extrapolating just one
    # incident triangle through the corner would cut into the next facet.
    lo = np.full(len(pos), .5)
    hi = np.full(len(pos), 1.2)
    for _ in range(21):
        theta = (lo + hi) / 2
        x = R * (1 - np.cos(theta))
        y = R * (np.sin(theta) - np.tan(theta / 2))
        low = np.array([height(i, u) for i, u in enumerate(x)]) > y
        hi[low] = theta[low]
        lo[~low] = theta[~low]
    s = theta[:, None] * np.linspace(0, 1, STEPS + 1)
    x = R * (1 - np.cos(s))
    y = R * (np.sin(s) - np.tan(theta[:, None] / 2))
    # Extend the wall chord through its tangent point. Lift the bevel
    # endpoint 0.2 microns to avoid coincident triangles at STL precision,
    # then close the cutting profile in air on the outside of the lip.
    x[:, 0] -= x[:, 1]
    y[:, 0] += y[:, 0] - y[:, 1]
    x = np.c_[x, x[:, -1] + .055]
    y = np.c_[y, y[:, -1] + .055 / np.tan(theta) + .019]
    y[:, -2] += .0002
    x = np.c_[x, x[:, -1] + .1, np.full(len(x), -.25)]
    y = np.c_[y, y[:, -1] + .34, np.full(len(x), .35)]
    grid = pos[:, None] - x[:, :, None] * out[:, None]
    grid[:, :, 2] += y / scale[:, None]

    # Wrap both the edge loop and the cutting profile.
    a = np.arange(grid.size // 3, dtype=np.uint64).reshape(grid.shape[:2])
    b = np.roll(a, -1, axis=1)
    c, d = np.roll(b, -1, axis=0), np.roll(a, -1, axis=0)
    faces = np.stack((a, b, c, a, c, d), axis=-1).reshape(-1, 3)
    return Manifold(Mesh64(grid.reshape(-1, 3), faces))


def apply(m: Manifold) -> Manifold:
    """Subtract the outside R0.8 only. Leave the crest and inside bevel intact."""
    result = m - _tool(m)
    if (not 9 < m.volume() - result.volume() < 10
            or result.bounding_box() != m.bounding_box()
            or result.genus() != m.genus() or len(result.decompose()) != 1):
        raise ValueError('Unexpected rim cut')
    return result
