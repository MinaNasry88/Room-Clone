# Unreal side of the crank and the lift (puzzle 8), and of the orrery that rises under the lid. exec() this inside
# the editor's Python (execute_python), then call the functions; each one can be run again safely. Run after
# build_train.py's.
#
#   import_textures()   T_DeckPerlage, T_LidSky, T_OrreryBase
#   import_sounds()     S_LiftRumble, S_LiftWhirr (looping)
#   set_materials()     M_Thread, M_EnamelRed, M_Moonstone, M_VelvetBlue, M_SunCore; M_DeckPerlage, M_LidSky,
#                       M_OrreryBase (instances of M_VesperEngraved)
#   import_meshes()     the deck under the lid, the lid's underside, a lead screw, the fitted crank, the orrery
#   place_parts()       those, with everything that rides on the lid attached to SM_Lid and everything that rides
#                       on the orrery attached to SM_Orrery_Base (which waits sunk in its well); Sun_Glow, the
#                       light inside the sun; Back_Focus, which Cam_Back's focus now follows
#   build_blueprints()  BP_Lift; BP_DialMech's MaxLead (how far the hand may get ahead of a heavy part; 0 = any);
#                       BP_Train's share (the crank in the hand, on the first wheel, and the winding);
#                       the controller's share (the crank taken in hand, three events, the hint line)
#   place_mechs()       Puzzle_Lift, and the new settings of Puzzle_Train
#   place_cameras()     Cam_Open: the hero view drawn back to hold the raised lid (key 1 once the lid is up)
#   dress_parts()       material overrides on level actors (run again after re-importing those meshes)
#   strays()            as build_maze.strays(), with the orrery expected sunk
#
# BP_Lift follows one number, P (0 shut, 1 open): the lid and what rides on it climb, the four lead screws turn
# so that their threads stand still in the deck, the orrery rises out of its well, the tell-tale's hand swings
# from SHUT to OPEN, the sun warms, and the Moon's mask (build_maze.mask_moon) climbs with the maze it shades.
# BP_Train writes P as the crank is wound; a test can write it directly (Puzzle_Lift.P).
#
# This replaces events and functions written by build_train.py: run it after that.
import unreal, json, math, re

TOOLS = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/tools/'
_tr = {'__name__': 'build_train', 'call_tool': globals().get('call_tool')}
exec(compile(open(TOOLS + 'build_train.py').read(), 'build_train.py', 'exec'), _tr)
_mz = _tr['_mz']
MEL, EAL, AT, T, M, BP, SND, MESH, EXP, AUDIO_SRC = (_tr[n] for n in ('MEL', 'EAL', 'AT', 'T', 'M', 'BP', 'SND', 'MESH', 'EXP', 'AUDIO_SRC'))
level_actors, manifest, cm = _tr['level_actors'], _tr['manifest'], _tr['cm']
BT, DSL, MECH, CTL, _swap = _tr['BT'], _tr['DSL'], _tr['MECH'], _tr['CTL'], _tr['_swap']
LIFT = '`/Game/Vesper/Blueprints/BP_Lift.%s`'

MESHES = ('SM_Deck', 'SM_Lid_Under', 'SM_LeadScrew', 'SM_Train_Crank', 'SM_Orrery_Base', 'SM_Orrery_Petal', 'SM_Orrery_Core',
          'SM_Orrery_Arm1', 'SM_Orrery_Arm2', 'SM_Orrery_Arm3')


# --------------------------------------------------------------------------------------------- imports
def import_textures():
    out = {}
    for name in ('T_DeckPerlage', 'T_LidSky', 'T_OrreryBase'):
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
    for name, wav, loop in (('S_LiftRumble', 'lift_rumble.wav', False), ('S_LiftWhirr', 'lift_whirr.wav', True)):
        t = unreal.AssetImportTask()
        t.filename = AUDIO_SRC + wav
        t.destination_path = '/Game/Vesper/Audio'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(SND + name)
        a.modify()
        a.set_editor_property('looping', loop)
        EAL.save_asset(SND + name, only_if_is_dirty=False)
        out[name] = [round(a.get_editor_property('duration'), 3), a.get_editor_property('looping')]
    return out


def import_meshes(names=MESHES):
    return _mz['import_meshes'](names)


# ------------------------------------------------------------------------------------------- materials
FLATS = {
    # name: (colour, metallic, roughness, specular, glow colour or None)
    'M_Thread': ((0.62, 0.60, 0.56), 1.0, 0.36, 0.5, None),            # the lead screws: bright steel, lightly oiled
    'M_EnamelRed': ((0.50, 0.03, 0.02), 0.0, 0.20, 0.5, None),         # the red world
    'M_Moonstone': ((0.78, 0.82, 0.90), 0.0, 0.32, 0.5, None),         # the pale world
    'M_VelvetBlue': ((0.003, 0.006, 0.026), 0.0, 1.0, 0.12, None),     # the lining of the well
    # the heart of the sun; BP_Lift drives EmissiveStrength on its own copy
    'M_SunCore': ((1.0, 0.60, 0.22), 0.0, 0.5, 0.5, (1.0, 0.55, 0.18)),
}
# name: (metal it copies its textures and tint from, engraving, metal texture repeats across the UV square, extra scalars)
INSTANCES = {
    # the deck around the well: grained brass, as the plate behind the wheels (build_maze M_Perlage)
    # (tints set in Play mode with the lid up: the lamp reaches under it, and a light brass goes cream there)
    'M_DeckPerlage': ('M_Brass', 'T_DeckPerlage', (1.8, 1.8), {'RoughMul': 1.3, 'MetalAmount': 0.95, 'GrooveDepth': 1.0, 'Tint': (0.46, 0.33, 0.16)}),
    # the lid's underside: a night sky, its ground cut away and filled with blue enamel, the stars left in gilt brass
    'M_LidSky': ('M_Brass', 'T_LidSky', (1.86, 1.86), {'RoughMul': 1.6, 'MetalAmount': 0.85, 'GrooveDepth': 0.35, 'InkRough': 0.16, 'InkSpecular': 0.5,
                                                       'Tint': (1.0, 0.80, 0.50), 'InkColor': (0.006, 0.020, 0.110)}),
    # the orrery's table: satin brass with the orbits, their stations and a ring of signs cut in and inked
    'M_OrreryBase': ('M_Brass', 'T_OrreryBase', (1.18, 1.18), {'RoughMul': 1.8, 'MetalAmount': 0.9, 'GrooveDepth': 0.3, 'InkSpecular': 0.05,
                                                               'Tint': (0.52, 0.37, 0.18), 'InkColor': (0.004, 0.003, 0.006)}),
}


def set_materials(extra=None):
    keep = _mz['FLATS'], _mz['INSTANCES']
    _mz['FLATS'], _mz['INSTANCES'] = {k: v[:4] for k, v in FLATS.items()}, INSTANCES
    try:
        out = _mz['set_materials'](extra)
    finally:
        _mz['FLATS'], _mz['INSTANCES'] = keep
    for name, v in FLATS.items():
        if v[4]:
            mi = unreal.load_asset(M + name)
            MEL.set_material_instance_vector_parameter_value(mi, 'EmissiveColor', unreal.LinearColor(v[4][0], v[4][1], v[4][2], 1))
            MEL.set_material_instance_scalar_parameter_value(mi, 'EmissiveStrength', 0.0)
            MEL.update_material_instance(mi)
            EAL.save_asset(M + name, only_if_is_dirty=False)
            out[name] = 'flat, glows'
    return out


# ----------------------------------------------------------------------------------------------- level
LID_RIDERS = ('SM_Maze_Tray', 'SM_Maze_Ball', 'SM_Maze_Glass', 'Cam_Maze')     # with SM_Lid_Under and the four screws
SUN_GLOW = {'cd': 1.0, 'radius': 110.0, 'source': 1.2, 'colour': (255, 178, 96)}
CORE_GLOW = 60.0                    # EmissiveStrength of the sun's heart once the lid is up
# Cam_Back draws back to this once the winding starts: (place, point looked at, lens in mm). From here the crank
# is still under the hand and the lid can be seen all the way up.
LIFT_CAM = ((-24.0, -122.0, 54.0), (0.0, -19.0, 37.0), 35.0)
BACK_FOCUS_OUT = 4.0                # cm in front of the wheels: between the train and a thing held before it
# The winding: the hand may lead the first wheel by LIFT_LEAD radians at most (BP_DialMech.MaxLead), against
# LIFT_DAMPING. With the mech's hand spring (5200) and hand damping (140) that is 3 radians a second at best,
# some seven seconds for the lid. (Damping + 140 must stay well under 240, the mech's steps per second, or its
# explicit integration rings: 1500 made the wheel leap and stall.)
LIFT_LEAD, LIFT_DAMPING = 0.115, 60.0
CAMERAS = {
    # label: (tag, location, look-at point, focal length, f-stop, actor the focus follows or None, offset from its pivot)
    # The hero view, drawn back and up to hold the casket with its lid raised. Key 1 goes here once the lid is up.
    'Cam_Open': ('Cam.Open', (86.0, 165.0, 74.0), (0.0, 0.0, 30.0), 45.0, 5.6, None, None),
}


def place_parts():
    man = manifest()
    lift, orr, units = man['lift'], man['orrery'], man['units']
    sub, by = level_actors()
    out = {}
    KEEP = unreal.AttachmentRule.KEEP_WORLD
    MOVABLE = unreal.ComponentMobility.MOVABLE

    def ride(a, parent):
        a.attach_to_actor(by[parent], '', KEEP, KEEP, KEEP, False)

    def part(label, mesh, loc, yaw=0.0, parent=None, movable=True, shadow=True):
        a = by.get(label)
        if a is None:
            a = sub.spawn_actor_from_object(unreal.load_asset(MESH + mesh), unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(label)
            by[label] = a
            out[label] = 'new'
        c = a.static_mesh_component
        if movable:
            c.set_mobility(MOVABLE)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('cast_shadow', shadow)
        a.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, False)
        a.set_actor_scale3d(unreal.Vector(1, 1, 1))
        a.set_folder_path('Casket')
        if parent:
            ride(a, parent)
        out.setdefault(label, [round(v, 2) for v in loc] + [round(yaw, 1)])
        return a

    pivot = lambda n: cm(units[n]['pivot'])
    part('SM_Deck', 'SM_Deck', pivot('SM_Deck'), movable=False)
    # what climbs with the lid
    by['SM_Lid'].static_mesh_component.set_mobility(MOVABLE)
    part('SM_Lid_Under', 'SM_Lid_Under', pivot('SM_Lid_Under'), parent='SM_Lid')
    for i, at in enumerate(lift['screws']['at']):
        part('SM_LeadScrew_%d' % (i + 1), 'SM_LeadScrew', cm(at), parent='SM_Lid')
    for label in LID_RIDERS:
        ride(by[label], 'SM_Lid')
    # the crank, modelled seated on the first wheel (BP_Train hides it until it is brought)
    part('SM_Train_Crank', 'SM_Train_Crank', cm(lift['crank']['pivot']))
    # the orrery, sunk in its well; the worlds stand at their starting stations
    down = orr['sunk'] * 100.0
    sunk = lambda p: (p[0], p[1], p[2] - down)
    part('SM_Orrery_Base', 'SM_Orrery_Base', sunk(cm(orr['mount'])))
    for i, k in enumerate(orr['start']):
        n = 'SM_Orrery_Arm%d' % (i + 1)
        # station k is k/stations of a turn anticlockwise seen from above; Unreal's yaw runs clockwise
        part(n, n, sunk(pivot(n)), yaw=-360.0 * k / orr['stations'], parent='SM_Orrery_Base')
    for k in range(orr['sun']['petals']):
        # the bud is closed around the light: it must not swallow it
        part('SM_Orrery_Petal_%d' % (k + 1), 'SM_Orrery_Petal', sunk(pivot('SM_Orrery_Petal')), yaw=360.0 * k / orr['sun']['petals'], parent='SM_Orrery_Base', shadow=False)
    core = part('SM_Orrery_Core', 'SM_Orrery_Core', sunk(pivot('SM_Orrery_Core')), parent='SM_Orrery_Base', shadow=False)
    # the light inside the sun
    g = by.get('Sun_Glow')
    if g is None:
        g = sub.spawn_actor_from_class(unreal.PointLight, core.get_actor_location(), unreal.Rotator(0, 0, 0))
        g.set_actor_label('Sun_Glow')
        by['Sun_Glow'] = g
        out['Sun_Glow'] = 'new'
    lc = g.light_component
    lc.set_mobility(MOVABLE)
    r, gr, b = SUN_GLOW['colour']
    lc.set_editor_properties({'intensity_units': unreal.LightUnits.CANDELAS, 'intensity': 0.0, 'attenuation_radius': SUN_GLOW['radius'],
                              'source_radius': SUN_GLOW['source'], 'light_color': unreal.Color(b=b, g=gr, r=r, a=255), 'cast_shadows': True,
                              'use_temperature': False})
    g.set_actor_location(core.get_actor_location(), False, False)
    g.set_folder_path(by['Candle_Light'].get_folder_path())
    ride(g, 'SM_Orrery_Base')
    # Cam_Back's focus follows a point just in front of the train, so it holds as the camera draws back
    mid = cm(man['back']['middle'])
    at = unreal.Vector(mid[0], mid[1] - BACK_FOCUS_OUT, mid[2])
    f = by.get('Back_Focus')
    if f is None:
        f = sub.spawn_actor_from_class(unreal.TargetPoint, at, unreal.Rotator(0, 0, 0))
        f.set_actor_label('Back_Focus')
        by['Back_Focus'] = f
        out['Back_Focus'] = 'new'
    f.set_actor_location(at, False, False)
    f.set_folder_path('Mechanisms')
    c = by['Cam_Back'].get_cine_camera_component()
    fs = c.focus_settings
    fs.focus_method = unreal.CameraFocusMethod.TRACKING
    ts = fs.tracking_focus_settings
    ts.actor_to_track = f
    ts.relative_offset = unreal.Vector(0, 0, 0)
    fs.tracking_focus_settings = ts
    c.set_editor_property('focus_settings', fs)
    return out


def place_cameras(cams=None):
    return _mz['_sd']['place_cameras'](cams or CAMERAS)


def place_mechs():
    man = manifest()
    lift, orr, back = man['lift'], man['orrery'], man['back']
    sub, by = level_actors()
    snd = lambda n: unreal.load_asset(SND + n)
    a = by.get('Puzzle_Lift')
    if a is None:
        a = sub.spawn_actor_from_class(unreal.load_asset(BP + 'BP_Lift').generated_class(), unreal.Vector(*cm(orr['mount'])), unreal.Rotator(0, 0, 0))
        a.set_actor_label('Puzzle_Lift')
    a.set_actor_location(unreal.Vector(*cm(orr['mount'])), False, False)
    a.set_folder_path('Mechanisms')
    mask = unreal.load_asset(M + 'M_MoonMask')
    well = MEL.get_material_default_vector_parameter_value(mask, 'WellCentre')
    a.set_editor_properties({
        'Lid': by['SM_Lid'], 'Orrery': by['SM_Orrery_Base'], 'Hand': by['SM_Train_Hand'], 'Core': by['SM_Orrery_Core'], 'SunLight': by['Sun_Glow'],
        'Screw1': by['SM_LeadScrew_1'], 'Screw2': by['SM_LeadScrew_2'], 'Screw3': by['SM_LeadScrew_3'], 'Screw4': by['SM_LeadScrew_4'],
        'Moon': by['Moon'], 'MoonMask': mask, 'Well0': unreal.Vector(well.r, well.g, well.b),
        'P': 0.0, 'Follow': 7.0, 'Rise': lift['rise'] * 100.0, 'Sunk': orr['sunk'] * 100.0, 'Lead': lift['screws']['lead'] * 100.0, 'ScrewTurn': 1.0,
        'HandAxis': unreal.Vector(*_mz['HAND_AXIS']), 'HandFrom': back['hand']['start_rad'], 'HandTo': -back['hand']['start_rad'],
        'GlowScale': 1.0, 'SunMax': SUN_GLOW['cd'], 'CoreMax': CORE_GLOW,
        'WhirrSound': snd('S_LiftWhirr'), 'WhirrGain': 2.6, 'WhirrVolume': 0.45,
    })
    p = by['Puzzle_Train']
    p.set_editor_properties({
        'Crank': by['SM_Train_Crank'], 'Lift': a, 'RD': 2.4, 'Turns': lift['crank']['turns'], 'CrankPick': (lift['crank']['arm'] + 0.017) * 100.0,
        'LiftDamping': LIFT_DAMPING, 'LiftLead': LIFT_LEAD, 'PullRate': 0.4, 'FLift': LIFT_CAM[2], 'CamLoc1': unreal.Vector(*LIFT_CAM[0]),
        'CamLook0': unreal.Vector(*_mz['CAMERAS']['Cam_Back'][2]), 'CamLook1': unreal.Vector(*LIFT_CAM[1]),
        'RumbleSound': snd('S_LiftRumble'), 'ClunkSound': snd('S_SolveClunk'),
    })
    return ['Puzzle_Lift', 'Puzzle_Train']


# Actor-level material overrides, by slot name. Polished M_Brass mirrors the dark room (see build_maze.DRESS).
DRESS = {
    'SM_Train_Crank': {'M_Brass': 'M_BrassPlate'},           # as the wheels it sits among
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


def strays(tol=0.05):
    """As build_maze.strays(); the orrery's table is expected sunk in its well."""
    man = manifest()
    base = cm(man['orrery']['mount'])
    return _mz['_sd']['strays'](tol, {'SM_Train_Hand': cm(man['back']['hand']['pivot']),
                                      'SM_Orrery_Base': (base[0], base[1], base[2] - man['orrery']['sunk'] * 100.0)})


# ----------------------------------------------------------------------------------------- blueprints
def _forms(doc):
    """A DSL document cut at its top-level forms: {'Key|H': text, 'Kin': text, ...}, in order."""
    out = {}
    for p in re.split(r'\n(?=\((?:event|fn) `)', doc.strip()):
        out[re.match(r'\((?:event|fn) `([^`]+)`', p).group(1)] = p.rstrip()
    return out


def _depth(text):
    d, quoted, esc = 0, False, False
    for ch in text:
        if quoted:
            if esc: esc = False
            elif ch == '\\': esc = True
            elif ch == '"': quoted = False
        elif ch == '"': quoted = True
        elif ch == '(': d += 1
        elif ch == ')': d -= 1
    return d


def _once(text, old, new):
    """Replace the one place old stands in text; runs of white space in old match any white space."""
    pat = r'\s+'.join(re.escape(tok) for tok in old.split())
    n = len(re.findall(pat, text))
    assert n == 1, '%d places for: %s' % (n, old[:80])
    return re.sub(pat, lambda m: new, text)


def _doc(forms):
    for name, text in forms.items():
        assert _depth(text) == 0, 'brackets of %s: %+d' % (name, _depth(text))
    return '\n\n'.join(forms.values()) + '\n'


# ---- BP_Lift.
LIFT_STUB_DSL = r'''
(fn `Pose`)
'''
LIFT_DSL = r'''
(event `self.ReceiveBeginPlay`
  (if (`KismetSystemLibrary.IsValid` (`self.Lid`))
    (set `self.Lid0` (`self.K2_GetActorLocation` (`self.Lid`))))
  (if (`KismetSystemLibrary.IsValid` (`self.Orrery`))
    (set `self.Orrery0` (`self.K2_GetActorLocation` (`self.Orrery`))))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Moon`)) (`KismetSystemLibrary.IsValid` (`self.MoonMask`)))
    (set `self.Mid` (`KismetMaterialLibrary.CreateDynamicMaterialInstance` (`self.MoonMask`)))
    (`LightComponent.SetLightFunctionMaterial` (`Light.LightComponent` (`self.Moon`)) (`self.Mid`)))
  (if (`KismetSystemLibrary.IsValid` (`self.Core`))
    (set `self.CoreMid` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`StaticMeshActor.StaticMeshComponent` (`self.Core`)) :`ElementIndex` 0)))
  (set `self.WhirrComp` (`GameplayStatics.SpawnSound2D` (`self.WhirrSound`) 0.001))
  (set `self.Shown` (`self.P`))
  (set `self.Last` (`self.P`))
  (`self.Pose`))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _dt (`KismetMathLibrary.FClamp` DeltaSeconds 0.0 0.05))
  (set `self.Shown` (`KismetMathLibrary.FInterpTo` (`self.Shown`) (`KismetMathLibrary.FClamp` (`self.P`) 0.0 1.0) _dt (`self.Follow`)))
  (if (> _dt 0.0001)
    (set `self.Speed` (`KismetMathLibrary.FInterpTo` (`self.Speed`) (/ (`KismetMathLibrary.Abs` (- (`self.Shown`) (`self.Last`))) _dt) _dt 8.0)))
  (set `self.Last` (`self.Shown`))
  (`self.Pose`)
  (if (`KismetSystemLibrary.IsValid` (`self.WhirrComp`))
    (`AudioComponent.SetVolumeMultiplier` (`self.WhirrComp`) (`KismetMathLibrary.FClamp` (* (`self.Speed`) (`self.WhirrGain`)) 0.001 (`self.WhirrVolume`)))
    (`AudioComponent.SetPitchMultiplier` (`self.WhirrComp`) (`KismetMathLibrary.FClamp` (+ 0.75 (* (`self.Speed`) 2.0)) 0.6 1.5))))

(fn `Pose`
  (locals (E :type "Float (double-precision)") (H :type "Float (double-precision)") (O :type "Float (double-precision)") (Yaw :type "Float (double-precision)"))
  (set `local.E` (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Shown`) 2.0))
  (set `local.H` (* (`self.Rise`) (`local.E`)))
  (if (`KismetSystemLibrary.IsValid` (`self.Lid`))
    (`self.K2_SetActorLocation` (`self.Lid`) (+ (`self.Lid0`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (`local.H`))) false true))
  (if (> (`self.Lead`) 0.001)
    (set `local.Yaw` (* (`self.ScrewTurn`) (* 360.0 (/ (`local.H`) (`self.Lead`))))))
  (if (`KismetSystemLibrary.IsValid` (`self.Screw1`))
    (`self.K2_SetActorRelativeRotation` (`self.Screw1`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`local.Yaw`)) false true))
  (if (`KismetSystemLibrary.IsValid` (`self.Screw2`))
    (`self.K2_SetActorRelativeRotation` (`self.Screw2`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`local.Yaw`)) false true))
  (if (`KismetSystemLibrary.IsValid` (`self.Screw3`))
    (`self.K2_SetActorRelativeRotation` (`self.Screw3`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`local.Yaw`)) false true))
  (if (`KismetSystemLibrary.IsValid` (`self.Screw4`))
    (`self.K2_SetActorRelativeRotation` (`self.Screw4`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`local.Yaw`)) false true))
  (set `local.O` (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (- (`self.Shown`) 0.12) 0.88) 0.0 1.0) 2.0))
  (if (`KismetSystemLibrary.IsValid` (`self.Orrery`))
    (`self.K2_SetActorLocation` (`self.Orrery`) (+ (`self.Orrery0`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* (`self.Sunk`) (`local.O`)))) false true))
  (if (`KismetSystemLibrary.IsValid` (`self.Hand`))
    (`self.K2_SetActorRotation` (`self.Hand`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.HandAxis`) (`KismetMathLibrary.RadiansToDegrees` (`KismetMathLibrary.Lerp` (`self.HandFrom`) (`self.HandTo`) (`self.Shown`)))) false))
  (set `self.Glow` (* (`self.GlowScale`) (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (- (`self.Shown`) 0.1) 0.9) 0.0 1.0) 2.0)))
  (if (`KismetSystemLibrary.IsValid` (`self.SunLight`))
    (`LightComponent.SetIntensity` (`Light.LightComponent` (`self.SunLight`)) (* (`self.SunMax`) (`self.Glow`))))
  (if (`KismetSystemLibrary.IsValid` (`self.CoreMid`))
    (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.CoreMid`) "EmissiveStrength" (* (`self.CoreMax`) (`self.Glow`))))
  (if (`KismetSystemLibrary.IsValid` (`self.Mid`))
    (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mid`) "WellCentre" (`KismetMathLibrary.Conv_VectorToLinearColor` (+ (`self.Well0`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (`local.H`)))))))
'''
LIFT_VARS = {
    'object': {
        'Lid': '/Script/Engine.Actor', 'Orrery': '/Script/Engine.Actor', 'Hand': '/Script/Engine.Actor', 'Core': '/Script/Engine.StaticMeshActor',
        'Screw1': '/Script/Engine.Actor', 'Screw2': '/Script/Engine.Actor', 'Screw3': '/Script/Engine.Actor', 'Screw4': '/Script/Engine.Actor',
        'SunLight': '/Script/Engine.Light', 'Moon': '/Script/Engine.Light', 'MoonMask': '/Script/Engine.MaterialInterface',
        'Mid': '/Script/Engine.MaterialInstanceDynamic', 'CoreMid': '/Script/Engine.MaterialInstanceDynamic',
        'WhirrSound': '/Script/Engine.SoundBase', 'WhirrComp': '/Script/Engine.AudioComponent'},
    'vector': ('Lid0', 'Orrery0', 'HandAxis', 'Well0'),
    'float': ('P', 'Shown', 'Last', 'Speed', 'Follow', 'Rise', 'Sunk', 'Lead', 'ScrewTurn', 'HandFrom', 'HandTo', 'Glow', 'GlowScale', 'SunMax', 'CoreMax',
              'WhirrGain', 'WhirrVolume'),
}


# ---- The controller's part: the crank is taken in hand like a wheel, three events from the train, and the hint
# line up to the open casket.
CONTROLLER_STUB_DSL = r'''
(event `CrankSeated`)

(event `LiftStarted`)

(event `LiftDone`)
'''
CONTROLLER_NEW_DSL = r'''
(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.Inspecting`)
      _
      (elif (> (`self.GlassHot`) 0.5)
        (`self.ToggleGlass`)
        (elif (> (`self.WheelHot`) 0.5)
          (`self.TakeInHand` "Wheel")
          (elif (> (`self.GreatHot`) 0.5)
            (`self.TakeInHand` "Great")
            (elif (> (`self.CrankHot`) 0.5)
              (`self.TakeInHand` "Crank"))))))))

(event `TakeInHand`
  (params (Id :type Name))
  (if (not (or (and (== Id "Wheel") (`self.HasWheel`)) (and (== Id "Great") (`self.HasGreat`)) (and (== Id "Crank") (`self.HasCrank`))))
    _
    (elif (and (== (`self.ViewTag`) "Cam.Back") (`self.BackOpen`) (not (`self.Lifting`)))
      (if (== (`self.InHand`) Id)
        (set `self.InHand` "None")
        (else
          (set `self.InHand` Id)
          (set `self.GlassOn` false)
          (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.45 1.3)
          (if (== Id "Crank")
            (if (not (`self.CrankSaid`))
              (set `self.CrankSaid` true)
              (`self.ShowCaption` "The crank is in your hand. Its socket is square: offer it to the first wheel." 7.0))
            (elif (not (`self.HandSaid`))
              (set `self.HandSaid` true)
              (`self.ShowCaption` "The wheel is in your hand. Offer it to a spindle." 6.0)))))
      (elif (== Id "Wheel")
        (`self.ShowCaption` "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other." 7.0)
        (elif (== Id "Great")
          (`self.ShowCaption` "Twenty-four teeth in red bronze. Heavy for its size." 7.0)
          (elif (`self.TrainWhole`)
            (`self.ShowCaption` "The square socket is worn bright with use. The first wheel of the train ends in a square to match." 8.0)
            (else
              (`self.ShowCaption` "The square socket is worn bright with use. Someone wound this often." 7.0))))))))

(event `WheelSeated`
  (params (Id :type Name))
  (set `self.InHand` "None")
  (if (== Id "Wheel")
    (set `self.HasWheel` false)
    (set `self.WheelRes` false)
    (set `self.PlacedSmall` true)
    (else
      (set `self.HasGreat` false)
      (set `self.GreatRes` false)
      (set `self.PlacedGreat` true)))
  (if (and (`self.PlacedSmall`) (`self.PlacedGreat`))
    (`KismetSystemLibrary.Delay` 0.9)
    (set `self.TrainWhole` true)
    (if (`self.CrankOn`)
      (`self.ShowCaption` "The train is whole. Now wind the crank: round and round." 8.0)
      (else
        (`self.ShowCaption` "The train is whole. It wants only a hand to drive it." 8.0)))
    (elif (== Id "Wheel")
      (`self.ShowCaption` "The small wheel drops home, and its teeth find their neighbours." 6.0)
      (else
        (`self.ShowCaption` "The great wheel drops home, and its teeth find their neighbours." 6.0)))))

(event `Key|One`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.LidUp`)
      (`self.GoToView` "Cam.Open" 1.4)
      (else
        (`self.GoToView` "Cam.Hero" 1.4)))))

(event `CrankSeated`
  (set `self.InHand` "None")
  (set `self.HasCrank` false)
  (set `self.CrankRes` false)
  (set `self.CrankOn` true)
  (if (and (`self.PlacedSmall`) (`self.PlacedGreat`))
    (`self.ShowCaption` "The crank sits home on its square. Wind it: round and round." 7.0)
    (elif (or (`self.PlacedSmall`) (`self.PlacedGreat`))
      (`self.ShowCaption` "The crank turns the first wheel, but the train is still broken: one spindle stands bare." 8.0)
      (else
        (`self.ShowCaption` "The crank turns the first wheel, but the train is broken in two places." 8.0)))))

(event `LiftStarted`
  (`self.ShowCaption` "Something heavy begins to climb." 4.0))

(event `LiftDone`
  (set `self.LidUp` true)
  (`KismetSystemLibrary.Delay` 0.6)
  (`self.GoToView` "Cam.Open" 3.0)
  (`KismetSystemLibrary.Delay` 3.2)
  (`self.ShowCaption` "The casket stands open like a lantern. Three small worlds wait inside." 9.0))
'''
CONTROLLER_VARS = {'bool': ('CrankOn', 'LidUp', 'CrankSaid')}


def _controller_dsl():
    old = _forms(_tr['CONTROLLER_DSL'])
    h = old['Key|H']
    h = _once(h, '(:`Pressed` (if (`self.PinsDown`)', '''(:`Pressed`
    (if (`self.LidUp`)
      (`self.ShowCaption` "The casket stands open like a lantern. Step back and look at what has risen inside: press 1." 8.0)
      (elif (`self.PinsDown`)''') + ')'
    h = _once(h, '(not (and (or (`self.HasGreat`) (`self.PlacedGreat`)) (`self.HasCrank`)))',
              '(not (and (or (`self.HasGreat`) (`self.PlacedGreat`)) (or (`self.HasCrank`) (`self.CrankOn`))))')
    h = _once(h, '''(if (`self.TrainWhole`)
                (`self.ShowCaption` "The train is whole, and too stiff for a finger. The first wheel ends in a square boss: the crank is made for it." 9.0)
                (elif (!= (`self.InHand`) "None")''', '''(if (== (`self.InHand`) "Crank")
                (`self.ShowCaption` "Offer the crank to the first wheel: click the square boss at its centre." 7.0)
                (elif (and (`self.CrankOn`) (`self.TrainWhole`))
                  (`self.ShowCaption` "Wind the crank: drag it round and round, clockwise." 7.0)
                  (elif (and (`self.TrainWhole`) (`self.HasCrank`))
                    (`self.ShowCaption` "The train is whole, and too stiff for a finger. The first wheel ends in a square boss, and the crank fits it: click the crank in your inventory, then the boss." 10.0)
                    (elif (`self.TrainWhole`)
                      (`self.ShowCaption` "The train is whole, and too stiff for a finger. It wants the crank that lies in the drawer under the three dials: press 9." 9.0)
                      (elif (!= (`self.InHand`) "None")''')
    h = _once(h, '"A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials: press 9." 9.0)))))',
              '"A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials: press 9." 9.0))))))))')
    t = _once(old['self.ReceiveTick'], '(select `bool` (> (`self.CrankHot`) 0.5) :`true` 1.0)',
              '(select `bool` (or (> (`self.CrankHot`) 0.5) (== (`self.InHand`) "Crank")) :`true` 1.0)')
    forms = {'Key|H': h, 'self.ReceiveTick': t}
    forms.update(_forms(CONTROLLER_NEW_DSL))
    return _doc(forms)


# ---- BP_Train's part.
#   Track / OverSpindle / Hold / Offer   the crank is carried like a wheel; it answers only to the first wheel (D)
#   Fly()           FlyKind 4: the crank flies onto the square boss, a quarter-turn that fits, and stays
#   Kin()           the crank turns with the first wheel. With the train whole and the crank on, the stop that made
#                   the train stiff is gone, the wheel is heavy (the mech's Damping becomes LiftDamping and its
#                   MaxLead LiftLead), and every turn of the first wheel raises Progress, Turns turns in all;
#                   it is written to Lift.P. At the top the first wheel is locked and the controller told.
#   The tick also draws Cam back to CamLoc1 / CamLook1 / FLift once the winding has started.
# Test without a pointer: controller.TakeInHand("Crank") at the back view, then Puzzle_Train.Offer("D"), then
# pie_harness.hold(Mech_TrainD, x) to wind.
def _train_dsl():
    names = dict(
        MECH_Suspended=MECH % 'Suspended', MECH_MinX=MECH % 'MinX', MECH_MaxX=MECH % 'MaxX', MECH_Idx=MECH % 'Idx', MECH_X=MECH % 'X',
        MECH_Damping=MECH % 'Damping', MECH_MaxLead=MECH % 'MaxLead', MECH_PickOuter=MECH % 'PickOuter', MECH_Lock=MECH % 'Lock',
        CTL_ViewTag=CTL % 'ViewTag', CTL_BackOpen=CTL % 'BackOpen', CTL_Inspecting=CTL % 'Inspecting', CTL_InHand=CTL % 'InHand',
        CTL_ShowCaption=CTL % 'ShowCaption', CTL_WheelSeated=CTL % 'WheelSeated', CTL_TrainStiff=CTL % 'TrainStiff',
        CTL_CrankSeated=CTL % 'CrankSeated', CTL_LiftStarted=CTL % 'LiftStarted', CTL_LiftDone=CTL % 'LiftDone',
        LIFT_P=LIFT % 'P', PITCH_D=repr(math.tau / _tr['TEETH']['D']), RATCHET_BACK=repr(_tr['RATCHET_BACK']),
        SHAKE='`PlayerController.ClientStartCameraShake` :`self` (`GameplayStatics.GetPlayerController` 0) :`Shake` "/Game/Vesper/Blueprints/BP_SolveShake.BP_SolveShake_C" :`Scale`')
    sw = lambda s: _swap(s, **names)
    once = lambda text, a, b: _once(text, sw(a), sw(b))
    f = _forms(_tr['TRAIN_DSL'])

    f['self.ReceiveBeginPlay'] = once(f['self.ReceiveBeginPlay'], '''
  (if (`KismetSystemLibrary.IsValid` (`self.Cam`))
    (set `self.FWide` (`CineCameraComponent.CurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`))))))''', '''
  (if (`KismetSystemLibrary.IsValid` (`self.Cam`))
    (set `self.FWide` (`CineCameraComponent.CurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`))))
    (set `self.CamLoc0` (`self.K2_GetActorLocation` (`self.Cam`))))
  (if (`KismetSystemLibrary.IsValid` (`self.Crank`))
    (`self.SetActorHiddenInGame` (`self.Crank`) true)))''')

    f['self.ReceiveTick'] = once(f['self.ReceiveTick'], '''
      (`CineCameraComponent.SetCurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`)) (`KismetMathLibrary.Lerp` (`self.FWide`) (`self.FClose`) (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Zoom`) 2.0)))))''', '''
      (set `self.Pull` (`KismetMathLibrary.FInterpTo_Constant` (`self.Pull`) (select `bool` (`self.Started`) :`true` 1.0) (`self.Dt`) (`self.PullRate`)))
      (bind _pull (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Pull`) 2.0))
      (`CineCameraComponent.SetCurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`)) (`KismetMathLibrary.Lerp` (`KismetMathLibrary.Lerp` (`self.FWide`) (`self.FClose`) (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Zoom`) 2.0)) (`self.FLift`) _pull))
      (if (> (`self.Pull`) 0.0005)
        (bind _camloc (`KismetMathLibrary.VLerp` (`self.CamLoc0`) (`self.CamLoc1`) _pull))
        (`self.K2_SetActorLocationAndRotation` (`self.Cam`) _camloc (`KismetMathLibrary.FindLookAtRotation` _camloc (`KismetMathLibrary.VLerp` (`self.CamLook0`) (`self.CamLook1`) _pull)) false true))))''')

    f['Track'] = once(f['Track'], '''
        (set `self.HeldActor` (`self.WheelB`))
        (else
          (set `self.HeldActor` null))))))''', '''
        (set `self.HeldActor` (`self.WheelB`))
        (elif (and (== (`local.Id`) "Crank") (not (`self.Cranked`)))
          (set `self.HeldActor` (`self.Crank`))
          (else
            (set `self.HeldActor` null)))))))''')

    f['OverSpindle'] = sw(r'''(fn `OverSpindle`
  (params (Wide :type Boolean))
  (returns (At :type Name))
  (bind (_hit _p) (`self.PointerPlane` 0.0))
  (if _hit
    (if (== (`self.HeldId`) "Crank")
      (if (and (not (`self.Cranked`)) (< (`KismetMathLibrary.VSize` (- _p (`self.CD`))) (`self.RD`)))
        (return "D")
        (else
          (return "None")))
      (elif (and (not (`self.PlacedA`)) (< (`KismetMathLibrary.VSize` (- _p (`self.CA`))) (select `bool` (`local.Wide`) :`true` (`self.RA`) :`false` 1.0)))
        (return "A")
        (elif (and (not (`self.PlacedB`)) (< (`KismetMathLibrary.VSize` (- _p (`self.CB`))) (select `bool` (`local.Wide`) :`true` (`self.RB`) :`false` 1.0)))
          (return "B")
          (else
            (return "None")))))
    (else
      (return "None"))))''')

    f['Hold'] = once(f['Hold'], '''
        (elif (== _at "B")
          (set `local.Tgt` (+ (`self.CB`) (* (`self.Out`) (`self.HoldOut`))))))''', '''
        (elif (== _at "B")
          (set `local.Tgt` (+ (`self.CB`) (* (`self.Out`) (`self.HoldOut`))))
          (elif (== _at "D")
            (set `local.Tgt` (+ (`self.CD`) (* (`self.Out`) (`self.HoldOut`)))))))''')

    f['Offer'] = sw(r'''(fn `Offer`
  (params (At :type Name))
  (if (and (== (`self.FlyKind`) 0) (`KismetSystemLibrary.IsValid` (`self.HeldActor`))
           (or (and (== (`local.At`) "D") (== (`self.HeldId`) "Crank") (not (`self.Cranked`)))
               (and (!= (`self.HeldId`) "Crank") (or (and (== (`local.At`) "A") (not (`self.PlacedA`))) (and (== (`local.At`) "B") (not (`self.PlacedB`)))))))
    (set `self.FlyAt` (`local.At`))
    (set `self.FlyId` (`self.HeldId`))
    (set `self.FlyT` 0.0)
    (set `self.Stage` 0)
    (set `self.FlyTurn` 0.0)
    (set `self.FlySpin0` (`self.Spin`))
    (set `self.FlyDep0` (`KismetMathLibrary.Dot_VectorVector` (- (`self.HeldPos`) (`self.CD`)) (`self.Out`)))
    (set `self.FlyFlat` (- (`self.HeldPos`) (* (`self.Out`) (`self.FlyDep0`))))
    (if (== (`local.At`) "D")
      (set `self.FlyKind` 4)
      (set `self.FlyEnd` (+ (`self.X`) (* (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.Round` (/ (- (+ (`self.Spin`) 1.2) (`self.X`)) 1.5707963267948966))) 1.5707963267948966)))
      (elif (or (and (== (`self.HeldId`) "Wheel") (== (`local.At`) "A")) (and (== (`self.HeldId`) "Great") (== (`local.At`) "B")))
        (set `self.FlyKind` 1)
        (elif (== (`self.HeldId`) "Wheel")
          (set `self.FlyKind` 2)
          (else
            (set `self.FlyKind` 3)))))
    (`GameplayStatics.PlaySound2D` (`self.WhooshSound`) 0.3 1.35)))''')

    fly = f['Fly']
    fly = once(fly, '(set `local.C` (`KismetMathLibrary.SelectVector` (`self.CA`) (`self.CB`) (== (`self.FlyAt`) "A")))',
               '(set `local.C` (`KismetMathLibrary.SelectVector` (`self.CD`) (`KismetMathLibrary.SelectVector` (`self.CA`) (`self.CB`) (== (`self.FlyAt`) "A")) (== (`self.FlyAt`) "D")))')
    fly = once(fly, '''
    (set `local.Done` false)
    (if (== (`self.FlyKind`) 1)
      (if (> (`self.FlyT`) 0.4)''', '''
    (if (== (`self.FlyKind`) 4)
      (set `local.Ang` (`KismetMathLibrary.Lerp` (`self.FlySpin0`) (`self.FlyEnd`) (`local.U`))))
    (set `local.Done` false)
    (if (or (== (`self.FlyKind`) 1) (== (`self.FlyKind`) 4))
      (if (> (`self.FlyT`) 0.4)''')
    fly = once(fly, '''
      (if (== (`self.FlyKind`) 1)
        (`GameplayStatics.PlaySound2D` (`self.LatchSound`) 0.9)
        (`self.K2_SetActorLocation` (`self.HeldActor`) (`local.C`) false true)
        (if (== (`self.FlyAt`) "A")
          (set `self.ThA` (`local.Ang`))
          (set `self.PlacedA` true)
          (else
            (set `self.ThB` (`local.Ang`))
            (set `self.PlacedB` true)))''', '''
      (if (or (== (`self.FlyKind`) 1) (== (`self.FlyKind`) 4))
        (`GameplayStatics.PlaySound2D` (`self.LatchSound`) 0.9)
        (`self.K2_SetActorLocation` (`self.HeldActor`) (`local.C`) false true)
        (if (== (`self.FlyAt`) "D")
          (set `self.CrankPh` (- (`local.Ang`) (`self.X`)))
          (set `self.Cranked` true)
          (if (`KismetSystemLibrary.IsValid` (`self.MechD`))
            (set MECH_PickOuter (`self.CrankPick`) (`self.MechD`)))
          (elif (== (`self.FlyAt`) "A")
            (set `self.ThA` (`local.Ang`))
            (set `self.PlacedA` true)
            (else
              (set `self.ThB` (`local.Ang`))
              (set `self.PlacedB` true))))''')
    fly = once(fly, '''
          (CTL_WheelSeated (`self.Ctl`) (`self.FlyId`)))''', '''
          (if (== (`self.FlyAt`) "D")
            (CTL_CrankSeated (`self.Ctl`))
            (else
              (CTL_WheelSeated (`self.Ctl`) (`self.FlyId`)))))''')
    f['Fly'] = fly

    kin = f['Kin']
    kin = once(kin, '''
    (if (and (`self.PlacedA`) (`self.PlacedB`) (not (`self.Cranked`)))
      (if (not (`self.Whole`))
        (set `self.Whole` true)
        (set `self.WholeAt` (* (`KismetMathLibrary.Conv_IntToDouble` (`local.Tooth`)) PITCH_D)))
      (set MECH_MaxX (+ (`self.WholeAt`) (`self.Give`)) (`self.MechD`))
      (if (and (> (`self.X`) (+ (`self.WholeAt`) (* (`self.Give`) 0.8))) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
        (CTL_TrainStiff (`self.Ctl`)))
      (else
        (set MECH_MaxX 1000000000.0 (`self.MechD`)))))''', '''
    (if (and (`self.PlacedA`) (`self.PlacedB`))
      (if (not (`self.Whole`))
        (set `self.Whole` true)
        (set `self.WholeAt` (* (`KismetMathLibrary.Conv_IntToDouble` (`local.Tooth`)) PITCH_D)))
      (if (`self.Cranked`)
        (set MECH_MaxX 1000000000.0 (`self.MechD`))
        (if (not (`self.Armed`))
          (set `self.Armed` true)
          (set `self.LiftX0` (`self.X`))
          (set MECH_Damping (`self.LiftDamping`) (`self.MechD`))
          (set MECH_MaxLead (`self.LiftLead`) (`self.MechD`)))
        (if (and (not (`self.Started`)) (> (`self.X`) (+ (`self.LiftX0`) 0.15)))
          (set `self.Started` true)
          (`GameplayStatics.PlaySound2D` (`self.RumbleSound`) 0.8)
          (SHAKE 0.25)
          (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
            (CTL_LiftStarted (`self.Ctl`))))
        (if (not (`self.LiftDone`))
          (set `self.Progress` (`KismetMathLibrary.FMax` (`self.Progress`) (`KismetMathLibrary.FClamp` (/ (- (`self.X`) (`self.LiftX0`)) (* 6.283185307179586 (`self.Turns`))) 0.0 1.0)))
          (if (`KismetSystemLibrary.IsValid` (`self.Lift`))
            (set LIFT_P (`self.Progress`) (`self.Lift`)))
          (if (>= (`self.Progress`) 1.0)
            (set `self.LiftDone` true)
            (MECH_Lock (`self.MechD`))
            (`GameplayStatics.PlaySound2D` (`self.ClunkSound`) 0.9)
            (SHAKE 0.6)
            (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
              (CTL_LiftDone (`self.Ctl`)))))
        (else
          (set MECH_MaxX (+ (`self.WholeAt`) (`self.Give`)) (`self.MechD`))
          (if (and (> (`self.X`) (+ (`self.WholeAt`) (* (`self.Give`) 0.8))) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
            (CTL_TrainStiff (`self.Ctl`)))))
      (else
        (set MECH_MaxX 1000000000.0 (`self.MechD`)))))''')
    kin = once(kin, '''
  (set `local.Prev` (`self.X`))''', '''
  (if (and (`self.Cranked`) (`KismetSystemLibrary.IsValid` (`self.Crank`)))
    (`self.K2_SetActorRotation` (`self.Crank`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Out`) (`KismetMathLibrary.RadiansToDegrees` (+ (`self.X`) (`self.CrankPh`)))) false))
  (set `local.Prev` (`self.X`))''')
    f['Kin'] = kin
    return _doc(f)


TRAIN_VARS = {
    'object': {'Crank': '/Script/Engine.Actor', 'Lift': BP + 'BP_Lift.BP_Lift_C', 'RumbleSound': '/Script/Engine.SoundBase', 'ClunkSound': '/Script/Engine.SoundBase'},
    'vector': ('CamLoc0', 'CamLoc1', 'CamLook0', 'CamLook1'),
    'float': ('RD', 'CrankPh', 'FlyEnd', 'LiftX0', 'Progress', 'Turns', 'Pull', 'PullRate', 'FLift', 'CrankPick', 'LiftDamping', 'LiftLead'),
    'bool': ('Armed', 'Started', 'LiftDone'),
}


MECH_LEAD_OLD = """(if (`self.Grabbed`)
        (set `local.F`"""
MECH_LEAD_NEW = """(if (`self.Grabbed`)
        (if (and (> (`self.MaxLead`) 0.0) (> (`self.Target`) (+ (`self.X`) (`self.MaxLead`))))
          (set `self.Target` (+ (`self.X`) (`self.MaxLead`))))
        (set `local.F`"""


async def build_blueprints(mech=True, lift=True, controller=True, train=True):
    """BP_DialMech and BP_Lift before BP_Train (which writes to both), the controller before BP_Train (which
    calls its events). Run outside Play mode."""
    out = {}
    add_vars = _tr['_add_vars']
    if mech:
        # A hand on a heavy part cannot run ahead of it: with MaxLead set, Step holds the hand's Target to within
        # that of the part, so however fast the pointer circles the part comes on at its own pace.
        path = BP + 'BP_DialMech'
        ref = {'refPath': path + '.BP_DialMech'}
        notes = []
        await add_vars(ref, {'float': ('MaxLead',)}, 'Mech', notes)
        step = _forms((await call_tool(DSL + 'Read', assetPath=path))['dsl'])['Step']
        if 'MaxLead' in step:
            out['mech_write'] = 'already there'
        else:
            try:
                out['mech_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_doc({'Step': _once(step, MECH_LEAD_OLD, MECH_LEAD_NEW)})))[:120]
            except Exception as e:
                out['mech_write_error'] = str(e)[:3000]
                return out
        out['mech_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:200]
        EAL.save_asset(path, only_if_is_dirty=False)
    if lift:
        path = BP + 'BP_Lift'
        ref = {'refPath': path + '.BP_Lift'}
        if unreal.load_asset(path) is None:
            f = unreal.BlueprintFactory()
            f.set_editor_property('parent_class', unreal.Actor)
            out['create'] = AT.create_asset('BP_Lift', '/Game/Vesper/Blueprints', unreal.Blueprint, f).get_path_name()
        notes = []
        await add_vars(ref, LIFT_VARS, 'Lift', notes)
        try:
            await call_tool(BT + 'AddFunctionGraph', blueprint=ref, graphName='Pose')
        except Exception as e:
            notes.append('Pose: ' + str(e)[:90])
        out['lift_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=LIFT_STUB_DSL)
            out['lift_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=LIFT_DSL))[:200]
        except Exception as e:
            out['lift_write_error'] = str(e)[:6000]
            return out
        out['lift_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:400]
        EAL.save_asset(path, only_if_is_dirty=False)
    if controller:
        path = BP + 'BP_VesperController'
        ref = {'refPath': path + '.BP_VesperController'}
        notes = []
        await add_vars(ref, CONTROLLER_VARS, 'Lift', notes)
        out['controller_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=CONTROLLER_STUB_DSL)
            out['controller_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_controller_dsl()))[:200]
        except Exception as e:
            out['controller_write_error'] = str(e)[:6000]
            return out
        out['controller_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:300]
        EAL.save_asset(path, only_if_is_dirty=False)
    if train:
        path = BP + 'BP_Train'
        ref = {'refPath': path + '.BP_Train'}
        notes = []
        await add_vars(ref, TRAIN_VARS, 'Lift', notes)
        out['train_notes'] = notes[:8]
        try:
            out['train_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_train_dsl()))[:200]
        except Exception as e:
            out['train_write_error'] = str(e)[:6000]
            return out
        out['train_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:400]
        EAL.save_asset(path, only_if_is_dirty=False)
    return out
