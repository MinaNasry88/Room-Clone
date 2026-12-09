# Run inside Blender (vesper.blend), for the Godot build. Rewrites the letter as a proper letter in a pen
# hand: a place-and-date line, a salutation, the body across the whole page, a signature and the postscript.
# The signs only the Vesper Glass shows move to the blank band under the signature, and the reading glass
# moves off the writing to lie beside the page. The old objects are kept in the Archive collection.
# Everything is in the letter's local frame, centimetres: x along the handwriting, y up the page, 21 x 14.8.
import bpy, math, os, runpy
from mathutils import Vector, Matrix

D = bpy.data
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'godot', 'assets', 'textures'))
FONT = r"C:\Windows\Fonts\VLADIMIR.TTF"      # only the drawn text is kept, as mesh; the font file is not shipped
LEFT, RIGHT = -9.2, 9.2
BODY_W = 17.6                                # the longest body line is fitted to this width
LINES = [                                    # (text, align, baseline y, scale against the body size)
    ("The Observatory, Midwinter", 'R', 5.55, 0.82),
    ("My dear Vesper,", 'L', 4.05, 1.0),
    ("What you hold once kept the first star of every evening.", 'L', 2.65, 1.0),
    ("Set the hours as she rose, and it will remember.", 'L', 1.45, 1.0),
    ("\u2014 A.", 'R', 0.05, 1.25),
]
PS = ("P.S.  The rest I have written for the glass alone.", 'L', -6.0, 0.86)
SEAL = (8.2, -3.1)
INK_WEIGHT = 0.014
INK_LIFT = 0.00018                           # the ink stands this far proud of the sheet, metres
HID_C, HID_SIZE = (0.0, -2.75), 7.2          # centre and side of the square the hidden mask covers
SIGN_Y, SIGN_X, SIGN_R = -2.6, (-2.15, 0.0, 2.15), 0.95
GLASS_LENS_AT = (0.530, -0.178)              # world x, y of the reading glass's lens, beside the page


def paper_z(x, y):
    return 0.006 * (abs(x) / 0.105) ** 2.2 + 0.0015 * math.sin(y * 40) * (x / 0.105) + 0.0012


_bvh = None


def sheet_z(x, y):
    """Height of the paper as it is actually meshed (its facets stray from the curve by more than the ink is
    thick, and the ink would sink into them): a ray dropped onto the sheet, in the letter's own frame."""
    global _bvh
    if _bvh is None:
        from mathutils.bvhtree import BVHTree
        me = D.objects['Letter'].data
        _bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    hit = _bvh.ray_cast(Vector((x, y, 0.05)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else paper_z(x, y)


def text_mesh(body, size, font):
    cu = D.curves.new('_tmp_txt', 'FONT')
    cu.body = body; cu.font = font; cu.size = size
    cu.offset = size * INK_WEIGHT            # a slightly fuller stroke, so the hand reads from the chair
    ob = D.objects.new('_tmp_txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = D.meshes.new_from_object(ob.evaluated_get(dg))
    D.objects.remove(ob, do_unlink=True); D.curves.remove(cu)
    return me


def archive(name):
    ob = D.objects.get(name)
    if not ob or D.objects.get(name + '_pre_godot'):
        return                                # already archived: what is in Props now is ours to replace
    for c in list(ob.users_collection): c.objects.unlink(ob)
    D.collections['Archive'].objects.link(ob)
    ob.name = name + '_pre_godot'
    ob.hide_render = True; ob.hide_viewport = True


def lay(me, align, base_cm, L):
    xs = [v.co.x for v in me.vertices]
    x0, x1 = min(xs), max(xs)
    dx = (LEFT / 100 - x0) if align == 'L' else (RIGHT / 100 - x1)
    for v in me.vertices:
        x = v.co.x + dx; y = v.co.y + base_cm / 100
        v.co = Vector((x, y, sheet_z(x, y) + INK_LIFT))
    for p in me.polygons: p.use_smooth = False


def make(name, lines, size, font, L):
    old = D.objects.get(name)
    if old:
        me = old.data; D.objects.remove(old, do_unlink=True)
        if me.users == 0: D.meshes.remove(me)
    import bmesh
    bm = bmesh.new()
    for body, align, base, k in lines:
        me = text_mesh(body, size * k, font)
        lay(me, align, base, L)
        bm.from_mesh(me); D.meshes.remove(me)
    out = D.meshes.new(name); bm.to_mesh(out); bm.free()
    ob = D.objects.new(name, out)
    D.collections['Props'].objects.link(ob)
    ob.matrix_world = L.matrix_world.copy()
    out.materials.append(D.materials['M_Ink'])
    return len(out.vertices)


def run():
    L = D.objects['Letter']
    font = D.fonts.load(FONT, check_existing=True)
    archive('Letter_Text'); archive('Letter_PS')
    ref = text_mesh(LINES[2][0], 1.0, font)
    rw = max(v.co.x for v in ref.vertices) - min(v.co.x for v in ref.vertices)
    D.meshes.remove(ref)
    size = BODY_W / 100 / rw
    n1 = make('Letter_Text', LINES, size, font, L)
    n2 = make('Letter_PS', [PS], size, font, L)

    seal = D.objects['Letter_Seal']
    sx, sy = SEAL[0] / 100, SEAL[1] / 100
    w = L.matrix_world @ Vector((sx, sy, paper_z(sx, sy)))
    slope = 0.006 * 2.2 * (abs(sx) / 0.105) ** 1.2 / 0.105       # the page's curl where the seal sits
    seal.rotation_euler = (L.matrix_world.to_3x3() @ Matrix.Rotation(-math.atan(slope), 3, 'Y')).to_euler()
    seal.location = (w.x, w.y, w.z - 0.0009)

    lens = D.objects['Glass_Lens']
    c = sum((lens.matrix_world @ Vector(b) for b in lens.bound_box), Vector()) / 8
    d = Vector((GLASS_LENS_AT[0] - c.x, GLASS_LENS_AT[1] - c.y, 0))
    if d.length > 1e-5:
        for n in ('Glass_Lens', 'Glass_Rim', 'Glass_Handle'):
            D.objects[n].location += d

    # the hidden signs: the old painter, pointed at the new place on the page
    old = runpy.run_path(os.path.join(HERE, 'letter_glass_layer.py'))
    os.makedirs(OUT, exist_ok=True)
    g = old['paint_mask'].__globals__
    g.update(EXPORT=OUT, HID_C=HID_C, HID_SIZE=HID_SIZE, SIGN_Y=SIGN_Y, SIGN_X=SIGN_X)
    mask = old['paint_mask']()
    return {'size': round(size, 5), 'text_verts': n1, 'ps_verts': n2, 'glass_moved': [round(v, 4) for v in d], 'mask': mask}


if __name__ != 'consts':                     # export_godot.py reads the constants above without running this
    result = run()
