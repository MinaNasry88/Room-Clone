# Run inside Blender (vesper.blend). Adds the visible postscript to the letter and paints the mask of the
# signs only the Vesper Glass shows. Everything is in the letter's local frame, centimetres:
# x along the handwriting, y up the page, paper 21 x 14.8.
import bpy, math, os
import numpy as np
from mathutils import Vector

D = bpy.data
EXPORT = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\export"
PS_BODY = "P.S.  The rest I have written for the glass alone."
PS_LEFT, PS_BASE = -9.3, -5.75          # left end and baseline of the postscript
HID_C, HID_SIZE = (6.85, -0.25), 7.2    # centre and side of the square the mask covers
SIGN_Y, SIGN_X, SIGN_R = 0.15, (4.7, 6.85, 9.0), 0.95
RES = 1024


def paper_z(x, y):
    """Height of the curled paper (metres) at local x, y (metres); same curve the sheet was built with."""
    return 0.006 * (abs(x) / 0.105) ** 2.2 + 0.0015 * math.sin(y * 40) * (x / 0.105) + 0.0012


def text_mesh(body, size, font):
    cu = D.curves.new('_tmp_txt', 'FONT')
    cu.body = body; cu.font = font; cu.size = size
    ob = D.objects.new('_tmp_txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = D.meshes.new_from_object(ob.evaluated_get(dg))
    D.objects.remove(ob, do_unlink=True); D.curves.remove(cu)
    return me


def add_postscript():
    L = D.objects['Letter']; T = D.objects['Letter_Text']
    font = D.fonts['Gabriola Regular']
    # size of the existing handwriting: its first long line is the widest thing in the block
    inv = L.matrix_world.inverted()
    xs = [(inv @ (T.matrix_world @ v.co)).x for v in T.data.vertices]
    block_w = max(xs) - min(xs)
    ref = text_mesh("Vesper,\nWhat you hold once kept the first\nstar of every evening. Set the hours\nas she rose, and it will remember.\n\u2014 A.", 0.0125, font)
    rw = max(v.co.x for v in ref.vertices) - min(v.co.x for v in ref.vertices)
    D.meshes.remove(ref)
    size = 0.0125 * block_w / rw * 0.9
    old = D.objects.get('Letter_PS')
    if old:
        me = old.data; D.objects.remove(old, do_unlink=True)
        if me.users == 0: D.meshes.remove(me)
    me = text_mesh(PS_BODY, size, font)
    x0 = min(v.co.x for v in me.vertices)
    for v in me.vertices:
        x = v.co.x - x0 + PS_LEFT / 100; y = v.co.y + PS_BASE / 100
        v.co = Vector((x, y, paper_z(x, y) + 0.00012 - L.location.z + 0.001))
    me.name = 'Letter_PS'
    ob = D.objects.new('Letter_PS', me)
    D.collections['Props'].objects.link(ob)
    ob.matrix_world = L.matrix_world.copy()
    me.materials.append(D.materials['M_Ink'])
    for p in me.polygons: p.use_smooth = False
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    return {'size': round(size, 5), 'x': [round(min(xs) * 100, 2), round(max(xs) * 100, 2)], 'y': [round(min(ys) * 100, 2), round(max(ys) * 100, 2)], 'verts': len(me.vertices)}


# ------------------------------------------------------------------ mask painting (pixels, y down)
def _grid():
    y, x = np.mgrid[0:RES, 0:RES].astype(np.float32)
    return x + 0.5, y + 0.5


def _cover(d, soft=0.8):
    return np.clip(0.5 - d / (2 * soft), 0.0, 1.0)


def _seg(X, Y, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(X - (ax + t * dx), Y - (ay + t * dy))


def _poly_d(X, Y, pts, closed=False):
    d = np.full(X.shape, 1e9, np.float32)
    n = len(pts)
    for i in range(n if closed else n - 1):
        d = np.minimum(d, _seg(X, Y, pts[i], pts[(i + 1) % n]))
    return d


def _fill(X, Y, pts):
    """Antialiased polygon fill: even-odd test on a 4x4 sample pattern."""
    acc = np.zeros(X.shape, np.float32)
    offs = [(i + 0.5) / 4 - 0.5 for i in range(4)]
    n = len(pts)
    for ox in offs:
        for oy in offs:
            px, py = X + ox, Y + oy
            inside = np.zeros(X.shape, bool)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if y1 == y2: continue
                c = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
                inside ^= c
            acc += inside
    return acc / 16.0


def _arc(cx, cy, r, a0, a1, n=40):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def glyph(img, X, Y, name, cx, cy, r):
    lw = max(1.2, r * 0.125)
    if name == 'comet':
        # head up and to the right, three tails fanned down and to the left (the original drew its three
        # tails on top of one another, which reads as a single bar)
        hx, hy = cx + r * 0.42, cy - r * 0.42
        img[:] = np.maximum(img, _cover(np.hypot(X - hx, Y - hy) - r * 0.25))
        for i, length in ((-1, 1.12), (0, 1.45), (1, 1.12)):
            a = math.radians(135 + 17 * i)
            ex, ey = hx + math.cos(a) * r * length, hy + math.sin(a) * r * length
            mx, my = (hx + ex) / 2 - i * r * 0.07 * math.sin(a), (hy + ey) / 2 + i * r * 0.07 * math.cos(a)
            pts = []
            for k in range(25):
                t = k / 24
                pts.append(((1 - t) ** 2 * hx + 2 * t * (1 - t) * mx + t * t * ex, (1 - t) ** 2 * hy + 2 * t * (1 - t) * my + t * t * ey))
            img[:] = np.maximum(img, _cover(_poly_d(X, Y, pts) - lw * 0.42))
    elif name == 'moon':
        # a crescent with pointed horns: one disc with a smaller one bitten out of its right side
        outer = _cover(np.hypot(X - cx, Y - cy) - r * 0.82)
        bite = _cover(np.hypot(X - (cx + r * 0.36), Y - cy) - r * 0.70)
        img[:] = np.maximum(img, outer * (1.0 - bite))
    elif name == 'saturn':
        img[:] = np.maximum(img, _cover(np.hypot(X - cx, Y - cy) - r * 0.42))
        ca, sa = math.cos(-0.4), math.sin(-0.4)
        pts = []
        for k in range(72):
            a = k / 72 * math.tau
            ex, ey = r * math.cos(a), r * 0.3 * math.sin(a)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        img[:] = np.maximum(img, _cover(_poly_d(X, Y, pts, closed=True) - lw / 2))


def numeral(img, X, Y, n, cx, base, h):
    """Roman numeral one to three: upright strokes with slab serifs, centred on cx, standing on base."""
    sw, pitch, serif = h * 0.17, h * 0.42, h * 0.2
    x0 = cx - (n - 1) * pitch / 2
    for i in range(n):
        x = x0 + i * pitch
        img[:] = np.maximum(img, _cover(_seg(X, Y, (x, base - h), (x, base)) - sw / 2, 0.7))
    for yy in (base - h, base):
        img[:] = np.maximum(img, _cover(_seg(X, Y, (x0 - serif, yy), (x0 + (n - 1) * pitch + serif, yy)) - h * 0.045, 0.7))


def paint_mask():
    X, Y = _grid()
    img = np.zeros((RES, RES), np.float32)
    s = RES / HID_SIZE
    px = lambda x: (x - (HID_C[0] - HID_SIZE / 2)) * s
    py = lambda y: ((HID_C[1] + HID_SIZE / 2) - y) * s
    R = SIGN_R * s
    for i, name in enumerate(('comet', 'moon', 'saturn')):
        cx, cy = px(SIGN_X[i]), py(SIGN_Y)
        glyph(img, X, Y, name, cx, cy, R * 78 / 108)
        img[:] = np.maximum(img, _cover(np.abs(np.hypot(X - cx, Y - cy) - R) - 3.4))
        numeral(img, X, Y, i + 1, cx, cy + R * 168 / 108, R * 0.27)
    ry = py(SIGN_Y) - R * 150 / 108
    half = (SIGN_X[2] - SIGN_X[1]) * s * 330 / 250
    img[:] = np.maximum(img, _cover(_seg(X, Y, (px(SIGN_X[1]) - half, ry), (px(SIGN_X[1]) + half, ry)) - 2.8))
    # soft halo for the glow: separable gaussian of the sharp mask
    sig = 9.0
    k = np.exp(-0.5 * (np.arange(-27, 28) / sig) ** 2); k /= k.sum()
    halo = np.apply_along_axis(lambda m: np.convolve(m, k, mode='same'), 0, img)
    halo = np.apply_along_axis(lambda m: np.convolve(m, k, mode='same'), 1, halo)
    rgba = np.zeros((RES, RES, 4), np.float32)
    rgba[..., 0] = img; rgba[..., 1] = np.clip(halo * 1.6, 0, 1); rgba[..., 3] = 1.0
    im = D.images.new('_T_Letter_Hidden', RES, RES, alpha=False, is_data=True)
    im.pixels.foreach_set(rgba[::-1].ravel())
    path = os.path.join(EXPORT, 'T_Letter_Hidden.png')
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    D.images.remove(im)
    return {'path': path, 'coverage': round(float(img.mean()), 4), 'px_per_cm': round(s, 1)}
