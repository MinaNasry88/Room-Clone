# Run inside Blender (vesper.blend), after maze_and_back.py has been run once. The two wheels the gear train lacks:
#   Train_A_*   twelve teeth: the small wheel from the cupboard
#   Train_B_*   twenty-four teeth: the great wheel from the left drawer
# Each is modelled seated on its spindle and turned so that the whole train meshes as it stands. The game hides
# them until the player brings them, and carries the same two objects about as the wheel in the player's hand.
#
#   build_wheels()   the four objects (web and collar of each), in the Back collection
#   check_mesh()     turns the first wheel through a whole tooth and looks for teeth running into each other
#   export()         SM_Train_A.fbx, SM_Train_B.fbx and their entries in manifest.json
#   render_icons()   T_Item_Great.png, T_Item_Crank.png for the inventory
import bpy, math, os
from mathutils import Vector, Matrix

HERE = r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
mb = {'__name__': 'maze_and_back'}
exec(compile(open(os.path.join(HERE, 'maze_and_back.py')).read(), 'maze_and_back.py', 'exec'), mb)
D = bpy.data
TEETH, MOD, TRAIN_STEPS, FACE_B, YB, TRAIN_Z, T = (mb[n] for n in ('TEETH', 'MOD', 'TRAIN_STEPS', 'FACE_B', 'YB', 'TRAIN_Z', 'T'))
ORDER = 'DAMBE'
SPOKES = {'A': 4, 'B': 6}        # as the loose wheels are cut where the player finds them (Gear_Niche, Gear24_Web)


def build_wheels():
    cen = mb['train_centres'](); ph = mb['train_phases'](cen)
    out = {}
    for name, spokes in SPOKES.items():
        web, collar = mb['gear'](TEETH[name], spokes)
        for pn, me in (('Web', web), ('Collar', collar)):
            ob = mb['put']('Train_%s_%s' % (name, pn), me, 'Back', ['M_Brass'], uv=mb['UV_METAL'])
            ob.matrix_world = FACE_B @ T((cen[name][0], YB + cen[name][1], TRAIN_Z)) @ Matrix.Rotation(ph[name], 4, 'Z')
        out[name] = {'centre': [round(v, 4) for v in cen[name]], 'phase_deg': round(math.degrees(ph[name]), 3),
                     'outer_r': round(MOD * TEETH[name] / 2 + MOD, 4)}
    return out


# ------------------------------------------------------------------------------------------- the check
def outline(N):
    """The tooth outline maze_and_back.gear() cuts, tooth 0 on +x."""
    m = MOD
    rp = m * N / 2; ra = rp + m; rr = rp - 1.2 * m; p = math.tau / N
    prof = [(rr, -0.31), (rp - 0.5 * m, -0.285), (rp, -0.25), (rp + 0.55 * m, -0.18), (ra, -0.115),
            (ra, 0.115), (rp + 0.55 * m, 0.18), (rp, 0.25), (rp - 0.5 * m, 0.285), (rr, 0.31)]
    return [(math.cos(i * p + f * p) * r, math.sin(i * p + f * p) * r) for i in range(N) for r, f in prof]


def inside(pt, poly):
    x, y = pt; n = len(poly); c = False
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[i - 1]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def depth(pt, poly):
    """How far inside poly the point is (distance to the nearest edge)."""
    x, y = pt; best = 1e9
    for i in range(len(poly)):
        x0, y0 = poly[i]; x1, y1 = poly[i - 1]
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - x0 - t * dx, y - y0 - t * dy))
    return best


def check_mesh(steps=24):
    """The game's rule: turn D by x and every wheel after it turns the other way, by the ratio of the teeth.
    Returns, for each pair in mesh, the deepest any tooth corner of one gets into the other (metres)."""
    cen = mb['train_centres'](); ph = mb['train_phases'](cen)
    worst = {}
    for s in range(steps):
        x = (math.tau / TEETH['D']) * s / steps
        th = {'D': x}
        for a, b in zip(ORDER, ORDER[1:]):
            th[b] = -th[a] * TEETH[a] / TEETH[b]
        pts = {}
        for k in ORDER:
            a = ph[k] - th[k]            # a positive x is clockwise for the viewer, so it lowers the face-local angle
            ca, sa = math.cos(a), math.sin(a)
            pts[k] = [(cen[k][0] + px * ca - py * sa, cen[k][1] + px * sa + py * ca) for px, py in outline(TEETH[k])]
        for a, b in zip(ORDER, ORDER[1:]):
            near = lambda P, c, r: [p for p in P if math.hypot(p[0] - c[0], p[1] - c[1]) < r]
            ra, rb = MOD * TEETH[a] / 2 + MOD, MOD * TEETH[b] / 2 + MOD
            d = 0.0
            for p in near(pts[a], cen[b], rb):
                if inside(p, pts[b]):
                    d = max(d, depth(p, pts[b]))
            for p in near(pts[b], cen[a], ra):
                if inside(p, pts[a]):
                    d = max(d, depth(p, pts[a]))
            worst[a + b] = max(worst.get(a + b, 0.0), d)
    return {k: round(v * 1000, 3) for k, v in worst.items()}     # millimetres


def export():
    return mb['export_units'](only=['SM_Train_A', 'SM_Train_B'])


# ---------------------------------------------------------------------------------------------- icons
def render_icon(names, out_name, roll_deg=0.0, tilt=(0.0, 0.0), view='-X', margin=1.12, key=(-0.16, 0.14, 0.12, 2.2),
                rim=(0.18, -0.12, 0.07, 0.6), tint=None):
    """A 512 px picture of some objects on a clear ground, as the other T_Item_ pictures were made: a throw-away
    scene with linked copies, an orthographic camera, a warm key and a cool rim. view is the way the camera looks
    before the tilt ('-X' for things that stand facing +X, '-Z' for things lying in a drawer). tint (r, g, b)
    multiplies the colour of every metal in the picture."""
    main = bpy.data.scenes['Scene']
    src = [D.objects[n] for n in names]
    sc = D.scenes.new('TMP_Thumb')
    made_objs, made_data, made_mats = [], [], []
    for o in src:
        c = o.copy()                         # shares mesh data: nothing on the original is touched
        c.name = 'TMP_' + o.name
        sc.collection.objects.link(c)
        made_objs.append(c)
        if tint:
            for slot in c.material_slots:
                if slot.material and slot.material.name.startswith('M_Brass'):
                    m = slot.material.copy(); m.name = 'TMP_' + slot.material.name
                    b = m.node_tree.nodes.get('Principled BSDF')
                    if b:
                        link = b.inputs['Base Color'].links[0] if b.inputs['Base Color'].links else None
                        mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                        mix.inputs['Factor'].default_value = 1.0
                        mix.inputs['B'].default_value = (tint[0], tint[1], tint[2], 1.0)
                        if link:
                            m.node_tree.links.new(link.from_socket, mix.inputs['A'])
                        else:
                            mix.inputs['A'].default_value = b.inputs['Base Color'].default_value
                        m.node_tree.links.new(mix.outputs['Result'], b.inputs['Base Color'])
                    slot.link = 'OBJECT'; slot.material = m
                    made_mats.append(m)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in src for c in o.bound_box]
    base = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))) if view == '-X' else Matrix.Identity(3)
    M = base @ Matrix.Rotation(math.radians(tilt[1]), 3, 'Y') @ Matrix.Rotation(math.radians(tilt[0]), 3, 'X') @ Matrix.Rotation(math.radians(roll_deg), 3, 'Z')
    Mi = M.inverted()
    cp = [Mi @ p for p in pts]
    mn = Vector((min(p.x for p in cp), min(p.y for p in cp), min(p.z for p in cp)))
    mx = Vector((max(p.x for p in cp), max(p.y for p in cp), max(p.z for p in cp)))
    cc = (mn + mx) / 2
    size = max(mx.x - mn.x, mx.y - mn.y)
    cam_d = D.cameras.new('TMP_ThumbCam'); cam_d.type = 'ORTHO'; cam_d.ortho_scale = size * margin
    cam = D.objects.new('TMP_ThumbCam', cam_d)
    cam.matrix_world = Matrix.Translation(M @ Vector((cc.x, cc.y, mx.z + 0.3))) @ M.to_4x4()
    sc.collection.objects.link(cam); sc.camera = cam
    made_objs.append(cam); made_data.append(cam_d)
    ctr_w = M @ cc

    def area(name, v, size_m, col):
        d = D.lights.new(name, 'AREA'); d.size = size_m; d.energy = v[3]; d.color = col
        o = D.objects.new(name, d)
        loc = ctr_w + M @ Vector(v[:3])
        o.location = loc
        o.rotation_euler = (ctr_w - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)
        made_objs.append(o); made_data.append(d)
    area('TMP_Key', key, 0.12, (1.0, 0.84, 0.62))
    area('TMP_Rim', rim, 0.2, (0.7, 0.8, 1.0))
    w = D.worlds.new('TMP_ThumbWorld'); w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes.get('Background')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.6, 0.4, 0.2, 1)
    ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.36, 0.25, 0.13, 1)
    nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    sc.world = w
    r = sc.render
    r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = 512; r.resolution_percentage = 100
    r.film_transparent = True
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '8'
    sc.cycles.samples = 128; sc.cycles.use_denoising = True
    sc.cycles.device = main.cycles.device
    sc.view_settings.view_transform = main.view_settings.view_transform
    sc.view_settings.look = main.view_settings.look
    path = os.path.join(mb['EXPORT'], out_name)
    r.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    for o in made_objs:
        D.objects.remove(o)
    for d in made_data:
        (D.cameras if isinstance(d, bpy.types.Camera) else D.lights).remove(d)
    for m in made_mats:
        D.materials.remove(m)
    D.scenes.remove(sc)
    D.worlds.remove(w)
    return {'path': path, 'bytes': os.path.getsize(path), 'size_cm': round(size * 100, 2)}


BRONZE = (1.0, 0.72, 0.56)       # the great wheel is red bronze; Unreal's M_Bronze carries the same tint


def render_icons():
    lit = dict(key=(-0.2, 0.2, 0.05, 3.0), rim=(0.2, -0.14, 0.03, 1.0))
    return {
        'great': render_icon(['Gear24_Web', 'Gear24_Collar'], 'T_Item_Great.png', 8, tilt=(-20.0, 16.0), view='-Z', margin=1.14, tint=BRONZE, **lit),
        'crank': render_icon(['Crank_Brass', 'Crank_Socket', 'Crank_Handle'], 'T_Item_Crank.png', -32, tilt=(-24.0, 14.0), view='-Z', margin=1.12, **lit),
        'left': [o.name for o in D.objects if o.name.startswith('TMP_')] + [m.name for m in D.materials if m.name.startswith('TMP_')],
    }
