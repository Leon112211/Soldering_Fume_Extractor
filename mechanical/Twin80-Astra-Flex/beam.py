"""Twin80 Flex, assembly mm. Call beam.apply(items) after lid leveling and
all mount changes, before generating the STL print poses or GLB entries.
"""
from manifold3d import Manifold


def apply(items):
    """Move the rear control window's top rail from 61 to 99 in place."""
    shell, lid = items[61], items[99]
    # The two jambs start at |X|=92.5. Cut into the existing open window
    # below the rail and stay behind the guide shoulders at Z=-47.
    cut = Manifold.cube((185., 4., 5.)).translate((-92.5, 64., -52.1))
    # Retain the 65..67 height band above the rear vents. Leave 0.30 at
    # each jamb and the rear module, and fuse 0.20 into the deck at Z=-47.
    lip = Manifold.cube((184.4, 2., 3.9)).translate((-92.2, 65., -50.7))
    opened, extended = shell - cut, lid + lip
    if (abs(shell.volume() - opened.volume() - 185 * 2 * 3.76) > .01
            or abs(extended.volume() - lid.volume() - 184.4 * 2 * 3.7) > .01
            or len(opened.decompose()) != 1 or len(extended.decompose()) != 1):
        raise ValueError("Unexpected rear window or lid geometry. Use unmodified Flex rear edges in assembly mm.")
    items[61], items[99] = opened, extended
