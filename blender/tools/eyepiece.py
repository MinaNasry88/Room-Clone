# Vesper, the Godot build: the Vesper Glass in the cupboard becomes an eyepiece.
#
# The hand glass with its ebony handle is replaced by an astronomer's eyepiece of the casket's own make: a
# short brass barrel with a knurled band, an ebony cup for the eye, a belled front holding the blue glass,
# and a small ring to hang it by. It stands on its cup on a small brass tray in the cupboard, glass upward.
# The hand glass is kept in the Archive collection as Glass_Niche*_pre_godot.
#
# Run inside Blender with vesper.blend open. Safe to run again: it rebuilds the eyepiece in place.
import bpy, bmesh, math
from mathutils import Vector, Matrix

D = bpy.data

LENGTH = 0.040                              # eye end to glass end, along the barrel
STAND_TOP = 0.166                           # the top of the little stand already in the cupboard
TRAY = 0.0012                               # the tray's floor above the stand
AT = (0.154, -0.042, STAND_TOP + TRAY + LENGTH / 2)   # the middle of the barrel, world metres
OLD = ('Glass_NicheRim', 'Glass_NicheHandle', 'Glass_NicheLens')
H = LENGTH / 2


def lathe(bm, outline, sides=64, closed=False):
    """The outline [(r, z), ...] turned about +Z. A closed outline makes a ring."""
    rings = []
    for r, z in outline:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                          for a in (2 * math.pi * j / sides for j in range(sides))])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for j in range(sides):
            k = (j + 1) % sides
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                f = bm.faces.new((a[0], b[j], b[k]))
            elif len(b) == 1:
                f = bm.faces.new((a[j], a[k], b[0]))
            else:
                f = bm.faces.new((a[j], a[k], b[k], b[j]))
            f.smooth = True


def torus(bm, R, r, at, axis='Y', arc=(0.0, 2 * math.pi), major=40, minor=10):
    """A ring of wire. axis is the ring's own axis; arc limits it to part of a turn."""
    full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    n = major if full else major + 1
    rings = []
    for i in range(n):
        u = arc[0] + (arc[1] - arc[0]) * i / major
        ring = []
        for j in range(minor):
            v = 2 * math.pi * j / minor
            rad, off = R + r * math.cos(v), r * math.sin(v)
            if axis == 'Y':
                p = Vector((rad * math.cos(u), off, rad * math.sin(u)))
            else:                                   # 'Z'
                p = Vector((rad * math.cos(u), rad * math.sin(u), off))
            ring.append(bm.verts.new(p + Vector(at)))
        rings.append(ring)
    for i in range(n if full else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(minor):
            f = bm.faces.new((a[j], a[(j + 1) % minor], b[(j + 1) % minor], b[j]))
            f.smooth = True
    if not full:
        bm.faces.new(rings[0]); bm.faces.new(reversed(rings[-1]))


def knurl(bm, r, z0, z1, teeth=96, depth=0.00035):
    """A band of fine ridges round the barrel."""
    ring = []
    for j in range(teeth * 2):
        a = math.pi * j / teeth
        rr = r + (depth if j % 2 == 0 else 0.0)
        ring.append((bm.verts.new((rr * math.cos(a), rr * math.sin(a), z0)),
                     bm.verts.new((rr * math.cos(a), rr * math.sin(a), z1))))
    for j in range(len(ring)):
        a, b = ring[j], ring[(j + 1) % len(ring)]
        bm.faces.new((a[0], b[0], b[1], a[1]))
    bm.faces.new([p[0] for p in reversed(ring)]); bm.faces.new([p[1] for p in ring])


def finish(name, bm, mat, world):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (math.atan2(c.y, c.x) / (2 * math.pi) + 0.5, c.z * 20.0 + 0.5)
    old = D.objects.get(name)
    if old:
        D.objects.remove(old, do_unlink=True)
    me = D.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(D.materials[mat])
    ob = D.objects.new(name, me)
    D.collections['Lock'].objects.link(ob)
    ob.matrix_world = world
    return len(me.vertices)


def archive(name):
    ob = D.objects.get(name)
    if not ob:
        return
    for c in list(ob.users_collection): c.objects.unlink(ob)
    D.collections['Archive'].objects.link(ob)
    ob.name = name + '_pre_godot'
    ob.hide_render = True; ob.hide_viewport = True


def run():
    for n in OLD:
        archive(n)
    # the eyepiece's own space: +Z runs along the barrel from the eye to the glass; it stands upright, its
    # hanging ring (on its -X side) turned to the viewer's left
    world = Matrix.Translation(AT) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    counts = {}

    bm = bmesh.new()                                    # barrel, bell and bezel: one brass turning
    lathe(bm, [
        (0.0108, -H + 0.0075), (0.0126, -H + 0.0075), (0.0126, -H + 0.0105), (0.0120, -H + 0.0112),
        (0.0120, -H + 0.0128), (0.0126, -H + 0.0135), (0.0126, -H + 0.0215), (0.0120, -H + 0.0222),
        (0.0120, H - 0.0118), (0.0128, H - 0.0108), (0.0150, H - 0.0074), (0.0176, H - 0.0052),
        (0.0186, H - 0.0044), (0.0190, H - 0.0030), (0.0190, H - 0.0008), (0.0183, H),
        (0.0166, H), (0.0160, H - 0.0010), (0.0160, H - 0.0032), (0.0108, H - 0.0060),
    ], closed=True)
    knurl(bm, 0.0127, -H + 0.0140, -H + 0.0210)
    # a ring to hang it by, standing on a small boss on top of the barrel (on the barrel's -X side)
    lathe_boss = [(0.0, 0.0), (0.0022, 0.0), (0.0022, 0.0016), (0.0014, 0.0024), (0.0, 0.0024)]
    boss = bmesh.new()
    lathe(boss, lathe_boss, sides=16)
    to_top = Matrix.Translation((-0.0119, 0.0, H - 0.0150)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
    boss.transform(to_top)
    tmp = D.meshes.new('tmp_boss'); boss.to_mesh(tmp); boss.free()
    bm.from_mesh(tmp); D.meshes.remove(tmp)
    torus(bm, 0.0036, 0.0007, (-0.0119 - 0.0056, 0.0, H - 0.0150), axis='Y', major=28, minor=8)
    counts['Eyepiece_Brass'] = finish('Eyepiece_Brass', bm, 'M_Brass', world)

    bm = bmesh.new()                                    # the cup for the eye
    lathe(bm, [
        (0.0108, -H + 0.0080), (0.0100, -H + 0.0030), (0.0128, -H + 0.0004), (0.0150, -H),
        (0.0166, -H + 0.0006), (0.0170, -H + 0.0018), (0.0150, -H + 0.0046), (0.0132, -H + 0.0080),
    ], closed=True)
    counts['Eyepiece_Cup'] = finish('Eyepiece_Cup', bm, 'M_Ebony', world)

    bm = bmesh.new()                                    # the glass, a little domed
    lathe(bm, [(0.0, H - 0.0010), (0.0080, H - 0.0013), (0.0130, H - 0.0019), (0.0161, H - 0.0027),
               (0.0161, H - 0.0034), (0.0, H - 0.0034)], sides=48)
    counts['Eyepiece_Lens'] = finish('Eyepiece_Lens', bm, 'M_Glass', world)

    # the tray it stands on, on the cupboard's own stand
    bm = bmesh.new()
    lathe(bm, [(0.0, 0.0), (0.0172, 0.0), (0.0182, 0.0008), (0.0182, 0.0024), (0.0170, 0.0024),
               (0.0164, TRAY), (0.0, TRAY)], sides=48)
    rest = Matrix.Translation((AT[0], AT[1], STAND_TOP))
    counts['Eyepiece_Rest'] = finish('Eyepiece_Rest', bm, 'M_Brass', rest)

    return {'made': counts, 'archived': [n for n in OLD if D.objects.get(n + '_pre_godot')]}


result = run()
