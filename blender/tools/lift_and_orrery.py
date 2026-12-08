# Run inside Blender (vesper.blend), after maze_and_back.py and train_wheels.py have been run once.
# What the crank raises (puzzle 8) and what it uncovers (puzzle 9):
#   Deck_*          the plate under the lid, the velvet well the orrery sleeps in, a threaded boss at each corner
#   Lid_Under*      the lid's underside: a night sky in blue enamel with gilt stars, and a collar for each screw
#   Lift_Screw_*    four lead screws. They hang from the lid and run in the bosses; one mesh, four places
#   TrainCrank_*    the winding crank again, seated on the square of the first wheel, arm straight up
#   Orrery_*        the base with its three orbits, the column, three arms each carrying a world, the sun's six
#                   petals and its core. Modelled raised (as it stands once the lid is up); the game sinks it.
#
#   build_all()     materials, masks, every object above
#   check()         clearances: nothing in the well, nothing in the way of the screws, the crank's sweep, the sunk orrery
#   export()        the FBX units and the 'lift' and 'orrery' entries in manifest.json
import bpy, bmesh, math, os, json
import numpy as np
from mathutils import Vector, Matrix

HERE = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
mb = {'__name__': 'maze_and_back'}
exec(compile(open(os.path.join(HERE, 'maze_and_back.py')).read(), 'maze_and_back.py', 'exec'), mb)
sd = mb['sd']
D = bpy.data
put, lathe, plate, box, moved, join, planar_uv, coll, cyl, circle, face_toward, flat_material = (
    mb[n] for n in ('put', 'lathe', 'plate', 'box', 'moved', 'join', 'planar_uv', 'coll', 'cyl', 'circle', 'face_toward', 'flat_material'))
Canvas, glyph, cover, fill = sd['Canvas'], sd['glyph'], sd['cover'], sd['fill']
EXPORT, UV_METAL, T = mb['EXPORT'], mb['UV_METAL'], Matrix.Translation
V = Vector

Y1 = 0.33                        # top of the body, underside of the lid
LIFT = 0.215                     # how far the lid rises
WELL, WELL_DEPTH = 0.125, 0.126
DECK_HALF, DECK_TOP, DECK_T = 0.1785, 0.3297, 0.004
SCREW_AT, SCREW_R, SCREW_TOP = 0.162, 0.005, 0.337
SCREW_LEN = LIFT + 0.03
LEAD, STARTS, THREAD = 0.008, 2, 0.0007        # one turn of a screw raises the lid by LEAD
UNDER_Z, UNDER_HALF = 0.335, 0.186
MOUNT_Z = 0.3305                 # underside of the orrery's base once it is up
SUNK = 0.1185                    # how far below that it sleeps
ORBITS = (0.046, 0.073, 0.1)
STATIONS = 12
START = (1, 6, 10)               # station of each world as the orrery comes up
TARGET = (4, 9, 7)               # where each stood "that winter": what the glass shows (puzzle 9)
GHOSTS = ('star', 'saturn', 'moon')
ARM_Z = (0.02, 0.03, 0.04)
PLANE = 0.068                    # height of the worlds and of the sun's middle above the base's underside
SUN_R = 0.0205
BASE_R = 0.118
CRANK_SEAT = 0.0045              # the crank's boss stands this far out from the plane of the wheels
TEX = {'base': 1024, 'sky': 1024, 'deck': 2048}
RING_GLYPHS = sd['GLYPHS']


def station(i, k):
    """Scene position of station k on orbit i (x, y): 0 is toward the front face, then anticlockwise seen from above."""
    a = math.tau * k / STATIONS
    return ORBITS[i] * math.sin(a), -ORBITS[i] * math.cos(a)


# ------------------------------------------------------------------------------------------------ helpers
def sphere(r, seg=24, rings=14, at=(0, 0, 0)):
    prof = [(0, -r)] + [(r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings)) for k in range(1, rings)] + [(0, r)]
    return moved(lathe(prof, seg), T(at))


def torus(R, t, seg=40, tube=8):
    return lathe([(R + t * math.cos(math.tau * k / tube), t * math.sin(math.tau * k / tube)) for k in range(tube)], seg)


def rod(a, b, r, seg=10):
    a, b = V(a), V(b)
    d = b - a
    return moved(cyl(r, d.length, seg), T(a) @ V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4())


def tube(r, z0, z1, seg=64):
    """An open cylinder wall (lathe() would close a two-point outline into a ring)."""
    bm = bmesh.new()
    a = [bm.verts.new((r * math.cos(math.tau * i / seg), r * math.sin(math.tau * i / seg), z0)) for i in range(seg)]
    b = [bm.verts.new((v.co.x, v.co.y, z1)) for v in a]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((a[i], a[j], b[j], b[i]))
    me = D.meshes.new('_tube'); bm.to_mesh(me); bm.free()
    return me


def uv_square(me, half, flip_x=False):
    planar_uv(me, lambda co: (0.5 + (-co.x if flip_x else co.x) / (2 * half), 0.5 + co.y / (2 * half)))
    return me


def threaded_rod(r, length, lead, starts, depth, seg=16, per_pitch=8):
    """A rod along -Z from z = 0, cut with a thread of the given lead. Turned by -tau * h / lead about +Z while it
    rises by h, its thread stands still where it passes through a nut."""
    pitch = lead / starts
    nz = int(round(length / (pitch / per_pitch)))
    bm = bmesh.new()
    rings = []
    for j in range(nz + 1):
        z = -length * j / nz
        ring = []
        for i in range(seg):
            th = math.tau * i / seg
            u = (starts * th / math.tau + z / pitch) % 1.0
            cut = min(1.0, max(0.0, (abs(2 * u - 1) - 0.25) / 0.4))
            rr = r - depth * cut
            ring.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('_thread'); bm.to_mesh(me); bm.free()
    return me


def petal(r_out, t, half_deg=27.5, top=0.1, bottom=0.25, na=8, npol=18):
    """One leaf of the sun's bud, about the origin, centred on +X: a slice of a spherical shell."""
    bm = bmesh.new()

    def grid(r):
        g = []
        for j in range(npol + 1):
            th = top + (math.pi - bottom - top) * j / npol
            g.append([bm.verts.new((r * math.sin(th) * math.cos(az), r * math.sin(th) * math.sin(az), r * math.cos(th)))
                      for az in (math.radians(-half_deg + 2 * half_deg * i / na) for i in range(na + 1))])
        return g
    o, n = grid(r_out), grid(r_out - t)
    for j in range(npol):
        for i in range(na):
            bm.faces.new((o[j][i], o[j + 1][i], o[j + 1][i + 1], o[j][i + 1]))
            bm.faces.new((n[j][i], n[j][i + 1], n[j + 1][i + 1], n[j + 1][i]))
        bm.faces.new((o[j][0], n[j][0], n[j + 1][0], o[j + 1][0]))
        bm.faces.new((o[j][na], o[j + 1][na], n[j + 1][na], n[j][na]))
    for i in range(na):
        bm.faces.new((o[0][i], o[0][i + 1], n[0][i + 1], n[0][i]))
        bm.faces.new((o[npol][i], n[npol][i], n[npol][i + 1], o[npol][i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('_petal'); bm.to_mesh(me); bm.free()
    return me


def octahedron(r, stretch):
    bm = bmesh.new()
    p = [bm.verts.new(c) for c in ((r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, r * stretch), (0, 0, -r * stretch))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((p[i], p[j], p[4]))
        bm.faces.new((p[j], p[i], p[5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new('_octa'); bm.to_mesh(me); bm.free()
    return me


# ---------------------------------------------------------------------------------------------- materials
def make_materials():
    """Stand-ins so the scene reads in Blender; Unreal builds the real ones under the same names."""
    flat_material('M_DeckPerlage', (0.9, 0.7, 0.42, 1), 1.0, 0.3)
    flat_material('M_VelvetBlue', (0.012, 0.022, 0.085, 1), 0.0, 0.95)
    flat_material('M_LidSky', (0.01, 0.02, 0.09, 1), 0.0, 0.25)
    flat_material('M_OrreryBase', (0.9, 0.7, 0.42, 1), 1.0, 0.3)
    flat_material('M_Thread', (0.62, 0.6, 0.56, 1), 1.0, 0.32)
    flat_material('M_EnamelRed', (0.42, 0.02, 0.015, 1), 0.0, 0.18)
    flat_material('M_Moonstone', (0.78, 0.82, 0.86, 1), 0.0, 0.22)
    flat_material('M_SunCore', (1.0, 0.9, 0.7, 1), 0.0, 0.2)
    return ['M_DeckPerlage', 'M_VelvetBlue', 'M_LidSky', 'M_OrreryBase', 'M_Thread', 'M_EnamelRed', 'M_Moonstone', 'M_SunCore']


# -------------------------------------------------------------------------------------------------- masks
def paint_base():
    """The orrery's base: three orbits with twelve stations each, a ring of signs, rays about the column."""
    n = TEX['base']; c = Canvas(n, n); h = n / 2; s = h / BASE_R
    for r, lw in ((490, 4), (478, 2), (452, 2)):
        c.ring(h, h, r * n / 1024, lw * n / 1024)
    for R in ORBITS:
        c.ring(h, h, R * s, 2.5)
    for k in range(STATIONS):
        a = math.tau * k / STATIONS
        for R in ORBITS:
            px, py = h + math.sin(a) * R * s, h + math.cos(a) * R * s
            sl, X, Y = c.window(px, py, 9)
            c.add(sl, cover(np.hypot(X - px, Y - py) - 5.0))
        c.line((h + math.sin(a) * 452, h + math.cos(a) * 452), (h + math.sin(a) * 478, h + math.cos(a) * 478), 2.0)
        b = a + math.tau / 24
        glyph(c, RING_GLYPHS[k % 8], h + math.sin(b) * 465, h + math.cos(b) * 465, 10, rot=b)
    for k in range(24):
        a = math.tau * k / 24
        r1 = 120 if k % 2 else 160
        c.line((h + math.cos(a) * 70, h + math.sin(a) * 70), (h + math.cos(a) * r1, h + math.sin(a) * r1), 1.5 if k % 2 else 3.0)
    return [c.save('T_OrreryBase'), round(float(c.img.mean()), 4)]


def paint_sky():
    """The lid's underside. The whole ground is cut and filled with blue enamel; what is left standing is gilt:
    a border, a scatter of stars, a crescent and a comet."""
    n = TEX['sky']; s = Canvas(n, n)
    for inset, lw in ((14, 5.0), (26, 2.0)):
        a, b = inset, n - inset
        for p, q in (((a, a), (b, a)), ((b, a), (b, b)), ((b, b), (a, b)), ((a, b), (a, a))):
            s.line(p, q, lw)
    rng = np.random.default_rng(11)
    placed = [(n * 0.30, n * 0.34, 70.0), (n * 0.68, n * 0.66, 80.0)]
    glyph(s, 'moon', placed[0][0], placed[0][1], 46, rot=0.5)
    glyph(s, 'comet', placed[1][0], placed[1][1], 52, rot=-0.3)
    count = 0
    for _ in range(4000):
        if count >= 120:
            break
        r = float(rng.choice((5, 6, 7, 9, 12, 16), p=(0.3, 0.25, 0.2, 0.13, 0.08, 0.04)))
        x, y = rng.uniform(44 + r, n - 44 - r, 2)
        if any(math.hypot(x - px, y - py) < pr + r * 2.2 + 8 for px, py, pr in placed):
            continue
        glyph(s, 'star', x, y, r, rot=float(rng.uniform(0, math.pi / 4)))
        placed.append((x, y, r))
        count += 1
    c = Canvas(n, n)
    c.img = 1.0 - s.img
    return [c.save('T_LidSky', depth=2.0), count, round(float(c.img.mean()), 4)]


def paint_deck():
    """Circular graining for the deck, as on the plate behind the wheels: a normal map, nothing cut."""
    n = TEX['deck']; side = 2 * DECK_HALF; sc = n / side
    Hm = np.full((n, n), 0.5, np.float32)
    pitch, R, period = 0.0074, 0.0064, 0.00105
    rng = np.random.default_rng(19)
    rows, cols = int(side / (pitch * 0.866)) + 4, int(side / pitch) + 4
    spots = 0
    for j in range(rows):
        y = side + pitch - j * pitch * 0.866
        for i in range(cols):
            x = -pitch + i * pitch + (pitch / 2 if j % 2 else 0.0)
            x0, x1 = max(0, int((x - R) * sc)), min(n, int((x + R) * sc) + 2)
            r0, r1 = max(0, int((side - y - R) * sc)), min(n, int((side - y + R) * sc) + 2)
            if x1 <= x0 or r1 <= r0:
                continue
            Y, X = np.mgrid[r0:r1, x0:x1].astype(np.float32)
            rho = np.hypot((X + 0.5) / sc - x, (side - (Y + 0.5) / sc) - y)
            m = rho < R
            h = 0.5 + 0.5 * np.cos(rho / period * math.tau + rng.uniform(0, math.tau)) * (0.75 + 0.25 * rng.uniform())
            Hm[r0:r1, x0:x1][m] = h[m]
            spots += 1
    g = np.exp(-0.5 * (np.arange(-2, 3) / 0.8) ** 2); g /= g.sum()
    Hm = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 1, Hm)
    Hm = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 0, Hm)
    gy, gx = np.gradient(Hm)
    nx, ny = np.clip(-gx * 1.5, -0.6, 0.6), np.clip(-gy * 1.5, -0.6, 0.6)
    nn = np.sqrt(nx * nx + ny * ny + 1.0)
    rgba = np.zeros((n, n, 4), np.float32)
    rgba[..., 0] = nx / nn * 0.5 + 0.5
    rgba[..., 1] = ny / nn * 0.5 + 0.5
    rgba[..., 3] = 1.0
    im = D.images.new('_T_DeckPerlage', n, n, alpha=False, is_data=True)
    im.pixels.foreach_set(rgba[::-1].ravel())
    path = os.path.join(EXPORT, 'T_DeckPerlage.png')
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    D.images.remove(im)
    return [path, spots]


# ------------------------------------------------------------------------------------------------ objects
def corners():
    return [(sx * SCREW_AT, sy * SCREW_AT) for sx in (1, -1) for sy in (1, -1)]


def build_deck():
    out = []
    sq = [(-DECK_HALF, -DECK_HALF), (DECK_HALF, -DECK_HALF), (DECK_HALF, DECK_HALF), (-DECK_HALF, DECK_HALF)]
    holes = [circle(WELL, 96)] + [circle(SCREW_R + 0.0012, 16, x, y) for x, y in corners()]
    me = moved(plate([sq] + holes, DECK_T, 0.0003, 1), T((0, 0, DECK_TOP - DECK_T)))
    uv_square(me, DECK_HALF)
    out.append(put('Deck_Plate', me, 'Lift', ['M_DeckPerlage'], uv=None).name)
    ring = lathe([(WELL - 0.001, -DECK_T), (WELL - 0.001, 0.0012), (WELL + 0.002, 0.0022), (WELL + 0.009, 0.0022), (WELL + 0.011, 0.0008), (WELL + 0.011, 0)], 96)
    boss = [moved(lathe([(SCREW_R + 0.0012, 0), (SCREW_R + 0.0012, 0.004), (0.009, 0.004), (0.0115, 0.0025), (0.0115, 0)], 24), T((x, y, 0))) for x, y in corners()]
    out.append(put('Deck_Brass', join([ring] + boss), 'Lift', ['M_Brass'], T((0, 0, DECK_TOP))).name)
    floor_z = Y1 - WELL_DEPTH
    wall = face_toward(tube(WELL, floor_z, DECK_TOP - DECK_T), (0, 0, (floor_z + DECK_TOP) / 2))
    floor = face_toward(lathe([(0, floor_z), (WELL, floor_z)], 64), (0, 0, Y1))
    out.append(put('Deck_Well', join([wall, floor]), 'Lift', ['M_VelvetBlue'], uv=4.0).name)
    heads, slots = [], []
    for k, (x, y) in enumerate(corners()):
        sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1)
        for j, (px, py) in enumerate(((x - sx * 0.03, y), (x, y - sy * 0.03))):
            h, sl = mb['screw'](0.0022, 0.5 + k * 0.9 + j * 1.3)
            heads.append(moved(h, T((px, py, DECK_TOP)))); slots.append(moved(sl, T((px, py, DECK_TOP))))
    out.append(put('Deck_Screws', join(heads), 'Lift', ['M_Blued']).name)
    out.append(put('Deck_ScrewSlots', join(slots), 'Lift', ['M_Ink'], smooth=None).name)
    return out


def build_lid_under():
    h = UNDER_HALF
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in ((-h, -h, UNDER_Z), (-h, h, UNDER_Z), (h, h, UNDER_Z), (h, -h, UNDER_Z))]
    bm.faces.new(vs)
    me = D.meshes.new('_under'); bm.to_mesh(me); bm.free()
    face_toward(me, (0, 0, 0))
    uv_square(me, h, flip_x=True)
    a = put('Lid_Under', me, 'Lift', ['M_LidSky'], uv=None, smooth=None)
    collars = [moved(lathe([(SCREW_R, 0), (0.008, 0), (0.0085, -0.0005), (0.0085, -0.001), (SCREW_R, -0.001)], 20), T((x, y, UNDER_Z))) for x, y in corners()]
    b = put('Lid_UnderCollars', join(collars), 'Lift', ['M_Brass'])
    return [a.name, b.name]


def build_screws():
    out = []
    for k, (x, y) in enumerate(corners()):
        me = threaded_rod(SCREW_R, SCREW_LEN, LEAD, STARTS, THREAD)
        out.append(put('Lift_Screw_%d' % (k + 1), me, 'Lift', ['M_Thread'], T((x, y, SCREW_TOP)), smooth=60.0).name)
    return out


def d_centre():
    c = mb['train_centres']()['D']
    return V(mb['scene_pt'](c[0], mb['YB'] + c[1], mb['TRAIN_Z']))


def build_crank():
    """The drawer's crank, copied onto the first wheel: socket over the square, handle toward the viewer, arm up."""
    src = [D.objects[n] for n in ('Crank_Brass', 'Crank_Socket', 'Crank_Handle')]
    bb = [src[1].matrix_world @ V(c) for c in src[1].bound_box]
    socket = V((sum(p.x for p in bb) / 8, sum(p.y for p in bb) / 8, min(p.z for p in bb)))
    hb = [src[2].matrix_world @ V(c) for c in src[2].bound_box]
    a = V((sum(p.x for p in hb) / 8 - socket.x, sum(p.y for p in hb) / 8 - socket.y, 0.0))
    arm_len = a.length
    a.normalize()
    z = V((0, 0, 1))
    b_local = Matrix((a, z, a.cross(z))).transposed()
    b_world = Matrix((V((0, 0, 1)), V((0, 1, 0)), V((0, 0, 1)).cross(V((0, 1, 0))))).transposed()
    R = (b_world @ b_local.inverted()).to_4x4()
    M = T(d_centre() + V((0, CRANK_SEAT, 0))) @ R @ T(-socket)
    out = []
    for o in src:
        me = o.data.copy()
        me.transform(M @ o.matrix_world)
        if M.determinant() < 0:
            me.flip_normals()
        ob = put('Train' + o.name, me, 'Back', [s.material.name for s in o.material_slots], uv=None)
        out.append(ob.name)
    return {'objects': out, 'arm_m': round(arm_len, 4), 'socket_was': [round(v, 4) for v in socket]}


def build_orrery():
    out = []
    base = moved(lathe([(0, 0), (BASE_R, 0), (BASE_R, 0.004), (BASE_R - 0.004, 0.006), (0, 0.006)], 96), T((0, 0, MOUNT_Z)))
    uv_square(base, BASE_R)
    out.append(put('Orrery_Base', base, 'Orrery', ['M_OrreryBase'], uv=None).name)
    col = lathe([(0, 0.006), (0.0125, 0.006), (0.0135, 0.009), (0.0072, 0.013), (0.0048, 0.02), (0.0042, 0.05), (0.0058, 0.053), (0.004, 0.056), (0, 0.056)], 28)
    out.append(put('Orrery_Column', col, 'Orrery', ['M_Brass'], T((0, 0, MOUNT_Z))).name)
    L = V((0, -1, 0))
    for i, R in enumerate(ORBITS):
        z0 = MOUNT_Z + ARM_Z[i]
        ph = PLANE - ARM_Z[i]
        at = T((0, 0, z0))
        tip = L * R
        brass = [lathe([(0.0048, -0.003), (0.0082, -0.003), (0.009, -0.002), (0.009, 0.002), (0.0082, 0.003), (0.0048, 0.003)], 24),
                 rod(L * -0.018, tip, 0.0012, 8), rod(tip, tip + V((0, 0, ph)), 0.001, 8), sphere(0.002, 10, 8, tip)]
        world_at = tip + V((0, 0, ph))
        name = 'Orrery_Arm%d_' % (i + 1)
        if i == 0:
            world = sphere(0.0075, 28, 18, world_at); mat = 'M_EnamelRed'
            brass.append(moved(torus(0.0076, 0.0005, 32, 6), T(world_at)))
        elif i == 1:
            world = sphere(0.0112, 32, 20, world_at); mat = 'M_Enamel'
            ring = lathe([(0.0145, -0.0002), (0.0195, -0.0002), (0.0195, 0.0002), (0.0145, 0.0002)], 48)
            brass.append(moved(ring, T(world_at) @ Matrix.Rotation(-0.2, 4, 'Y') @ Matrix.Rotation(0.42, 4, 'X')))
        else:
            world = sphere(0.009, 28, 18, world_at); mat = 'M_Moonstone'
            brass.append(rod(world_at, world_at + V((0.016, 0, 0)), 0.0005, 6))
            out.append(put(name + 'Moon', sphere(0.003, 14, 10, world_at + V((0.016, 0, 0))), 'Orrery', ['M_Steel'], at).name)
        out.append(put(name + 'Brass', join(brass), 'Orrery', ['M_Brass'], at).name)
        out.append(put(name + 'Weight', sphere(0.0042, 14, 10, L * -0.019), 'Orrery', ['M_BrassAged'], at).name)
        out.append(put(name + 'World', world, 'Orrery', [mat], at).name)
        # as it comes up: each world at its starting station
        for o in [o for o in D.collections['Orrery'].objects if o.name.startswith(name)]:
            o.data.transform(Matrix.Rotation(math.tau * START[i] / STATIONS, 4, 'Z'))
    sun = T((0, 0, MOUNT_Z + PLANE))
    for k in range(6):
        me = petal(SUN_R, 0.0008)
        out.append(put('Orrery_Petal_%d' % (k + 1), me, 'Orrery', ['M_Brass'], sun @ Matrix.Rotation(math.radians(30 + 60 * k), 4, 'Z'), smooth=60.0).name)
    out.append(put('Orrery_Core', octahedron(0.0085, 1.55), 'Orrery', ['M_SunCore'], sun, smooth=None).name)
    return out


def build_all():
    return {'materials': make_materials(), 'base': paint_base(), 'sky': paint_sky(), 'deck': paint_deck(),
            'deck_objs': build_deck(), 'lid': build_lid_under(), 'screws': build_screws(), 'crank': build_crank(), 'orrery': build_orrery()}


# -------------------------------------------------------------------------------------------------- checks
def check():
    """Millimetres of clearance, or lists of what is in the way (empty is good)."""
    mine = set(o.name for cn in ('Lift', 'Orrery') for o in D.collections[cn].objects) | {o.name for o in D.objects if o.name.startswith('TrainCrank_')}
    skip = {'Archive', 'Room', 'Props', 'Table', 'Stage'}
    in_well, on_screw, under_lid = {}, {}, {}
    for o in D.objects:
        if o.type != 'MESH' or o.name in mine or any(c.name in skip for c in o.users_collection):
            continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if math.hypot(p.x, p.y) < WELL + 0.001 and Y1 - WELL_DEPTH < p.z < Y1 - 0.0005:
                in_well[o.name] = in_well.get(o.name, 0) + 1
            if math.hypot(abs(p.x) - SCREW_AT, abs(p.y) - SCREW_AT) < SCREW_R + 0.0005 and SCREW_TOP - SCREW_LEN < p.z < SCREW_TOP:
                on_screw[o.name] = on_screw.get(o.name, 0) + 1
            if abs(p.x) < UNDER_HALF - 0.001 and abs(p.y) < UNDER_HALF - 0.001 and Y1 - 0.0005 < p.z < UNDER_Z - 0.0002 and math.hypot(p.x, p.y) > 0.0:
                under_lid[o.name] = under_lid.get(o.name, 0) + 1
    # the crank's sweep about the first wheel: anything of the back standing in its way, doors aside
    dc = d_centre()
    cr = [D.objects[n] for n in ('TrainCrank_Brass', 'TrainCrank_Socket', 'TrainCrank_Handle')]
    reach = max(math.hypot((o.matrix_world @ v.co).x - dc.x, (o.matrix_world @ v.co).z - dc.z) for o in cr for v in o.data.vertices)
    lowest = {}
    for o in cr:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            r = round(math.hypot(p.x - dc.x, p.z - dc.z), 3)
            if r > 0.012:
                lowest[r] = min(lowest.get(r, 9), p.y - dc.y)
    arm_under = min(lowest.values())
    in_sweep = {}
    for o in D.collections['Back'].objects:
        if o.type != 'MESH' or o.name in mine or 'Door' in o.name or o.name.startswith('Train_D_'):
            continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            r = math.hypot(p.x - dc.x, p.z - dc.z)
            if 0.012 < r < reach + 0.001 and p.y - dc.y > arm_under - 0.0005:
                in_sweep[o.name] = max(in_sweep.get(o.name, -9), round((p.y - dc.y) * 1000, 2))
    cav = mb['OPEN_W'] / 2, mb['YB'] - mb['OPEN_H'] / 2, mb['YB'] + mb['OPEN_H'] / 2
    orr = [o for o in D.collections['Orrery'].objects]
    top = max((o.matrix_world @ v.co).z for o in orr for v in o.data.vertices)
    far = max(math.hypot((o.matrix_world @ v.co).x, (o.matrix_world @ v.co).y) for o in orr for v in o.data.vertices)
    lid_low = min((o.matrix_world @ v.co).z for o in D.collections['Lid'].objects for v in o.data.vertices if math.hypot((o.matrix_world @ v.co).x, (o.matrix_world @ v.co).y) < WELL)
    return {
        'in_well': in_well, 'on_screws': on_screw, 'between_deck_and_lid_underside': under_lid, 'in_crank_sweep': in_sweep,
        'crank_reach_mm': round(reach * 1000, 1), 'crank_arm_underside_mm': round(arm_under * 1000, 2),
        'crank_to_cavity_side_mm': round((cav[0] - (abs(dc.x) + reach)) * 1000, 1), 'crank_to_cavity_floor_mm': round((dc.z - reach - cav[1]) * 1000, 1),
        'screw_to_back_cavity_mm': round((SCREW_AT - SCREW_R - mb['OPEN_W'] / 2) * 1000, 1),
        'orrery_radius_to_well_mm': round((WELL - far) * 1000, 1),
        'sunk_orrery_top_to_lid_mm': round((lid_low - (top - SUNK)) * 1000, 1), 'sunk_base_to_well_floor_mm': round((MOUNT_Z - SUNK - (Y1 - WELL_DEPTH)) * 1000, 1),
        'raised_orrery_top_to_raised_lid_mm': round((Y1 + LIFT - top) * 1000, 1),
        'screw_left_in_boss_when_up_mm': round((DECK_TOP - (SCREW_TOP - SCREW_LEN + LIFT)) * 1000, 1),
    }


# ------------------------------------------------------------------------------------------------- export
def my_units():
    names = lambda cn, prefix: [o.name for o in D.collections[cn].objects if o.name.startswith(prefix)]
    u = {
        'SM_Deck': (names('Lift', 'Deck_'), V((0, 0, 0)), None),
        'SM_Lid_Under': (names('Lift', 'Lid_Under'), V((0, 0, Y1)), None),
        'SM_LeadScrew': (['Lift_Screw_1'], V((SCREW_AT, SCREW_AT, SCREW_TOP)), None),
        'SM_Train_Crank': (names('Back', 'TrainCrank_'), d_centre(), None),
        'SM_Orrery_Base': (['Orrery_Base', 'Orrery_Column'], V((0, 0, MOUNT_Z)), None),
        'SM_Orrery_Petal': (['Orrery_Petal_1'], V((0, 0, MOUNT_Z + PLANE - SUN_R)), None),
        'SM_Orrery_Core': (['Orrery_Core'], V((0, 0, MOUNT_Z + PLANE)), None),
    }
    for i in range(3):
        # exported pointing at station 0; the game turns each arm to its station
        u['SM_Orrery_Arm%d' % (i + 1)] = (names('Orrery', 'Orrery_Arm%d_' % (i + 1)), V((0, 0, MOUNT_Z + ARM_Z[i])), Matrix.Rotation(-math.tau * START[i] / STATIONS, 4, 'Z'))
    return u


def export():
    keep = mb['units']
    mb['units'] = my_units
    try:
        info = mb['export_units']()
    finally:
        mb['units'] = keep
    mp = os.path.join(EXPORT, 'manifest.json')
    man = json.load(open(mp))
    dc = d_centre()
    man['lift'] = {
        'frame': 'Blender scene, metres',
        'rise': LIFT, 'lid_parts': ['SM_Lid', 'SM_Maze_Tray', 'SM_Maze_Ball', 'SM_Maze_Glass', 'SM_Lid_Under'],
        'screws': {'at': [[x, y, SCREW_TOP] for x, y in corners()], 'lead': LEAD, 'length': SCREW_LEN,
                   'turn': 'seen from above, a screw turns clockwise by one turn for every lead it rises (Unreal yaw +360 degrees)'},
        'well': {'r': WELL, 'floor': Y1 - WELL_DEPTH}, 'deck_top': DECK_TOP,
        'crank': {'pivot': [round(v, 5) for v in dc], 'seat': CRANK_SEAT, 'arm': 0.046, 'turns': 3.4,
                  'pose': 'modelled with its arm straight up; it turns with the first wheel'},
        'masks': {'M_DeckPerlage': 'T_DeckPerlage.png', 'M_LidSky': 'T_LidSky.png'},
        'made_by': 'blender/tools/lift_and_orrery.py',
    }
    man['orrery'] = {
        'frame': 'Blender scene, metres; heights are above the underside of the base',
        'mount': [0, 0, MOUNT_Z], 'sunk': SUNK, 'base_r': BASE_R, 'orbits': list(ORBITS), 'arm_heights': list(ARM_Z), 'plane': PLANE,
        'stations': STATIONS, 'start': list(START), 'target': list(TARGET), 'ghosts': list(GHOSTS),
        'station_rule': 'station k of an orbit of radius R is at (R sin a, -R cos a), a = k/12 of a turn: 0 faces the front, then anticlockwise seen from above',
        'sun': {'r': SUN_R, 'petals': 6, 'first_petal_deg': 30.0, 'hinge': 'each petal is pivoted at the foot of the bud; it opens by tipping outward'},
        'masks': {'M_OrreryBase': 'T_OrreryBase.png'},
        'made_by': 'blender/tools/lift_and_orrery.py',
    }
    json.dump(man, open(mp, 'w'), indent=1)
    return info
