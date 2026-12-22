"""PAD-002 and PAD-003. Dimensions include adhesive. All corners R3.00 mm."""
from build import rr, slab

WIDTH = 9.8
THICKNESS = 2.0
RADIUS = 3.0

def pads(thickness=THICKNESS):
    # In each end-face frame the pin is the origin. Keep the original
    # 25.15 mm bonding plane and -6.8735 mm transverse centre on both ends.
    y = -6.8735
    profile = rr(-11.9, y-WIDTH/2, 11.9, y+WIDTH/2, RADIUS, 9)
    result = {}
    for k in range(4):
        sign = (-1)**k
        pin = (-65 if k < 2 else 65, -57.05, -19.5 if sign > 0 else 79.5)
        limits = sorted((sign*25.15, sign*(25.15+thickness)))
        result[95+k] = slab(profile, *limits).rotate((-15*sign, 0, 0)).translate(pin)
    return result

def large_pads():
    """PAD-003. Local Y is normal to the table in the bearing pose."""
    result = {}
    for k in range(4):
        sign = (-1)**k
        pin = (-65 if k < 2 else 65, -57.05, -19.5 if sign > 0 else 79.5)
        for first, depth, distance, angle in (
            (67, 5.15, 12.95 + .15, 0),  # away from pin
            (91, 43.95, 12.44412, -105*sign),  # centred, then fold
        ):
            z = -sign * distance
            outline = rr(-20.2, z-4.7, 20.2, z+4.7, RADIUS, 9)
            pad = slab(outline, depth, depth+THICKNESS).rotate((90,0,0))
            result[first+k] = pad.rotate((angle,0,0)).translate(pin)
    return result
