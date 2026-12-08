# Unreal side of the orrery (puzzle 9) and of the ending. exec() this inside the editor's Python (execute_python),
# then call the functions; each one can be run again safely. Run after build_lift.py's.
#
#   import_textures()   T_Orrery_Hidden: the marks only the glass shows on the orrery's table
#   import_sounds()     S_FinaleSwell, S_StarChime
#   await make_collection()   MPC_Vesper, with the scalar OrreryGhost (0: the glass shows nothing at the orrery)
#   build_lens()        M_VesperGlassHeld again, by build_vesper_glass.py, with its tuned values kept
#   place_parts()       the three ghost arms (drawn into custom depth only, so that nothing but the glass's
#                       material can see them), collision on the orrery and the deck (the held glass rests on
#                       what the pointer is over), Orrery_Focus
#   place_cameras()     Cam_Orrery: under the raised lid, leaning over the table (key O, or a click on the orrery)
#   await build_widget()      WBP_End, the closing card
#   await build_blueprints()  BP_Orrery; the controller's share (the view, the hint line, five events);
#                       BP_HeldGlass's StartMore
#   place_mechs()       Mech_Orrery1..3 (BP_DialMech: twelve detents to the turn) and Puzzle_Orrery
#   strays()            as build_lift.strays()
#
# The three arms are BP_DialMech actors that never pick themselves (PickOuter 0) and never follow the pointer
# themselves (MinTrackR huge): BP_Orrery picks a world where the pointer's ray meets the plane the worlds ride in,
# and while it is held adds the pointer's change of bearing about the sun to that mech's Target. So the worlds
# are pushed, by the mech's own hand spring, against its detents, and a test can push them without a pointer
# (pie_harness.hold(Mech_Orrery1, k * tau / 12)).
#
# Solved when the three worlds rest at their stations: the mechs are locked and one clock, T, runs the finale
# (clunk, swell, six petals tipping open, the star rising out of the sun, the camera drawing in). A click on the
# star then swells it to white, and WBP_End fades in over it; a click on that card opens the level afresh.
import unreal, json, math, re

TOOLS = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/tools/'
_lf = {'__name__': 'build_lift', 'call_tool': globals().get('call_tool')}
exec(compile(open(TOOLS + 'build_lift.py').read(), 'build_lift.py', 'exec'), _lf)
_tr, _mz = _lf['_tr'], _lf['_mz']
MEL, EAL, AT, T, M, BP, SND, MESH, EXP, AUDIO_SRC = (_lf[n] for n in ('MEL', 'EAL', 'AT', 'T', 'M', 'BP', 'SND', 'MESH', 'EXP', 'AUDIO_SRC'))
level_actors, manifest, cm = _lf['level_actors'], _lf['manifest'], _lf['cm']
BT, DSL, MECH, CTL, LIFT, _swap = _lf['BT'], _lf['DSL'], _lf['MECH'], _lf['CTL'], _lf['LIFT'], _lf['_swap']
_forms, _once, _doc = _lf['_forms'], _lf['_once'], _lf['_doc']
UI = '/Game/Vesper/UI/'
UMG = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
MPC = M + 'MPC_Vesper'
TAU = math.tau


# --------------------------------------------------------------------------------------------- imports
def import_textures():
    out = {}
    for name in ('T_Orrery_Hidden',):
        t = unreal.AssetImportTask()
        t.filename = EXP + name + '.png'
        t.destination_path = '/Game/Vesper/Textures'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(T + name)
        a.modify()
        a.set_editor_properties({'srgb': False, 'compression_settings': unreal.TextureCompressionSettings.TC_MASKS, 'lod_group': unreal.TextureGroup.TEXTUREGROUP_WORLD,
                                 'never_stream': True})
        EAL.save_asset(T + name, only_if_is_dirty=False)
        out[name] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()]
    return out


def import_sounds():
    out = {}
    for name, wav in (('S_FinaleSwell', 'finale_swell.wav'), ('S_StarChime', 'star_chime.wav')):
        t = unreal.AssetImportTask()
        t.filename = AUDIO_SRC + wav
        t.destination_path = '/Game/Vesper/Audio'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(SND + name)
        EAL.save_asset(SND + name, only_if_is_dirty=False)
        out[name] = round(a.get_editor_property('duration'), 3)
    return out


async def make_collection():
    """MPC_Vesper: numbers the game sets for every material at once. OrreryGhost: how strongly the held glass
    shows the orrery's hidden marks and ghosts (BP_Orrery raises it once the lid is up)."""
    out = {}
    if unreal.load_asset(MPC) is None:
        r = await call_tool('EditorToolset.MaterialToolset.CreateParameterCollection', folderPath='/Game/Vesper/Materials', assetName='MPC_Vesper')
        out['created'] = str(r)[:120]
    c = unreal.load_asset(MPC)
    scalars = list(c.get_editor_property('scalar_parameters'))
    if 'OrreryGhost' not in [str(p.get_editor_property('parameter_name')) for p in scalars]:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property('parameter_name', 'OrreryGhost')
        p.set_editor_property('default_value', 0.0)
        c.modify()
        c.set_editor_property('scalar_parameters', scalars + [p])
    EAL.save_asset(MPC, only_if_is_dirty=False)
    c = unreal.load_asset(MPC)
    out['scalars'] = {str(p.get_editor_property('parameter_name')): p.get_editor_property('default_value') for p in c.get_editor_property('scalar_parameters')}
    return out


LENS_KEEP = {'HID_GAIN': 'HiddenGain', 'HID_SHADE': 'HiddenShade', 'EDGE_GLOW': 'EdgeGlowStrength', 'GLINT_W': 'WindowGlintStrength',
             'GLINT_C': 'CandleGlintStrength', 'REFLECT': 'Reflectance', 'ROUGH': 'Roughness'}
LENS = {}        # overrides for build_vesper_glass.py: ORR_GAIN, ORR_SHADE, GHOST_PX, GHOST_RIM, GHOST_FILL, ...


def build_lens(save=True, **over):
    """Rebuild the held glass's lens with the orrery layer. Values tuned on the material as it stands are read
    back first, so they survive."""
    lens = unreal.load_asset(M + 'M_VesperGlassHeld')
    ns = {'SAVE': save}
    for var, pname in LENS_KEEP.items():
        ns[var] = MEL.get_material_default_scalar_parameter_value(lens, pname)
    ns.update(LENS)
    ns.update(over)
    exec(compile(open(TOOLS + 'build_vesper_glass.py').read(), 'build_vesper_glass.py', 'exec'), ns)
    out = dict(ns['VESPER_GLASS_BUILD'])
    out['kept'] = {k: round(ns[k], 3) for k in LENS_KEEP}
    return out


# ----------------------------------------------------------------------------------------------- level
SOLID = ('SM_Deck', 'SM_Orrery_Base', 'SM_Orrery_Core', 'SM_Orrery_Arm1', 'SM_Orrery_Arm2', 'SM_Orrery_Arm3') + tuple('SM_Orrery_Petal_%d' % k for k in range(1, 7))
CAMERAS = {
    # label: (tag, location, look-at point, focal length, f-stop, actor the focus follows or None, offset from its pivot)
    # Outside the lid's front edge and a little above its underside, looking down under it over the table: the
    # steepest view the raised lid allows (its edge just closes the top of the frame).
    'Cam_Orrery': ('Cam.Orrery', (5.0, 46.0, 62.0), (0.0, -1.0, 38.0), 45.0, 8.0, 'Orrery_Focus', (0.0, 0.0, 0.0)),
}
# where Cam_Orrery ends the finale: (place, point looked at)
FINALE_CAM = ((4.0, 35.0, 53.0), (0.0, 0.0, 41.0))
GRIP_R = 2.3            # cm about a world's centre within which a press takes hold of it
STAR_R = 3.0            # cm about the star within which a click takes it
PETAL_OPEN = 100.0      # degrees a petal tips outward (the three.js original: 1.75 rad)
CORE_RISE = 2.8         # cm the star climbs out of the open sun
# The finale multiplies the sun's light (BP_Lift.GlowScale) by FINALE_GLOW and raises the star's own glow
# (BP_Lift.CoreMax) to CORE_GLOW: enough for the bloom to give it a halo. Taking the star multiplies both again.
FINALE_GLOW, CORE_GLOW, TAKE_GLOW = 5.0, 600.0, 2.5
# With the glass raised at the orrery its sweep starts this much further from the eye (BP_HeldGlass.StartMore), past
# the lid's front edge: otherwise the glass comes to rest against that edge, a hand's width from the camera.
GLASS_START = 17.0


def place_parts():
    man = manifest()
    orr, units = man['orrery'], man['units']
    sub, by = level_actors()
    out = {}
    KEEP = unreal.AttachmentRule.KEEP_WORLD
    down = orr['sunk'] * 100.0
    sunk = lambda p: (p[0], p[1], p[2] - down)
    # what the held glass's sweep can rest on
    for label in SOLID:
        c = by[label].static_mesh_component
        c.modify()
        c.set_collision_profile_name('BlockAll')
    out['solid'] = len(SOLID)
    # the ghosts: each arm again, standing where it stood that winter. Custom depth only.
    for i, k in enumerate(orr['target']):
        n = 'SM_Orrery_Arm%d' % (i + 1)
        label = 'Ghost_Arm%d' % (i + 1)
        loc = sunk(cm(units[n]['pivot']))
        a = by.get(label)
        if a is None:
            a = sub.spawn_actor_from_object(unreal.load_asset(MESH + n), unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(label)
            by[label] = a
            out[label] = 'new'
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        for prop, v in (('cast_shadow', False), ('render_in_main_pass', False), ('render_in_depth_pass', False), ('render_custom_depth', True),
                        ('visible_in_ray_tracing', False), ('affect_dynamic_indirect_lighting', False), ('affect_distance_field_lighting', False),
                        ('visible_in_reflection_captures', False), ('visible_in_real_time_sky_captures', False)):
            try:
                c.set_editor_property(prop, v)
            except Exception as e:
                out.setdefault('prop_errors', []).append(prop + ': ' + str(e)[:60])
        a.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-360.0 * k / orr['stations']), False, False)
        a.set_folder_path('Casket')
        a.attach_to_actor(by['SM_Orrery_Base'], '', KEEP, KEEP, KEEP, False)
        out.setdefault(label, round(-360.0 * k / orr['stations'], 1))
    # Cam_Orrery's focus follows the sun
    at = by['SM_Orrery_Core'].get_actor_location()
    f = by.get('Orrery_Focus')
    if f is None:
        f = sub.spawn_actor_from_class(unreal.TargetPoint, at, unreal.Rotator(0, 0, 0))
        f.set_actor_label('Orrery_Focus')
        by['Orrery_Focus'] = f
        out['Orrery_Focus'] = 'new'
    f.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    f.set_actor_location(at, False, False)
    f.set_folder_path('Mechanisms')
    f.attach_to_actor(by['SM_Orrery_Base'], '', KEEP, KEEP, KEEP, False)
    return out


def place_cameras(cams=None):
    return _mz['_sd']['place_cameras'](cams or CAMERAS)


def place_mechs():
    man = manifest()
    orr = man['orrery']
    sub, by = level_actors()
    snd = lambda n: unreal.load_asset(SND + n)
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

    mount = cm(orr['mount'])
    step = TAU / orr['stations']
    for i, k in enumerate(orr['start']):
        m = actor('Mech_Orrery%d' % (i + 1), mech_cls, mount)
        m.set_editor_properties({
            # seen from above the worlds go anticlockwise as X grows: station k stands at X = k * step
            'Part': by['SM_Orrery_Arm%d' % (i + 1)], 'X': k * step, 'Axis': unreal.Vector(0, 0, -1), 'RefUp': unreal.Vector(0, 1, 0),
            'Linear': False, 'Relative': False, 'Locked': False, 'Suspended': False,
            'PickInner': 0.0, 'PickOuter': 0.0, 'PickByTrace': False, 'MinTrackR': 1.0e9,     # BP_Orrery is its hand
            'DetentPitch': step, 'DetentStrength': 90.0, 'Damping': 10.0, 'Friction': 0.6, 'MinX': -1.0e9, 'MaxX': 1.0e9, 'MaxLead': 0.0,
            'ClickSound': snd('S_DialClick'), 'ClickVolume': 0.6, 'ClickPitch': 0.86 + 0.13 * i,
        })
    p = actor('Puzzle_Orrery', unreal.load_asset(BP + 'BP_Orrery').generated_class(), mount)
    cam = CAMERAS['Cam_Orrery']
    props = {
        'Mech1': by['Mech_Orrery1'], 'Mech2': by['Mech_Orrery2'], 'Mech3': by['Mech_Orrery3'], 'Lift': by['Puzzle_Lift'],
        'Base': by['SM_Orrery_Base'], 'Core': by['SM_Orrery_Core'], 'SunLight': by['Sun_Glow'], 'Cam': by['Cam_Orrery'],
        'Params': unreal.load_asset(MPC), 'GlassRig': by['GlassRig'], 'GlassStart': GLASS_START,
        'ClunkSound': snd('S_SolveClunk'), 'SwellSound': snd('S_FinaleSwell'), 'ChimeSound': snd('S_StarChime'), 'TickSound': snd('S_LeafTick'),
        'Xed': unreal.Vector(1, 0, 0), 'Yed': unreal.Vector(0, 1, 0), 'Zed': unreal.Vector(0, 0, 1),
        # petal 1 is modelled at 30 degrees from Blender's +X: in the mesh's own frame it leans towards (cos 30, -sin 30),
        # and tips outward by turning about this
        'TipAxis': unreal.Vector(0.5, math.sqrt(3) / 2, 0.0),
        'CamLoc0': unreal.Vector(*cam[1]), 'CamLook0': unreal.Vector(*cam[2]), 'CamLoc1': unreal.Vector(*FINALE_CAM[0]), 'CamLook1': unreal.Vector(*FINALE_CAM[1]),
        'PlaneUp': orr['plane'] * 100.0, 'R1': orr['orbits'][0] * 100.0, 'R2': orr['orbits'][1] * 100.0, 'R3': orr['orbits'][2] * 100.0,
        'GripR': GRIP_R, 'MinR': 1.6, 'BaseR': orr['base_r'] * 100.0, 'StarR': STAR_R,
        'Want1': orr['target'][0], 'Want2': orr['target'][1], 'Want3': orr['target'][2],
        'PetalOpen': PETAL_OPEN, 'CoreRise': CORE_RISE, 'SpinRate': 24.0, 'FinaleGlow': FINALE_GLOW, 'CoreGlow1': CORE_GLOW, 'TakeGlow': TAKE_GLOW,
    }
    for k in range(orr['sun']['petals']):
        props['Petal%d' % (k + 1)] = by['SM_Orrery_Petal_%d' % (k + 1)]
    p.set_editor_properties(props)
    return out


def strays(tol=0.05):
    return _lf['strays'](tol)


# ------------------------------------------------------------------------------------------- end card
END_TEXT = ('The first star of every evening, kept in brass for a winter that never quite ended. It is yours now. '
            'Keep it from men who count the stars only to own them.')
# name: (text, size, typeface, letter spacing, colour, top offset from the middle of the screen, wrap width or 0)
END_LINES = {
    'Title': ('VESPER', 46, 'Light', 620, (0.92, 0.84, 0.66, 1.0), -150.0, 0.0),
    'Body': (END_TEXT, 20, 'Italic', 60, (0.86, 0.80, 0.68, 1.0), -52.0, 760.0),
    'Fin': ('END OF THE FIRST CASKET', 13, 'Regular', 420, (0.62, 0.55, 0.40, 1.0), 88.0, 0.0),
    'Prompt': ('click to wind it back', 13, 'Italic', 120, (0.50, 0.47, 0.40, 1.0), 150.0, 0.0),
}


async def build_widget():
    """WBP_End: a black card over the whole screen with the closing words. BP_Orrery fades it in."""
    out = {}
    path = UI + 'WBP_End'
    ref = {'refPath': path + '.WBP_End'}
    if unreal.load_asset(path) is None:
        # (WidgetBlueprintEditorSubsystem.CreateWidgetBlueprint refuses a folder that already exists)
        f = unreal.WidgetBlueprintFactory()
        f.set_editor_property('parent_class', unreal.UserWidget)
        out['created'] = AT.create_asset('WBP_End', '/Game/Vesper/UI', unreal.WidgetBlueprint, f).get_path_name()
    have = {w['widgetName']: w for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']}

    async def add(name, cls, parent):
        if name not in have:
            kw = {'parentWidget': {'refPath': have[parent]['widget']['refPath']}} if parent else {}
            have[name] = await call_tool(UMG + 'CreateAndAddWidget', widgetBlueprint=ref, widgetClass={'refPath': '/Script/UMG.' + cls}, widgetDisplayName=name, **kw)
            out.setdefault('added', []).append(name)
        w = have[name]
        return unreal.load_object(None, w['widget']['refPath']), (unreal.load_object(None, w['slot']['refPath']) if parent else None)

    def lay(slot, anchors, offsets, align, auto):
        ld = slot.get_editor_property('layout_data')
        ld.anchors = unreal.Anchors(minimum=unreal.Vector2D(anchors[0], anchors[1]), maximum=unreal.Vector2D(anchors[2], anchors[3]))
        ld.offsets = unreal.Margin(*offsets)
        ld.alignment = unreal.Vector2D(*align)
        slot.set_editor_property('layout_data', ld)
        slot.set_editor_property('auto_size', auto)

    await add('Root', 'CanvasPanel', None)
    black, slot = await add('Black', 'Image', 'Root')
    lay(slot, (0, 0, 1, 1), (0, 0, 0, 0), (0, 0), False)
    black.set_editor_property('color_and_opacity', unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    font_src = unreal.load_object(None, UI + 'WBP_Caption.WBP_Caption:WidgetTree.CaptionText').get_editor_property('font')
    for name, (text, size, face, spacing, colour, top, wrap) in END_LINES.items():
        tb, slot = await add(name, 'TextBlock', 'Root')
        lay(slot, (0.5, 0.5, 0.5, 0.5), (0.0, top, wrap or 900.0, 40.0), (0.5, 0.0), True)
        f = font_src.copy() if hasattr(font_src, 'copy') else font_src
        f.typeface_font_name = face
        f.size = size
        f.letter_spacing = spacing
        tb.set_editor_property('font', f)
        tb.set_editor_property('text', unreal.Text(text))
        tb.set_editor_property('justification', unreal.TextJustify.CENTER)
        tb.set_editor_property('color_and_opacity', unreal.SlateColor(unreal.LinearColor(*colour)))
        if wrap:
            tb.set_editor_property('auto_wrap_text', False)
            tb.set_editor_property('wrap_text_at', wrap)
    out['compiled'] = str(await call_tool(UMG + 'CompileWidgetBlueprint', widgetBlueprint=ref))[:80]
    EAL.save_asset(path, only_if_is_dirty=False)
    out['widgets'] = [w['widgetName'] for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']]
    return out


# ----------------------------------------------------------------------------------------- blueprints
HG = '`/Game/Vesper/Blueprints/BP_HeldGlass.%s`'
NAMES = dict(
    MECH_X=MECH % 'X', MECH_Target=MECH % 'Target', MECH_Grabbed=MECH % 'Grabbed', MECH_SettledAt=MECH % 'SettledAt', MECH_Lock=MECH % 'Lock',
    CTL_ViewTag=CTL % 'ViewTag', CTL_Inspecting=CTL % 'Inspecting', CTL_LidUp=CTL % 'LidUp', CTL_GlassOn=CTL % 'GlassOn', CTL_GhostSaid=CTL % 'GhostSaid',
    CTL_OrreryView=CTL % 'OrreryView', CTL_FinaleStart=CTL % 'FinaleStart', CTL_StarRisen=CTL % 'StarRisen', CTL_StarTaken=CTL % 'StarTaken',
    CTL_GhostsSeen=CTL % 'GhostsSeen', LIFT_GlowScale=LIFT % 'GlowScale', LIFT_CoreMax=LIFT % 'CoreMax', HG_StartMore=HG % 'StartMore',
    IsValid='`KismetSystemLibrary.IsValid`', FClamp='`KismetMathLibrary.FClamp`', EaseIO='`KismetMathLibrary.FInterpEaseInOut`',
    MakeVec='`KismetMathLibrary.MakeVector`', Dot='`KismetMathLibrary.Dot_VectorVector`', VSize='`KismetMathLibrary.VSize`',
    ToDouble='`KismetMathLibrary.Conv_IntToDouble`', Sin='`KismetMathLibrary.Sin`', Cos='`KismetMathLibrary.Cos`',
    Play2D='`GameplayStatics.PlaySound2D`', GetPC='(`GameplayStatics.GetPlayerController` 0)',
    SHAKE='`PlayerController.ClientStartCameraShake` :`self` (`GameplayStatics.GetPlayerController` 0) :`Shake` "/Game/Vesper/Blueprints/BP_SolveShake.BP_SolveShake_C" :`Scale`')

ORRERY_FUNCTIONS = ('PointerPlane', 'Over', 'OverStar', 'Grab', 'Drag', 'Point', 'Check', 'PosePetal', 'Finale', 'Take', 'Star')
ORRERY_SIGNATURES_DSL = r'''
(fn `PointerPlane`
  (returns (Hit :type Boolean) (P :type "Vector Structure"))
  (return false (0.0 0.0 0.0)))

(fn `Over`
  (returns (I :type Integer))
  (return 0))

(fn `OverStar`
  (returns (Over :type Boolean))
  (return false))

(fn `Grab`
  (params (I :type Integer)))

(fn `PosePetal`
  (params (K :type Integer)))

(fn `Drag`)

(fn `Point`)

(fn `Check`)

(fn `Finale`)

(fn `Take`)

(fn `Star`)
'''
ORRERY_DSL = _swap(r'''
(event `self.ReceiveBeginPlay`
  (bind _pc GetPC)
  (`self.EnableInput` _pc)
  (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
  (set `self.Ctl` _ctl)
  (if (and (IsValid (`self.Base`)) (IsValid (`self.Core`)))
    (set `self.Core0` (- (`self.K2_GetActorLocation` (`self.Core`)) (`self.K2_GetActorLocation` (`self.Base`)))))
  (if (and (IsValid (`self.Base`)) (IsValid (`self.SunLight`)))
    (set `self.Sun0` (- (`self.K2_GetActorLocation` (`self.SunLight`)) (`self.K2_GetActorLocation` (`self.Base`)))))
  (if (IsValid (`self.Lift`))
    (set `self.CoreGlow0` (LIFT_CoreMax (`self.Lift`))))
  (bind _w (`|CreateWidget` "/Game/Vesper/UI/WBP_End.WBP_End_C" _pc))
  (set `self.EndWidget` _w)
  (`UserWidget.AddToViewport` _w 50)
  (`Widget.SetRenderOpacity` _w 0.0)
  (`Widget.SetVisibility` _w "Collapsed"))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (set `self.Dt` (FClamp DeltaSeconds 0.0 0.05))
  (if (and (IsValid (`self.Ctl`)) (IsValid (`self.Base`)) (IsValid (`self.Mech1`)) (IsValid (`self.Mech2`)) (IsValid (`self.Mech3`)))
    (set `self.Centre` (+ (`self.K2_GetActorLocation` (`self.Base`)) (MakeVec 0.0 0.0 (`self.PlaneUp`))))
    (set `self.Up` (and (CTL_LidUp (`self.Ctl`)) (not (`self.Solved`))))
    (set `self.Live` (and (`self.Up`) (== (CTL_ViewTag (`self.Ctl`)) "Cam.Orrery") (not (CTL_Inspecting (`self.Ctl`)))))
    (set `self.Ghost` (`KismetMathLibrary.FInterpTo_Constant` (`self.Ghost`) (select `bool` (`self.Up`) :`true` 1.0) (`self.Dt`) 0.8))
    (if (IsValid (`self.Params`))
      (`KismetMaterialLibrary.SetScalarParameterValue` (`self.Params`) "OrreryGhost" (`self.Ghost`)))
    (if (and (`self.Live`) (CTL_GlassOn (`self.Ctl`)) (not (CTL_GhostSaid (`self.Ctl`))))
      (set `self.GlassT` (+ (`self.GlassT`) (`self.Dt`)))
      (if (> (`self.GlassT`) 1.0)
        (CTL_GhostsSeen (`self.Ctl`))))
    (if (IsValid (`self.GlassRig`))
      (set HG_StartMore (select `bool` (`self.Live`) :`true` (`self.GlassStart`)) (`self.GlassRig`)))
    (`self.Drag`)
    (`self.Point`)
    (`self.Check`)
    (`self.Finale`)
    (`self.Star`)))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (bind _i (`self.Over`))
    (bind _star (`self.OverStar`))
    (bind (_hit _p) (`self.PointerPlane`))
    (if (IsValid (`self.Ctl`))
      (if (`self.Ended`)
        (`GameplayStatics.OpenLevel` "L_Vesper")
        (elif (and (`self.StarReady`) (not (`self.Taken`)))
          (if (and _star (== (CTL_ViewTag (`self.Ctl`)) "Cam.Orrery"))
            (`self.Take`))
          (elif (and (`self.Live`) (> _i 0) (== (`self.Held`) 0))
            (`self.Grab` _i)
            (elif (and (`self.Up`) (== (CTL_ViewTag (`self.Ctl`)) "Cam.Open") (not (CTL_Inspecting (`self.Ctl`))) _hit (< (VSize (- _p (`self.Centre`))) (`self.BaseR`)))
              (CTL_OrreryView (`self.Ctl`)))))))))

(fn `PointerPlane`
  (returns (Hit :type Boolean) (P :type "Vector Structure"))
  (locals (Den :type "Float (double-precision)") (K :type "Float (double-precision)"))
  (bind (_worldlocation _worlddirection _returnvalue) (`PlayerController.DeprojectMousePositionToWorld` GetPC))
  (if _returnvalue
    (set `local.Den` (Dot _worlddirection (`self.Zed`)))
    (if (< (`KismetMathLibrary.Abs` (`local.Den`)) 0.0001)
      (return false (0.0 0.0 0.0))
      (else
        (set `local.K` (/ (Dot (- (`self.Centre`) _worldlocation) (`self.Zed`)) (`local.Den`)))
        (return (> (`local.K`) 0.0) (+ _worldlocation (* _worlddirection (`local.K`))))))
    (else
      (return false (0.0 0.0 0.0)))))

(fn `Over`
  (returns (I :type Integer))
  (locals (D1 :type "Float (double-precision)") (D2 :type "Float (double-precision)") (D3 :type "Float (double-precision)"))
  (bind (_hit _p) (`self.PointerPlane`))
  (if _hit
    (set `local.D1` (VSize (- _p (+ (`self.Centre`) (MakeVec (* (`self.R1`) (Sin (MECH_X (`self.Mech1`)))) (* (`self.R1`) (Cos (MECH_X (`self.Mech1`)))) 0.0)))))
    (set `local.D2` (VSize (- _p (+ (`self.Centre`) (MakeVec (* (`self.R2`) (Sin (MECH_X (`self.Mech2`)))) (* (`self.R2`) (Cos (MECH_X (`self.Mech2`)))) 0.0)))))
    (set `local.D3` (VSize (- _p (+ (`self.Centre`) (MakeVec (* (`self.R3`) (Sin (MECH_X (`self.Mech3`)))) (* (`self.R3`) (Cos (MECH_X (`self.Mech3`)))) 0.0)))))
    (if (and (< (`local.D1`) (`self.GripR`)) (<= (`local.D1`) (`local.D2`)) (<= (`local.D1`) (`local.D3`)))
      (return 1)
      (elif (and (< (`local.D2`) (`self.GripR`)) (<= (`local.D2`) (`local.D3`)))
        (return 2)
        (elif (< (`local.D3`) (`self.GripR`))
          (return 3)
          (else
            (return 0)))))
    (else
      (return 0))))

(fn `OverStar`
  (returns (Over :type Boolean))
  (bind (_worldlocation _worlddirection _returnvalue) (`PlayerController.DeprojectMousePositionToWorld` GetPC))
  (if (and _returnvalue (IsValid (`self.Core`)))
    (return (< (`KismetMathLibrary.GetPointDistanceToLine` (`self.K2_GetActorLocation` (`self.Core`)) _worldlocation _worlddirection) (`self.StarR`)))
    (else
      (return false))))

(fn `Grab`
  (params (I :type Integer))
  (bind (_hit _p) (`self.PointerPlane`))
  (if (== (`local.I`) 1)
    (set `self.HeldMech` (`self.Mech1`))
    (elif (== (`local.I`) 2)
      (set `self.HeldMech` (`self.Mech2`))
      (else
        (set `self.HeldMech` (`self.Mech3`)))))
  (set `self.Held` (`local.I`))
  (set `self.LastAng` (`KismetMathLibrary.DegAtan2` (Dot (- _p (`self.Centre`)) (`self.Xed`)) (Dot (- _p (`self.Centre`)) (`self.Yed`))))
  (set MECH_Target (MECH_X (`self.HeldMech`)) (`self.HeldMech`))
  (set MECH_Grabbed true (`self.HeldMech`)))

(fn `Drag`
  (locals (A :type "Float (double-precision)"))
  (bind (_hit _p) (`self.PointerPlane`))
  (if (> (`self.Held`) 0)
    (if (not (IsValid (`self.HeldMech`)))
      (set `self.Held` 0)
      (elif (or (not (`self.Live`)) (not (MECH_Grabbed (`self.HeldMech`))))
        (set MECH_Grabbed false (`self.HeldMech`))
        (set `self.Held` 0)
        (elif _hit
          (set `local.A` (`KismetMathLibrary.DegAtan2` (Dot (- _p (`self.Centre`)) (`self.Xed`)) (Dot (- _p (`self.Centre`)) (`self.Yed`))))
          (if (> (VSize (- _p (`self.Centre`))) (`self.MinR`))
            (set MECH_Target (+ (MECH_Target (`self.HeldMech`)) (`KismetMathLibrary.DegreesToRadians` (`KismetMathLibrary.NormalizeAxis` (- (`local.A`) (`self.LastAng`))))) (`self.HeldMech`)))
          (set `self.LastAng` (`local.A`)))))))

(fn `Point`
  (bind _pc GetPC)
  (bind _i (`self.Over`))
  (bind _star (`self.OverStar`))
  (bind (_hit _p) (`self.PointerPlane`))
  (if (> (`self.Held`) 0)
    (set `self.Hovered` true)
    (elif (and (`self.Live`) (> _i 0))
      (set `PlayerController.CurrentMouseCursor` "GrabHand" _pc)
      (set `self.Hovered` true)
      (elif (or (and (`self.StarReady`) (not (`self.Taken`)) _star (== (CTL_ViewTag (`self.Ctl`)) "Cam.Orrery"))
                (and (`self.Up`) (== (CTL_ViewTag (`self.Ctl`)) "Cam.Open") (not (CTL_Inspecting (`self.Ctl`))) _hit (< (VSize (- _p (`self.Centre`))) (`self.BaseR`))))
        (set `PlayerController.CurrentMouseCursor` "Hand" _pc)
        (set `self.Hovered` true)
        (elif (`self.Hovered`)
          (set `self.Hovered` false)
          (set `PlayerController.CurrentMouseCursor` "Default" _pc))))))

(fn `Check`
  (bind _a (MECH_SettledAt (`self.Mech1`) 12 (`self.Want1`)))
  (bind _b (MECH_SettledAt (`self.Mech2`) 12 (`self.Want2`)))
  (bind _c (MECH_SettledAt (`self.Mech3`) 12 (`self.Want3`)))
  (if (and (`self.Up`) _a _b _c)
    (set `self.Solved` true)
    (set `self.Held` 0)
    (MECH_Lock (`self.Mech1`))
    (MECH_Lock (`self.Mech2`))
    (MECH_Lock (`self.Mech3`))
    (set `self.T` 0.0)
    (set `self.Stage` 1)))

(fn `PosePetal`
  (params (K :type Integer))
  (locals (U :type "Float (double-precision)") (S :type "Float (double-precision)"))
  (if (IsValid (`self.PetalNow`))
    (set `local.U` (- (FClamp (/ (- (`self.T`) (+ 1.0 (* 0.2 (ToDouble (`local.K`))))) 1.9) 0.0 1.0) 1.0))
    (set `local.S` (+ 1.0 (+ (* 2.70158 (* (`local.U`) (* (`local.U`) (`local.U`)))) (* 1.70158 (* (`local.U`) (`local.U`))))))
    (`self.K2_SetActorRelativeRotation` (`self.PetalNow`) (`KismetMathLibrary.ComposeRotators` (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.TipAxis`) (* (`self.PetalOpen`) (`local.S`))) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (* 60.0 (ToDouble (`local.K`))))) false true)))

(fn `Finale`
  (locals (U :type "Float (double-precision)") (Loc :type "Vector Structure"))
  (if (> (`self.Stage`) 0)
    (set `self.T` (+ (`self.T`) (`self.Dt`)))
    (if (and (== (`self.Stage`) 1) (>= (`self.T`) 0.25))
      (set `self.Stage` 2)
      (Play2D (`self.ClunkSound`) 0.9)
      (SHAKE 0.8)
      (CTL_FinaleStart (`self.Ctl`)))
    (if (and (== (`self.Stage`) 2) (>= (`self.T`) 0.95))
      (set `self.Stage` 3)
      (Play2D (`self.SwellSound`) 0.9))
    (if (and (IsValid (`self.Lift`)) (not (`self.Taken`)))
      (set LIFT_GlowScale (`KismetMathLibrary.Lerp` 1.0 (`self.FinaleGlow`) (EaseIO 0.0 1.0 (FClamp (/ (- (`self.T`) 0.95) 4.5) 0.0 1.0) 2.0)) (`self.Lift`))
      (set LIFT_CoreMax (`KismetMathLibrary.Lerp` (`self.CoreGlow0`) (`self.CoreGlow1`) (EaseIO 0.0 1.0 (FClamp (/ (- (`self.T`) 2.2) 3.0) 0.0 1.0) 2.0)) (`self.Lift`)))
    (if (and (< (`self.Petals`) 6) (>= (`self.T`) (+ 1.0 (* 0.2 (ToDouble (`self.Petals`))))))
      (set `self.Petals` (+ (`self.Petals`) 1))
      (Play2D (`self.TickSound`) 0.7 (+ 0.9 (* 0.05 (ToDouble (`self.Petals`))))))
    (set `self.PetalNow` (`self.Petal1`))
    (`self.PosePetal` 0)
    (set `self.PetalNow` (`self.Petal2`))
    (`self.PosePetal` 1)
    (set `self.PetalNow` (`self.Petal3`))
    (`self.PosePetal` 2)
    (set `self.PetalNow` (`self.Petal4`))
    (`self.PosePetal` 3)
    (set `self.PetalNow` (`self.Petal5`))
    (`self.PosePetal` 4)
    (set `self.PetalNow` (`self.Petal6`))
    (`self.PosePetal` 5)
    (set `self.Rise` (* (`self.CoreRise`) (EaseIO 0.0 1.0 (FClamp (/ (- (`self.T`) 2.2) 2.2) 0.0 1.0) 2.0)))
    (set `self.Spin` (+ (`self.Spin`) (* (`self.Dt`) (* (`self.SpinRate`) (FClamp (/ (- (`self.T`) 2.2) 2.2) 0.0 1.0)))))
    (if (IsValid (`self.Core`))
      (`self.K2_SetActorRelativeLocation` (`self.Core`) (+ (`self.Core0`) (MakeVec 0.0 0.0 (`self.Rise`))) false true)
      (`self.K2_SetActorRelativeRotation` (`self.Core`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.Spin`)) false true))
    (if (IsValid (`self.SunLight`))
      (`self.K2_SetActorRelativeLocation` (`self.SunLight`) (+ (`self.Sun0`) (MakeVec 0.0 0.0 (`self.Rise`))) false true))
    (if (IsValid (`self.Cam`))
      (set `local.U` (EaseIO 0.0 1.0 (FClamp (/ (- (`self.T`) 0.6) 4.6) 0.0 1.0) 2.0))
      (set `local.Loc` (`KismetMathLibrary.VLerp` (`self.CamLoc0`) (`self.CamLoc1`) (`local.U`)))
      (`self.K2_SetActorLocationAndRotation` (`self.Cam`) (`local.Loc`) (`KismetMathLibrary.FindLookAtRotation` (`local.Loc`) (`KismetMathLibrary.VLerp` (`self.CamLook0`) (`self.CamLook1`) (`local.U`))) false true))
    (if (and (== (`self.Stage`) 3) (>= (`self.T`) 4.5))
      (set `self.Stage` 4)
      (set `self.StarReady` true)
      (CTL_StarRisen (`self.Ctl`)))))

(fn `Take`
  (if (and (`self.StarReady`) (not (`self.Taken`)))
    (set `self.Taken` true)
    (set `self.TakeT` 0.0)
    (Play2D (`self.ChimeSound`) 0.9)
    (CTL_StarTaken (`self.Ctl`))))

(fn `Star`
  (locals (U :type "Float (double-precision)"))
  (if (`self.Taken`)
    (set `self.TakeT` (+ (`self.TakeT`) (`self.Dt`)))
    (set `local.U` (FClamp (/ (`self.TakeT`) 1.6) 0.0 1.0))
    (set `local.U` (* (`local.U`) (`local.U`)))
    (if (IsValid (`self.Core`))
      (`self.SetActorScale3D` (`self.Core`) (MakeVec (+ 1.0 (* 3.0 (`local.U`))) (+ 1.0 (* 3.0 (`local.U`))) (+ 1.0 (* 3.0 (`local.U`))))))
    (if (IsValid (`self.Lift`))
      (set LIFT_GlowScale (* (`self.FinaleGlow`) (+ 1.0 (* (`self.TakeGlow`) (`local.U`)))) (`self.Lift`)))
    (if (and (IsValid (`self.EndWidget`)) (> (`self.TakeT`) 1.3))
      (if (not (`self.EndShown`))
        (set `self.EndShown` true)
        (`Widget.SetVisibility` (`self.EndWidget`) "HitTestInvisible"))
      (set `self.EndA` (FClamp (/ (- (`self.TakeT`) 1.3) 2.4) 0.0 1.0))
      (`Widget.SetRenderOpacity` (`self.EndWidget`) (`self.EndA`))
      (if (>= (`self.EndA`) 1.0)
        (set `self.Ended` true)))))
''', **NAMES)
ORRERY_VARS = {
    'object': dict(
        {'Ctl': BP + 'BP_VesperController.BP_VesperController_C', 'Mech1': BP + 'BP_DialMech.BP_DialMech_C', 'Mech2': BP + 'BP_DialMech.BP_DialMech_C',
         'Mech3': BP + 'BP_DialMech.BP_DialMech_C', 'HeldMech': BP + 'BP_DialMech.BP_DialMech_C', 'Lift': BP + 'BP_Lift.BP_Lift_C',
         'GlassRig': BP + 'BP_HeldGlass.BP_HeldGlass_C',
         'Base': '/Script/Engine.Actor', 'Core': '/Script/Engine.Actor', 'SunLight': '/Script/Engine.Actor', 'Cam': '/Script/Engine.Actor',
         'PetalNow': '/Script/Engine.Actor', 'Params': '/Script/Engine.MaterialParameterCollection', 'EndWidget': '/Script/UMG.UserWidget',
         'ClunkSound': '/Script/Engine.SoundBase', 'SwellSound': '/Script/Engine.SoundBase', 'ChimeSound': '/Script/Engine.SoundBase',
         'TickSound': '/Script/Engine.SoundBase'},
        **{'Petal%d' % k: '/Script/Engine.Actor' for k in range(1, 7)}),
    'vector': ('Centre', 'Xed', 'Yed', 'Zed', 'Core0', 'Sun0', 'CamLoc0', 'CamLoc1', 'CamLook0', 'CamLook1', 'TipAxis'),
    'float': ('Dt', 'PlaneUp', 'R1', 'R2', 'R3', 'GripR', 'MinR', 'BaseR', 'StarR', 'LastAng', 'Ghost', 'GlassT', 'T', 'TakeT', 'Rise', 'CoreRise', 'Spin',
              'SpinRate', 'PetalOpen', 'FinaleGlow', 'TakeGlow', 'EndA', 'CoreGlow0', 'CoreGlow1', 'GlassStart'),
    'int': ('Held', 'Want1', 'Want2', 'Want3', 'Stage', 'Petals'),
    'bool': ('Up', 'Live', 'Solved', 'StarReady', 'Taken', 'Ended', 'EndShown', 'Hovered'),
}


# ---- The controller's part: the view over the orrery (key O, or BP_Orrery's click), the finale's events, a lock
# on the view while the finale plays, and the hint line carried to the end.
CONTROLLER_STUB_DSL = r'''
(event `OrreryView`)

(event `GhostsSeen`)

(event `FinaleStart`)

(event `StarRisen`)

(event `StarTaken`)
'''
CONTROLLER_NEW_DSL = r'''
(event `Key|O`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.OrreryView`)))

(event `OrreryView`
  (if (and (`self.LidUp`) (not (`self.Ended`)))
    (`self.GoToView` "Cam.Orrery" 1.6)
    (if (not (`self.OrrerySaid`))
      (set `self.OrrerySaid` true)
      (`self.ShowCaption` "Three worlds on three arms. Each can be pushed around the sun." 8.0))))

(event `GhostsSeen`
  (if (not (`self.GhostSaid`))
    (set `self.GhostSaid` true)
    (`self.ShowCaption` "Through the glass three ghosts hang in the air: each world, where it stood that winter." 9.0)))

(event `FinaleStart`
  (set `self.OrreryDone` true)
  (set `self.GlassOn` false)
  (set `self.ViewLock` 0.0)
  (`self.GoToView` "Cam.Orrery" 1.2)
  (set `self.ViewLock` (+ (`GameplayStatics.GetTimeSeconds`) 5.0))
  (`self.ShowCaption` "Each world stands where it stood that winter. The sun begins to open." 5.0))

(event `StarRisen`
  (set `self.StarUp` true)
  (`self.ShowCaption` "There it is. The first star of every evening, kept in brass." 9.0))

(event `StarTaken`
  (set `self.Ended` true)
  (set `self.GlassOn` false)
  (set `self.ViewLock` (+ (`GameplayStatics.GetTimeSeconds`) 1000000.0))
  (set `self.CaptionUntil` 0.0))
'''
CONTROLLER_VARS = {'bool': ('OrreryDone', 'StarUp', 'Ended', 'OrrerySaid', 'GhostSaid'), 'float': ('ViewLock',)}
HINT_OLD = '(`self.ShowCaption` "The casket stands open like a lantern. Step back and look at what has risen inside: press 1." 8.0)'
HINT_NEW = '''(if (`self.Ended`)
        _
        (elif (`self.StarUp`)
          (if (== (`self.ViewTag`) "Cam.Orrery")
            (`self.ShowCaption` "The star stands free of the sun. Take it." 7.0)
            (else
              (`self.ShowCaption` "The star has risen out of the sun. Lean in to it: press O." 7.0)))
          (elif (`self.OrreryDone`)
            (`self.ShowCaption` "Watch the sun." 4.0)
            (elif (!= (`self.ViewTag`) "Cam.Orrery")
              (`self.ShowCaption` "Three small worlds have risen under the lid. Lean in to them: click the orrery, or press O." 8.0)
              (elif (`self.GlassOn`)
                (`self.ShowCaption` "Push each world round until it stands inside its own ghost: the red world over the star, the ringed world over the ringed sign, the pale world over the crescent." 11.0)
                (elif (`self.GhostSaid`)
                  (`self.ShowCaption` "The glass shows where each world stood that winter. Raise it again (press L), and push each world into its ghost." 9.0)
                  (else
                    (`self.ShowCaption` "Each world can be pushed around the sun. The glass shows where each stood that winter: raise it (click it, or press L) and look at the orrery through it." 11.0))))))))'''
VIEW_OLD = '(if (not (`self.Inspecting`))'
VIEW_NEW = '(if (and (not (`self.Inspecting`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`)))'
GLASS_OLD = '(if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)))'
GLASS_NEW = '(if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)) (not (`self.OrreryDone`)))'


async def _controller_dsl():
    """The H event as build_lift.py writes it, with the open casket's line replaced; GoToView and ToggleGlass as
    they stand in the Blueprint, each with one condition more (left alone if it is already there)."""
    forms = {'Key|H': _once(_forms(_lf['_controller_dsl']())['Key|H'], HINT_OLD, HINT_NEW)}
    now = _forms((await call_tool(DSL + 'Read', assetPath=BP + 'BP_VesperController'))['dsl'])
    if 'ViewLock' not in now['GoToView']:
        forms['GoToView'] = _once(now['GoToView'], VIEW_OLD, VIEW_NEW)
    if 'OrreryDone' not in now['ToggleGlass']:
        forms['ToggleGlass'] = _once(now['ToggleGlass'], GLASS_OLD, GLASS_NEW)
    forms.update(_forms(CONTROLLER_NEW_DSL))
    return _doc(forms)


GLASS_OLD_START = '(* (`self.Dir`) 14.0)'
GLASS_NEW_START = '(* (`self.Dir`) (+ 14.0 (`self.StartMore`)))'


async def build_blueprints(glass=True, controller=True, orrery=True):
    """The controller and BP_HeldGlass before BP_Orrery (which calls the one's events and writes to the other).
    Run outside Play mode."""
    out = {}
    add_vars = _tr['_add_vars']
    if glass:
        # The held glass's sweep can start further out along the pointer's ray: StartMore cm past its usual 14.
        path = BP + 'BP_HeldGlass'
        ref = {'refPath': path + '.BP_HeldGlass'}
        notes = []
        await add_vars(ref, {'float': ('StartMore',)}, 'Glass', notes)
        tick = _forms((await call_tool(DSL + 'Read', assetPath=path))['dsl'])['self.ReceiveTick']
        if 'StartMore' in tick:
            out['glass_write'] = 'already there'
        else:
            try:
                out['glass_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_doc({'self.ReceiveTick': _once(tick, GLASS_OLD_START, GLASS_NEW_START)})))[:120]
            except Exception as e:
                out['glass_write_error'] = str(e)[:3000]
                return out
        out['glass_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:200]
        EAL.save_asset(path, only_if_is_dirty=False)
    if controller:
        path = BP + 'BP_VesperController'
        ref = {'refPath': path + '.BP_VesperController'}
        notes = []
        await add_vars(ref, CONTROLLER_VARS, 'Orrery', notes)
        out['controller_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=CONTROLLER_STUB_DSL)
            out['controller_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=await _controller_dsl()))[:200]
        except Exception as e:
            out['controller_write_error'] = str(e)[:6000]
            return out
        out['controller_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:300]
        EAL.save_asset(path, only_if_is_dirty=False)
    if orrery:
        path = BP + 'BP_Orrery'
        ref = {'refPath': path + '.BP_Orrery'}
        if unreal.load_asset(path) is None:
            f = unreal.BlueprintFactory()
            f.set_editor_property('parent_class', unreal.Actor)
            out['create'] = AT.create_asset('BP_Orrery', '/Game/Vesper/Blueprints', unreal.Blueprint, f).get_path_name()
        notes = []
        await add_vars(ref, ORRERY_VARS, 'Orrery', notes)
        for fn in ORRERY_FUNCTIONS:
            try:
                await call_tool(BT + 'AddFunctionGraph', blueprint=ref, graphName=fn)
            except Exception as e:
                notes.append(fn + ': ' + str(e)[:90])
        out['orrery_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=ORRERY_SIGNATURES_DSL)
            out['orrery_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_doc(_forms(ORRERY_DSL))))[:200]
        except Exception as e:
            out['orrery_write_error'] = str(e)[:6000]
            return out
        out['orrery_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:400]
        EAL.save_asset(path, only_if_is_dirty=False)
    return out
