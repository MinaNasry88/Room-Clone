# Unreal side of the three sign dials on the casket's left face (puzzle 5). exec() this inside the editor's
# Python (execute_python), then call the functions; each one can be run again safely.
#
#   import_textures()  T_SignDial, T_SignPlate
#   build_blueprints() BP_SignsPuzzle, and the controller's share (key 8 / 9, hint lines, the pins-down event)
#   build_material()   M_VesperEngraved: metal with cuts filled with dark enamel, read from one texture
#                      (blue = the cut, red/green = how the cut's walls lean)
#   set_instances()    M_SignDial (silvered) and M_SignPlate (brass)
#   place_parts()      plate, three dials, left drawer with the wheel and the crank in it
#   place_mechs()      a BP_DialMech per dial, one for the drawer, the puzzle actor, two remarks
#   place_cameras()    Cam_Signs (key 8) and Cam_SignsDrawer
#   strays()           unattached mesh actors that are not where blender/export/manifest.json puts them
#
# Left face: outward is -X, the viewer's right is +Y. Dial I is the one on the viewer's left.
import unreal, json, math

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
T = '/Game/Vesper/Textures/'
M = '/Game/Vesper/Materials/'
BP = '/Game/Vesper/Blueprints/'
SND = '/Game/Vesper/Audio/'
MANIFEST = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/blender/export/manifest.json'

DIALS = (('I', -9.5, 6, 3), ('II', 0.0, 2, 1), ('III', 9.5, 7, 4))    # tag, y, sign under the pointer at the start, sign wanted
DIAL_X, DIAL_Z = -19.26, 23.0
STEP = math.pi / 4


def level_actors():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return sub, {a.get_actor_label(): a for a in sub.get_all_level_actors()}


# ------------------------------------------------------------------------------------------- material
def build_material(save=True):
    """save=False rebuilds the graph while Play mode runs (assets cannot be saved then)."""
    path = M + 'M_VesperEngraved'
    m = unreal.load_asset(path)          # EditorAssetLibrary answers "no such asset" while Play mode runs
    if m:
        MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset('M_VesperEngraved', '/Game/Vesper/Materials', unreal.Material, unreal.MaterialFactoryNew())
    C = MEL.connect_material_expressions
    P = unreal.MaterialProperty
    ST = unreal.MaterialSamplerType

    def E(cls, x, y, **kw):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def scalar(name, value, x, y):
        return E(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value)

    def lerp(a, ao, b, bo, alpha, x, y):
        e = E(unreal.MaterialExpressionLinearInterpolate, x, y)
        C(a, ao, e, 'A'); C(b, bo, e, 'B'); C(alpha, 'B', e, 'Alpha')
        return e

    uv = E(unreal.MaterialExpressionTextureCoordinate, -1900, 0)
    # the mesh's UVs address the engraving; the metal's own texture repeats at its real size
    ds = E(unreal.MaterialExpressionVectorParameter, -1900, 200, parameter_name='DetailScale', default_value=unreal.LinearColor(1, 1, 0, 0))
    dsm = E(unreal.MaterialExpressionComponentMask, -1700, 200, r=True, g=True, b=False, a=False); C(ds, '', dsm, '')
    uvd = E(unreal.MaterialExpressionMultiply, -1500, 100); C(uv, '', uvd, 'A'); C(dsm, '', uvd, 'B')

    def tex(name, default, sampler, y, uvn):
        t = E(unreal.MaterialExpressionTextureSampleParameter2D, -1250, y, parameter_name=name, texture=unreal.load_asset(T + default), sampler_type=sampler)
        C(uvn, '', t, 'UVs')
        return t

    col = tex('Color', 'Metal048A_1K-JPG_Color', ST.SAMPLERTYPE_COLOR, -500, uvd)
    rgh = tex('Roughness', 'Metal048A_1K-JPG_Roughness', ST.SAMPLERTYPE_MASKS, -200, uvd)
    met = tex('Metalness', 'Metal048A_1K-JPG_Metalness', ST.SAMPLERTYPE_MASKS, 100, uvd)
    nrm = tex('Normal', 'Metal048A_1K-JPG_NormalGL', ST.SAMPLERTYPE_NORMAL, 400, uvd)
    eng = tex('Engraving', 'T_SignDial', ST.SAMPLERTYPE_LINEAR_COLOR, 750, uv)

    tint = E(unreal.MaterialExpressionVectorParameter, -1250, -700, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))
    base = E(unreal.MaterialExpressionMultiply, -900, -550); C(col, 'RGB', base, 'A'); C(tint, '', base, 'B')
    ink = E(unreal.MaterialExpressionVectorParameter, -900, -380, parameter_name='InkColor', default_value=unreal.LinearColor(0.006, 0.005, 0.01, 1))
    MEL.connect_material_property(lerp(base, '', ink, '', eng, -600, -500), '', P.MP_BASE_COLOR)

    r1 = E(unreal.MaterialExpressionMultiply, -900, -200); C(rgh, 'R', r1, 'A'); C(scalar('RoughMul', 1.0, -1250, -80), '', r1, 'B')
    MEL.connect_material_property(lerp(r1, '', scalar('InkRough', 0.42, -900, -80), '', eng, -600, -200), '', P.MP_ROUGHNESS)

    inv = E(unreal.MaterialExpressionOneMinus, -900, 150); C(eng, 'B', inv, '')
    mm = E(unreal.MaterialExpressionMultiply, -600, 100); C(met, 'R', mm, 'A'); C(inv, '', mm, 'B')
    # below 1 the metal keeps some of its colour where it mirrors only the dark room (lacquered brass)
    ma = E(unreal.MaterialExpressionMultiply, -450, 130); C(mm, '', ma, 'A'); C(scalar('MetalAmount', 1.0, -600, 190), '', ma, 'B')
    MEL.connect_material_property(ma, '', P.MP_METALLIC)

    # enamel is a dull dielectric: without this it shines pale under the candle
    MEL.connect_material_property(lerp(scalar('MetalSpecular', 0.5, -900, 230), '', scalar('InkSpecular', 0.08, -900, 310), '', eng, -600, 260), '', P.MP_SPECULAR)

    # normal: the metal's grain, flat under the enamel, plus the lean of the cut's walls
    flat = E(unreal.MaterialExpressionConstant3Vector, -1250, 600, constant=unreal.LinearColor(0, 0, 1, 0))
    n1 = E(unreal.MaterialExpressionLinearInterpolate, -900, 400); C(flat, '', n1, 'A'); C(nrm, 'RGB', n1, 'B'); C(scalar('NormalStrength', 1.0, -1250, 300), '', n1, 'Alpha')
    n1f = lerp(n1, '', flat, '', eng, -700, 500)
    exy = E(unreal.MaterialExpressionComponentMask, -1000, 800, r=True, g=True, b=False, a=False); C(eng, 'RGB', exy, '')
    e2 = E(unreal.MaterialExpressionMultiply, -850, 800, const_b=2.0); C(exy, '', e2, 'A')
    e3 = E(unreal.MaterialExpressionAdd, -700, 800, const_b=-1.0); C(e2, '', e3, 'A')
    gxy = E(unreal.MaterialExpressionMultiply, -550, 850); C(e3, '', gxy, 'A'); C(scalar('GrooveDepth', 1.0, -850, 950), '', gxy, 'B')
    nxy = E(unreal.MaterialExpressionComponentMask, -500, 450, r=True, g=True, b=False, a=False); C(n1f, '', nxy, '')
    nz = E(unreal.MaterialExpressionComponentMask, -500, 600, r=False, g=False, b=True, a=False); C(n1f, '', nz, '')
    sxy = E(unreal.MaterialExpressionAdd, -350, 550); C(nxy, '', sxy, 'A'); C(gxy, '', sxy, 'B')
    app = E(unreal.MaterialExpressionAppendVector, -200, 580); C(sxy, '', app, 'A'); C(nz, '', app, 'B')
    nn = E(unreal.MaterialExpressionNormalize, -60, 580); C(app, '', nn, 'VectorInput')
    MEL.connect_material_property(nn, '', P.MP_NORMAL)

    MEL.recompile_material(m)
    if save:
        EAL.save_asset(path, only_if_is_dirty=False)
    return {'expressions': MEL.get_num_material_expressions(m), 'scalars': [str(n) for n in MEL.get_scalar_parameter_names(m)]}


# name: (metal it copies its textures and tint from, engraving, metal texture repeats across the UV square, extra scalars)
INSTANCES = {
    'M_SignDial': ('M_Silvered', 'T_SignDial', (0.345, 0.345), {'RoughMul': 1.0, 'GrooveDepth': 0.35}),
    # Polished brass facing the candle mirrors the dark room and goes black, and then the cut lines read lighter
    # than the plate. A satin, slightly lacquered brass stays gold all over, so the enamel reads dark on it.
    'M_SignPlate': ('M_Brass', 'T_SignPlate', (1.5, 0.75), {'RoughMul': 2.2, 'MetalAmount': 0.78, 'GrooveDepth': 0.0, 'InkSpecular': 0.05,
                                                             'Tint': (0.95, 0.74, 0.44), 'InkColor': (0.004, 0.003, 0.006)}),
}


def set_instances(extra=None):
    out = {}
    parent = unreal.load_asset(M + 'M_VesperEngraved')
    for name, (src, engt, sc, scalars) in INSTANCES.items():
        p = M + name
        mi = unreal.load_asset(p) or AT.create_asset(name, '/Game/Vesper/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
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
        EAL.save_asset(p, only_if_is_dirty=False)
        out[name] = vals
    return out


def dress_drawer_parts():
    """Material overrides on the two drawer finds, by slot name. Run again after re-importing either mesh.
    - The crank's square socket is modelled as a dark face, not a hole. In glossy ink it catches the key light
      from the drawer camera and reads white, so it gets a dead-matte black of its own (M_Recess).
    - The great wheel's web: aged brass has non-metal blemishes in its metalness map, and lying flat under the
      key light one of them shows as a cream fleck on a spoke. Polished brass is clean there."""
    name = 'M_Recess'
    mi = unreal.load_asset(M + name) or AT.create_asset(name, '/Game/Vesper/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(M + 'M_VesperFlat'))
    MEL.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(0.004, 0.003, 0.005, 1))
    for k, v in (('Metallic', 0.0), ('Roughness', 1.0), ('Specular', 0.0)):
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_asset(M + name, only_if_is_dirty=False)
    path = '/Game/Vesper/Meshes/SM_Drawer_Crank'
    mesh = unreal.load_asset(path)
    idx = [str(s.material_slot_name) for s in mesh.static_materials].index('M_Ink')
    mesh.modify()
    mesh.set_material(idx, mi)
    EAL.save_asset(path, only_if_is_dirty=False)
    out = {'crank': [(str(s.material_slot_name), s.material_interface.get_name()) for s in mesh.static_materials]}
    path = '/Game/Vesper/Meshes/SM_Drawer_Gear'
    mesh = unreal.load_asset(path)
    idx = [str(s.material_slot_name) for s in mesh.static_materials].index('M_BrassAged')
    mesh.modify()
    mesh.set_material(idx, unreal.load_asset(M + 'M_Brass'))
    EAL.save_asset(path, only_if_is_dirty=False)
    out['gear'] = [(str(s.material_slot_name), s.material_interface.get_name()) for s in mesh.static_materials]
    return out


def import_textures():
    """The two engraving textures from blender/export (painted by blender/tools/sign_dials.py)."""
    out = {}
    for name in ('T_SignDial', 'T_SignPlate'):
        t = unreal.AssetImportTask()
        t.filename = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/blender/export/' + name + '.png'
        t.destination_path = '/Game/Vesper/Textures'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(T + name)
        a.modify()
        # never streamed: the signs must be sharp on the first frame of a cut to the dials (a few MB in all)
        a.set_editor_properties({'srgb': False, 'compression_settings': unreal.TextureCompressionSettings.TC_BC7, 'lod_group': unreal.TextureGroup.TEXTUREGROUP_WORLD,
                                 'never_stream': True})
        EAL.save_asset(T + name, only_if_is_dirty=False)
        out[name] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()]
    return out


# ----------------------------------------------------------------------------------------------- level
def place_parts():
    sub, by = level_actors()

    def place(label, mesh, loc, movable=False, parent=None):
        a = by.get(label)
        if a is None:
            a = sub.spawn_actor_from_object(unreal.load_asset('/Game/Vesper/Meshes/' + mesh), unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(label)
        a.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.Rotator(0, 0, 0), False, False)
        a.set_folder_path('Casket')
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE if movable else unreal.ComponentMobility.STATIC)
        if parent is not None and a.get_attach_parent_actor() != parent:
            a.attach_to_actor(parent, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
        by[label] = a
        return a

    place('SM_Signs_Fixed', 'SM_Signs_Fixed', (0, 0, 0))
    for tag, y, start, want in DIALS:
        place('SM_SignDial_' + tag, 'SM_SignDial', (DIAL_X, y, DIAL_Z), movable=True)
    d = place('SM_DrawerL', 'SM_DrawerL', (-19.0, 0.0, 10.2), movable=True)
    place('SM_Drawer_Gear', 'SM_Drawer_Gear', (-12.8, 4.0, 9.33), movable=True, parent=d)
    place('SM_Drawer_Crank', 'SM_Drawer_Crank', (-11.0, -4.5, 8.97), movable=True, parent=d)
    return sorted(k for k in by if k.startswith('SM_Sign') or k.startswith('SM_DrawerL') or k.startswith('SM_Drawer_'))


def place_mechs():
    sub, by = level_actors()
    mech_cls = unreal.load_asset(BP + 'BP_DialMech').generated_class()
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

    left = unreal.Vector(-1, 0, 0)
    up = unreal.Vector(0, 0, 1)
    for i, (tag, y, start, want) in enumerate(DIALS):
        m = actor('Mech_Sign' + tag, mech_cls, (DIAL_X, y, DIAL_Z))
        m.set_editor_properties({
            'Part': by['SM_SignDial_' + tag], 'X': start * STEP, 'Axis': left, 'RefUp': up, 'Linear': False, 'Relative': False, 'Locked': False,
            'PickInner': 0.0, 'PickOuter': 3.75, 'PickByTrace': True, 'MinTrackR': 0.5,
            'DetentPitch': STEP, 'DetentStrength': 150.0, 'Damping': 12.0, 'Friction': 0.4,
            'MinX': -1.0e9, 'MaxX': 1.0e9,
            'ClickSound': unreal.load_asset(SND + 'S_DialClick'), 'ClickVolume': 0.85, 'ClickPitch': 1.18 + 0.06 * i,
        })
        # show each dial in the editor as it will stand when play begins
        by['SM_SignDial_' + tag].set_actor_rotation(unreal.MathLibrary.rotator_from_axis_and_angle(left, math.degrees(start * STEP)), False)
    d = actor('Mech_DrawerL', mech_cls, (-19.0, 0.0, 10.2))
    d.set_editor_properties({
        'Part': by['SM_DrawerL'], 'X': 0.0, 'Axis': left, 'RefUp': up, 'Linear': True, 'Locked': True,
        'DetentPitch': 0.0, 'DetentStrength': 0.0, 'Damping': 7.0, 'Friction': 0.5, 'MinX': 0.0, 'MaxX': 0.104,
        'Restitution': 0.22, 'BounceMin': 0.05, 'LimitSound': unreal.load_asset(SND + 'S_DrawerThunk'), 'LimitVolume': 1.0,
    })
    if unreal.load_asset(BP + 'BP_SignsPuzzle'):
        p = actor('Puzzle_Signs', unreal.load_asset(BP + 'BP_SignsPuzzle').generated_class(), (DIAL_X, 0.0, DIAL_Z))
        p.set_editor_properties({
            'DialA': by['Mech_SignI'], 'DialB': by['Mech_SignII'], 'DialC': by['Mech_SignIII'], 'Drawer': d,
            'WantA': DIALS[0][3], 'WantB': DIALS[1][3], 'WantC': DIALS[2][3],
            'PinSound': unreal.load_asset(SND + 'S_LeafTick'), 'ClunkSound': unreal.load_asset(SND + 'S_SolveClunk'), 'LatchSound': unreal.load_asset(SND + 'S_CatchLatch'),
        })
    rem_cls = unreal.load_asset(BP + 'BP_Remark').generated_class()
    for label, item, line in (
            ('Remark_Crank', 'SM_Drawer_Crank', 'A crank handle, its socket cut square. Something on this casket is meant to be wound.'),
            ('Remark_Wheel', 'SM_Drawer_Gear', 'A great wheel of twenty-four teeth. It wants an arbor, and company.')):
        r = actor(label, rem_cls, tuple(by[item].get_actor_location().to_tuple()))
        r.set_editor_properties({'Item': by[item], 'Line': line, 'Seconds': 7.0})
    return out


CAMERAS = {
    # label: (tag, location, look-at point, focal length, f-stop, actor the focus follows or None, offset from its pivot)
    # Both sit high: a camera level with the dials looks straight through the candle flame.
    'Cam_Signs': ('Cam.Signs', (-92.0, -12.0, 56.0), (-19.3, 0.0, 23.6), 70.0, 5.6, None, None),
    'Cam_SignsDrawer': ('Cam.SignsDrawer', (-74.0, -22.0, 64.0), (-27.0, 1.0, 11.0), 58.0, 5.6, 'SM_DrawerL', (5.5, 0.0, -1.0)),
}


def place_cameras(cams=None):
    sub, by = level_actors()
    out = {}
    for label, (tag, loc, target, focal, fstop, follow, offset) in (cams or CAMERAS).items():
        a = by.get(label)
        if a is None:
            a = sub.duplicate_actor(by['Cam_Drawer'], None, unreal.Vector(0, 0, 0))
            a.set_actor_label(label)
        rot = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*loc), unreal.Vector(*target))
        a.set_actor_location_and_rotation(unreal.Vector(*loc), rot, False, False)
        a.set_folder_path('Cameras')
        a.tags = [unreal.Name(tag)]
        c = a.get_cine_camera_component()
        c.set_editor_property('current_focal_length', focal)
        c.set_editor_property('current_aperture', fstop)
        fs = c.focus_settings          # the copy of Cam_Drawer arrives following the medallion
        fs.manual_focus_distance = (unreal.Vector(*target) - unreal.Vector(*loc)).length()
        if follow:
            fs.focus_method = unreal.CameraFocusMethod.TRACKING
            ts = fs.tracking_focus_settings
            ts.actor_to_track = by[follow]
            ts.relative_offset = unreal.Vector(*offset)
            fs.tracking_focus_settings = ts
        else:
            fs.focus_method = unreal.CameraFocusMethod.MANUAL
        c.set_editor_property('focus_settings', fs)
        out[label] = {'rot': [round(rot.pitch, 2), round(rot.yaw, 2)], 'focus': round(fs.manual_focus_distance, 1), 'hfov': round(c.get_horizontal_field_of_view(), 2)}
    return out


# ----------------------------------------------------------------------------------------- blueprints
BT = 'BlueprintToolsets.BlueprintToolset.'
DSL = 'BlueprintToolsets.BlueprintDslToolset.'
MECH = '`/Game/Vesper/Blueprints/BP_DialMech.%s`'
CTL = '`/Game/Vesper/Blueprints/BP_VesperController.%s`'

# The controller's part: the pins-down flag, the two views, and where the hint line now leads.
# (build_maze.py writes a longer H event that carries on past this one: run its build_blueprints() after this.)
CONTROLLER_DSL = r'''
(event `SignsSolved`
  (set `self.PinsDown` true)
  (`self.ShowCaption` "Three pins fall, one after another." 7.0)
  (`KismetSystemLibrary.Delay` 1.1)
  (`self.GoToView` "Cam.SignsDrawer" 2.0))

(event `SignsDrawerOpened`
  (set `self.SignsDrawerSeen` true)
  (`self.ShowCaption` "A crank handle, and a great wheel of twenty-four teeth. Their places are elsewhere on the casket." 8.0))

(event `Key|Eight`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.Signs" 1.4)))

(event `Key|Nine`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.GoToView` "Cam.SignsDrawer" 1.4)))

(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (`self.ShowCaption` "The crank and the great wheel wait in their drawer. Their places are elsewhere on the casket." 8.0)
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

# The puzzle actor: when all three dials rest on their signs, three pins drop one after another (rising pitch),
# the case thumps, and the left drawer is let go with a small push.
PUZZLE_DSL = r'''
(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (if (and (not (`self.Solved`)) (`KismetSystemLibrary.IsValid` (`self.DialA`)) (`KismetSystemLibrary.IsValid` (`self.DialB`)) (`KismetSystemLibrary.IsValid` (`self.DialC`)) (`KismetSystemLibrary.IsValid` (`self.Drawer`)))
    (bind _a (MECH_SettledAt (`self.DialA`) 8 (`self.WantA`)))
    (bind _b (MECH_SettledAt (`self.DialB`) 8 (`self.WantB`)))
    (bind _c (MECH_SettledAt (`self.DialC`) 8 (`self.WantC`)))
    (if (and _a _b _c)
      (set `self.Solved` true)
      (MECH_Lock (`self.DialA`))
      (MECH_Lock (`self.DialB`))
      (MECH_Lock (`self.DialC`))
      (`KismetSystemLibrary.Delay` 0.25)
      (`GameplayStatics.PlaySound2D` (`self.PinSound`) 1.0 0.9)
      (`KismetSystemLibrary.Delay` 0.22)
      (`GameplayStatics.PlaySound2D` (`self.PinSound`) 1.0 1.0)
      (`KismetSystemLibrary.Delay` 0.22)
      (`GameplayStatics.PlaySound2D` (`self.PinSound`) 1.0 1.12)
      (`KismetSystemLibrary.Delay` 0.3)
      (`GameplayStatics.PlaySound2D` (`self.ClunkSound`))
      (`PlayerController.ClientStartCameraShake` :`self` _pc :`Shake` "/Game/Vesper/Blueprints/BP_SolveShake.BP_SolveShake_C" :`Scale` 0.8)
      (`KismetSystemLibrary.Delay` 0.35)
      (MECH_Unlock (`self.Drawer`) 0.24)
      (`GameplayStatics.PlaySound2D` (`self.LatchSound`))
      (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
      (CTL_SignsSolved _ctl))
    (elif (and (`self.Solved`) (not (`self.Shown`)) (`KismetSystemLibrary.IsValid` (`self.Drawer`)))
      (if (> (MECH_X (`self.Drawer`)) 0.075)
        (set `self.Shown` true)
        (bind _ctl2 (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
        (CTL_SignsDrawerOpened _ctl2)))))
'''.replace('MECH_SettledAt', MECH % 'SettledAt').replace('MECH_Lock', MECH % 'Lock').replace('MECH_Unlock', MECH % 'Unlock').replace('MECH_X', MECH % 'X').replace('CTL_SignsSolved', CTL % 'SignsSolved').replace('CTL_SignsDrawerOpened', CTL % 'SignsDrawerOpened')


async def build_blueprints():
    """Controller first (the puzzle calls its SignsSolved event), then the puzzle Blueprint."""
    out = {}
    ctl = {'refPath': BP + 'BP_VesperController.BP_VesperController'}
    cbp = unreal.load_asset(BP + 'BP_VesperController')
    have = [str(v) for v in unreal.BlueprintEditorLibrary.list_variable_names(cbp)] if hasattr(unreal.BlueprintEditorLibrary, 'list_variable_names') else []
    for flag in ('PinsDown', 'SignsDrawerSeen'):
        if flag not in have:
            try:
                await call_tool(BT + 'AddVariable', blueprint=ctl, name=flag, typeName='bool', options={'category': 'Signs'})
                await call_tool(BT + 'SetVariableInstanceEditable', blueprint=ctl, variableName=flag, bInstanceEditable=True)
            except Exception as e:
                out[flag] = str(e)[:200]
    out['controller_write'] = str(await call_tool(DSL + 'Write', assetPath=BP + 'BP_VesperController', dsl=CONTROLLER_DSL))[:300]
    out['controller_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ctl))[:200]

    path = BP + 'BP_SignsPuzzle'
    ref = {'refPath': path + '.BP_SignsPuzzle'}
    if unreal.load_asset(path) is None:
        out['create'] = str(await call_tool(BT + 'Create', folderPath='/Game/Vesper/Blueprints', assetName='BP_SignsPuzzle', assetType={'refPath': '/Script/Engine.Actor'}))[:200]
        mech = {'refPath': BP + 'BP_DialMech.BP_DialMech_C'}
        for n in ('DialA', 'DialB', 'DialC', 'Drawer'):
            await call_tool(BT + 'AddObjectVariable', blueprint=ref, name=n, objectClass=mech, options={'category': 'Signs'})
        for n in ('PinSound', 'ClunkSound', 'LatchSound'):
            await call_tool(BT + 'AddObjectVariable', blueprint=ref, name=n, objectClass={'refPath': '/Script/Engine.SoundBase'}, options={'category': 'Signs'})
        for n in ('WantA', 'WantB', 'WantC'):
            await call_tool(BT + 'AddVariable', blueprint=ref, name=n, typeName='int', options={'category': 'Signs'})
        await call_tool(BT + 'AddVariable', blueprint=ref, name='Solved', typeName='bool', options={'category': 'Signs'})
        for n in ('DialA', 'DialB', 'DialC', 'Drawer', 'PinSound', 'ClunkSound', 'LatchSound', 'WantA', 'WantB', 'WantC', 'Solved'):
            await call_tool(BT + 'SetVariableInstanceEditable', blueprint=ref, variableName=n, bInstanceEditable=True)
    try:        # added later: the line about the drawer's contents is spoken once
        await call_tool(BT + 'AddVariable', blueprint=ref, name='Shown', typeName='bool', options={'category': 'Signs'})
        await call_tool(BT + 'SetVariableInstanceEditable', blueprint=ref, variableName='Shown', bInstanceEditable=True)
    except Exception as e:
        out['Shown'] = str(e)[:160]
    out['puzzle_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=PUZZLE_DSL))[:300]
    out['puzzle_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:200]
    for p in (BP + 'BP_VesperController', path):
        EAL.save_asset(p, only_if_is_dirty=False)
    return out


# -------------------------------------------------------------------------------------------- checks
def strays(tol=0.05, also=None):
    """Unattached static-mesh actors whose pivot is not where the export manifest puts it (cm).
    also: {label: place} for parts that stand turned at a place of their own, like the sign dials."""
    units = json.load(open(MANIFEST))['units']
    sub, by = level_actors()
    known = {'SM_SignDial_' + tag: (DIAL_X, y, DIAL_Z) for tag, y, s, w in DIALS}
    known.update(also or {})
    out = {}
    for label, a in by.items():
        if not isinstance(a, unreal.StaticMeshActor) or a.get_attach_parent_actor() is not None:
            continue
        mesh = a.static_mesh_component.static_mesh
        if mesh is None:
            continue
        if label in known:
            want = known[label]
        elif mesh.get_name() in units:
            p = units[mesh.get_name()]['pivot']
            want = (p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)
        else:
            continue
        l = a.get_actor_location()
        r = a.get_actor_rotation()
        off = max(abs(l.x - want[0]), abs(l.y - want[1]), abs(l.z - want[2]))
        turned = label not in known and max(abs(r.pitch), abs(r.yaw), abs(r.roll)) > 0.01
        if off > tol or turned:
            out[label] = {'is': [round(l.x, 2), round(l.y, 2), round(l.z, 2)], 'want': [round(v, 2) for v in want], 'rot': [round(r.pitch, 2), round(r.yaw, 2), round(r.roll, 2)]}
    return out
