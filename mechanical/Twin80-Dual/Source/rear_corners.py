"""Dual 01 -> 03 rear post tips, in assembly millimetres (+Y up, -Z rear)."""
import numpy as np
from manifold3d import Manifold, CrossSection

def transfer(upper, lid):
    # Match the actual float32 planes on the existing mating parts.
    rail = float(np.float32(63.4))
    seat = float(np.float32(63.7))
    rear = float(np.float32(-50.7))
    # Stop inside the original 0.24 gap, before the guide shoulders at -47.
    tool = Manifold.cube((210, 6, 5)).translate((-105, rail, -52.1))
    opened = upper - tool
    # Original flanks follow abs(X)+Y=161.7863. Merge each tip with the
    # existing 2 mm rail through the old end seam. Keep vents clear below it.
    section = CrossSection([np.array([
        [92.5, seat], [161.7863-seat, seat], [94.7863, 67.],
        [92., 67.], [92., 65.], [92.5, 65.]])])
    end = section.extrude(-47.-rear).translate((0, 0, rear))
    cap = lid + end + end.mirror((1,0,0))
    assert abs(upper.volume()-opened.volume()-2*3.76*3.6*(2.2863+1.8)) < .003
    assert abs(cap.volume()-lid.volume()-2*3.7*(3.3*(2.2863+1.65)+.6)) < .003
    assert all(len(m.decompose()) == 1 for m in [opened, cap])
    return opened, cap


def build_pair(items, seed):
    from build import Path, save_stl, stl_check
    from lid_mount import print_pose
    from manifold3d import Mesh
    ref = Path('Parts/Control/A-Trial.stl')
    items[61], items[99] = transfer(items[61], stl_check(seed/ref)[0])
    save_stl(items[99], ref)
    # Remove the sub-micron float32 residual on the original five bed lands.
    mesh = print_pose(items[99]).to_mesh()
    v = mesh.vert_properties[:,:3].copy()
    v[abs(v[:,2]) < 1e-5, 2] = 0.
    save_stl(Manifold(Mesh(v, mesh.tri_verts.copy())), ref.with_name('Lid-Print.stl'))
