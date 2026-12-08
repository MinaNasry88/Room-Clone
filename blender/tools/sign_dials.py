# Run inside Blender (vesper.blend). Builds the casket's left face for the three sign dials: the ebony frame,
# the engraved plate with its pointers, one sign dial (placed three times), the left drawer with the crank and
# the large wheel in it, and the two engraving masks. Lengths are metres.
#
# Face-local frame used below: x to the viewer's right, y up, z out of the face (as in src/puzzles.js).
import bpy, bmesh, math, os, json
import numpy as np
from mathutils import Vector, Matrix

D = bpy.data
EXPORT = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\export"
W = 0.19
FACE = Matrix(((0, 0, -1, -W), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # face-local -> scene
ROT = FACE.to_3x3().to_4x4()
YC = 0.230                       # height of the dial centres
DIAL_X = (-0.095, 0.0, 0.095)    # dial I is on the viewer's left
DIAL_R = 0.0345
PLATE_W, PLATE_H, PLATE_YC, PLATE_T = 0.30, 0.106, 0.234, 0.0026
GLYPHS = ('sun', 'moon', 'star', 'comet', 'saturn', 'spiral', 'hourglass', 'wave')
START = (6, 2, 7)                # glyph under each pointer at the start
CODE = (3, 1, 4)                 # comet, moon, ringed world: what the letter shows under the glass
UV_METAL, UV_WOOD = 5.0, 1 / 0.45
VELVET_TOP = 0.0897
PLATE_TEX = (2048, 1024, 724)    # width, height, rows the plate uses (from the top)
DIAL_TEX = 1024


# ------------------------------------------------------------------------------------------- mesh helpers
def coll(name):
    c = D.collections.get(name)
    if not c:
        c = D.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def box_uv(me, scale, name='Float2'):
    uvl = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
            uvl.data[li].uv = (uv[0] * scale, uv[1] * scale)


def planar_uv(me, fn, name='Float2'):
    uvl = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    for l in me.loops:
        uvl.data[l.index].uv = fn(me.vertices[l.vertex_index].co)


def shade(me, angle=40.0):
    bm = bmesh.new(); bm.from_mesh(me)
    lim = math.radians(angle)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim)
    bm.to_mesh(me); bm.free()


def join(meshes):
    bm = bmesh.new()
    for me in meshes:
        bm.from_mesh(me)
        D.meshes.remove(me)
    out = D.meshes.new('_join'); bm.to_mesh(out); bm.free()
    return out


def moved(me, matrix):
    me.transform(matrix)
    return me


def put(name, me, collection, mats, matrix=None, uv=UV_METAL, smooth=40.0):
    """Replace the object called name with a new one holding me. uv: box scale, None keeps what is there."""
    old = D.objects.get(name)
    if old:
        om = old.data
        D.objects.remove(old, do_unlink=True)
        if om.users == 0:
            D.meshes.remove(om)
    stale = D.meshes.get(name)
    if stale and stale.users == 0:
        D.meshes.remove(stale)
    me.name = name
    if matrix is not None:
        me.transform(matrix)
    for l in [l for l in me.uv_layers if l.name != 'Float2']:
        me.uv_layers.remove(l)
    if smooth:
        shade(me, smooth)
    if uv:
        box_uv(me, uv)
    me.materials.clear()
    for m in mats:
        me.materials.append(D.materials[m])
    ob = D.objects.new(name, me)
    coll(collection).objects.link(ob)
    return ob


def lathe(prof, seg):
    """The outline [(r, h), ...] turned about +Z. Outlines that start and end off the axis are closed into a ring."""
    bm = bmesh.new()
    rings = []
    for r, h in prof:
        if r < 1e-9:
            rings.append([bm.verts.new((0, 0, h))])
        else:
            rings.append([bm.verts.new((r * math.cos(math.tau * i / seg), r * math.sin(math.tau * i / seg), h)) for i in range(seg)])
    pairs = list(zip(rings[:-1], rings[1:]))
    if prof[0][0] > 1e-9 and prof[-1][0] > 1e-9:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], b[0], a[j]))
            else:
                bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('_lathe'); bm.to_mesh(me); bm.free()
    return me


def plate(loops, depth, bevel=0.0006, res=2):
    """Flat part from closed 2D outlines (holes are found by Blender): base at z = 0, face at z = depth."""
    cu = D.curves.new('_plate', 'CURVE')
    cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    for pts in loops:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = max(depth / 2 - bevel, 1e-5)
    cu.bevel_depth = bevel; cu.bevel_resolution = res; cu.offset = -bevel
    ob = D.objects.new('_plate', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = D.meshes.new_from_object(ob.evaluated_get(dg))
    D.objects.remove(ob, do_unlink=True); D.curves.remove(cu)
    me.transform(Matrix.Translation((0, 0, depth / 2)))
    return me


def box(sx, sy, sz, at=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    me = D.meshes.new('_box'); bm.to_mesh(me); bm.free()
    return me


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def rect(w, h, cx=0.0, cy=0.0, r=0.0, n=6):
    if r <= 0:
        return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    pts = []
    for (sx, sy, a) in ((1, -1, -0.5), (1, 1, 0.0), (-1, 1, 0.5), (-1, -1, 1.0)):
        pts += arc(cx + sx * (w / 2 - r), cy + sy * (h / 2 - r), r, a * math.pi, (a + 0.5) * math.pi, n)
    return pts


# --------------------------------------------------------------------------------------- the casket body
def archive(name, suffix='_pre_dials'):
    src = D.objects[name]
    if D.objects.get(name + suffix):
        return False
    c = src.copy(); c.data = src.data.copy()
    c.name = name + suffix; c.data.name = name + suffix
    for cc in list(c.users_collection):
        cc.objects.unlink(c)
    D.collections['Archive'].objects.link(c)
    return True


def prepare_body():
    """Open the left wall for the drawer and clear the raised panel the dial plate replaces. The meshes as they
    were are kept in the Archive collection."""
    out = {}
    # the raised field panel on the left face
    if archive('FieldPanels'):
        me = D.objects['FieldPanels'].data
        bm = bmesh.new(); bm.from_mesh(me)
        gone = [v for v in bm.verts if v.co.x < -0.185]
        out['panel_verts_removed'] = len(gone)
        bmesh.ops.delete(bm, geom=gone, context='VERTS')
        bm.to_mesh(me); bm.free()
    # the drawer opening through the left wall, the same size as the one in the front
    if archive('Walls'):
        walls = D.objects['Walls']
        cut = D.objects.new('_cut', box(0.03, 0.212, 0.038, (-0.186, 0, 0.102)))
        bpy.context.scene.collection.objects.link(cut)
        mod = walls.modifiers.new('_cut', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'; mod.object = cut; mod.solver = 'EXACT'
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        new = D.meshes.new_from_object(walls.evaluated_get(dg))
        walls.modifiers.remove(mod)
        cm = cut.data; D.objects.remove(cut, do_unlink=True); D.meshes.remove(cm)
        old = walls.data; old.name = '_walls_old'
        new.name = 'Walls'
        for i in reversed(range(len(new.materials))):      # the cutter leaves an empty slot behind
            if new.materials[i] is None:
                new.materials.pop(index=i)
        walls.data = new
        if old.users == 0:
            D.meshes.remove(old)
        shade(new, 40.0); box_uv(new, UV_WOOD)
        out['walls_polys'] = len(new.polygons)
    # the dark cavity behind that opening: the front one, turned to face left
    src = D.objects['DrawerCavity'].data.copy()
    src.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    put('DrawerCavity_L', src, 'Casket', ['M_Ink'], uv=UV_WOOD, smooth=None)
    return out


# ------------------------------------------------------------------------------------------ fixed parts
def build_fixed():
    out = {}
    # ebony frame
    fy = YC + 0.002
    me = plate([rect(0.33, 0.186, 0, fy), rect(0.308, 0.164, 0, fy)], 0.005, 0.0012)
    put('Signs_Frame', me, 'Signs', ['M_Ebony'], FACE, UV_WOOD)
    # the brass plate; its UVs address the engraving mask
    me = plate([rect(PLATE_W, PLATE_H, 0, PLATE_YC, 0.008)], PLATE_T, 0.0006)
    tw, th, rows = PLATE_TEX
    s = tw / PLATE_W
    top = PLATE_YC + PLATE_H / 2
    planar_uv(me, lambda co: ((co.x + PLATE_W / 2) / PLATE_W, 1.0 - (top - co.y) * s / th))
    put('Signs_Plate', me, 'Signs', ['M_SignPlate'], FACE, uv=None)
    # four screws
    r = 0.002
    heads, slots = [], []
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        at = Matrix.Translation((sx * 0.141, PLATE_YC + sy * 0.044, PLATE_T))
        heads.append(moved(lathe([(0, r * 0.5), (r * 0.55, r * 0.46), (r * 0.9, r * 0.3), (r, 0), (0, 0)], 16), at))
        slots.append(moved(box(r * 1.7, r * 0.24, r * 0.3, (0, 0, r * 0.4)), at @ Matrix.Rotation(0.5 + i * 0.9, 4, 'Z')))
    put('Signs_Screws', join(heads), 'Signs', ['M_Steel'], FACE)
    put('Signs_ScrewSlots', join(slots), 'Signs', ['M_Ink'], FACE, smooth=None)
    # a pointer above each dial, tip down
    tris = [moved(plate([[(-0.0045, 0.008), (0.0045, 0.008), (0, 0)]], 0.0022, 0.0004), Matrix.Translation((dx, YC + 0.0375, PLATE_T))) for dx in DIAL_X]
    put('Signs_Pointers', join(tris), 'Signs', ['M_Brass'], FACE)
    for n in ('Signs_Frame', 'Signs_Plate', 'Signs_Pointers'):
        bb = [D.objects[n].matrix_world @ Vector(c) for c in D.objects[n].bound_box]
        out[n] = [[round(min(p[i] for p in bb), 4) for i in range(3)], [round(max(p[i] for p in bb), 4) for i in range(3)]]
    return out


# ------------------------------------------------------------------------------------------- the dials
def build_dials():
    """One dial, three times. Objects sit at the dial centres on the plate; the meshes are face-local."""
    R = DIAL_R
    for ob in [o for o in D.objects if o.name.startswith('SignDial_')]:
        D.objects.remove(ob, do_unlink=True)
    for me in [m for m in D.meshes if m.name.startswith('SignDial_') and m.users == 0]:
        D.meshes.remove(me)
    disc = lathe([(0, 0.006), (0.024, 0.006), (0.0315, 0.0052), (R, 0.0035), (R, 0), (0, 0)], 96)
    planar_uv(disc, lambda co: (0.5 + co.x / (2 * R), 0.5 + co.y / (2 * R)))
    # a fluted grip ring round the edge
    seg = 144
    rim = lathe([(0.0343, 0.0), (0.0359, 0.0005), (0.0359, 0.0031), (0.0343, 0.0036)], seg)
    for v in rim.vertices:
        rr = math.hypot(v.co.x, v.co.y)
        if rr > 0.035 and round(math.atan2(v.co.y, v.co.x) / (math.tau / seg)) % 2:
            k = 0.03535 / rr
            v.co.x *= k; v.co.y *= k
    knob = lathe([(0, 0.006), (0.0075, 0.006), (0.0075, 0.0068), (0.0062, 0.008), (0.0062, 0.0115), (0.0045, 0.013), (0, 0.013)], 32)
    parts = {'Disc': (disc, ['M_SignDial'], None, 40.0), 'Rim': (rim, ['M_Brass'], UV_METAL, 25.0), 'Knob': (knob, ['M_Brass'], UV_METAL, 40.0)}
    out = {}
    for pname, (me, mats, uv, sm) in parts.items():
        first = None
        for i, tag in enumerate(('II', 'I', 'III')):
            idx = (1, 0, 2)[i]
            name = 'SignDial_%s_%s' % (tag, pname)
            if first is None:
                first = put(name, me, 'Signs', mats, uv=uv, smooth=sm)
                first.data.name = 'SignDial_' + pname
                ob = first
            else:
                old = D.objects.get(name)
                if old:
                    D.objects.remove(old, do_unlink=True)
                ob = D.objects.new(name, first.data)
                coll('Signs').objects.link(ob)
            # shown at the starting position: a turn of k steps clockwise brings glyph k under the pointer
            ob.matrix_world = FACE @ Matrix.Translation((DIAL_X[idx], YC, PLATE_T)) @ Matrix.Rotation(-START[idx] * math.pi / 4, 4, 'Z')
        out[pname] = len(first.data.polygons)
    return out


# -------------------------------------------------------------------------------------- the left drawer
def build_drawer():
    out = {}
    turn = Matrix.Rotation(-math.pi / 2, 4, 'Z')          # front face -> left face
    for old, new in (('DrawerFronts', 'DrawerL_Front'), ('DrawerKnobs', 'DrawerL_Knobs')):
        ob = D.objects.get(old)
        if ob:
            ob.name = new; ob.data.name = new
            for c in list(ob.users_collection):
                c.objects.unlink(ob)
            coll('DrawerL').objects.link(ob)
    for src, name, mat in (('Drawer_Tray', 'DrawerL_Tray', 'M_PaleWood'), ('Drawer_Velvet', 'DrawerL_Velvet', 'M_Velvet')):
        me = D.objects[src].data.copy()
        me.transform(turn)
        put(name, me, 'DrawerL', [mat], uv=UV_WOOD, smooth=None)

    # the large wheel: 24 teeth, module 3.5 mm, six spokes
    N, m, bore = 24, 0.0035, 0.0021
    rp = m * N / 2; ra = rp + m; rr = rp - 1.2 * m; p = math.tau / N
    prof = [(rr, -0.31), (rp - 0.5 * m, -0.285), (rp, -0.25), (rp + 0.55 * m, -0.18), (ra, -0.115),
            (ra, 0.115), (rp + 0.55 * m, 0.18), (rp, 0.25), (rp - 0.5 * m, 0.285), (rr, 0.31)]
    outline = [(math.cos(i * p + f * p) * r, math.sin(i * p + f * p) * r) for i in range(N) for r, f in prof]
    loops = [outline, arc(0, 0, bore, 0, math.tau, 24)[:-1]]
    ri = rr - 1.6 * m; rh = max(bore * 2.6, rp * 0.3); w = max(0.0028, rp * 0.16)
    mi = math.asin(w / 2 / ri); mh = math.asin(w / 2 / rh)
    for k in range(6):
        a0, a1 = k * math.tau / 6, (k + 1) * math.tau / 6
        loops.append(arc(0, 0, ri, a0 + mi, a1 - mi, 14) + arc(0, 0, rh, a1 - mh, a0 + mh, 8))
    web = moved(plate(loops, 0.005, 0.00035), Matrix.Translation((0, 0, -0.0025)))
    collar = lathe([(0.0021, -0.0036), (0.0058, -0.0036), (0.0064, -0.003), (0.0064, 0.003), (0.0058, 0.0036), (0.0021, 0.0036)], 28)
    gear_at = Matrix.Translation((-W + 0.062, -0.04, VELVET_TOP + 0.0036)) @ Matrix.Rotation(0.3, 4, 'Z')
    put('Gear24_Web', web, 'DrawerL', ['M_BrassAged'], gear_at)
    put('Gear24_Collar', collar, 'DrawerL', ['M_Brass'], gear_at)
    out['gear_outer_r'] = round(ra, 4)

    # the crank: boss with a square socket, tapered arm, turned ebony handle (shortened to clear the drawer opening)
    boss = lathe([(0.004, 0), (0.0085, 0), (0.0092, 0.001), (0.0092, 0.007), (0.008, 0.0085), (0.004, 0.0085)], 28)
    arm_pts = [(-0.0055, 0.0), (-0.0038, 0.046)] + arc(0, 0.046, 0.0052, math.pi, 0.0, 14) + [(0.0055, 0.0)] + arc(0, 0, 0.0075, 0.0, -math.pi, 16)
    arm = moved(plate([arm_pts], 0.003, 0.0006), Matrix.Translation((0, 0, 0.0055)))
    kz = (0.029 - 0.0085) / (0.036 - 0.0085)
    hp = [(0, 0.0085), (0.0025, 0.0085), (0.0034, 0.011), (0.0052, 0.014), (0.006, 0.022), (0.0052, 0.032), (0.0036, 0.0355), (0, 0.036)]
    handle = moved(lathe([(r, 0.0085 + (h - 0.0085) * kz) for r, h in hp], 24), Matrix.Translation((0, 0.046, 0)))
    ferrule = moved(lathe([(0.0024, 0.0085), (0.0042, 0.0085), (0.0042, 0.0105), (0.0024, 0.0105)], 20), Matrix.Translation((0, 0.046, 0)))
    socket = box(0.0062, 0.0062, 0.0084, (0, 0, 0.0043))
    crank_at = Matrix.Translation((-W + 0.080, 0.045, VELVET_TOP)) @ Matrix.Rotation(math.atan2(0.6, 0.8), 4, 'Z')
    put('Crank_Brass', join([boss, arm, ferrule]), 'DrawerL', ['M_Brass'], crank_at)
    put('Crank_Socket', socket, 'DrawerL', ['M_Ink'], crank_at, smooth=None)
    put('Crank_Handle', handle, 'DrawerL', ['M_Ebony'], crank_at, UV_WOOD)
    for n in ('DrawerL_Front', 'DrawerL_Tray', 'Gear24_Web', 'Crank_Brass', 'Crank_Handle'):
        bb = [D.objects[n].matrix_world @ Vector(c) for c in D.objects[n].bound_box]
        out[n] = [[round(min(q[i] for q in bb), 4) for i in range(3)], [round(max(q[i] for q in bb), 4) for i in range(3)]]
    return out


# ----------------------------------------------------------------------------- engraving masks (pixels, y down)
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = np.zeros((h, w), np.float32)

    def window(self, cx, cy, half):
        x0, x1 = max(0, int(cx - half)), min(self.w, int(cx + half) + 1)
        y0, y1 = max(0, int(cy - half)), min(self.h, int(cy + half) + 1)
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return (slice(y0, y1), slice(x0, x1)), X + 0.5, Y + 0.5

    def add(self, sl, cov):
        self.img[sl] = np.maximum(self.img[sl], cov)

    def line(self, a, b, lw):
        half = lw + 3
        sl, X, Y = self.window((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, max(abs(a[0] - b[0]), abs(a[1] - b[1])) / 2 + half)
        self.add(sl, cover(seg_d(X, Y, a, b) - lw / 2))

    def ring(self, cx, cy, r, lw):
        sl, X, Y = self.window(cx, cy, r + lw + 3)
        self.add(sl, cover(np.abs(np.hypot(X - cx, Y - cy) - r) - lw / 2))

    def save(self, name, depth=3.0):
        """Blue: the cut (1 = cut and enamelled). Red and green: the slope of the cut's walls as a tangent-space
        normal with y pointing down the image, which is how Unreal reads a normal map."""
        g = np.exp(-0.5 * (np.arange(-4, 5) / 1.3) ** 2); g /= g.sum()
        soft = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 1, self.img)
        soft = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 0, soft)
        gy, gx = np.gradient(soft)                    # walls lean toward the middle of the cut
        nx, ny = gx * depth, gy * depth
        n = np.sqrt(nx * nx + ny * ny + 1.0)
        rgba = np.zeros((self.h, self.w, 4), np.float32)
        rgba[..., 0] = nx / n * 0.5 + 0.5
        rgba[..., 1] = ny / n * 0.5 + 0.5
        rgba[..., 2] = self.img
        rgba[..., 3] = 1.0
        im = D.images.new('_' + name, self.w, self.h, alpha=False, is_data=True)
        im.pixels.foreach_set(rgba[::-1].ravel())
        path = os.path.join(EXPORT, name + '.png')
        im.filepath_raw = path; im.file_format = 'PNG'; im.save()
        D.images.remove(im)
        return path


def cover(d, soft=0.8):
    return np.clip(0.5 - d / (2 * soft), 0.0, 1.0)


def seg_d(X, Y, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(X - (ax + t * dx), Y - (ay + t * dy))


def poly_d(X, Y, pts, closed=False):
    d = np.full(X.shape, 1e9, np.float32)
    n = len(pts)
    for i in range(n if closed else n - 1):
        d = np.minimum(d, seg_d(X, Y, pts[i], pts[(i + 1) % n]))
    return d


def fill(X, Y, pts):
    acc = np.zeros(X.shape, np.float32)
    offs = [(i + 0.5) / 4 - 0.5 for i in range(4)]
    n = len(pts)
    for ox in offs:
        for oy in offs:
            px, py = X + ox, Y + oy
            inside = np.zeros(X.shape, bool)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                inside ^= ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
            acc += inside
    return acc / 16.0


def glyph(c, name, cx, cy, r, rot=0.0):
    """One sign centred on (cx, cy), radius r, turned rot radians anticlockwise as the viewer sees it. The comet,
    moon and ringed world are drawn exactly as on the letter's hidden layer (letter_glass_layer.py)."""
    sl, X, Y = c.window(cx, cy, r * 1.75)
    ca, sa = math.cos(rot), math.sin(rot)
    x = (X - cx) * ca - (Y - cy) * sa
    y = (X - cx) * sa + (Y - cy) * ca
    lw = max(1.2, r * 0.125)
    out = np.zeros(x.shape, np.float32)
    def stroke(pts, closed=False, k=1.0):
        return cover(poly_d(x, y, pts, closed) - lw * k / 2)
    if name == 'sun':
        out = np.maximum(out, cover(np.abs(np.hypot(x, y) - r * 0.4) - lw / 2))
        out = np.maximum(out, cover(np.hypot(x, y) - r * 0.13))
        for i in range(8):
            a = i * math.tau / 8
            r2 = r * (0.82 if i % 2 else 1.0)
            out = np.maximum(out, stroke([(math.cos(a) * r * 0.58, math.sin(a) * r * 0.58), (math.cos(a) * r2, math.sin(a) * r2)]))
    elif name == 'moon':
        out = cover(np.hypot(x, y) - r * 0.82) * (1.0 - cover(np.hypot(x - r * 0.36, y) - r * 0.70))
    elif name == 'star':
        pts = []
        for i in range(8):
            a = i * math.tau / 8 - math.pi / 2
            rr = r * 0.24 if i % 2 else r
            pts.append((math.cos(a) * rr, math.sin(a) * rr))
        out = fill(x, y, pts)
    elif name == 'comet':
        hx, hy = r * 0.42, -r * 0.42
        out = cover(np.hypot(x - hx, y - hy) - r * 0.25)
        for i, length in ((-1, 1.12), (0, 1.45), (1, 1.12)):
            a = math.radians(135 + 17 * i)
            ex, ey = hx + math.cos(a) * r * length, hy + math.sin(a) * r * length
            mx, my = (hx + ex) / 2 - i * r * 0.07 * math.sin(a), (hy + ey) / 2 + i * r * 0.07 * math.cos(a)
            pts = [((1 - t) ** 2 * hx + 2 * t * (1 - t) * mx + t * t * ex, (1 - t) ** 2 * hy + 2 * t * (1 - t) * my + t * t * ey) for t in (k / 24 for k in range(25))]
            out = np.maximum(out, stroke(pts, k=0.84))
    elif name == 'saturn':
        out = cover(np.hypot(x, y) - r * 0.42)
        ce, se = math.cos(-0.4), math.sin(-0.4)
        pts = [(r * math.cos(a) * ce - r * 0.3 * math.sin(a) * se, r * math.cos(a) * se + r * 0.3 * math.sin(a) * ce) for a in (k / 72 * math.tau for k in range(72))]
        out = np.maximum(out, stroke(pts, closed=True))
    elif name == 'spiral':
        pts = [(math.cos(t * math.tau * 2.3) * t * r * 0.95, math.sin(t * math.tau * 2.3) * t * r * 0.95) for t in (i / 90 for i in range(91))]
        out = stroke(pts)
    elif name == 'hourglass':
        out = stroke([(-r * 0.6, -r * 0.85), (r * 0.6, -r * 0.85), (-r * 0.6, r * 0.85), (r * 0.6, r * 0.85)], closed=True)
        out = np.maximum(out, fill(x, y, [(-r * 0.32, r * 0.42), (r * 0.32, r * 0.42), (0, r * 0.02)]))
    elif name == 'wave':
        for k in (-1, 0, 1):
            pts = [(-r + i / 24 * 2 * r, k * r * 0.5 + math.sin(i / 24 * math.tau * 1.5) * r * 0.2) for i in range(25)]
            out = np.maximum(out, stroke(pts))
    c.add(sl, out)


def numeral(c, n, cx, base, h):
    """Roman numeral one to three: upright strokes with slab serifs, centred on cx, standing on base."""
    sw, pitch, serif = h * 0.17, h * 0.42, h * 0.2
    x0 = cx - (n - 1) * pitch / 2
    for i in range(n):
        c.line((x0 + i * pitch, base - h), (x0 + i * pitch, base), sw)
    for yy in (base - h, base):
        c.line((x0 - serif, yy), (x0 + (n - 1) * pitch + serif, yy), h * 0.09)


def paint_masks():
    """The two engraving textures: where the metal is cut and filled with dark enamel, and how the cut's walls lean."""
    out = {}
    # the dial face: glyph k sits k eighths of a turn anticlockwise from the top, standing on the centre
    S = DIAL_TEX; c = Canvas(S, S); h = S / 2; k = S / 512
    for r, lw in ((245, 2.6), (232, 2.2), (116, 2.2)):
        c.ring(h, h, r * k, lw * k)
    RG, GR = 174 * k, 46 * k
    for i, name in enumerate(GLYPHS):
        th = i * math.pi / 4
        glyph(c, name, h - RG * math.sin(th), h - RG * math.cos(th), GR, th)
        ph = th + math.pi / 8
        c.line((h - 122 * k * math.sin(ph), h - 122 * k * math.cos(ph)), (h - 228 * k * math.sin(ph), h - 228 * k * math.cos(ph)), 2.0 * k)
    out['dial'] = [c.save('T_SignDial'), round(float(c.img.mean()), 4)]

    # the plate: double border, a graduated ring round each dial, I II III, two small stars along the bottom
    tw, th_, rows = PLATE_TEX
    c = Canvas(tw, th_); s = tw / PLATE_W; k = tw / 1024
    for inset, lw in ((10 * k, 5 * k), (19 * k, 2.4 * k)):
        a, b = inset, tw - inset; t, u = inset, rows - inset
        for p, q in (((a, t), (b, t)), ((b, t), (b, u)), ((b, u), (a, u)), ((a, u), (a, t))):
            c.line(p, q, lw)
    cy = rows / 2 + (PLATE_YC - YC) * s
    for i, dx in enumerate(DIAL_X):
        cx = tw / 2 + dx * s
        c.ring(cx, cy, 0.0405 * s, 3 * k)
        for j in range(40):
            a = j / 40 * math.tau
            r2 = (0.0452 if j % 5 == 0 else 0.0432) * s
            c.line((cx + math.cos(a) * 0.0405 * s, cy + math.sin(a) * 0.0405 * s), (cx + math.cos(a) * r2, cy + math.sin(a) * r2), (3.8 if j % 5 == 0 else 2.6) * k)
        numeral(c, i + 1, cx - 0.036 * s, 60 * k, 28 * k)     # clear of the corner screws and of the ticks
    for sx in (-1, 1):                                        # a small star low between the dials
        glyph(c, 'star', tw / 2 + sx * 0.0475 * s, rows - 0.013 * s, 13 * k)
    out['plate'] = [c.save('T_SignPlate'), round(float(c.img[:rows].mean()), 4)]
    return out


# ------------------------------------------------------------------------------ preview materials in Blender
def make_materials():
    """Stand-ins so the scene reads in Blender; the real materials are built in Unreal from the same masks."""
    out = []
    for name, tex, metal, rough in (('M_SignDial', 'T_SignDial.png', (0.86, 0.85, 0.82, 1), 0.32), ('M_SignPlate', 'T_SignPlate.png', (0.9, 0.7, 0.42, 1), 0.3)):
        m = D.materials.get(name) or D.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        t = nt.nodes.new('ShaderNodeTexImage'); mix = nt.nodes.new('ShaderNodeMix'); inv = nt.nodes.new('ShaderNodeMath')
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        path = os.path.join(EXPORT, tex)
        img = next((i for i in D.images if bpy.path.abspath(i.filepath) == path), None) or D.images.load(path)
        img.reload(); img.colorspace_settings.name = 'Non-Color'
        t.image = img
        mix.data_type = 'RGBA'          # sockets by index: 0 factor, 6 and 7 the two colours, output 2 the colour
        mix.inputs[6].default_value = metal; mix.inputs[7].default_value = (0.012, 0.012, 0.03, 1)
        inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(t.outputs['Color'], sep.inputs[0])     # the cut is in the blue channel
        nt.links.new(sep.outputs[2], mix.inputs[0])
        nt.links.new(sep.outputs[2], inv.inputs[1])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        nt.links.new(inv.outputs[0], b.inputs['Metallic'])
        b.inputs['Roughness'].default_value = rough
        nt.links.new(b.outputs[0], o.inputs[0])
        out.append(name)
    return out


# --------------------------------------------------------------------------------------------- export
UNITS = {
    'SM_Casket_Body': (lambda: [o.name for o in D.collections['Casket'].objects], Vector((0, 0, 0)), None),
    'SM_Signs_Fixed': (lambda: ['Signs_Frame', 'Signs_Plate', 'Signs_Screws', 'Signs_ScrewSlots', 'Signs_Pointers'], Vector((0, 0, 0)), None),
    # one dial, at the origin, in the position that puts glyph 0 (the sun) under the pointer
    'SM_SignDial': (lambda: ['SignDial_II_Disc', 'SignDial_II_Rim', 'SignDial_II_Knob'], Vector((0, 0, 0)), ROT),
    'SM_DrawerL': (lambda: ['DrawerL_Front', 'DrawerL_Knobs', 'DrawerL_Tray', 'DrawerL_Velvet'], Vector((-W, 0, 0.102)), None),
    'SM_Drawer_Gear': (lambda: ['Gear24_Web', 'Gear24_Collar'], Vector((-W + 0.062, -0.04, VELVET_TOP + 0.0036)), None),
    'SM_Drawer_Crank': (lambda: ['Crank_Brass', 'Crank_Socket', 'Crank_Handle'], Vector((-W + 0.080, 0.045, VELVET_TOP)), None),
}


def export_units(names=None):
    scene = bpy.context.scene
    tmp = D.collections.new('_export'); scene.collection.children.link(tmp)
    win = bpy.context.window_manager.windows[0]
    info = {}
    for uname, (members, pivot, matrix) in UNITS.items():
        if names and uname not in names:
            continue
        copies = []
        for n in members():
            o = D.objects[n]
            c = o.copy(); c.data = o.data.copy(); tmp.objects.link(c)
            c.data.transform(matrix if matrix is not None else c.matrix_world)
            c.matrix_world = Matrix.Identity(4)
            c.data.transform(Matrix.Translation(-pivot))
            copies.append(c)
        with bpy.context.temp_override(window=win, active_object=copies[0], selected_objects=copies, selected_editable_objects=copies, object=copies[0]):
            if len(copies) > 1:
                bpy.ops.object.join()
        j = copies[0]; j.name = uname; j.data.name = uname
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        j.select_set(True); bpy.context.view_layer.objects.active = j
        fp = os.path.join(EXPORT, uname + '.fbx')
        with bpy.context.temp_override(window=win, active_object=j, selected_objects=[j], object=j):
            bpy.ops.export_scene.fbx(filepath=fp, use_selection=True, apply_unit_scale=True, global_scale=1.0, axis_forward='-Y', axis_up='Z',
                                     mesh_smooth_type='FACE', use_mesh_modifiers=True, use_tspace=False, bake_space_transform=True,
                                     object_types={'MESH'}, path_mode='STRIP', embed_textures=False, bake_anim=False)
        info[uname] = {'pivot': [round(v, 4) for v in pivot], 'materials': [m.name if m else None for m in j.data.materials],
                       'tris': sum(len(p.vertices) - 2 for p in j.data.polygons), 'size': os.path.getsize(fp)}
    for o in list(tmp.objects):
        me = o.data; D.objects.remove(o, do_unlink=True)
        if me.users == 0:
            D.meshes.remove(me)
    D.collections.remove(tmp)
    mp = os.path.join(EXPORT, 'manifest.json')
    man = json.load(open(mp))
    man['units'].update(info)
    man['sign_dials'] = {
        'frame': 'left face: x to the viewer\'s right, y up, z out; scene = (-0.19 - z, -x, y)',
        'dial_centres': [[-W - PLATE_T, -dx, YC] for dx in DIAL_X],
        'glyphs': list(GLYPHS), 'start': list(START), 'code': list(CODE),
        'turn': 'k steps of 45 degrees clockwise (as the viewer sees it) bring glyph k under the pointer',
        'masks': {'M_SignDial': 'T_SignDial.png', 'M_SignPlate': 'T_SignPlate.png'},
        'plate_uv_scale': [PLATE_W, PLATE_TEX[1] * PLATE_W / PLATE_TEX[0]], 'dial_uv_scale': [2 * DIAL_R, 2 * DIAL_R],
        'drawer_travel': 0.104, 'made_by': 'blender/tools/sign_dials.py',
    }
    json.dump(man, open(mp, 'w'), indent=1)
    return info


def build_all():
    out = {'masks': paint_masks(), 'materials': make_materials(), 'body': prepare_body(), 'fixed': build_fixed(),
           'dials': build_dials(), 'drawer': build_drawer()}
    return out
