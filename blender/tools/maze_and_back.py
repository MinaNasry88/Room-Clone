# Run inside Blender (vesper.blend), after sign_dials.py has been run once. Two jobs:
#   1. the lid: the maze becomes a tray that can tip inside a deeper cup, under a raised glass;
#   2. the back face: frame, cavity with a perlage plate, two sprung doors, and the fixed part of the gear train.
# Lengths are metres. The maze is described in the tray's own plane (x and y as in the scene, origin at the pivot);
# the back face uses a face-local frame: x to the viewer's right, y up, z out of the face.
import bpy, bmesh, math, os, json
import numpy as np
from mathutils import Vector, Matrix

HERE = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
sd = {'__name__': 'sign_dials'}
exec(compile(open(os.path.join(HERE, 'sign_dials.py')).read(), 'sign_dials.py', 'exec'), sd)
coll, box_uv, planar_uv, shade, join, moved, put, lathe, plate, box, arc, rect, archive = (
    sd[n] for n in ('coll', 'box_uv', 'planar_uv', 'shade', 'join', 'moved', 'put', 'lathe', 'plate', 'box', 'arc', 'rect', 'archive'))
Canvas, cover, poly_d = sd['Canvas'], sd['cover'], sd['poly_d']

D = bpy.data
EXPORT = sd['EXPORT']
W = 0.19
UV_METAL, UV_WOOD = sd['UV_METAL'], sd['UV_WOOD']
SUF = '_pre_maze'
T = Matrix.Translation
rad = math.radians

# ------------------------------------------------------------------------------------------------ the maze
PIVOT_Z = 0.349                  # top of the tray plate at its centre: the point the tray tips about
PLATE_R, PLATE_T = 0.116, 0.002
WALL_H, WALL_HALF = 0.0075, 0.001
OUTER_IN, OUTER_OUT = 0.112, 0.115
BALL_R = 0.0052
HOLE_R = 0.0095
POST_R = 0.0016
START = (0.1055, 0.0)            # radius, angle of the ball at the start
MAX_TILT = 0.08                  # radians the cup leaves room for
RINGS = [                        # radius, [(gap centre, gap width)], degrees anticlockwise from +X seen from above
    (0.098, [(72, 25), (267, 25)]),
    (0.080, [(32, 20), (215, 30)]),
    (0.062, [(110, 30), (315, 30)]),
    (0.044, [(90, 32), (268, 32)]),
    (0.026, [(355, 60)]),
]
SPOKES = [                       # angle, from radius, to radius
    (310, 0.026, 0.044), (60, 0.044, 0.062), (252, 0.044, 0.062), (200, 0.062, 0.080), (140, 0.080, 0.098), (20, 0.098, 0.1125)]
CUP_R, CUP_FLOOR, LID_TOP = 0.1185, 0.3365, 0.3664
GLASS_LIFT = 0.004
TRAY = ['Maze_Plate', 'Maze_Walls', 'Maze_Posts', 'Maze_Goal', 'Maze_Well']

# ------------------------------------------------------------------------------------------- the back face
YB = 0.232                       # height of the middle of the opening
OPEN_W, OPEN_H = 0.312, 0.168
CAV_D = 0.0375                   # the perlage plate is this far behind the face
TRAIN_Z = -0.027                 # plane of the wheels
FACE_B = Matrix(((-1, 0, 0, 0), (0, 0, 1, W), (0, 1, 0, 0), (0, 0, 0, 1)))   # face-local -> scene
ROT_B = FACE_B.to_3x3().to_4x4()
HINGE_X, HINGE_Z = 0.1585, 0.0085
DOOR_W, DOOR_H, DOOR_BACK, DOOR_FRONT = 0.155, 0.166, -0.006, 0.004
MOD = 0.0035
TEETH = {'D': 16, 'A': 12, 'M': 20, 'B': 24, 'E': 16}
TRAIN_STEPS = (('D', 'A', 40), ('A', 'M', -35), ('M', 'B', 33), ('B', 'E', -25))
PAWL_AT = (-0.012, 0.041)        # from the centre of D
HAND_AT = (-0.052, 0.0535 - 0.0)  # pivot of the tell-tale hand, from the middle of the opening
HAND_START = 1.0
TELL = (0.094, 0.030, -0.052, 0.066)     # width, height, centre
MAKER = (0.074, 0.016, 0.062, -0.072)
PLATES_TEX = (1024, 512)
PERLAGE_TEX = (2048, 1024)
UPY = Matrix.Rotation(-math.pi / 2, 4, 'X')    # a part turned about +Z, stood along the face's y instead
XZ = Matrix.Rotation(math.pi / 2, 4, 'X')      # a plate drawn in (x, z), its thickness along -y


# ------------------------------------------------------------------------------------------------- helpers
def circle(r, n, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(math.tau * i / n), cy + r * math.sin(math.tau * i / n)) for i in range(n)]


def star(cx, cy, R, r, n=8, rot=math.pi / 2):
    return [(cx + (R if i % 2 == 0 else r) * math.cos(rot + i * math.pi / n), cy + (R if i % 2 == 0 else r) * math.sin(rot + i * math.pi / n))
            for i in range(2 * n)]


def face_toward(me, point):
    """Turn an open surface so that it looks at the given point."""
    if sum((Vector(point) - p.center).dot(p.normal) * p.area for p in me.polygons) < 0:
        me.flip_normals()
    return me


def cyl(r, h, seg=24, z0=0.0):
    return lathe([(0, z0), (r, z0), (r, z0 + h), (0, z0 + h)], seg)


def screw(r, turn=0.0):
    head = lathe([(0, r * 0.5), (r * 0.55, r * 0.46), (r * 0.9, r * 0.3), (r, 0), (0, 0)], 16)
    slot = moved(box(r * 1.7, r * 0.24, r * 0.3, (0, 0, r * 0.4)), Matrix.Rotation(turn, 4, 'Z'))
    return head, slot


def flat_material(name, colour, metallic, rough):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b:
        b.inputs['Base Color'].default_value = colour
        b.inputs['Metallic'].default_value = metallic
        b.inputs['Roughness'].default_value = rough
    m.diffuse_color = colour
    return m


def make_materials():
    """Stand-ins so the scene reads in Blender; Unreal builds the real ones under the same names."""
    flat_material('M_Recess', (0.004, 0.003, 0.005, 1), 0.0, 1.0)
    flat_material('M_Blued', (0.02, 0.045, 0.16, 1), 1.0, 0.28)
    flat_material('M_Perlage', (0.9, 0.7, 0.42, 1), 1.0, 0.3)
    flat_material('M_MakerPlate', (0.9, 0.7, 0.42, 1), 1.0, 0.3)
    flat_material('M_TellTale', (0.86, 0.85, 0.82, 1), 1.0, 0.32)
    return ['M_Recess', 'M_Blued', 'M_Perlage', 'M_MakerPlate', 'M_TellTale']


def extent(names):
    out = {}
    for n in names:
        o = D.objects[n]
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        out[n] = [[round(min(p[i] for p in pts), 4) for i in range(3)], [round(max(p[i] for p in pts), 4) for i in range(3)], len(o.data.polygons)]
    return out


# ------------------------------------------------------------------------------------------- maze layout
def wall_spans():
    """[(radius, from, to)] in degrees: the stretches of wall between the gaps of each ring."""
    out = []
    for r, gaps in RINGS:
        gs = sorted(gaps)
        for i, (c, w) in enumerate(gs):
            nc, nw = gs[(i + 1) % len(gs)]
            a0, a1 = c + w / 2, nc - nw / 2
            if a1 <= a0:
                a1 += 360
            out.append((r, a0, a1))
    return out


def check_layout():
    """Every spoke must end on solid wall, and every gap must let the ball through with room to spare."""
    bad = []
    solid = lambda r, a: any(abs(sr - r) < 1e-6 and (a - a0) % 360 <= (a1 - a0) for sr, a0, a1 in wall_spans())
    for a, r0, r1 in SPOKES:
        for r in (r0, r1):
            if r < OUTER_IN and not solid(r, a):
                bad.append('spoke at %s ends in a gap of ring %s' % (a, r))
    for r, gaps in RINGS:
        for c, w in gaps:
            clear = 2 * r * math.sin(rad(w / 2)) - 2 * POST_R
            if clear < 4 * BALL_R:
                bad.append('gap at %s in ring %s is %.1f mm clear' % (c, r, clear * 1000))
    return bad


def layout():
    """What the game needs to roll the ball: all in the tray's plane."""
    spans = wall_spans()
    posts = []
    for r, a0, a1 in spans:
        posts += [[r * math.cos(rad(a)), r * math.sin(rad(a))] for a in (a0, a1)]
    return {
        'arcs': [[r, ((a0 + a1) / 2) % 360, (a1 - a0) / 2] for r, a0, a1 in spans],
        'posts': posts,
        'spokes': [[r0 * math.cos(rad(a)), r0 * math.sin(rad(a)), r1 * math.cos(rad(a)), r1 * math.sin(rad(a))] for a, r0, r1 in SPOKES],
    }


# ---------------------------------------------------------------------------------------------- the lid
def build_maze():
    for n in ('Lid_Cup', 'Lid_Rim', 'Maze_Ball', 'Maze_Glass', 'Maze_Goal', 'Maze_Plate', 'Maze_Walls'):
        archive(n, SUF)
    # a deeper cup, so the tray has room to tip
    cup = face_toward(lathe([(0, CUP_FLOOR), (CUP_R, CUP_FLOOR), (CUP_R, LID_TOP)], 128), (0, 0, 0.36))
    put('Lid_Cup', cup, 'Lid', ['M_Enamel'])
    # a taller bezel to hold the raised glass
    rim = lathe([(0.1173, 0.3655), (0.1173, 0.3716), (0.1183, 0.3725), (0.1205, 0.3728), (0.1228, 0.3722), (0.1238, 0.3706),
                 (0.1250, 0.3698), (0.1262, 0.3692), (0.1270, 0.3664)], 128)
    put('Lid_Rim', rim, 'Lid', ['M_Brass'], smooth=50.0)
    # the glass, lifted clear of the tipped tray
    src = D.objects['Maze_Glass' + SUF]
    glass = src.data.copy()
    glass.transform(T((0, 0, GLASS_LIFT)) @ src.matrix_world)
    put('Maze_Glass', glass, 'Lid', ['M_Glass'], uv=None, smooth=None)

    up = T((0, 0, PIVOT_Z))
    # the tray: a plate with a hole at its centre
    pl = moved(plate([circle(PLATE_R, 160), circle(HOLE_R, 48)], PLATE_T, 0.0003), T((0, 0, -PLATE_T)))
    put('Maze_Plate', pl, 'Lid', ['M_Silvered'], up)      # pale, so the walls and the ball read against it
    # ring walls, spokes, the outer wall
    loops = []
    for r, a0, a1 in wall_spans():
        n = max(6, int((a1 - a0) / 1.5))
        loops.append(arc(0, 0, r + WALL_HALF, rad(a0), rad(a1), n) + arc(0, 0, r - WALL_HALF, rad(a1), rad(a0), n))
    rings = plate(loops, WALL_H, 0.0004)
    loops = []
    for a, r0, r1 in SPOKES:
        ca, sa = math.cos(rad(a)), math.sin(rad(a))
        loops.append([(x * ca - y * sa, x * sa + y * ca) for x, y in ((r0, -WALL_HALF), (r1, -WALL_HALF), (r1, WALL_HALF), (r0, WALL_HALF))])
    spokes = plate(loops, WALL_H - 0.00015, 0.0004)        # a hair lower, so tops do not fight where they cross a ring
    outer = lathe([(OUTER_IN, 0), (OUTER_IN, WALL_H - 0.0004), (OUTER_IN + 0.0004, WALL_H), (OUTER_OUT - 0.0004, WALL_H),
                   (OUTER_OUT, WALL_H - 0.0004), (OUTER_OUT, 0)], 160)
    put('Maze_Walls', join([rings, spokes, outer]), 'Lid', ['M_Brass'], up)
    # a turned post at each end of each wall
    H = WALL_H
    prof = [(0, 0), (POST_R, 0), (POST_R, H - 0.0003), (POST_R + 0.0003, H), (POST_R + 0.0003, H + 0.0005), (POST_R - 0.0003, H + 0.0011), (0, H + 0.0013)]
    put('Maze_Posts', join([moved(lathe(prof, 16), T((x, y, 0))) for x, y in layout()['posts']]), 'Lid', ['M_Brass'], up)
    # a brass ring round the hole, and the dark well below it
    goal = lathe([(HOLE_R - 0.0002, -0.0012), (HOLE_R + 0.0004, 0.00025), (HOLE_R + 0.0036, 0.00025), (HOLE_R + 0.004, 0.0)], 64)
    put('Maze_Goal', face_toward(goal, (0, 0, 1)), 'Lid', ['M_Brass'], up)
    well = lathe([(HOLE_R - 0.0002, -0.0012), (HOLE_R - 0.0002, -0.011), (0, -0.011)], 48)
    put('Maze_Well', face_toward(well, (0, 0, -0.004)), 'Lid', ['M_Recess'], up, smooth=None)
    # the ball, at its start
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=BALL_R)
    ball = D.meshes.new('_ball'); bm.to_mesh(ball); bm.free()
    bx, by = START[0] * math.cos(rad(START[1])), START[0] * math.sin(rad(START[1]))
    put('Maze_Ball', ball, 'Lid', ['M_Steel'], T((bx, by, PIVOT_Z + BALL_R)), smooth=180.0)
    return extent(['Lid_Cup', 'Lid_Rim', 'Maze_Glass', 'Maze_Ball'] + TRAY)


# ------------------------------------------------------------------------------------------ the gear train
def train_centres():
    c = {'D': (-0.1, -0.03)}
    for a, b, ang in TRAIN_STEPS:
        d = MOD * (TEETH[a] + TEETH[b]) / 2
        c[b] = (c[a][0] + d * math.cos(rad(ang)), c[a][1] + d * math.sin(rad(ang)))
    return c


def train_phases(centres):
    """Angle of tooth 0 of each wheel so that the whole train meshes and the pawl sits between two teeth of D."""
    pd = math.tau / TEETH['D']
    pawl_dir = math.atan2(PAWL_AT[1], PAWL_AT[0])
    ph = {'D': (pawl_dir - 0.5 * pd) % pd}
    for a, b, ang in TRAIN_STEPS:
        pa, pb = math.tau / TEETH[a], math.tau / TEETH[b]
        phi = rad(ang)
        ua = ((phi - ph[a]) / pa) % 1.0          # where the line of centres falls between two teeth of a
        ub = (0.5 - ua) % 1.0                    # a tooth of one meets a gap of the other
        ph[b] = (phi + math.pi - pb * ub) % pb
    return ph


def gear(N, spokes, thick=0.005, bore=0.0021):
    m = MOD
    rp = m * N / 2; ra = rp + m; rr = rp - 1.2 * m; p = math.tau / N
    prof = [(rr, -0.31), (rp - 0.5 * m, -0.285), (rp, -0.25), (rp + 0.55 * m, -0.18), (ra, -0.115),
            (ra, 0.115), (rp + 0.55 * m, 0.18), (rp, 0.25), (rp - 0.5 * m, 0.285), (rr, 0.31)]
    outline = [(math.cos(i * p + f * p) * r, math.sin(i * p + f * p) * r) for i in range(N) for r, f in prof]
    loops = [outline, circle(bore, 24)]
    ri = rr - 1.6 * m; rh = max(bore * 2.6, rp * 0.3); w = max(0.0028, rp * 0.16)
    mi = math.asin(w / 2 / ri); mh = math.asin(w / 2 / rh)
    for k in range(spokes):
        a0, a1 = k * math.tau / spokes, (k + 1) * math.tau / spokes
        loops.append(arc(0, 0, ri, a0 + mi, a1 - mi, 14) + arc(0, 0, rh, a1 - mh, a0 + mh, 8))
    web = moved(plate(loops, thick, 0.00035), T((0, 0, -thick / 2)))
    collar = lathe([(bore, -0.0036), (0.0058, -0.0036), (0.0064, -0.003), (0.0064, 0.003), (0.0058, 0.0036), (bore, 0.0036)], 28)
    return web, collar


def jewel(z):
    """A garnet in a brass setting, its base at height z."""
    setting = lathe([(0.0012, 0.0), (0.0030, 0.0), (0.0030, 0.0005), (0.0022, 0.0009), (0.0012, 0.0009)], 24)
    stone = lathe([(0, 0.0016), (0.0009, 0.0014), (0.0016, 0.0008), (0.0017, 0.0002), (0, 0.0002)], 20)
    return moved(setting, T((0, 0, z))), moved(stone, T((0, 0, z)))


# --------------------------------------------------------------------------------------------- textures
FONT = {     # capitals as strokes in a box one unit tall: (advance, [polylines])
    'O': (0.86, [[(0.38 + 0.38 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for a in (i * math.tau / 40 for i in range(41))]]),
    'C': (0.80, [[(0.42 + 0.42 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for a in (rad(48 + i * 264 / 30) for i in range(31))]]),
    'M': (1.00, [[(0, 0), (0, 1), (0.45, 0.18), (0.9, 1), (0.9, 0)]]),
    'N': (0.74, [[(0, 0), (0, 1), (0.62, 0), (0.62, 1)]]),
    'F': (0.66, [[(0, 0), (0, 1), (0.58, 1)], [(0, 0.52), (0.44, 0.52)]]),
    'E': (0.70, [[(0.58, 0), (0, 0), (0, 1), (0.58, 1)], [(0, 0.52), (0.44, 0.52)]]),
    'I': (0.22, [[(0.05, 0), (0.05, 1)]]),
    'T': (0.76, [[(0, 1), (0.66, 1)], [(0.33, 1), (0.33, 0)]]),
    'H': (0.76, [[(0, 0), (0, 1)], [(0.62, 0), (0.62, 1)], [(0, 0.52), (0.62, 0.52)]]),
    'U': (0.74, [[(0, 1), (0, 0.3)] + [(0.3 + 0.3 * math.cos(a), 0.3 + 0.3 * math.sin(a)) for a in (rad(180 + i * 9) for i in range(21))] + [(0.6, 1)]]),
    'P': (0.70, [[(0, 0), (0, 1), (0.32, 1)] + [(0.32 + 0.26 * math.cos(a), 0.74 + 0.26 * math.sin(a)) for a in (rad(90 - i * 9) for i in range(21))] + [(0, 0.48)]]),
    'S': (0.66, [[(0.28 + 0.26 * math.cos(a), 0.74 + 0.26 * math.sin(a)) for a in (rad(25 + i * 245 / 24) for i in range(25))]
                 + [(0.28 + 0.27 * math.cos(a), 0.25 + 0.25 * math.sin(a)) for a in (rad(90 - i * 245 / 24) for i in range(1, 25))]]),
    '.': (0.42, [[(0.16, 0.5), (0.16, 0.5001)]]),
    ' ': (0.34, []),
}


SPACING = 0.12      # extra room after every letter, in letter heights


def text_width(s, h):
    return sum(FONT[ch][0] + SPACING for ch in s) * h - (0.14 + SPACING) * h


def draw_text(c, s, cx, base, h, lw=None):
    """Capitals h pixels tall, centred on cx, standing on the row called base (pixels, y down)."""
    lw = lw or h * 0.13
    x = cx - text_width(s, h) / 2
    for ch in s:
        adv, lines = FONT[ch]
        for pts in lines:
            px = [(x + u * h, base - v * h) for u, v in pts]
            xs, ys = [p[0] for p in px], [p[1] for p in px]
            sl, X, Y = c.window((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys)) / 2 + lw + 3)
            c.add(sl, cover(poly_d(X, Y, px) - (lw * (1.5 if ch == '.' else 1.0)) / 2))
        x += (adv + SPACING) * h


def plate_regions():
    """Where each small plate sits in T_BackPlates: (x0, y0, width, height) in pixels, one scale for both."""
    s = PLATES_TEX[0] / TELL[0]
    return s, (0, 0, TELL[0] * s, TELL[1] * s), (0, int(TELL[1] * s) + 9, MAKER[0] * s, MAKER[1] * s)


def paint_plates():
    """The tell-tale's scale and the maker's plate, as one engraving mask."""
    c = Canvas(*PLATES_TEX)
    s, tell, maker = plate_regions()
    for x0, y0, w, h in (tell, maker):
        a, b, t, u = x0 + 7, x0 + w - 7, y0 + 7, y0 + h - 7
        for p, q in (((a, t), (b, t)), ((b, t), (b, u)), ((b, u), (a, u)), ((a, u), (a, t))):
            c.line(p, q, 2.6)
    # the tell-tale: an arc with eleven marks, SHUT at one end and OPEN at the other
    x0, y0, w, h = tell
    cx = x0 + w / 2
    cy = y0 + h - (HAND_AT[1] - (TELL[3] - TELL[1] / 2)) * s
    R = 0.0200 * s
    pts = [(cx + R * math.sin(a), cy - R * math.cos(a)) for a in (-HAND_START + i * 2 * HAND_START / 48 for i in range(49))]
    for p, q in zip(pts[:-1], pts[1:]):
        c.line(p, q, 2.6)
    for i in range(11):
        a = -HAND_START + i * 2 * HAND_START / 10
        r2 = R + (0.0032 if i in (0, 5, 10) else 0.0020) * s
        c.line((cx + R * math.sin(a), cy - R * math.cos(a)), (cx + r2 * math.sin(a), cy - r2 * math.cos(a)), 3.4 if i in (0, 5, 10) else 2.4)
    th = 0.0040 * s
    draw_text(c, 'SHUT', cx - 0.0335 * s, cy - 0.0030 * s, th)
    draw_text(c, 'OPEN', cx + 0.0335 * s, cy - 0.0030 * s, th)
    # the maker's plate
    x0, y0, w, h = maker
    th = 0.0062 * s
    draw_text(c, 'O . M . FECIT', x0 + w / 2, y0 + h / 2 + th / 2, th)
    return [c.save('T_BackPlates'), round(float(c.img.mean()), 4)]


def paint_perlage():
    """Overlapping spots of circular graining, as a normal map (red and green; blue stays empty: nothing is cut)."""
    Wp, Hp = PERLAGE_TEX
    sx, sy = Wp / OPEN_W, Hp / OPEN_H
    Hm = np.full((Hp, Wp), 0.5, np.float32)
    pitch, R, period = 0.0074, 0.0064, 0.00105
    rng = np.random.default_rng(7)
    rows = int(OPEN_H / (pitch * 0.866)) + 4
    cols = int(OPEN_W / pitch) + 4
    n = 0
    for j in range(rows):
        y = OPEN_H + pitch - j * pitch * 0.866            # from the top down, each row lapping the one above
        for i in range(cols):
            x = -pitch + i * pitch + (pitch / 2 if j % 2 else 0.0)
            x0, x1 = max(0, int((x - R) * sx)), min(Wp, int((x + R) * sx) + 2)
            r0, r1 = max(0, int((OPEN_H - y - R) * sy)), min(Hp, int((OPEN_H - y + R) * sy) + 2)
            if x1 <= x0 or r1 <= r0:
                continue
            Y, X = np.mgrid[r0:r1, x0:x1].astype(np.float32)
            rho = np.hypot((X + 0.5) / sx - x, (OPEN_H - (Y + 0.5) / sy) - y)
            m = rho < R
            h = 0.5 + 0.5 * np.cos(rho / period * math.tau + rng.uniform(0, math.tau)) * (0.75 + 0.25 * rng.uniform())
            Hm[r0:r1, x0:x1][m] = h[m]
            n += 1
    g = np.exp(-0.5 * (np.arange(-2, 3) / 0.8) ** 2); g /= g.sum()
    Hm = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 1, Hm)
    Hm = np.apply_along_axis(lambda r: np.convolve(r, g, mode='same'), 0, Hm)
    gy, gx = np.gradient(Hm)
    k = 1.5
    nx, ny = np.clip(-gx * k, -0.6, 0.6), np.clip(-gy * k * sy / sx, -0.6, 0.6)
    nn = np.sqrt(nx * nx + ny * ny + 1.0)
    rgba = np.zeros((Hp, Wp, 4), np.float32)
    rgba[..., 0] = nx / nn * 0.5 + 0.5
    rgba[..., 1] = ny / nn * 0.5 + 0.5
    rgba[..., 3] = 1.0
    im = D.images.new('_T_Perlage', Wp, Hp, alpha=False, is_data=True)
    im.pixels.foreach_set(rgba[::-1].ravel())
    path = os.path.join(EXPORT, 'T_Perlage.png')
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    D.images.remove(im)
    return [path, n, round(float(np.abs(nx).mean()), 4)]


# ------------------------------------------------------------------------------------------ the back face
def prepare_back():
    """Open the back wall and clear its raised panel. The meshes as they were go to the Archive collection."""
    out = {}
    if archive('FieldPanels', SUF):
        ob = D.objects['FieldPanels']; me = ob.data
        D.objects.remove(ob, do_unlink=True)
        if me.users == 0:
            D.meshes.remove(me)
        out['field_panel'] = 'removed'
    if archive('Walls', SUF):
        walls = D.objects['Walls']
        cut = D.objects.new('_cut', box(OPEN_W + 0.002, 0.05, OPEN_H + 0.002, (0, W - 0.005, YB)))
        bpy.context.scene.collection.objects.link(cut)
        mod = walls.modifiers.new('_cut', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'; mod.object = cut; mod.solver = 'EXACT'
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        new = D.meshes.new_from_object(walls.evaluated_get(dg))
        walls.modifiers.remove(mod)
        cm = cut.data; D.objects.remove(cut, do_unlink=True); D.meshes.remove(cm)
        old = walls.data; old.name = '_walls_old'
        new.name = 'Walls'
        for i in reversed(range(len(new.materials))):
            if new.materials[i] is None:
                new.materials.pop(index=i)
        walls.data = new
        if old.users == 0:
            D.meshes.remove(old)
        shade(new, 40.0); box_uv(new, UV_WOOD)
        out['walls_polys'] = len(new.polygons)
    return out


def build_door(s):
    """One door, shut, in face-local coordinates. s = +1 is the door on the viewer's right. Returns its part names."""
    tag = 'Back_Door%s_' % ('R' if s > 0 else 'L')
    cx = s * (0.0005 + DOOR_W / 2)
    thick = DOOR_FRONT - DOOR_BACK
    slab = moved(plate([rect(DOOR_W, DOOR_H, cx, YB)], thick, 0.0008), T((0, 0, DOOR_BACK)))
    put(tag + 'Panel', slab, 'Back', ['M_Walnut'], FACE_B, UV_WOOD)
    mould = moved(plate([rect(0.118, 0.150, cx, YB), rect(0.105, 0.137, cx, YB)], 0.0024, 0.0010), T((0, 0, DOOR_FRONT)))
    put(tag + 'Mould', mould, 'Back', ['M_Ebony'], FACE_B, UV_WOOD)

    brass = []
    # the star on the front: two eight-point stars and a boss
    brass.append(moved(plate([star(cx, YB, 0.026, 0.0128)], 0.0011, 0.00015), T((0, 0, DOOR_FRONT))))
    brass.append(moved(plate([star(cx, YB, 0.0155, 0.0082, rot=math.pi / 2 + math.pi / 8)], 0.0019, 0.0002), T((0, 0, DOOR_FRONT))))
    brass.append(moved(lathe([(0, 0.0034), (0.0016, 0.0031), (0.0028, 0.0022), (0.0032, 0.0), (0, 0.0)], 20), T((cx, YB, DOOR_FRONT))))
    # two strap hinges: the strap, the block that lifts it to the pin, the middle knuckle, two screws
    for yc in (YB - 0.058, YB + 0.058):
        hx = HINGE_X
        strap = [(hx - 0.0100, -0.0060), (hx - 0.0320, -0.0048), (hx - 0.0400, -0.0062), (hx - 0.0450, -0.0030), (hx - 0.0520, 0.0),
                 (hx - 0.0450, 0.0030), (hx - 0.0400, 0.0062), (hx - 0.0320, 0.0048), (hx - 0.0100, 0.0060)]
        brass.append(moved(plate([[(s * x, yc + y) for x, y in strap]], 0.0016, 0.0004), T((0, 0, DOOR_FRONT))))
        block = [(hx - 0.0125, 0.0052), (hx + 0.0005, 0.0052), (hx + 0.0005, HINGE_Z), (hx - 0.0025, HINGE_Z + 0.0020), (hx - 0.0085, 0.0072), (hx - 0.0125, 0.0058)]
        blk = plate([[(s * x, z) for x, z in block]], 0.0120, 0.0003)
        brass.append(moved(blk, T((0, yc + 0.0060, 0)) @ XZ))
        brass.append(moved(cyl(0.0036, 0.0135, 20, -0.00675), T((s * hx, yc, HINGE_Z)) @ UPY))
        for dx in (0.019, 0.036):
            brass.append(moved(lathe([(0, 0.0009), (0.0010, 0.0008), (0.0017, 0.0), (0, 0.0)], 12), T((s * (hx - dx), yc, DOOR_FRONT + 0.0016))))
    if s > 0:    # the astragal that covers the meeting of the doors
        brass.append(moved(plate([rect(0.006, DOOR_H, 0.0, YB)], 0.004, 0.0016), T((0, 0, DOOR_FRONT))))
    # inside: a night sky in enamel, edged with a brass line and set with small stars
    lw, lh = DOOR_W - 0.016, DOOR_H - 0.016
    bm = bmesh.new()
    vs = [bm.verts.new((cx + sx * lw / 2, YB + sy * lh / 2, DOOR_BACK - 0.0002)) for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    bm.faces.new(vs)
    lining = D.meshes.new('_lining'); bm.to_mesh(lining); bm.free()
    face_toward(lining, (cx, YB, -1.0))
    put(tag + 'Lining', lining, 'Back', ['M_Enamel'], FACE_B, smooth=None)
    brass.append(moved(plate([rect(lw + 0.003, lh + 0.003, cx, YB), rect(lw, lh, cx, YB)], 0.0006, 0.0002), T((0, 0, DOOR_BACK - 0.0007))))
    rng = np.random.default_rng(11 if s > 0 else 23)
    placed, loops = [], []
    while len(placed) < 13:
        R = float(rng.choice((0.0022, 0.0028, 0.0036, 0.0048, 0.0062), p=(0.3, 0.3, 0.2, 0.12, 0.08)))
        x = cx + float(rng.uniform(-lw / 2 + 0.01, lw / 2 - 0.01)); y = YB + float(rng.uniform(-lh / 2 + 0.01, lh / 2 - 0.01))
        if all(math.hypot(x - px, y - py) > R + pr + 0.006 for px, py, pr in placed):
            placed.append((x, y, R))
            loops.append(star(x, y, R, R * 0.36, n=4 if R < 0.004 else 8, rot=math.pi / 2 + float(rng.uniform(-0.15, 0.15))))
    brass.append(moved(plate(loops, 0.0005, 0.00015), T((0, 0, DOOR_BACK - 0.0007))))
    put(tag + 'Brass', join(brass), 'Back', ['M_Brass'], FACE_B)
    return [tag + n for n in ('Panel', 'Mould', 'Lining', 'Brass')]


def build_back():
    out = {}
    cen = train_centres()
    ph = train_phases(cen)
    at = lambda name, z=TRAIN_Z: T((cen[name][0], YB + cen[name][1], z))

    # ebony frame, the walls of the cavity, the perlage plate
    put('Back_Frame', plate([rect(0.33, 0.186, 0, YB), rect(OPEN_W, OPEN_H, 0, YB)], 0.005, 0.0012), 'Back', ['M_Ebony'], FACE_B, UV_WOOD)
    cav = box(OPEN_W, OPEN_H, CAV_D, (0, YB, -CAV_D / 2))
    bm = bmesh.new(); bm.from_mesh(cav)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.5], context='FACES')
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(cav); bm.free()
    put('Back_Cavity', cav, 'Back', ['M_Ebony'], FACE_B, UV_WOOD, smooth=None)
    bm = bmesh.new()
    vs = [bm.verts.new((sx * OPEN_W / 2, YB + sy * OPEN_H / 2, -CAV_D)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs)
    bp = D.meshes.new('_bp'); bm.to_mesh(bp); bm.free()
    face_toward(bp, (0, YB, 1.0))
    planar_uv(bp, lambda co: ((co.x + OPEN_W / 2) / OPEN_W, (co.y - (YB - OPEN_H / 2)) / OPEN_H))
    put('Back_Plate', bp, 'Back', ['M_Perlage'], FACE_B, uv=None, smooth=None)

    blued, slots, brass, steel, garnet = [], [], [], [], []
    def add_screw(x, y, z, r, turn):
        h, sl = screw(r, turn)
        blued.append(moved(h, T((x, y, z)))); slots.append(moved(sl, T((x, y, z))))
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        add_screw(sx * 0.147, YB + sy * 0.076, -CAV_D, 0.0028, 0.4 + i * 1.1)

    # the fixed halves of the hinges: a leaf on the frame, the top and bottom knuckles, the pin's ends
    for s in (-1, 1):
        for yc in (YB - 0.058, YB + 0.058):
            brass.append(moved(plate([rect(0.0062, 0.031, s * (HINGE_X + 0.0030), yc, 0.001)], 0.0012, 0.0003), T((0, 0, 0.005))))
            for d in (-1, 1):
                brass.append(moved(cyl(0.0036, 0.0078, 20, -0.0039), T((s * HINGE_X, yc + d * 0.0111, HINGE_Z)) @ UPY))
                tip = lathe([(0, 0.0), (0.0022, 0.0), (0.0026, 0.0006), (0.0018, 0.0016), (0, 0.0022)], 16)
                brass.append(moved(tip, T((s * HINGE_X, yc + d * 0.0150, HINGE_Z)) @ (UPY if d > 0 else UPY @ Matrix.Rotation(math.pi, 4, 'X'))))

    # every wheel's spindle and its seat on the plate
    for name in TEETH:
        top = 0.0048 if name in 'AB' else 0.0025
        sp = lathe([(0, -0.0105), (0.0021, -0.0105), (0.0021, top - 0.0006), (0.0015, top), (0, top)], 16)
        steel.append(moved(sp, at(name)))
        brass.append(moved(lathe([(0.0021, 0.0030), (0.0042, 0.0030), (0.0052, 0.0020), (0.0058, 0.0), (0.0021, 0.0)], 24), at(name, TRAIN_Z - 0.0105)))

    # the bridge over the idler: two pillars, two screws, a jewel for the spindle
    BR = rad(80); bx, by = math.cos(BR), math.sin(BR); half = 0.043
    mx, my = cen['M'][0], YB + cen['M'][1]
    brass.append(moved(plate([rect(2 * half + 0.009, 0.009, 0, 0, 0.0043)], 0.0018, 0.0004), T((mx, my, TRAIN_Z + 0.0039)) @ Matrix.Rotation(BR, 4, 'Z')))
    for d in (-1, 1):
        px, py = mx + d * half * bx, my + d * half * by
        brass.append(moved(lathe([(0, 0), (0.0036, 0), (0.0036, 0.0008), (0.0028, 0.0014), (0.0028, 0.0136), (0.0033, 0.0144), (0, 0.0144)], 20), T((px, py, TRAIN_Z - 0.0105))))
        add_screw(px, py, TRAIN_Z + 0.0057, 0.0022, 0.7 + d)
    st, gn = jewel(TRAIN_Z + 0.0057)
    brass.append(moved(st, T((mx, my, 0)))); garnet.append(moved(gn, T((mx, my, 0))))

    # the pawl's post
    pwx, pwy = cen['D'][0] + PAWL_AT[0], YB + cen['D'][1] + PAWL_AT[1]
    steel.append(moved(lathe([(0, 0), (0.0030, 0), (0.0030, 0.0008), (0.0019, 0.0014), (0.0019, 0.0108), (0, 0.0108)], 16), T((pwx, pwy, TRAIN_Z - 0.0105))))

    # the two small plates, their pins, the hand's post
    s_tex, tell_px, maker_px = plate_regions()
    tw, th = PLATES_TEX
    for name, (pw, phh, pcx, pcy), reg, mat in (('Back_TellTale', TELL, tell_px, 'M_TellTale'), ('Back_MakerPlate', MAKER, maker_px, 'M_MakerPlate')):
        me = moved(plate([rect(pw, phh, pcx, YB + pcy, 0.0022)], 0.0012, 0.0003), T((0, 0, -CAV_D)))
        x0, y0 = reg[0], reg[1]
        left, topy = pcx - pw / 2, YB + pcy + phh / 2
        planar_uv(me, lambda co, left=left, topy=topy, x0=x0, y0=y0: ((x0 + (co.x - left) * s_tex) / tw, 1.0 - (y0 + (topy - co.y) * s_tex) / th))
        put(name, me, 'Back', [mat], FACE_B, uv=None)
        for sx in (-1, 1):
            brass.append(moved(lathe([(0, 0.0007), (0.0007, 0.0006), (0.0011, 0.0), (0, 0.0)], 10), T((pcx + sx * (pw / 2 - 0.0035), YB + pcy + (phh / 2 - 0.0035 if name == 'Back_TellTale' else 0.0), -CAV_D + 0.0012))))
    hx, hy = HAND_AT[0], YB + HAND_AT[1]
    steel.append(moved(cyl(0.0012, 0.0030, 12), T((hx, hy, -CAV_D + 0.0012))))

    put('Back_Brass', join(brass), 'Back', ['M_Brass'], FACE_B)
    put('Back_Steel', join(steel), 'Back', ['M_Steel'], FACE_B)
    put('Back_Blued', join(blued), 'Back', ['M_Blued'], FACE_B)
    put('Back_Slots', join(slots), 'Back', ['M_Ink'], FACE_B, smooth=None)
    put('Back_Garnet', join(garnet), 'Back', ['M_Garnet'], FACE_B)
    fixed = ['Back_Frame', 'Back_Cavity', 'Back_Plate', 'Back_TellTale', 'Back_MakerPlate', 'Back_Brass', 'Back_Steel', 'Back_Blued', 'Back_Slots', 'Back_Garnet']

    # the three wheels that are already in place; each object sits at its centre, turned to its place in the train
    wheels = {}
    for name, spokes in (('D', 5), ('M', 5), ('E', 5)):
        web, collar = gear(TEETH[name], spokes)
        parts = [('Web', web, ['M_Brass']), ('Collar', collar, ['M_Brass'])]
        if name == 'D':     # the square the crank fits
            parts.append(('Square', box(0.0056, 0.0056, 0.009, (0, 0, 0.0036 + 0.0045)), ['M_Steel']))
        if name == 'E':
            st, gn = jewel(0.0036)
            parts += [('Setting', st, ['M_Brass']), ('Jewel', gn, ['M_Garnet'])]
        names = []
        for pn, me, mats in parts:
            ob = put('Train_%s_%s' % (name, pn), me, 'Back', mats, uv=UV_METAL, smooth=None if pn == 'Square' else 40.0)
            ob.matrix_world = FACE_B @ at(name) @ Matrix.Rotation(ph[name], 4, 'Z')
            names.append(ob.name)
        wheels[name] = names

    # the pawl, its nose between two teeth of the first wheel
    L = math.hypot(*PAWL_AT) - (MOD * TEETH['D'] / 2 - 0.0026)
    nose = [(0.0036 * math.cos(a), 0.0036 * math.sin(a)) for a in (rad(55 + i * 250 / 20) for i in range(21))] + [(L - 0.0050, -0.0019), (L, -0.0004), (L - 0.0046, 0.0015)]
    pawl = moved(plate([nose, circle(0.0012, 12)], 0.0016, 0.0003), T((0, 0, 0.0002)))
    hd, sl = screw(0.0021, 0.3)
    aim = math.atan2(-PAWL_AT[1], -PAWL_AT[0])
    pw_names = []
    for pn, me, mats in (('Arm', pawl, ['M_Steel']), ('Screw', moved(hd, T((0, 0, 0.0018))), ['M_Blued']), ('Slot', moved(sl, T((0, 0, 0.0018))), ['M_Ink'])):
        ob = put('Train_Pawl_' + pn, me, 'Back', mats)
        ob.matrix_world = FACE_B @ T((pwx, pwy, TRAIN_Z)) @ Matrix.Rotation(aim, 4, 'Z')
        pw_names.append(ob.name)

    # the tell-tale's hand: drawn pointing up, shown at SHUT
    needle = [(-0.0008, 0.0), (-0.0003, 0.0190), (0.0, 0.0205), (0.0003, 0.0190), (0.0008, 0.0), (0.0006, -0.0045), (-0.0006, -0.0045)]
    hand = join([moved(plate([needle], 0.0006, 0.0002), T((0, 0, 0.0030))), moved(lathe([(0, 0.0046), (0.0013, 0.0044), (0.0021, 0.0036), (0.0021, 0.0028), (0, 0.0028)], 16), T((0, 0, 0)))])
    ob = put('Train_Hand', hand, 'Back', ['M_Blued'])
    ob.matrix_world = FACE_B @ T((hx, hy, -CAV_D + 0.0012)) @ Matrix.Rotation(HAND_START, 4, 'Z')

    doors = {'L': build_door(-1), 'R': build_door(1)}
    out['centres'] = {k: [round(v[0], 4), round(v[1], 4)] for k, v in cen.items()}
    out['phases_deg'] = {k: round(math.degrees(v), 3) for k, v in ph.items()}
    out['extent'] = extent(fixed + sum(wheels.values(), []) + pw_names + ['Train_Hand'] + doors['L'] + doors['R'])
    out['groups'] = {'fixed': fixed, 'wheels': wheels, 'pawl': pw_names, 'doors': doors}
    return out


# ------------------------------------------------------------------------------------------------ export
def scene_pt(x, y, z):
    v = FACE_B @ Vector((x, y, z))
    return Vector((v.x, v.y, v.z))


def units():
    cen = train_centres()
    names = lambda prefix: [o.name for o in D.collections['Back'].objects if o.name.startswith(prefix)]
    u = {
        'SM_Lid': ([o.name for o in D.collections['Lid'].objects if not o.name.startswith('Maze_')], Vector((0, 0, 0.33)), None),
        'SM_Maze_Tray': (TRAY, Vector((0, 0, PIVOT_Z)), None),
        'SM_Maze_Ball': (['Maze_Ball'], Vector((START[0] * math.cos(rad(START[1])), START[0] * math.sin(rad(START[1])), PIVOT_Z + BALL_R)), None),
        'SM_Maze_Glass': (['Maze_Glass'], Vector((0, 0, 0.33)), None),
        'SM_Casket_Body': ([o.name for o in D.collections['Casket'].objects], Vector((0, 0, 0)), None),
        'SM_Back_Fixed': (['Back_Frame', 'Back_Cavity', 'Back_Plate', 'Back_TellTale', 'Back_MakerPlate', 'Back_Brass', 'Back_Steel', 'Back_Blued', 'Back_Slots', 'Back_Garnet'], Vector((0, 0, 0)), None),
        'SM_Back_DoorL': (names('Back_DoorL_'), scene_pt(-HINGE_X, YB, HINGE_Z), None),
        'SM_Back_DoorR': (names('Back_DoorR_'), scene_pt(HINGE_X, YB, HINGE_Z), None),
        'SM_Train_Pawl': (names('Train_Pawl_'), scene_pt(cen['D'][0] + PAWL_AT[0], YB + cen['D'][1] + PAWL_AT[1], TRAIN_Z), None),
        # the hand is exported pointing straight up; the game turns it
        'SM_Train_Hand': (['Train_Hand'], Vector((0, 0, 0)), ROT_B),
    }
    for k in TEETH:      # A and B are the two loose wheels, there once train_wheels.py has been run
        if names('Train_%s_' % k):
            u['SM_Train_' + k] = (names('Train_%s_' % k), scene_pt(cen[k][0], YB + cen[k][1], TRAIN_Z), None)
    return u


def export_units(only=None):
    scene = bpy.context.scene
    tmp = D.collections.new('_export'); scene.collection.children.link(tmp)
    win = bpy.context.window_manager.windows[0]
    info = {}
    for uname, (members, pivot, matrix) in units().items():
        if only and uname not in only:
            continue
        copies = []
        for n in members:
            o = D.objects[n]
            c = o.copy(); c.data = o.data.copy(); tmp.objects.link(c)
            c.data.transform(matrix if matrix is not None else c.matrix_world)
            c.matrix_world = Matrix.Identity(4)
            c.data.transform(T(-pivot))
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

    cen = train_centres(); ph = train_phases(cen)
    mp = os.path.join(EXPORT, 'manifest.json')
    man = json.load(open(mp))
    man['units'].update(info)
    lay = layout()
    man['maze'] = {
        'frame': 'the tray\'s plane: metres, x and y as in the Blender scene, origin at the pivot',
        'pivot': [0, 0, PIVOT_Z], 'max_tilt': MAX_TILT,
        'ball_r': BALL_R, 'ball_start': [START[0] * math.cos(rad(START[1])), START[0] * math.sin(rad(START[1]))],
        'hole_r': HOLE_R, 'outer_r': OUTER_IN, 'wall_half': WALL_HALF, 'post_r': POST_R,
        'arcs': [[round(v, 5) for v in a] for a in lay['arcs']],
        'posts': [[round(v, 5) for v in p] for p in lay['posts']],
        'spokes': [[round(v, 5) for v in s] for s in lay['spokes']],
        'glass': {'r': 0.117, 'z': LID_TOP + GLASS_LIFT},
        'made_by': 'blender/tools/maze_and_back.py',
    }
    pt = lambda x, y, z: [round(v, 5) for v in scene_pt(x, y, z)]
    man['back'] = {
        'frame': 'back face: x to the viewer\'s right, y up, z out; scene = (-x, 0.19 + z, y)',
        'opening': [OPEN_W, OPEN_H], 'middle': pt(0, YB, 0), 'depth': CAV_D, 'train_plane_depth': -TRAIN_Z,
        'hinges': {'L': pt(-HINGE_X, YB, HINGE_Z), 'R': pt(HINGE_X, YB, HINGE_Z)},
        'astragal_on': 'R', 'door_swing': [0.0, 2.0, 1.9],
        'train': {k: {'teeth': TEETH[k], 'centre': pt(cen[k][0], YB + cen[k][1], TRAIN_Z), 'phase_deg': round(math.degrees(ph[k]), 4),
                      'fitted': k in 'DME'} for k in TEETH},
        'module': MOD,
        'pawl': pt(cen['D'][0] + PAWL_AT[0], YB + cen['D'][1] + PAWL_AT[1], TRAIN_Z),
        'hand': {'pivot': pt(HAND_AT[0], YB + HAND_AT[1], -CAV_D + 0.0012), 'start_rad': HAND_START,
                 'turn': 'positive angles turn the hand anticlockwise as the viewer sees it; +1 is SHUT, -1 is OPEN'},
        'masks': {'M_Perlage': 'T_Perlage.png', 'M_TellTale': 'T_BackPlates.png', 'M_MakerPlate': 'T_BackPlates.png'},
        'made_by': 'blender/tools/maze_and_back.py',
    }
    json.dump(man, open(mp, 'w'), indent=1)
    return info


def preview(path, loc, target, lens=50, size=(1280, 720)):
    """A quick Workbench picture from a throw-away camera, to check shapes."""
    sc = bpy.context.scene
    cam = D.cameras.new('_pv'); ob = D.objects.new('_pv', cam); sc.collection.objects.link(ob)
    cam.lens = lens; cam.clip_start = 0.01
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    keep = (sc.render.engine, sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath, sc.render.resolution_percentage)
    sh = sc.display.shading
    keep_sh = (sh.light, sh.color_type, sh.show_cavity, sh.show_shadows)
    try:
        sc.render.engine = 'BLENDER_WORKBENCH'; sc.camera = ob
        sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = False
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    finally:
        sc.render.engine, sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath, sc.render.resolution_percentage = keep
        sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = keep_sh
        D.objects.remove(ob, do_unlink=True); D.cameras.remove(cam)
    return path


def build_all():
    return {'materials': make_materials(), 'plates': paint_plates(), 'perlage': paint_perlage(), 'maze': build_maze(),
            'body': prepare_back(), 'back': build_back()}
