# Vesper, the Godot build: the reading glass beside the letter becomes a pair of reading spectacles.
#
# An astronomer's own: round lenses in aged brass wire, an arched bridge, and straight temples that end in
# small rings, folded behind the lenses. They lie face up on the leather, along the letter's right edge.
# The magnifying glass they replace is kept in the Archive collection as Glass_*_pre_godot.
#
# Run inside Blender with vesper.blend open. Safe to run again: it rebuilds the spectacles in place.
import bpy, bmesh, math
from mathutils import Vector, Matrix

D = bpy.data

AT = (0.502, -0.185, 0.0017)                # where they lie, world metres (on the leather)
TURN = math.radians(76.0)                   # their long axis runs along the letter's edge
LENS_R = 0.0190                             # a lens, metres
HALF_GAP = 0.0258                           # from the middle of the bridge to the middle of a lens
WIRE = 0.0011                               # the rim's wire, radius
RIM_Z = 0.0050                              # the rims rest on the folded temples
OLD = ('Glass_Lens', 'Glass_Rim', 'Glass_Handle')


def tube(bm, pts, r, closed=False, sides=10):
    """A round wire along a path that stays near the horizontal."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (closed or i > 0) else p
        b = pts[(i + 1) % n] if (closed or i < n - 1) else p
        t = (b - a).normalized()
        side = t.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        up = side.cross(t).normalized()
        rings.append([bm.verts.new(p + (side * math.cos(k) + up * math.sin(k)) * r)
                      for k in (2 * math.pi * j / sides for j in range(sides))])
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(sides):
            f = bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
            f.smooth = True
    if not closed:
        bm.faces.new(reversed(rings[0])); bm.faces.new(rings[-1])


def circle(c, r, n=64):
    return [c + Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) * r for i in range(n)]


def finish(name, bm, mat):
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 18.0 + 0.5, (l.vert.co.y + l.vert.co.z) * 18.0 + 0.5)
    old = D.objects.get(name)
    if old:
        D.objects.remove(old, do_unlink=True)
    me = D.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(D.materials[mat])
    ob = D.objects.new(name, me)
    D.collections['Props'].objects.link(ob)
    ob.location = AT
    ob.rotation_euler = (0, 0, TURN)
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

    # the frame: two rims, the bridge between them, a hinge block at each temple
    bm = bmesh.new()
    for s in (-1, 1):
        c = Vector((s * HALF_GAP, 0, RIM_Z))
        tube(bm, circle(c, LENS_R + WIRE * 0.6), WIRE, closed=True)
        hx = s * (HALF_GAP + LENS_R + WIRE + 0.0012)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((hx, 0, RIM_Z - 0.0006)) @ Matrix.Diagonal((0.0034, 0.0030, 0.0036, 1)))
    inner = HALF_GAP - LENS_R - WIRE * 0.6
    arch = [Vector((-(inner + 0.0012) * math.cos(t), 0.0045 + 0.0062 * math.sin(t), RIM_Z + 0.0012 * math.sin(t)))
            for t in (math.pi * i / 16 for i in range(17))]
    tube(bm, arch, 0.00095)
    out = {'frame': finish('Spec_Frame', bm, 'M_BrassAged')}

    # the temples, folded: each runs from its hinge across the back of both lenses and ends in a ring
    bm = bmesh.new()
    for s, z, y0, y1 in ((1, 0.0010, 0.0012, -0.0048), (-1, 0.0030, -0.0012, 0.0052)):
        x0 = s * (HALF_GAP + LENS_R + WIRE + 0.0012)
        x1 = -s * (HALF_GAP + 0.0085)
        a = Vector((x0, y0, RIM_Z - 0.0012)); b = Vector((x0 - s * 0.004, y0, z)); e = Vector((x1, y1, z))
        tube(bm, [a, b] + [b.lerp(e, i / 8) for i in range(1, 9)], 0.00085)
        ring_c = e + (e - b).normalized() * 0.0040
        tube(bm, circle(ring_c, 0.0034, 28), 0.00075, closed=True, sides=8)
    out['temples'] = finish('Spec_Temples', bm, 'M_BrassAged')

    # the lenses
    bm = bmesh.new()
    for s in (-1, 1):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=56, radius1=LENS_R, radius2=LENS_R, depth=0.0011,
                              matrix=Matrix.Translation((s * HALF_GAP, 0, RIM_Z)))
    out['lenses'] = finish('Spec_Lenses', bm, 'M_ReadingGlass')
    out['archived'] = [o.name for o in D.collections['Archive'].objects if o.name.startswith('Glass_')]
    return out


result = run()
