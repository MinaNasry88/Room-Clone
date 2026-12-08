# Run inside Blender (vesper.blend), after lift_and_orrery.py's export() has written the 'orrery' entry of the manifest.
# Paints what only the Vesper Glass shows on the orrery's table (puzzle 9): each orbit as a dashed circle, and where
# each world stood "that winter" a double ring with that world's sign in it and a line to it from the column.
#
#   paint_ghost_layer()   blender/export/T_Orrery_Hidden.png (R the marks, G their soft halo), and the 'glass_layer'
#                         entry under 'orrery' in manifest.json
#
# The picture is the table seen from above by someone standing at the casket's front: right is scene +x, down is
# toward the viewer (scene -y). Pixel of a table point (x, y) in metres: (c + x * s, c - y * s), s = RES / (2 base_r).
# The worlds' ghosts themselves are not painted: the game draws the three arms a second time, as shapes only the
# glass can see, turned to these stations.
import bpy, math, os, json
import numpy as np

D = bpy.data
HERE = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
EXPORT = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\export"
lg = {'__name__': 'letter_glass_layer'}
exec(compile(open(os.path.join(HERE, 'letter_glass_layer.py')).read(), 'letter_glass_layer.py', 'exec'), lg)
_cover, _seg, _poly_d, _fill, glyph = lg['_cover'], lg['_seg'], lg['_poly_d'], lg['_fill'], lg['glyph']
RES = 1024
RING, RING_OUT, SIGN = 38.0, 50.0, 21.0       # pixels: the inner ring, the fine outer one, the sign's size
GROW = 5.0                                    # each orbit outward draws its rings this much larger


def star(img, X, Y, cx, cy, r):
    """A four-pointed star with a small diagonal cross behind it."""
    pts = []
    for k in range(8):
        a = math.tau * k / 8
        rr = r if k % 2 == 0 else r * 0.3
        pts.append((cx + rr * math.sin(a), cy - rr * math.cos(a)))
    img[:] = np.maximum(img, _fill(X, Y, pts))
    d = r * 0.62 / math.sqrt(2)
    for sx in (1, -1):
        img[:] = np.maximum(img, _cover(_seg(X, Y, (cx - d, cy - sx * d), (cx + d, cy + sx * d)) - max(1.0, r * 0.05)))


def paint_ghost_layer():
    mp = os.path.join(EXPORT, 'manifest.json')
    man = json.load(open(mp))
    orr = man['orrery']
    y, x = np.mgrid[0:RES, 0:RES].astype(np.float32)
    X, Y = x + 0.5, y + 0.5
    c = RES / 2
    s = c / orr['base_r']                     # pixels per metre
    img = np.zeros((RES, RES), np.float32)
    rho = np.hypot(X - c, Y - c)
    ang = np.arctan2(X - c, Y - c)
    feet = []
    for i, R in enumerate(orr['orbits']):
        # the orbit, dashed: six pixels on, twelve off
        arc = (ang % math.tau) * R * s
        img = np.maximum(img, _cover(np.abs(rho - R * s) - 1.0) * (np.mod(arc, 18.0) < 6.0))
        a = math.tau * orr['target'][i] / orr['stations']
        fx, fy = c + math.sin(a) * R * s, c + math.cos(a) * R * s
        feet.append([round(fx, 1), round(fy, 1)])
        r1, r2 = RING + GROW * i, RING_OUT + GROW * i
        d = np.hypot(X - fx, Y - fy)
        img = np.maximum(img, _cover(np.abs(d - r1) - 2.0))
        img = np.maximum(img, _cover(np.abs(d - r2) - 1.0))
        # a line from the column's foot to the ring
        r0 = 0.0145 * s
        img = np.maximum(img, _cover(_seg(X, Y, (c + math.sin(a) * r0, c + math.cos(a) * r0), (c + math.sin(a) * (R * s - r2), c + math.cos(a) * (R * s - r2))) - 0.8))
        name = orr['ghosts'][i]
        if name == 'star':
            star(img, X, Y, fx, fy, SIGN + 2 * i)
        else:
            glyph(img, X, Y, name, fx, fy, SIGN + 2 * i)
    sig = 9.0
    k = np.exp(-0.5 * (np.arange(-27, 28) / sig) ** 2); k /= k.sum()
    halo = np.apply_along_axis(lambda m: np.convolve(m, k, mode='same'), 0, img)
    halo = np.apply_along_axis(lambda m: np.convolve(m, k, mode='same'), 1, halo)
    rgba = np.zeros((RES, RES, 4), np.float32)
    rgba[..., 0] = img; rgba[..., 1] = np.clip(halo * 1.6, 0, 1); rgba[..., 3] = 1.0
    im = D.images.new('_T_Orrery_Hidden', RES, RES, alpha=False, is_data=True)
    im.pixels.foreach_set(rgba[::-1].ravel())
    path = os.path.join(EXPORT, 'T_Orrery_Hidden.png')
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    D.images.remove(im)
    orr['glass_layer'] = {
        'texture': 'T_Orrery_Hidden.png', 'side': 2 * orr['base_r'],
        'frame': 'the table from above, seen from the front: pixel (c + x s, c - y s) for a table point (x, y) in metres, s = pixels / side',
        'made_by': 'blender/tools/orrery_ghosts.py',
    }
    json.dump(man, open(mp, 'w'), indent=1)
    return {'path': path, 'coverage': round(float(img.mean()), 4), 'px_per_cm': round(s / 100, 2), 'feet_px': feet}
