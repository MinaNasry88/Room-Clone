# Unreal side of the maze on the lid (puzzle 6) and of the back face it opens. exec() this inside the editor's
# Python (execute_python), then call the functions; each one can be run again safely.
#
#   import_textures()   T_Perlage, T_BackPlates
#   import_sounds()     S_BallHit, S_BallRoll (looping)
#   set_materials()     M_Blued, M_BallSteel; M_Perlage, M_TellTale, M_MakerPlate (instances of M_VesperEngraved)
#   import_meshes()     the lid without its tray, the tray, ball and glass, the body with its back opened,
#                       the back face's fixed parts, its two doors, the three fitted wheels, pawl and hand
#   build_blueprints()  BP_Maze, and the controller's share (keys M and 0, two events, the hint line)
#   place_parts()       tray, back face, doors, wheels
#   place_mechs()       a BP_DialMech per door, the maze actor with the layout from the manifest
#   place_cameras()     Cam_Maze (key M) and Cam_Back (key 0)
#   dress_parts()       brass overrides on level actors (run again after re-importing those meshes)
#   mask_moon()         M_MoonMask, a light function on the Moon: none of it in the maze well, a share in the back
#   strays()            unattached mesh actors that are not where blender/export/manifest.json puts them
#
# The maze lives in the tray's own plane: metres, x and y as in the Blender scene, origin at the pivot.
# Unreal's y runs the other way, so a tray point (x, y) is at (100 x, -100 y) cm from the pivot.
# Back face: outward is -Y, the viewer's right is -X.
import unreal, json, math

TOOLS = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/tools/'
EXP = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/blender/export/'
AUDIO_SRC = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/audio_src/'
_sd = {'__name__': 'build_sign_dials'}
exec(compile(open(TOOLS + 'build_sign_dials.py').read(), 'build_sign_dials.py', 'exec'), _sd)
MEL, EAL, AT = _sd['MEL'], _sd['EAL'], _sd['AT']
T, M, BP, SND, MANIFEST = _sd['T'], _sd['M'], _sd['BP'], _sd['SND'], _sd['MANIFEST']
level_actors = _sd['level_actors']
MESH = '/Game/Vesper/Meshes/'

MESHES = ('SM_Lid', 'SM_Maze_Tray', 'SM_Maze_Ball', 'SM_Maze_Glass', 'SM_Casket_Body', 'SM_Back_Fixed', 'SM_Back_DoorL', 'SM_Back_DoorR',
          'SM_Train_D', 'SM_Train_M', 'SM_Train_E', 'SM_Train_Pawl', 'SM_Train_Hand')
MOVABLE = ('SM_Maze_Tray', 'SM_Maze_Ball', 'SM_Back_DoorL', 'SM_Back_DoorR', 'SM_Train_D', 'SM_Train_M', 'SM_Train_E', 'SM_Train_Pawl', 'SM_Train_Hand')
HAND_AXIS = (0.0, 1.0, 0.0)       # positive angles turn the hand anticlockwise as the viewer sees it


def manifest():
    return json.load(open(MANIFEST))


def cm(p):
    """Blender metres -> Unreal centimetres."""
    return (p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


# --------------------------------------------------------------------------------------------- imports
def import_textures():
    out = {}
    for name in ('T_Perlage', 'T_BackPlates'):
        t = unreal.AssetImportTask()
        t.filename = EXP + name + '.png'
        t.destination_path = '/Game/Vesper/Textures'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(T + name)
        a.modify()
        a.set_editor_properties({'srgb': False, 'compression_settings': unreal.TextureCompressionSettings.TC_BC7, 'lod_group': unreal.TextureGroup.TEXTUREGROUP_WORLD,
                                 'never_stream': True})
        EAL.save_asset(T + name, only_if_is_dirty=False)
        out[name] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()]
    return out


def import_sounds():
    out = {}
    for name, wav, loop in (('S_BallHit', 'ball_hit.wav', False), ('S_BallRoll', 'ball_roll.wav', True)):
        t = unreal.AssetImportTask()
        t.filename = AUDIO_SRC + wav
        t.destination_path = '/Game/Vesper/Audio'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(SND + name)
        a.modify()
        a.set_editor_property('looping', loop)
        EAL.save_asset(SND + name, only_if_is_dirty=False)
        out[name] = [type(a).__name__, round(a.get_editor_property('duration'), 3), a.get_editor_property('looping')]
    return out


def import_meshes(names=MESHES):
    out = {}
    for name in names:
        t = unreal.AssetImportTask()
        t.filename = EXP + name + '.fbx'; t.destination_path = '/Game/Vesper/Meshes'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = True
        ui = unreal.FbxImportUI()
        ui.import_materials = False; ui.import_textures = False; ui.import_as_skeletal = False
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        sm = ui.static_mesh_import_data
        sm.combine_meshes = True; sm.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sm.auto_generate_collision = False
        t.options = ui
        AT.import_asset_tasks([t])
        a = unreal.load_asset(MESH + name)
        a.modify()
        missing = []
        for i, s in enumerate(a.static_materials):
            mi = unreal.load_asset(M + str(s.material_slot_name))
            if mi:
                a.set_material(i, mi)
            else:
                missing.append(str(s.material_slot_name))
        EAL.save_asset(MESH + name, only_if_is_dirty=False)
        out[name] = {'slots': [str(s.material_slot_name) for s in a.static_materials], 'tris': a.get_num_triangles(0)}
        if missing:
            out[name]['missing'] = missing
    return out


# ------------------------------------------------------------------------------------------- materials
FLATS = {
    # name: (colour, metallic, roughness, specular)
    'M_Blued': ((0.020, 0.045, 0.160), 1.0, 0.28, 0.5),
    # the maze ball: mirror-bright M_Steel shows only the dark room, a satin ball shows the lamp as a broad highlight
    'M_BallSteel': ((0.92, 0.93, 0.95), 1.0, 0.30, 0.5),
}

# name: (metal it copies its textures and tint from, engraving, metal texture repeats across the UV square, extra scalars)
INSTANCES = {
    # The back face looks straight at the Moon, the brightest light in the room. Tints here were set in Play mode
    # from Cam_Back, with the Moon already cut to BACK_MOON_SHARE inside the cavity (mask_moon): the flat plates
    # send far more of it to the camera than the grained one, so they are much darker metals than they look.
    # the plate behind the wheels: brass with circular graining
    'M_Perlage': ('M_Brass', 'T_Perlage', (1.56, 0.84), {'RoughMul': 1.5, 'MetalAmount': 0.9, 'GrooveDepth': 1.0, 'Tint': (0.95, 0.76, 0.46)}),
    'M_TellTale': ('M_Silvered', 'T_BackPlates', (0.47, 0.235), {'RoughMul': 1.0, 'GrooveDepth': 0.35, 'Tint': (0.17, 0.17, 0.175)}),
    'M_MakerPlate': ('M_Brass', 'T_BackPlates', (0.47, 0.235), {'RoughMul': 2.2, 'MetalAmount': 0.78, 'GrooveDepth': 0.0, 'InkSpecular': 0.05,
                                                              'Tint': (0.34, 0.25, 0.13), 'InkColor': (0.004, 0.003, 0.006)}),
}


def set_materials(extra=None):
    out = {}
    for name, (col, metal, rough, spec) in FLATS.items():
        mi = unreal.load_asset(M + name) or AT.create_asset(name, '/Game/Vesper/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, unreal.load_asset(M + 'M_VesperFlat'))
        MEL.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(col[0], col[1], col[2], 1))
        for k, v in (('Metallic', metal), ('Roughness', rough), ('Specular', spec)):
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.update_material_instance(mi)
        EAL.save_asset(M + name, only_if_is_dirty=False)
        out[name] = 'flat'
    parent = unreal.load_asset(M + 'M_VesperEngraved')
    for name, (src, engt, sc, scalars) in INSTANCES.items():
        mi = unreal.load_asset(M + name) or AT.create_asset(name, '/Game/Vesper/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        s = unreal.load_asset(M + src)
        for tn in ('Color', 'Roughness', 'Normal', 'Metalness'):
            MEL.set_material_instance_texture_parameter_value(mi, tn, MEL.get_material_instance_texture_parameter_value(s, tn))
        MEL.set_material_instance_texture_parameter_value(mi, 'Engraving', unreal.load_asset(T + engt))
        MEL.set_material_instance_vector_parameter_value(mi, 'Tint', MEL.get_material_instance_vector_parameter_value(s, 'Tint'))
        MEL.set_material_instance_vector_parameter_value(mi, 'DetailScale', unreal.LinearColor(sc[0], sc[1], 0, 0))
        MEL.set_material_instance_scalar_parameter_value(mi, 'NormalStrength', MEL.get_material_instance_scalar_parameter_value(s, 'NormalStrength'))
        vals = dict(scalars)
        vals.update((extra or {}).get(name, {}))
        for k, v in vals.items():
            if isinstance(v, (tuple, list)):
                MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], 1))
            else:
                MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.update_material_instance(mi)
        EAL.save_asset(M + name, only_if_is_dirty=False)
        out[name] = vals
    return out


# ----------------------------------------------------------------------------------------------- level
def place_parts():
    man = manifest()
    sub, by = level_actors()
    out = {}
    for name in MESHES:
        if name == 'SM_Train_Hand':
            loc = cm(man['back']['hand']['pivot'])
            rot = unreal.MathLibrary.rotator_from_axis_and_angle(unreal.Vector(*HAND_AXIS), math.degrees(man['back']['hand']['start_rad']))
        else:
            loc = cm(man['units'][name]['pivot'])
            rot = unreal.Rotator(0, 0, 0)
        a = by.get(name)
        if a is None:
            a = sub.spawn_actor_from_object(unreal.load_asset(MESH + name), unreal.Vector(*loc), rot)
            a.set_actor_label(name)
            out[name] = 'new'
        a.set_actor_location_and_rotation(unreal.Vector(*loc), rot, False, False)
        a.set_actor_scale3d(unreal.Vector(1, 1, 1))
        a.set_folder_path('Casket')
        if name in MOVABLE:
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        out.setdefault(name, [round(v, 2) for v in loc])
    return out


def place_mechs():
    man = manifest()
    mz, back = man['maze'], man['back']
    sub, by = level_actors()
    out = []

    def actor(label, cls, loc):
        a = by.get(label)
        if a is None:
            a = sub.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(label)
        a.set_actor_location(unreal.Vector(*loc), False, False)
        a.set_folder_path('Mechanisms')
        by[label] = a
        out.append(label)
        return a

    mech_cls = unreal.load_asset(BP + 'BP_DialMech').generated_class()
    lo, hi, rest = back['door_swing']
    # each door swings out about its hinge; the one with the astragal (R) must leave first
    for tag, axis, damping in (('R', (0, 0, -1), 3.4), ('L', (0, 0, 1), 3.9)):
        d = actor('Mech_BackDoor' + tag, mech_cls, cm(back['hinges'][tag]))
        d.set_editor_properties({
            'Part': by['SM_Back_Door' + tag], 'X': 0.0, 'Axis': unreal.Vector(*axis), 'RefUp': unreal.Vector(0, -1, 0), 'Linear': False, 'Relative': False,
            'Locked': True, 'Suspended': True, 'MinX': lo, 'MaxX': hi, 'SpringK': 15.0, 'SpringRest': rest, 'Damping': damping, 'Friction': 0.0,
            'DetentPitch': 0.0, 'DetentStrength': 0.0, 'Restitution': 0.3, 'BounceMin': 0.3,
            'LimitSound': unreal.load_asset(SND + 'S_DrawerThunk'), 'LimitVolume': 0.55, 'PickByTrace': True,
        })
    p = actor('Puzzle_Maze', unreal.load_asset(BP + 'BP_Maze').generated_class(), cm(mz['pivot']))
    sim = {}
    exec(compile(open(TOOLS + 'maze_solver.py').read(), 'maze_solver.py', 'exec'), sim)
    start = mz['ball_start']
    p.set_editor_properties({
        'Tray': by['SM_Maze_Tray'], 'Ball': by['SM_Maze_Ball'], 'DoorA': by['Mech_BackDoorR'], 'DoorB': by['Mech_BackDoorL'],
        'Arcs': [unreal.Vector(*a) for a in mz['arcs']],
        'Posts': [unreal.Vector(x, y, 0.0) for x, y in mz['posts']],
        'Spokes': [unreal.Vector(math.degrees(math.atan2(y0, x0)), math.hypot(x0, y0), math.hypot(x1, y1)) for x0, y0, x1, y1 in mz['spokes']],
        'P': unreal.Vector(start[0], start[1], 0.0), 'BallR': mz['ball_r'], 'HoleR': mz['hole_r'], 'OuterR': mz['outer_r'], 'WallHalf': mz['wall_half'], 'PostR': mz['post_r'],
        'MaxTilt': mz['max_tilt'], 'TargetMax': sim['TARGET_MAX'], 'HandK': sim['HAND_K'], 'HandC': sim['HAND_C'], 'SpringK': sim['SPRING_K'], 'Damping': sim['DAMPING'],
        'Gravity': sim['GRAVITY'], 'Restitution': sim['RESTITUTION'],
        'GlassZ': mz['glass']['z'] * 100.0, 'GlassR': mz['glass']['r'] * 100.0,
        'HitSound': unreal.load_asset(SND + 'S_BallHit'), 'RollSound': unreal.load_asset(SND + 'S_BallRoll'), 'KnockSound': unreal.load_asset(SND + 'S_DrawerThunk'),
        'ClunkSound': unreal.load_asset(SND + 'S_SolveClunk'), 'WhooshSound': unreal.load_asset(SND + 'S_Whoosh'), 'HitVolume': 0.8, 'RollVolume': 0.6,
    })
    return out


CAMERAS = {
    # label: (tag, location, look-at point, focal length, f-stop, actor the focus follows or None, offset from its pivot)
    # Over the lid from the front, steep enough that no wall hides the ball; screen right is the tray's +x.
    'Cam_Maze': ('Cam.Maze', (0.0, 24.0, 96.0), (0.0, 1.5, 35.0), 48.0, 8.0, None, None),
    # Behind the casket, a little to the viewer's right and above, with room for both doors to swing out.
    'Cam_Back': ('Cam.Back', (-16.0, -98.0, 46.0), (0.0, -22.0, 22.5), 42.0, 5.6, None, None),
}


def place_cameras(cams=None):
    out = _sd['place_cameras'](cams or CAMERAS)
    # no motion blur over the maze: it smears the one small thing the player has to follow
    cam = level_actors()[1].get('Cam_Maze')
    if cam:
        cc = cam.get_cine_camera_component()
        cc.modify()
        pp = cc.get_editor_property('post_process_settings')
        pp.set_editor_property('override_motion_blur_amount', True)
        pp.set_editor_property('motion_blur_amount', 0.0)
        cc.set_editor_property('post_process_settings', pp)
    return out


def strays(tol=0.05):
    """As in build_sign_dials.py, plus the tell-tale's hand, which stands turned at its own pivot."""
    man = manifest()
    return _sd['strays'](tol, {'SM_Train_Hand': cm(man['back']['hand']['pivot'])})


# Actor-level material overrides, by slot name. M_BrassAged has non-metal blemishes that show as cream flecks on
# flat parts in strong light: the lid's corner plates under the lamp (in view over the maze) and the star strip
# below the back doors under the Moon. Polished M_Brass wheels mirror the dark room and read black from Cam_Back.
DRESS = {
    'SM_Maze_Ball': {'M_Steel': 'M_BallSteel'},
    'SM_Lid': {'M_BrassAged': 'M_BrassPlate'},
    'SM_Casket_Body': {'M_BrassAged': 'M_BrassPlate'},
    'SM_Train_D': {'M_Brass': 'M_BrassPlate'},
    'SM_Train_M': {'M_Brass': 'M_BrassPlate'},
    'SM_Train_E': {'M_Brass': 'M_BrassPlate'},
}


def dress_parts():
    sub, by = level_actors()
    out = {}
    for label, swaps in DRESS.items():
        comp = by[label].static_mesh_component
        names = [str(n) for n in comp.get_material_slot_names()]
        comp.modify()
        for slot, mat in swaps.items():
            if slot in names:
                comp.set_material(names.index(slot), unreal.load_asset(M + mat))
                out[label + '.' + slot] = mat
            else:
                out[label + '.' + slot] = 'no such slot'
    return out


# The Moon comes in low (18 degrees) from behind the casket. On the lid that means each 7.5 mm maze wall throws a
# 23 mm shadow across an 18 mm channel: the tray became a puzzle of light patches with the ball lost among them.
# On the back it lights the opened cavity head on, about four times what the lamp gives the other faces.
# A light function on the Moon alone settles both without touching the lighting channels (all three are taken):
# none of it inside the maze well, BACK_MOON_SHARE of it inside the back cavity, all of it everywhere else.
BACK_MOON_SHARE = 0.35
MOON_MASK_CODE = '''float d = length(WP.xy - C.xy);
float inR = 1.0 - smoothstep(R - Feather, R, d);
float inZ = 1.0 - smoothstep(HalfH - Feather, HalfH, abs(WP.z - C.z));
float3 q = abs(WP - BoxC.xyz) - BoxH.xyz;
float box = 1.0 - smoothstep(-Feather, 0.0, max(q.x, max(q.y, q.z)));
return lerp(1.0, Floor, inR * inZ) * lerp(1.0, BoxFloor, box);'''


def mask_moon():
    """Run outside Play mode (the material is saved here)."""
    man = manifest()
    mz, back = man['maze'], man['back']
    # the well: from just under the cup's floor to just under the glass
    top = mz['glass']['z'] * 100.0 - 0.09
    bottom = mz['pivot'][2] * 100.0 - 1.45
    well_c, well_h, well_r = (0.0, 0.0, (top + bottom) / 2), (top - bottom) / 2, mz['glass']['r'] * 100.0 + 0.1
    # the cavity behind the back doors: outward is -Y, so it runs from the face (y = -19) inward
    w, h = back['opening']
    mid = cm(back['middle'])                                 # the middle of the opening, on the face
    y0, y1 = mid[1] + 0.05, mid[1] + back['depth'] * 100.0 + 0.25
    box_c = (mid[0], (y0 + y1) / 2, mid[2])
    box_h = (w * 50.0 + 0.1, (y1 - y0) / 2, h * 50.0 + 0.1)
    path = M + 'M_MoonMask'
    m = unreal.load_asset(path) or AT.create_asset('M_MoonMask', '/Game/Vesper/Materials', unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    E = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    cus = E(unreal.MaterialExpressionCustom, -700, 0)
    cus.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cus.set_editor_property('description', 'Moon mask: none in the maze well, a share in the back cavity')
    ins = []
    for n in ('WP', 'C', 'R', 'HalfH', 'Feather', 'Floor', 'BoxC', 'BoxH', 'BoxFloor'):
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cus.set_editor_property('inputs', ins)
    cus.set_editor_property('code', MOON_MASK_CODE)

    def scalar(name, val, y, pin):
        e = E(unreal.MaterialExpressionScalarParameter, -1200, y)
        e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', val)
        MEL.connect_material_expressions(e, '', cus, pin)

    def vector(name, val, y, pin):
        e = E(unreal.MaterialExpressionVectorParameter, -1200, y)
        e.set_editor_property('parameter_name', name); e.set_editor_property('default_value', unreal.LinearColor(val[0], val[1], val[2], 0.0))
        MEL.connect_material_expressions(e, '', cus, pin)

    MEL.connect_material_expressions(E(unreal.MaterialExpressionWorldPosition, -1200, -150), '', cus, 'WP')
    vector('WellCentre', well_c, 0, 'C'); scalar('WellRadius', well_r, 200, 'R'); scalar('WellHalfHeight', well_h, 290, 'HalfH')
    scalar('Feather', 0.12, 380, 'Feather'); scalar('WellShare', 0.0, 470, 'Floor')
    vector('BackCentre', box_c, 560, 'BoxC'); vector('BackHalfSize', box_h, 760, 'BoxH'); scalar('BackShare', BACK_MOON_SHARE, 960, 'BoxFloor')
    MEL.connect_material_property(cus, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_asset(path, only_if_is_dirty=False)
    sub, by = level_actors()
    lc = by['Moon'].light_component
    lc.modify()
    lc.set_editor_property('light_function_material', m)
    r = lambda t: [round(v, 3) for v in t]
    return {'well': [r(well_c), round(well_h, 3), round(well_r, 3)], 'back': [r(box_c), r(box_h)], 'share': BACK_MOON_SHARE}


# ----------------------------------------------------------------------------------------- blueprints
BT = 'BlueprintToolsets.BlueprintToolset.'
DSL = 'BlueprintToolsets.BlueprintDslToolset.'
MECH = '`/Game/Vesper/Blueprints/BP_DialMech.%s`'
CTL = '`/Game/Vesper/Blueprints/BP_VesperController.%s`'

# The controller's part: two flags, two events, two views, and the hint line, which now ends at the back doors.
# (This replaces the H event written by build_sign_dials.py: run this script's build_blueprints() after that one.)
CONTROLLER_DSL = r'''
(event `MazeSolved`
  (set `self.MazeDone` true)
  (`self.ShowCaption` "The ball drops, and rolls on, somewhere inside the walls." 4.5)
  (`self.GoToView` "Cam.Back" 2.0))

(event `BackOpened`
  (set `self.BackOpen` true)
  (`self.ShowCaption` "It struck something. On the far side, two doors spring apart." 8.0))

(event `Key|M`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Maze" 1.4)))

(event `Key|Zero`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Back" 1.4)))

(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (if (`self.MazeDone`)
          (if (== (`self.ViewTag`) "Cam.Back")
            (`self.ShowCaption` "A train of wheels, and two spindles standing empty. The wheels that fit them are not far away." 8.0)
            (else
              (`self.ShowCaption` "Two doors have sprung open on the back of the casket: press 0." 7.0)))
          (elif (== (`self.ViewTag`) "Cam.Maze")
            (`self.ShowCaption` "Drag across the glass to tip the tray. Every ring has a gap: walk the ball inward, ring by ring, to the hole at the centre." 9.0)
            (else
              (`self.ShowCaption` "The lid holds a steel ball in a ring maze. Lean over it: click the glass, or press M." 8.0))))
        (else
          (`self.ShowCaption` "The drawer under the three dials is free. Draw it out: a crank and a great wheel lie inside." 8.0)))
      (elif (`self.DoorOpen`)
        (if (and (`self.HasGlass`) (`self.HasWheel`))
          (if (`self.SignsSeen`)
            (if (== (`self.ViewTag`) "Cam.Signs")
              (`self.ShowCaption` "Set the dials left to right: comet, crescent moon, ringed world, each under its pointer." 8.0)
              (else
                (`self.ShowCaption` "A comet, a moon, a ringed world, in that order. The left face of the casket has three dials: press 8." 9.0)))
            (elif (`self.GlassOn`)
              (`self.ShowCaption` "Carry the glass over the letter. Press 7 to lean in, and look where the page is bare." 8.0)
              (else
                (`self.ShowCaption` "The letter promised more, for the glass alone. Raise the glass (click it, or press L) and read the letter again: press 7." 9.0))))
          (else
            (`self.ShowCaption` "The little cupboard stands open. Take what it holds." 7.0)))
        (elif (`self.KeyInLock`)
          (`self.ShowCaption` "The key stands in the lock. Turn it by hand, a quarter turn clockwise." 7.0)
          (elif (`self.HasKey`)
            (if (== (`self.ViewTag`) "Cam.Lock")
              (`self.ShowCaption` "A small brass tear hangs over the keyhole. Swing it all the way aside, then click the keyhole." 8.0)
              (else
                (`self.ShowCaption` "A key wants a lock. Try another face of the casket: press 6 for the right-hand side." 7.0)))
            (elif (`self.HasMedallion`)
              (if (`self.Inspecting`)
                (`self.ShowCaption` "Its upper leaf turns against the lower. Drag it a quarter turn, clockwise." 7.0)
                (else
                  (`self.ShowCaption` "The medallion deserves a closer look. Click it in your inventory." 6.0)))
              (elif (`self.Solved`)
                (`self.ShowCaption` "The drawer under the front face is loose. Draw it out and take what lies inside." 7.0)
                (else
                  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 8.0))))))))))
'''

# The maze. State is in the tray's plane (metres): P and Vel for the ball, Tilt for the tray (x and y are the
# downhill slopes, radians). Step() runs at 480 Hz: the tray's two sprung axes, then the ball: gravity along the
# slope, rolling resistance, and Collide() against the outer wall, the ring walls (arcs), the posts at their ends
# and the spokes. Remote = true lets a test drive TiltTarget without a mouse.
H = '0.0020833333333333333'
MAZE_DSL = (r'''
(event `self.ReceiveBeginPlay`
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (`self.EnableInput` _pc)
  (if (`KismetSystemLibrary.IsValid` (`self.Tray`))
    (set `self.PivotLoc` (`self.K2_GetActorLocation` (`self.Tray`))))
  (set `self.RollComp` (`GameplayStatics.SpawnSound2D` (`self.RollSound`) 0.001))
  (`self.ApplyPose`)
  (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
  (set `self.Ctl` _ctl))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (bind _over (`self.PointerOver`))
  (if (and (`self.Grabbed`) (not (`self.Remote`)))
    (bind (_mx _my _ok) (`PlayerController.GetMousePosition` _pc))
    (if _ok
      (`self.DragTo` (- _mx (`self.GrabX`)) (- _my (`self.GrabY`)))))
  (if (`self.Grabbed`)
    (set `PlayerController.CurrentMouseCursor` "GrabHandClosed" _pc)
    (set `self.Hovered` true)
    (elif _over
      (set `PlayerController.CurrentMouseCursor` "GrabHand" _pc)
      (set `self.Hovered` true)
      (elif (`self.Hovered`)
        (set `self.Hovered` false)
        (set `PlayerController.CurrentMouseCursor` "Default" _pc))))
  (set `self.Acc` (+ (`self.Acc`) (`KismetMathLibrary.FClamp` DeltaSeconds 0.0 0.05)))
  (while (>= (`self.Acc`) HSTEP)
    (`self.Step` HSTEP)
    (set `self.Acc` (- (`self.Acc`) HSTEP)))
  (if (and (`self.Dropped`) (not (`self.DropStarted`)))
    (set `self.DropStarted` true)
    (`self.Drop`))
  (if (and (`self.DropStarted`) (not (`self.Sunk`)))
    (set `self.DropT` (+ (`self.DropT`) DeltaSeconds)))
  (`self.ApplyPose`)
  (if (`KismetSystemLibrary.IsValid` (`self.RollComp`))
    (`AudioComponent.SetVolumeMultiplier` (`self.RollComp`) (select `bool` (`self.Dropped`) :`true` 0.001 :`false` (`KismetMathLibrary.FClamp` (* (* (`KismetMathLibrary.VSize` (`self.Vel`)) 2.4) (`self.RollVolume`)) 0.001 0.5)))
    (`AudioComponent.SetPitchMultiplier` (`self.RollComp`) (`KismetMathLibrary.FClamp` (+ 0.75 (* (`KismetMathLibrary.VSize` (`self.Vel`)) 1.6)) 0.6 1.7))))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (bind _over (`self.PointerOver`))
    (if (and _over (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
      (if (== (CTL_ViewTag (`self.Ctl`)) "Cam.Maze")
        (`self.BeginGrab`)
        (else
          (CTL_GoToView (`self.Ctl`) "Cam.Maze" 1.2)))))
  (:`Released`
    (set `self.Grabbed` false)))

(event `Drop`
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (`self.HitVolume`) 0.9)
  (`KismetSystemLibrary.Delay` 0.34)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.50 (`self.HitVolume`)) 0.96)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.12 1.5)
  (`KismetSystemLibrary.Delay` 0.16)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.45 (`self.HitVolume`)) 0.92)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.12 1.45)
  (`KismetSystemLibrary.Delay` 0.172)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.40 (`self.HitVolume`)) 0.88)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.11 1.4)
  (`KismetSystemLibrary.Delay` 0.184)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.35 (`self.HitVolume`)) 0.84)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.10 1.35)
  (`KismetSystemLibrary.Delay` 0.196)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.30 (`self.HitVolume`)) 0.80)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.09 1.3)
  (`KismetSystemLibrary.Delay` 0.208)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.25 (`self.HitVolume`)) 0.76)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.08 1.25)
  (`KismetSystemLibrary.Delay` 0.22)
  (`GameplayStatics.PlaySound2D` (`self.HitSound`) (* 0.20 (`self.HitVolume`)) 0.72)
  (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.07 1.2)
  (`KismetSystemLibrary.Delay` 0.232)
  (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
    (CTL_MazeSolved (`self.Ctl`)))
  (`KismetSystemLibrary.Delay` 2.2)
  (`GameplayStatics.PlaySound2D` (`self.ClunkSound`) 0.8)
  (`PlayerController.ClientStartCameraShake` :`self` _pc :`Shake` "/Game/Vesper/Blueprints/BP_SolveShake.BP_SolveShake_C" :`Scale` 0.5)
  (`KismetSystemLibrary.Delay` 0.3)
  (if (`KismetSystemLibrary.IsValid` (`self.DoorA`))
    (MECH_Unlock (`self.DoorA`) 0.0))
  (`GameplayStatics.PlaySound2D` (`self.WhooshSound`) 0.5)
  (`KismetSystemLibrary.Delay` 0.18)
  (if (`KismetSystemLibrary.IsValid` (`self.DoorB`))
    (MECH_Unlock (`self.DoorB`) 0.0))
  (`KismetSystemLibrary.Delay` 1.3)
  (set `self.Solved` true)
  (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
    (CTL_BackOpened (`self.Ctl`))))

(fn `BeginGrab`
  (locals (R :type "Vector Structure") (F :type "Vector Structure"))
  (bind _rot (`PlayerCameraManager.GetCameraRotation` (`GameplayStatics.GetPlayerCameraManager` 0)))
  (bind (_mx _my _ok) (`PlayerController.GetMousePosition` (`GameplayStatics.GetPlayerController` 0)))
  (set `local.R` (`KismetMathLibrary.GetRightVector` _rot))
  (set `local.F` (`KismetMathLibrary.GetForwardVector` _rot))
  (if (< (`KismetMathLibrary.VSizeXY` (`local.F`)) 0.2)
    (set `local.F` (`KismetMathLibrary.GetUpVector` _rot)))
  (set `self.Right` (`KismetMathLibrary.Normal` (`KismetMathLibrary.MakeVector` (.x (`local.R`)) (- (.y (`local.R`))) 0.0)))
  (set `self.Fwd` (`KismetMathLibrary.Normal` (`KismetMathLibrary.MakeVector` (.x (`local.F`)) (- (.y (`local.F`))) 0.0)))
  (set `self.GrabX` _mx)
  (set `self.GrabY` _my)
  (set `self.TiltTarget` (0.0 0.0 0.0))
  (set `self.Grabbed` true)
  (if (and (not (`self.Touched`)) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
    (set `self.Touched` true)
    (CTL_ShowCaption (`self.Ctl`) "The tray tips under your finger. The ball is steel, and heavy." 6.0)))

(fn `DragTo`
  (params (Dx :type "Float (double-precision)") (Dy :type "Float (double-precision)"))
  (locals (S :type "Float (double-precision)") (Wv :type "Vector Structure"))
  (bind (_sx _sy) (`PlayerController.GetViewportSize` (`GameplayStatics.GetPlayerController` 0)))
  (set `local.S` (/ 1.0 (* (`KismetMathLibrary.FMax` (`KismetMathLibrary.Conv_IntToDouble` _sy) 200.0) 0.12)))
  (set `local.Wv` (+ (* (`self.Right`) (* (`local.Dx`) (`local.S`))) (* (`self.Fwd`) (* (- (`local.Dy`)) (`local.S`)))))
  (set `self.TiltTarget` (* (`KismetMathLibrary.ClampVectorSize` (`local.Wv`) 0.0 1.0) (`self.TargetMax`))))

(fn `PointerOver`
  (returns (Over :type Boolean))
  (locals (Along :type "Float (double-precision)") (Hit :type "Vector Structure"))
  (bind (_loc _dir _ok) (`PlayerController.DeprojectMousePositionToWorld` (`GameplayStatics.GetPlayerController` 0)))
  (if (and _ok (not (`self.Dropped`)) (< (.z _dir) -0.05) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
    (if (CTL_Inspecting (`self.Ctl`))
      (return false)
      (else
        (set `local.Along` (/ (- (`self.GlassZ`) (.z _loc)) (.z _dir)))
        (set `local.Hit` (+ _loc (* _dir (`local.Along`))))
        (return (and (> (`local.Along`) 0.0) (< (`KismetMathLibrary.VSizeXY` (- (`local.Hit`) (`self.PivotLoc`))) (`self.GlassR`))))))
    (else
      (return false))))

(fn `Step`
  (params (Dt :type "Float (double-precision)"))
  (locals (F :type "Vector Structure") (Sp :type "Float (double-precision)") (Dec :type "Float (double-precision)"))
  (set `local.F` (- (* (`self.Tilt`) (- (`self.SpringK`))) (* (`self.TiltV`) (`self.Damping`))))
  (if (and (or (`self.Grabbed`) (`self.Remote`)) (not (`self.Dropped`)))
    (set `local.F` (+ (`local.F`) (- (* (- (`self.TiltTarget`) (`self.Tilt`)) (`self.HandK`)) (* (`self.TiltV`) (`self.HandC`))))))
  (set `self.TiltV` (+ (`self.TiltV`) (* (`local.F`) (`local.Dt`))))
  (set `self.Tilt` (`KismetMathLibrary.ClampVectorSize` (+ (`self.Tilt`) (* (`self.TiltV`) (`local.Dt`))) 0.0 (`self.MaxTilt`)))
  (if (not (`self.Dropped`))
    (set `self.Vel` (+ (`self.Vel`) (* (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.Sin` (.x (`self.Tilt`))) (`KismetMathLibrary.Sin` (.y (`self.Tilt`))) 0.0) (* (`self.Gravity`) (`local.Dt`)))))
    (set `local.Sp` (`KismetMathLibrary.VSize` (`self.Vel`)))
    (if (> (`local.Sp`) 1e-09)
      (set `local.Dec` (`KismetMathLibrary.FMin` (`local.Sp`) (* (+ 0.012 (* 0.25 (`local.Sp`))) (`local.Dt`))))
      (set `self.Vel` (* (`self.Vel`) (/ (- (`local.Sp`) (`local.Dec`)) (`local.Sp`)))))
    (set `self.P` (+ (`self.P`) (* (`self.Vel`) (`local.Dt`))))
    (`self.Collide`)
    (set `self.Clock` (+ (`self.Clock`) (`local.Dt`)))
    (if (< (`KismetMathLibrary.VSize` (`self.P`)) (- (`self.HoleR`) 0.003))
      (set `self.Dropped` true)
      (set `self.Grabbed` false)
      (set `self.DropFrom` (`self.P`)))))

(fn `Collide`
  (locals (Rho :type "Float (double-precision)") (Reach :type "Float (double-precision)") (N :type "Vector Structure") (D :type "Vector Structure") (Dist :type "Float (double-precision)") (C :type "Vector Structure") (Dir :type "Vector Structure"))
  (set `local.Rho` (`KismetMathLibrary.VSize` (`self.P`)))
  (if (> (`local.Rho`) (- (`self.OuterR`) (`self.BallR`)))
    (set `local.N` (/ (`self.P`) (- (`local.Rho`))))
    (set `self.P` (* (`local.N`) (- (`self.BallR`) (`self.OuterR`))))
    (`self.Bounce` (`local.N`)))
  (set `local.Reach` (+ (`self.BallR`) (`self.WallHalf`)))
  (for _arc (`self.Arcs`)
    (set `local.Rho` (`KismetMathLibrary.VSize` (`self.P`)))
    (if (and (< (`KismetMathLibrary.Abs` (- (`local.Rho`) (.x _arc))) (`local.Reach`)) (> (`local.Rho`) 0.0001))
      (if (< (`KismetMathLibrary.Abs` (`KismetMathLibrary.NormalizeAxis` (- (`KismetMathLibrary.DegAtan2` (.y (`self.P`)) (.x (`self.P`))) (.y _arc)))) (.z _arc))
        (if (> (`local.Rho`) (.x _arc))
          (set `local.N` (/ (`self.P`) (`local.Rho`)))
          (set `self.P` (* (`local.N`) (+ (.x _arc) (`local.Reach`))))
          (else
            (set `local.N` (/ (`self.P`) (- (`local.Rho`))))
            (set `self.P` (* (`local.N`) (- (`local.Reach`) (.x _arc))))))
        (`self.Bounce` (`local.N`)))))
  (for _post (`self.Posts`)
    (set `local.D` (- (`self.P`) _post))
    (set `local.Dist` (`KismetMathLibrary.VSize` (`local.D`)))
    (if (and (< (`local.Dist`) (+ (`self.BallR`) (`self.PostR`))) (> (`local.Dist`) 0.00001))
      (set `local.N` (/ (`local.D`) (`local.Dist`)))
      (set `self.P` (+ _post (* (`local.N`) (+ (`self.BallR`) (`self.PostR`)))))
      (`self.Bounce` (`local.N`))))
  (for _spoke (`self.Spokes`)
    (set `local.Dir` (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.DegCos` (.x _spoke)) (`KismetMathLibrary.DegSin` (.x _spoke)) 0.0))
    (set `local.C` (* (`local.Dir`) (`KismetMathLibrary.FClamp` (`KismetMathLibrary.Dot_VectorVector` (`self.P`) (`local.Dir`)) (.y _spoke) (.z _spoke))))
    (set `local.D` (- (`self.P`) (`local.C`)))
    (set `local.Dist` (`KismetMathLibrary.VSize` (`local.D`)))
    (if (and (< (`local.Dist`) (`local.Reach`)) (> (`local.Dist`) 0.00001))
      (set `local.N` (/ (`local.D`) (`local.Dist`)))
      (set `self.P` (+ (`local.C`) (* (`local.N`) (`local.Reach`))))
      (`self.Bounce` (`local.N`)))))

(fn `Bounce`
  (params (N :type "Vector Structure"))
  (locals (Vn :type "Float (double-precision)"))
  (set `local.Vn` (`KismetMathLibrary.Dot_VectorVector` (`self.Vel`) (`local.N`)))
  (if (< (`local.Vn`) 0.0)
    (set `self.Vel` (- (`self.Vel`) (* (`local.N`) (* (+ 1.0 (`self.Restitution`)) (`local.Vn`)))))
    (if (and (< (`local.Vn`) -0.035) (> (- (`self.Clock`) (`self.LastHit`)) 0.05))
      (set `self.LastHit` (`self.Clock`))
      (set `self.Hits` (+ (`self.Hits`) 1))
      (`GameplayStatics.PlaySound2D` (`self.HitSound`) (`KismetMathLibrary.FClamp` (* (* (`local.Vn`) -2.6) (`self.HitVolume`)) 0.03 1.0) (`KismetMathLibrary.RandomFloatInRange` 0.92 1.12)))))

(fn `ApplyPose`
  (locals (Rot :type "Rotator Structure") (K :type "Float (double-precision)") (L :type "Vector Structure") (Q :type "Vector Structure") (Sc :type "Float (double-precision)"))
  (set `local.Rot` (`KismetMathLibrary.MakeRotFromZX` (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.Tan` (.x (`self.Tilt`))) (- (`KismetMathLibrary.Tan` (.y (`self.Tilt`)))) 1.0) (1.0 0.0 0.0)))
  (if (`KismetSystemLibrary.IsValid` (`self.Tray`))
    (`self.K2_SetActorRotation` (`self.Tray`) (`local.Rot`) false))
  (if (`KismetSystemLibrary.IsValid` (`self.Ball`))
    (if (`self.DropStarted`)
      (set `local.K` (`KismetMathLibrary.FClamp` (/ (`self.DropT`) 0.28) 0.0 1.0))
      (set `local.Q` (* (`self.DropFrom`) (- 1.0 (`local.K`))))
      (set `local.L` (`KismetMathLibrary.MakeVector` (* (.x (`local.Q`)) 100.0) (* (.y (`local.Q`)) -100.0) (- (* (`self.BallR`) 100.0) (* 1.6 (* (`local.K`) (`local.K`))))))
      (set `local.Sc` (- 1.0 (* 0.3 (`local.K`))))
      (`self.SetActorScale3D` (`self.Ball`) (`KismetMathLibrary.MakeVector` (`local.Sc`) (`local.Sc`) (`local.Sc`)))
      (if (and (>= (`local.K`) 1.0) (not (`self.Sunk`)))
        (set `self.Sunk` true)
        (`self.SetActorHiddenInGame` (`self.Ball`) true))
      (else
        (set `local.L` (`KismetMathLibrary.MakeVector` (* (.x (`self.P`)) 100.0) (* (.y (`self.P`)) -100.0) (* (`self.BallR`) 100.0)))))
    (`self.K2_SetActorLocation` (`self.Ball`) (+ (`self.PivotLoc`) (`KismetMathLibrary.GreaterGreater_VectorRotator` (`local.L`) (`local.Rot`))) false true)))
'''.replace('HSTEP', H)
    .replace('MECH_Unlock', MECH % 'Unlock')
    .replace('CTL_ViewTag', CTL % 'ViewTag').replace('CTL_GoToView', CTL % 'GoToView').replace('CTL_MazeSolved', CTL % 'MazeSolved')
    .replace('CTL_BackOpened', CTL % 'BackOpened').replace('CTL_ShowCaption', CTL % 'ShowCaption').replace('CTL_Inspecting', CTL % 'Inspecting'))

# Written first, so that every function has its pins before anything calls it.
MAZE_SIGNATURES_DSL = r'''
(fn `Step`
  (params (Dt :type "Float (double-precision)")))

(fn `Bounce`
  (params (N :type "Vector Structure")))

(fn `DragTo`
  (params (Dx :type "Float (double-precision)") (Dy :type "Float (double-precision)")))

(fn `PointerOver`
  (returns (Over :type Boolean))
  (return false))
'''

MAZE_VARS = {
    # category: (type name, container, names)
    'object': {
        'Tray': '/Script/Engine.Actor', 'Ball': '/Script/Engine.Actor', 'DoorA': BP + 'BP_DialMech.BP_DialMech_C', 'DoorB': BP + 'BP_DialMech.BP_DialMech_C',
        'Ctl': BP + 'BP_VesperController.BP_VesperController_C', 'RollComp': '/Script/Engine.AudioComponent',
        'HitSound': '/Script/Engine.SoundBase', 'RollSound': '/Script/Engine.SoundBase', 'KnockSound': '/Script/Engine.SoundBase',
        'ClunkSound': '/Script/Engine.SoundBase', 'WhooshSound': '/Script/Engine.SoundBase'},
    'vector_array': ('Arcs', 'Posts', 'Spokes'),
    'vector': ('P', 'Vel', 'Tilt', 'TiltV', 'TiltTarget', 'Right', 'Fwd', 'PivotLoc', 'DropFrom'),
    'float': ('BallR', 'HoleR', 'OuterR', 'WallHalf', 'PostR', 'MaxTilt', 'TargetMax', 'HandK', 'HandC', 'SpringK', 'Damping', 'Gravity', 'Restitution',
              'GlassZ', 'GlassR', 'HitVolume', 'RollVolume', 'Acc', 'Clock', 'LastHit', 'DropT', 'GrabX', 'GrabY'),
    'bool': ('Grabbed', 'Remote', 'Dropped', 'DropStarted', 'Sunk', 'Solved', 'Touched', 'Hovered'),
    'int': ('Hits',),
}
MAZE_FUNCTIONS = ('Step', 'Collide', 'Bounce', 'ApplyPose', 'PointerOver', 'BeginGrab', 'DragTo')


async def build_blueprints(maze=True, controller=True):
    """Controller first (the maze calls its events), then BP_Maze."""
    out = {}
    if controller:
        ctl = {'refPath': BP + 'BP_VesperController.BP_VesperController'}
        for flag in ('MazeDone', 'BackOpen'):
            try:
                await call_tool(BT + 'AddVariable', blueprint=ctl, name=flag, typeName='bool', options={'category': 'Maze'})
                await call_tool(BT + 'SetVariableInstanceEditable', blueprint=ctl, variableName=flag, bInstanceEditable=True)
            except Exception as e:
                out[flag] = str(e)[:160]
        try:
            out['controller_write'] = str(await call_tool(DSL + 'Write', assetPath=BP + 'BP_VesperController', dsl=CONTROLLER_DSL))[:300]
        except Exception as e:
            out['controller_write_error'] = str(e)[:3000]
            return out
        out['controller_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ctl))[:200]
        EAL.save_asset(BP + 'BP_VesperController', only_if_is_dirty=False)
    if not maze:
        return out
    path = BP + 'BP_Maze'
    ref = {'refPath': path + '.BP_Maze'}
    if unreal.load_asset(path) is None:
        # (the toolset's own Create refused here with "Could not create Blueprint"; the factory does the same job)
        f = unreal.BlueprintFactory()
        f.set_editor_property('parent_class', unreal.Actor)
        out['create'] = AT.create_asset('BP_Maze', '/Game/Vesper/Blueprints', unreal.Blueprint, f).get_path_name()
    notes = []
    async def add(tool, **kw):
        try:
            await call_tool(BT + tool, **kw)
        except Exception as e:
            notes.append(kw.get('name', kw.get('variableName', '?')) + ': ' + str(e)[:90])
    for n, cls in MAZE_VARS['object'].items():
        await add('AddObjectVariable', blueprint=ref, name=n, objectClass={'refPath': cls}, options={'category': 'Maze'})
    for n in MAZE_VARS['vector_array']:
        await add('AddVariable', blueprint=ref, name=n, typeName='Vector', options={'category': 'Maze', 'containerType': 'Array'})
    for kind, tn in (('vector', 'Vector'), ('float', 'float'), ('bool', 'bool'), ('int', 'int')):
        for n in MAZE_VARS[kind]:
            await add('AddVariable', blueprint=ref, name=n, typeName=tn, options={'category': 'Maze'})
    every = list(MAZE_VARS['object']) + list(MAZE_VARS['vector_array']) + [n for k in ('vector', 'float', 'bool', 'int') for n in MAZE_VARS[k]]
    for n in every:
        await add('SetVariableInstanceEditable', blueprint=ref, variableName=n, bInstanceEditable=True)
    for fn in MAZE_FUNCTIONS:
        await add('AddFunctionGraph', blueprint=ref, graphName=fn)
    out['notes'] = notes[:12]
    try:
        await call_tool(DSL + 'Write', assetPath=path, dsl=MAZE_SIGNATURES_DSL)
        out['maze_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=MAZE_DSL))[:300]
    except Exception as e:
        out['maze_write_error'] = str(e)[:6000]
        return out
    out['maze_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:400]
    EAL.save_asset(path, only_if_is_dirty=False)
    return out
