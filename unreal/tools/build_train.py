# Unreal side of the gear train behind the back doors (puzzle 7). exec() this inside the editor's Python
# (execute_python), then call the functions; each one can be run again safely. Run after build_maze.py's.
#
#   import_textures()   T_Item_Great, T_Item_Crank (inventory pictures)
#   import_sounds()     S_Ratchet, S_WheelSeat
#   set_materials()     M_Bronze, the great wheel's red bronze
#   import_meshes()     SM_Train_A, SM_Train_B: the two loose wheels, modelled seated on their spindles
#   build_blueprints()  BP_Train; BP_Pickup's Take event and its pull of focus onto the thing it shows; the
#                       controller's share (four inventory slots, a wheel in the hand, the hint line); and
#                       BP_DialMech's Target made settable on an instance, for tests
#   place_parts()       the two wheels on their spindles (BP_Train hides them until they are brought)
#   place_mechs()       Mech_TrainD (the first wheel turns under a finger, with a ratchet), Puzzle_Train, a pickup
#                       each for the great wheel and the crank in the left drawer (their remarks go), the focus
#                       target that rides in that drawer, and Cam_Back's focus for its closer view of the train
#   dress_parts()       material overrides on level actors (run again after re-importing those meshes)
#   strays()            as build_maze.strays()
#
# Angles in BP_Train are radians, positive clockwise as the viewer at the back sees them: that is a positive turn
# about Out = (0, -1, 0), the way out of the back face. The wheels are modelled in mesh, so with the first wheel
# turned by x each one after it stands at minus its neighbour's angle times the ratio of their teeth, plus a
# whole number of its own teeth (Ph*, settled when the wheel drops into the train).
import unreal, json, math

TOOLS = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/tools/'
_mz = {'__name__': 'build_maze'}
exec(compile(open(TOOLS + 'build_maze.py').read(), 'build_maze.py', 'exec'), _mz)
MEL, EAL, AT, T, M, BP, SND, MESH, EXP, AUDIO_SRC = (_mz[n] for n in ('MEL', 'EAL', 'AT', 'T', 'M', 'BP', 'SND', 'MESH', 'EXP', 'AUDIO_SRC'))
level_actors, manifest, cm, strays = _mz['level_actors'], _mz['manifest'], _mz['cm'], _mz['strays']
UI = '/Game/Vesper/UI/'
OUT = (0.0, -1.0, 0.0)
ORDER = 'DAMBE'


# --------------------------------------------------------------------------------------------- imports
def import_textures():
    out = {}
    like = unreal.load_asset(UI + 'T_Item_Wheel')
    for name in ('T_Item_Great', 'T_Item_Crank'):
        t = unreal.AssetImportTask()
        t.filename = EXP + name + '.png'
        t.destination_path = '/Game/Vesper/UI'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(UI + name)
        a.modify()
        a.set_editor_properties({k: like.get_editor_property(k) for k in ('srgb', 'compression_settings', 'lod_group', 'never_stream', 'mip_gen_settings')})
        EAL.save_asset(UI + name, only_if_is_dirty=False)
        out[name] = [a.blueprint_get_size_x(), a.blueprint_get_size_y()]
    return out


def import_sounds():
    out = {}
    for name, wav in (('S_Ratchet', 'ratchet.wav'), ('S_WheelSeat', 'wheel_seat.wav')):
        t = unreal.AssetImportTask()
        t.filename = AUDIO_SRC + wav
        t.destination_path = '/Game/Vesper/Audio'; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        AT.import_asset_tasks([t])
        a = unreal.load_asset(SND + name)
        EAL.save_asset(SND + name, only_if_is_dirty=False)
        out[name] = round(a.get_editor_property('duration'), 3)
    return out


def import_meshes():
    return _mz['import_meshes'](('SM_Train_A', 'SM_Train_B'))


# name: (metal it copies its textures from, tint, roughness multiplier)
METALS = {
    # The great wheel, "twenty-four teeth in red bronze": the same wheel in the drawer, in the hand and in the train.
    'M_Bronze': ('M_Brass', (1.0, 0.62, 0.42), 2.4),
}


def set_materials(extra=None):
    out = {}
    for name, (src, tint, rough) in METALS.items():
        tint, rough = (extra or {}).get(name, (tint, rough))
        mi = unreal.load_asset(M + name) or AT.create_asset(name, '/Game/Vesper/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        s = unreal.load_asset(M + src)
        MEL.set_material_instance_parent(mi, s.parent)
        for tn in ('Color', 'Roughness', 'Normal', 'Metalness'):
            MEL.set_material_instance_texture_parameter_value(mi, tn, MEL.get_material_instance_texture_parameter_value(s, tn))
        for sn in ('Coat', 'CoatRough', 'NormalStrength', 'UseMetalTex'):
            MEL.set_material_instance_scalar_parameter_value(mi, sn, MEL.get_material_instance_scalar_parameter_value(s, sn))
        MEL.set_material_instance_scalar_parameter_value(mi, 'RoughMul', rough)
        MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(tint[0], tint[1], tint[2], 1))
        MEL.update_material_instance(mi)
        EAL.save_asset(M + name, only_if_is_dirty=False)
        out[name] = [list(tint), rough]
    return out


# ----------------------------------------------------------------------------------------------- level
def place_parts():
    man = manifest()
    sub, by = level_actors()
    out = {}
    for name in ('SM_Train_A', 'SM_Train_B'):
        loc = cm(man['units'][name]['pivot'])
        a = by.get(name)
        if a is None:
            a = sub.spawn_actor_from_object(unreal.load_asset(MESH + name), unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(name)
            out[name] = 'new'
        a.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.Rotator(0, 0, 0), False, False)
        a.set_actor_scale3d(unreal.Vector(1, 1, 1))
        a.set_folder_path('Casket')
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')      # carried in the hand: nothing may be traced against it
        out.setdefault(name, [round(v, 2) for v in loc])
    return out


# Actor-level material overrides, by slot name.
DRESS = {
    'SM_Train_A': {'M_Brass': 'M_BrassPlate'},            # as the three fitted wheels (see build_maze.DRESS)
    'SM_Train_B': {'M_Brass': 'M_Bronze'},
    'SM_Drawer_Gear': {'M_BrassAged': 'M_Bronze', 'M_Brass': 'M_Bronze'},
    # polished brass shown to the camera mirrors the presentation light, white or black with the sway
    'SM_Drawer_Crank': {'M_Brass': 'M_BrassSatin'},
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
    # The presentation lights of a pickup reach lighting channel 2 only. (Python cannot write a LightingChannels
    # struct's fields, so the channels are copied from the wheel in the cupboard: 0 and 2.)
    like = by['SM_Niche_Gear'].static_mesh_component.lighting_channels
    for label in ('SM_Drawer_Gear', 'SM_Drawer_Crank'):
        comp = by[label].static_mesh_component
        comp.modify()
        comp.set_editor_property('lighting_channels', like)
        lc = comp.lighting_channels
        out[label + '.channels'] = [lc.channel0, lc.channel1, lc.channel2]
    return out


PICKUPS = (
    # label, item, id, line when lifted, how far along the way to the camera it is shown, the lamp on it (cd)
    ('Pickup_Great', 'SM_Drawer_Gear', 'Great', 'A great wheel of twenty-four teeth, in red bronze.', 0.62, 1.0),
    ('Pickup_Crank', 'SM_Drawer_Crank', 'Crank', 'A winding crank. Its socket is cut square.', 0.66, 0.8),
)
# The ratchet behind the first wheel: once the wheel is this near a tooth (in teeth) it cannot fall back past that
# line. BP_Train only ever raises Mech_TrainD's MinX to a line the wheel has already crossed, so the stop never
# shoves the wheel or takes its speed away.
RATCHET_BACK = 0.3
DRAWER_FOCUS = (5.5, 0.0, -1.0)     # from SM_DrawerL's pivot: the middle of its floor
BACK_CLOSE_MM = 76.0                # Cam_Back's lens once the back doors are open (42 mm before)
BACK_FOCUS_CM = 85.0


def place_mechs():
    man = manifest()
    train = man['back']['train']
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

    snd = lambda n: unreal.load_asset(SND + n)
    out_v = unreal.Vector(*OUT)
    # The first wheel under a finger: a detent at every ratchet tooth, and BP_Train raises MinX behind it.
    d = actor('Mech_TrainD', unreal.load_asset(BP + 'BP_DialMech').generated_class(), cm(train['D']['centre']))
    d.set_editor_properties({
        'Part': by['SM_Train_D'], 'X': 0.0, 'Axis': out_v, 'RefUp': unreal.Vector(0, 0, 1), 'Linear': False, 'Relative': False,
        'Locked': False, 'Suspended': False, 'PickInner': 0.0, 'PickOuter': 3.3, 'PickByTrace': False, 'MinTrackR': 0.5,
        'DetentPitch': math.tau / train['D']['teeth'], 'DetentStrength': 70.0, 'Damping': 5.0, 'Friction': 0.6,
        'MinX': -RATCHET_BACK * math.tau / train['D']['teeth'], 'MaxX': 1.0e9, 'Restitution': 0.1, 'BounceMin': 0.5,
        'LimitSound': snd('S_DrawerThunk'), 'LimitVolume': 0.22,
        'ClickSound': snd('S_Ratchet'), 'ClickVolume': 0.8, 'ClickPitch': 1.0,
    })
    p = actor('Puzzle_Train', unreal.load_asset(BP + 'BP_Train').generated_class(), cm(man['back']['middle']))
    p.set_editor_properties({
        'WheelD': by['SM_Train_D'], 'WheelA': by['SM_Train_A'], 'WheelM': by['SM_Train_M'], 'WheelB': by['SM_Train_B'], 'WheelE': by['SM_Train_E'],
        'Pawl': by['SM_Train_Pawl'], 'MechD': d, 'Out': out_v,
        'HoldOut': 5.5, 'RA': 2.5, 'RB': 3.4, 'Give': 0.10, 'PawlKick': 9.0, 'PawlLift': 0.27,
        'LatchSound': snd('S_WheelSeat'), 'WhooshSound': snd('S_Whoosh'), 'TickSound': snd('S_LeafTick'), 'KnockSound': snd('S_BallHit'),
        # once the doors stand open the back view closes in on the train: the same camera, a longer lens
        'Cam': by['Cam_Back'], 'FClose': BACK_CLOSE_MM,
    })
    c = by['Cam_Back'].get_cine_camera_component()
    fs = c.focus_settings
    fs.manual_focus_distance = BACK_FOCUS_CM         # between the train and a wheel held in front of it
    c.set_editor_property('focus_settings', fs)
    # The drawer view kept the drawer's floor sharp (its focus tracked the drawer itself). It now tracks a target
    # point that rides in the drawer, which a pickup carries up with the thing it shows to the camera.
    drawer = by['SM_DrawerL']
    at = drawer.get_actor_location() + unreal.Vector(*DRAWER_FOCUS)
    f = by.get('SignsDrawer_Focus')
    if f is None:
        f = sub.spawn_actor_from_class(unreal.TargetPoint, at, unreal.Rotator(0, 0, 0))
        f.set_actor_label('SignsDrawer_Focus')
        by['SignsDrawer_Focus'] = f
    f.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    f.set_actor_location(at, False, False)
    f.attach_to_actor(drawer, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    f.set_folder_path('Mechanisms')
    out.append('SignsDrawer_Focus')
    c = by['Cam_SignsDrawer'].get_cine_camera_component()
    fs = c.focus_settings
    ts = fs.tracking_focus_settings
    ts.actor_to_track = f
    ts.relative_offset = unreal.Vector(0, 0, 0)
    fs.tracking_focus_settings = ts
    c.set_editor_property('focus_settings', fs)
    pick_cls = unreal.load_asset(BP + 'BP_Pickup').generated_class()
    for label, item, iid, line, dist, lamp in PICKUPS:
        k = actor(label, pick_cls, tuple(by[item].get_actor_location().to_tuple()))
        k.set_editor_properties({
            'Item': by[item], 'ItemId': iid, 'Drawer': by['Mech_DrawerL'], 'MinOpen': 0.06, 'ClosedLine': 'Draw the drawer out first.',
            'TakeLine': line, 'LiftView': 'Cam.SignsDrawer', 'ShowDist': dist, 'ShowUp': 1.0, 'RiseTime': 0.75, 'HoldTime': 1.1, 'FlyTime': 0.55,
            'FaceX': False, 'TiltUp': 0.0, 'SwayBias': 4.0, 'SwayAmp': 10.0, 'ShowLight': by['Item_Key'], 'ShowLightMax': lamp,
            'FocusTarget': f,
        })      # (PickSound is a class default of BP_Pickup)
    # a click on either find now takes it; the two remarks build_sign_dials.py put on them would answer as well
    for label in ('Remark_Wheel', 'Remark_Crank'):
        if label in by:
            sub.destroy_actor(by[label])
            out.append('removed ' + label)
    return out


# ----------------------------------------------------------------------------------------- blueprints
BT = 'BlueprintToolsets.BlueprintToolset.'
DSL = 'BlueprintToolsets.BlueprintDslToolset.'
MECH = '`/Game/Vesper/Blueprints/BP_DialMech.%s`'
CTL = '`/Game/Vesper/Blueprints/BP_VesperController.%s`'
SLOT = '`/Game/Vesper/UI/WBP_Inventory.%s`'
ITEMS = (('Glass', 'VESPER GLASS'), ('Wheel', 'SMALL WHEEL'), ('Great', 'GREAT WHEEL'), ('Crank', 'WINDING CRANK'))


def _swap(text, **names):
    for k in sorted(names, key=len, reverse=True):
        text = text.replace(k, names[k])
    return text


# ---- BP_Pickup: what a click did is now the event Take, so a test can start a pickup without a pointer.
PICKUP_STUB_DSL = r'''
(event `Take`)
'''
PICKUP_DSL = _swap(r'''
(event `Take`
  (bind _parent (`self.GetAttachParentActor` (`self.Item`)))
  (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` (`GameplayStatics.GetPlayerController` 0)))
  (if (and (`KismetSystemLibrary.IsValid` (`self.Item`)) (not (`self.Taken`)) (not (`self.Taking`)) (not (CTL_Lifting _ctl)))
    (if (and (`KismetSystemLibrary.IsValid` (`self.Drawer`)) (< (MECH_X (`self.Drawer`)) (`self.MinOpen`)))
      (CTL_ShowCaption _ctl (`self.ClosedLine`) 4.0)
      (else
        (set `self.Taking` true)
        (set `self.T` 0.0)
        (set `self.StartPos` (`self.K2_GetActorLocation` (`self.Item`)))
        (set `self.StartRot` (`self.K2_GetActorRotation` (`self.Item`)))
        (if (`KismetSystemLibrary.IsValid` _parent)
          (set `self.RelPos` (- (`self.StartPos`) (`self.K2_GetActorLocation` _parent))))
        (if (`KismetSystemLibrary.IsValid` (`self.FocusTarget`))
          (set `self.FocusRel` (- (`self.K2_GetActorLocation` (`self.FocusTarget`)) (`self.StartPos`))))
        (`self.SetActorEnableCollision` (`self.Item`) false)
        (for _child (`self.GetAttachedActors` (`self.Item`) true false)
          (`self.SetActorEnableCollision` _child false))
        (`GameplayStatics.PlaySound2D` (`self.PickSound`))
        (set CTL_LiftedItem (`self.Item`) _ctl)
        (CTL_ItemLifted _ctl (`self.TakeLine`) (`self.LiftView`) (`self.ItemId`))))))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (bind _over (`self.PointerOver`))
    (if _over
      (`self.Take`))))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (bind _cm (`GameplayStatics.GetPlayerCameraManager` 0))
  (bind _cam (`PlayerCameraManager.GetCameraLocation` _cm))
  (bind _crot (`PlayerCameraManager.GetCameraRotation` _cm))
  (bind _fwd (`KismetMathLibrary.GetForwardVector` _crot))
  (bind _up (`KismetMathLibrary.GetUpVector` _crot))
  (bind _rise (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (`self.T`) (`self.RiseTime`))) 2.2))
  (bind _fly (`KismetMathLibrary.FClamp` (/ (- (`self.T`) (+ (`self.RiseTime`) (`self.HoldTime`))) (`self.FlyTime`))))
  (bind (_sizex _sizey) (`PlayerController.GetViewportSize` _pc))
  (bind _parent (`self.GetAttachParentActor` (`self.Item`)))
  (bind _dist (* (`KismetMathLibrary.Vector_Distance` _cam (`self.StartPos`)) (`self.ShowDist`)))
  (bind _fly2 (* _fly _fly))
  (bind _scale (- 1.0 (* 0.86 _fly2)))
  (bind _lamp (+ (+ (+ _cam (* _fwd (* _dist 0.45))) (* _up 9.0)) (* (`KismetMathLibrary.GetRightVector` _crot) -11.0)))
  (bind _over (`self.PointerOver`))
  (if _over
    (set `PlayerController.CurrentMouseCursor` "Hand" _pc)
    (set `self.Hovered` true)
    (elif (`self.Hovered`)
      (set `self.Hovered` false)
      (set `PlayerController.CurrentMouseCursor` "Default" _pc)))
  (if (`self.Taking`)
    (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
    (bind _y (CTL_SlotOffset _ctl (`self.ItemId`)))
    (set `self.T` (+ (`self.T`) DeltaSeconds))
    (bind (_worldposition _worlddirection) (`GameplayStatics.DeprojectScreenToWorld` _pc (`KismetMathLibrary.MakeVector2D` (- (`KismetMathLibrary.Conv_IntToDouble` _sizex) (* (`KismetMathLibrary.Conv_IntToDouble` _sizey) 0.05)) (+ (* (`KismetMathLibrary.Conv_IntToDouble` _sizey) 0.5) (* _y (`WidgetLayoutLibrary.GetViewportScale`))))))
    (`self.K2_SetActorLocationAndRotation` (`self.Item`) (`KismetMathLibrary.VLerp` (+ (`KismetMathLibrary.VLerp` (`self.StartPos`) (+ (+ _cam (* _fwd _dist)) (* _up (`self.ShowUp`))) _rise) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* (`KismetMathLibrary.Sin` (* _rise 3.14159)) 2.5))) (+ _worldposition (* _worlddirection _dist)) _fly2) (`KismetMathLibrary.RLerp` (`self.StartRot`) (`KismetMathLibrary.ComposeRotators` (`KismetMathLibrary.ComposeRotators` (`KismetMathLibrary.RLerp` (`KismetMathLibrary.MakeRotFromZY` (* _fwd -1.0) (* _up -1.0)) (`KismetMathLibrary.MakeRotFromXZ` (* _fwd -1.0) _up) (select `bool` (`self.FaceX`) :`true` 1.0) true) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`KismetMathLibrary.GetRightVector` _crot) (`self.TiltUp`))) (`KismetMathLibrary.RotatorFromAxisAndAngle` _up (+ (`self.SwayBias`) (* (`KismetMathLibrary.Sin` (* (`self.T`) 3.0)) (`self.SwayAmp`))))) _rise true) false true)
    (`self.SetActorScale3D` (`self.Item`) (`KismetMathLibrary.MakeVector` _scale _scale _scale))
    (if (`KismetSystemLibrary.IsValid` (`self.FocusTarget`))
      (if (`KismetSystemLibrary.IsValid` _parent)
        (`self.K2_SetActorLocation` (`self.FocusTarget`) (`KismetMathLibrary.VLerp` (`self.K2_GetActorLocation` (`self.Item`)) (+ (+ (`self.K2_GetActorLocation` _parent) (`self.RelPos`)) (`self.FocusRel`)) _fly2) false true)
        (else
          (`self.K2_SetActorLocation` (`self.FocusTarget`) (`KismetMathLibrary.VLerp` (`self.K2_GetActorLocation` (`self.Item`)) (+ (`self.StartPos`) (`self.FocusRel`)) _fly2) false true))))
    (if (`KismetSystemLibrary.IsValid` (`self.ShowLight`))
      (`self.K2_SetActorLocationAndRotation` (`self.ShowLight`) _lamp (`KismetMathLibrary.MakeRotFromX` (- (`self.K2_GetActorLocation` (`self.Item`)) _lamp)) false true)
      (`LightComponent.SetIntensity` (`Light.LightComponent` (`self.ShowLight`)) (* (* (`self.ShowLightMax`) _rise) (- 1.0 _fly2))))
    (if (>= _fly 1.0)
      (set `self.Taking` false)
      (set `self.Taken` true)
      (`self.SetActorHiddenInGame` (`self.Item`) true)
      (if (`KismetSystemLibrary.IsValid` (`self.ShowLight`))
        (`LightComponent.SetIntensity` (`Light.LightComponent` (`self.ShowLight`)) 0.0))
      (for _child (`self.GetAttachedActors` (`self.Item`) true false)
        (`self.SetActorHiddenInGame` _child true))
      (`self.SetActorScale3D` (`self.Item`) (1.0 1.0 1.0))
      (if (`KismetSystemLibrary.IsValid` _parent)
        (`self.K2_SetActorLocationAndRotation` (`self.Item`) (+ (`self.K2_GetActorLocation` _parent) (`self.RelPos`)) (`self.StartRot`) false true)
        (else
          (`self.K2_SetActorLocationAndRotation` (`self.Item`) (`self.StartPos`) (`self.StartRot`) false true)))
      (CTL_ItemTaken _ctl (`self.ItemId`)))))
''', MECH_X=MECH % 'X', CTL_Lifting=CTL % 'Lifting', CTL_ShowCaption=CTL % 'ShowCaption', CTL_LiftedItem=CTL % 'LiftedItem', CTL_ItemLifted=CTL % 'ItemLifted',
                   CTL_SlotOffset=CTL % 'SlotOffset', CTL_ItemTaken=CTL % 'ItemTaken')
# FocusTarget: what the view's camera keeps sharp (a target point its focus tracks). While an item is shown to the
# camera the target rides on the item, and it goes home as the item flies to its slot.
PICKUP_VARS = {'object': {'FocusTarget': '/Script/Engine.Actor'}, 'vector': ('FocusRel',)}


# ---- The controller: four inventory slots (glass, small wheel, great wheel, crank) that share the right edge, a
# wheel in the hand (InHand) while the player stands behind the casket, and the hint line up to the whole train.
# This replaces events written by build_vesper_glass.py, build_sign_dials.py and build_maze.py: run it after them.
def _controller_dsl():
    scale = lambda a, h: '(* (+ (+ 0.3 (* 0.7 %s)) (* 0.22 (`KismetMathLibrary.Sin` (* %s 3.14159)))) (+ 1.0 (* 0.1 %s)))' % (a, a, h)
    var = lambda n: '(`self.%s`)' % n
    hot = {'Glass': '(or (> (`self.GlassHot`) 0.5) (`self.GlassOn`))', 'Wheel': '(or (> (`self.WheelHot`) 0.5) (== (`self.InHand`) "Wheel"))',
           'Great': '(or (> (`self.GreatHot`) 0.5) (== (`self.InHand`) "Great"))', 'Crank': '(> (`self.CrankHot`) 0.5)'}
    tick, begin, lifted, over_binds, over_tests = [], [], [], [], ''
    for i, (I, label) in enumerate(ITEMS):
        s = scale(var(I + 'A'), var(I + 'HotA'))
        tick.append(_swap(r'''
  (if (`KismetSystemLibrary.IsValid` (`self.IWidget`))
    (bind _yN (`self.SlotOffset` "IID"))
    (set `self.IA` (`KismetMathLibrary.FInterpTo` (`self.IA`) (select `bool` (`self.HasI`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.IY` (`KismetMathLibrary.FInterpTo` (`self.IY`) _yN DeltaSeconds 7.0))
    (set `self.IHotA` (`KismetMathLibrary.FInterpTo` (`self.IHotA`) (select `bool` HOT :`true` 1.0) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.IWidget`) (`self.IA`))
    (`Widget.SetRenderTranslation` (`self.IWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (`self.IY`)))
    (`Widget.SetRenderScale` (SLOT_ItemSlot (`self.IWidget`)) (`KismetMathLibrary.MakeVector2D` SCALE SCALE)))''',
                          IWidget=I + 'Widget', IID=I, IA=I + 'A', IY=I + 'Y', IHotA=I + 'HotA', HasI='Has' + I, _yN='_y%d' % i, HOT=hot[I], SCALE=s,
                          SLOT_ItemSlot=SLOT % 'ItemSlot'))
        begin.append(_swap(r'''
  (bind _wN (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.IWidget` _wN)
  (`UserWidget.AddToViewport` _wN 1)
  (`Widget.SetRenderOpacity` _wN 0.0)
  (`Widget.SetVisibility` _wN "Collapsed")
  (`Image.SetBrushFromTexture` (SLOT_ItemIcon _wN) (`self.IIcon`) false)
  (`TextBlock.SetText` (SLOT_ItemName _wN) "LABEL")''', IWidget=I + 'Widget', IIcon=I + 'Icon', _wN='_w%d' % i, LABEL=label,
                           SLOT_ItemIcon=SLOT % 'ItemIcon', SLOT_ItemName=SLOT % 'ItemName'))
        lifted.append('  (if (== Id "%s")\n    (set `self.%sRes` true))' % (I, I))
        over_binds.append(_swap(r'''
  (bind _gN (`Widget.GetCachedGeometry` (SLOT_ItemSlot (`self.IWidget`))))
  (bind (_axN _ayN) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _gN (`KismetMathLibrary.MakeVector2D` 0.0))))
  (bind (_bxN _byN) (`KismetMathLibrary.BreakVector2D` (`SlateBlueprintLibrary.LocalToViewport` _gN (`SlateBlueprintLibrary.GetLocalSize` _gN))))''',
                                IWidget=I + 'Widget', _gN='_g%d' % i, _axN='_ax%d' % i, _ayN='_ay%d' % i, _bxN='_bx%d' % i, _byN='_by%d' % i,
                                SLOT_ItemSlot=SLOT % 'ItemSlot'))
    # OverItem's chain of tests, innermost last
    chain = '(else\n(return false))'
    for i, (I, label) in reversed(list(enumerate(ITEMS))):
        test = '(and (== (`local.Id`) "%s") (`KismetSystemLibrary.IsValid` (`self.%sWidget`)))' % (I, I)
        ret = '(return (and _ok (>= _mx _ax%d) (<= _mx _bx%d) (>= _my _ay%d) (<= _my _by%d)))' % (i, i, i, i)
        chain = '(%s %s\n%s\n%s)' % ('if' if i == 0 else 'elif', test, ret, chain)
    over_tests = chain
    res = lambda I: '(select `bool` (`self.%sRes`) :`true` 1.0)' % I
    return _swap(r'''
(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (`self.PinsDown`)
      (if (`self.SignsDrawerSeen`)
        (if (and (== (`self.ViewTag`) "Cam.SignsDrawer") (not (and (or (`self.HasGreat`) (`self.PlacedGreat`)) (`self.HasCrank`))))
          (`self.ShowCaption` "Take what the drawer holds: click the crank, and the great wheel." 7.0)
          (elif (`self.MazeDone`)
            (if (== (`self.ViewTag`) "Cam.Back")
              (if (`self.TrainWhole`)
                (`self.ShowCaption` "The train is whole, and too stiff for a finger. The first wheel ends in a square boss: the crank is made for it." 9.0)
                (elif (!= (`self.InHand`) "None")
                  (`self.ShowCaption` "Offer the wheel to a bare spindle: click the spindle. Each wheel fits one place only." 8.0)
                  (elif (or (`self.HasWheel`) (`self.HasGreat`))
                    (`self.ShowCaption` "Two spindles stand bare. Click a wheel in your inventory to take it in hand, then click the spindle it belongs on." 9.0)
                    (else
                      (`self.ShowCaption` "A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials: press 9." 9.0)))))
              (else
                (`self.ShowCaption` "Two doors have sprung open on the back of the casket: press 0." 7.0)))
            (elif (== (`self.ViewTag`) "Cam.Maze")
              (`self.ShowCaption` "Drag across the glass to tip the tray. Every ring has a gap: walk the ball inward, ring by ring, to the hole at the centre." 9.0)
              (else
                (`self.ShowCaption` "The lid holds a steel ball in a ring maze. Lean over it: click the glass, or press M." 8.0)))))
        (else
          (`self.ShowCaption` "The drawer under the three dials is free. Draw it out: a crank and a great wheel lie inside." 8.0)))
      (elif (`self.DoorOpen`)
        (if (and (`self.HasGlass`) (or (`self.HasWheel`) (`self.PlacedSmall`)))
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

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _medscale MEDSCALE)
  (if (`KismetSystemLibrary.IsValid` (`self.CaptionWidget`))
    (set `self.CaptionAlpha` (`KismetMathLibrary.FInterpTo` (`self.CaptionAlpha`) (select `bool` (< (`GameplayStatics.GetTimeSeconds`) (`self.CaptionUntil`)) :`true` 1.0) DeltaSeconds 2.5))
    (`Widget.SetRenderOpacity` (`self.CaptionWidget`) (`self.CaptionAlpha`))
    (set `self.CapLift` (`KismetMathLibrary.FInterpTo` (`self.CapLift`) (select `bool` (`self.Inspecting`) :`true` 96.0) DeltaSeconds 6.0))
    (`Widget.SetRenderTranslation` (`self.CaptionWidget`) (`KismetMathLibrary.MakeVector2D` 0.0 (* (`self.CapLift`) -1.0))))
  (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
    (set `self.SlotAlpha` (`KismetMathLibrary.FInterpTo` (`self.SlotAlpha`) (select `bool` (`self.HasMedallion`) :`true` 1.0) DeltaSeconds 5.0))
    (set `self.SlotHotA` (`KismetMathLibrary.FInterpTo` (`self.SlotHotA`) (`self.SlotHot`) DeltaSeconds 12.0))
    (`Widget.SetRenderOpacity` (`self.InventoryWidget`) (`self.SlotAlpha`))
    (`Widget.SetRenderScale` (SLOT_ItemSlot (`self.InventoryWidget`)) (`KismetMathLibrary.MakeVector2D` _medscale _medscale)))
  (bind _o0 (`self.OverItem` "Glass"))
  (bind _o1 (`self.OverItem` "Wheel"))
  (bind _o2 (`self.OverItem` "Great"))
  (bind _o3 (`self.OverItem` "Crank"))
  (set `self.GlassHot` (select `bool` (and (`self.HasGlass`) _o0) :`true` 1.0))
  (set `self.WheelHot` (select `bool` (and (`self.HasWheel`) _o1) :`true` 1.0))
  (set `self.GreatHot` (select `bool` (and (`self.HasGreat`) _o2) :`true` 1.0))
  (set `self.CrankHot` (select `bool` (and (`self.HasCrank`) _o3) :`true` 1.0))
  (if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5) (> (`self.GreatHot`) 0.5) (> (`self.CrankHot`) 0.5))
    (if (not (`self.ItemHover`))
      (set `self.ItemHover` true)
      (set `self.CurrentMouseCursor` "Hand"))
    (elif (`self.ItemHover`)
      (set `self.ItemHover` false)
      (set `self.CurrentMouseCursor` "Default")))TICK_ITEMS)

(event `ItemLifted`
  (params (Line :type Text) (View :type Name) (Id :type Name))
  (set `self.Lifting` true)
LIFTED_ITEMS
  (`self.ShowCaption` Line 6.5)
  (`self.GoToView` View 0.8))

(event `ItemTaken`
  (params (Id :type Name))
  (set `self.Lifting` false)
  (if (== Id "Glass")
    (set `self.HasGlass` true)
    (if (`KismetSystemLibrary.IsValid` (`self.GlassWidget`))
      (`Widget.SetVisibility` (`self.GlassWidget`) "SelfHitTestInvisible"))
    (elif (== Id "Wheel")
      (set `self.HasWheel` true)
      (if (`KismetSystemLibrary.IsValid` (`self.WheelWidget`))
        (`Widget.SetVisibility` (`self.WheelWidget`) "SelfHitTestInvisible"))
      (elif (== Id "Great")
        (set `self.HasGreat` true)
        (if (`KismetSystemLibrary.IsValid` (`self.GreatWidget`))
          (`Widget.SetVisibility` (`self.GreatWidget`) "SelfHitTestInvisible"))
        (elif (== Id "Crank")
          (set `self.HasCrank` true)
          (if (`KismetSystemLibrary.IsValid` (`self.CrankWidget`))
            (`Widget.SetVisibility` (`self.CrankWidget`) "SelfHitTestInvisible"))
          (else
            (set `self.HasMedallion` true)
            (if (`KismetSystemLibrary.IsValid` (`self.InventoryWidget`))
              (`Widget.SetVisibility` (`self.InventoryWidget`) "SelfHitTestInvisible"))))))))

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
              (if (`self.TrainWhole`)
                (`self.ShowCaption` "The square socket is worn bright with use. The first wheel of the train ends in a square to match." 8.0)
                (else
                  (`self.ShowCaption` "The square socket is worn bright with use. Someone wound this often." 7.0))))))))))

(event `self.ReceiveBeginPlay`
  (set `self.bShowMouseCursor` true)
  (bind _cap (`|CreateWidget` "/Game/Vesper/UI/WBP_Caption.WBP_Caption_C" self))
  (set `self.CaptionWidget` _cap)
  (`UserWidget.AddToViewport` _cap 0)
  (`Widget.SetRenderOpacity` _cap 0.0)
  (bind _med (`|CreateWidget` "/Game/Vesper/UI/WBP_Inventory.WBP_Inventory_C" self))
  (set `self.InventoryWidget` _med)
  (`UserWidget.AddToViewport` _med 1)
  (`Widget.SetRenderOpacity` _med 0.0)
  (`Widget.SetVisibility` _med "Collapsed")BEGIN_ITEMS
  (`self.GoToView` "Cam.Hero")
  (`KismetSystemLibrary.Delay` 1.5)
  (`self.GoToView` "Cam.Dial" 2.5)
  (`KismetSystemLibrary.Delay` 2.2)
  (`self.ShowCaption` "Bring the sixth hour beneath the mark, and set the jewel upon it." 10.0))

(event `GoToView`
  (params (Tag :type Name) (Blend :type "Float (single-precision)"))
  (if (not (`self.Inspecting`))
    (set `self.ViewTag` Tag)
    (if (!= Tag "Cam.Back")
      (set `self.InHand` "None"))
    (bind _outactors (`GameplayStatics.GetAllActorsWithTag` Tag))
    (for _array_element _outactors
      (`self.SetViewTargetWithBlend` _array_element Blend "VTBlend_EaseInOut" 2.0))))

(event `ToggleGlass`
  (if (and (`self.HasGlass`) (not (`self.Inspecting`)) (not (`self.Lifting`)))
    (set `self.GlassOn` (not (`self.GlassOn`)))
    (if (`self.GlassOn`)
      (set `self.InHand` "None"))
    (`GameplayStatics.PlaySound2D` (`self.GlassSound`))
    (if (and (`self.GlassOn`) (not (`self.GlassUsed`)))
      (set `self.GlassUsed` true)
      (`self.ShowCaption` "The glass follows your hand. Look at old things through it." 6.0))))

(event `TakeInHand`
  (params (Id :type Name))
  (if (not (or (and (== Id "Wheel") (`self.HasWheel`)) (and (== Id "Great") (`self.HasGreat`))))
    _
    (elif (and (== (`self.ViewTag`) "Cam.Back") (`self.BackOpen`) (not (`self.Lifting`)))
      (if (== (`self.InHand`) Id)
        (set `self.InHand` "None")
        (else
          (set `self.InHand` Id)
          (set `self.GlassOn` false)
          (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.45 1.3)
          (if (not (`self.HandSaid`))
            (set `self.HandSaid` true)
            (`self.ShowCaption` "The wheel is in your hand. Offer it to a spindle." 6.0))))
      (elif (== Id "Wheel")
        (`self.ShowCaption` "Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other." 7.0)
        (else
          (`self.ShowCaption` "Twenty-four teeth in red bronze. Heavy for its size." 7.0))))))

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
    (`self.ShowCaption` "The train is whole. It wants only a hand to drive it." 8.0)
    (elif (== Id "Wheel")
      (`self.ShowCaption` "The small wheel drops home, and its teeth find their neighbours." 6.0)
      (else
        (`self.ShowCaption` "The great wheel drops home, and its teeth find their neighbours." 6.0)))))

(event `TrainStiff`
  (if (> (- (`GameplayStatics.GetTimeSeconds`) (`self.StiffAt`)) 9.0)
    (set `self.StiffAt` (`GameplayStatics.GetTimeSeconds`))
    (`self.ShowCaption` "The whole train stirs, and stops. There is weight on it now: more than a finger can shift." 8.0)))

(fn `OverItem`
  (params (Id :type Name))
  (returns (Over :type Boolean))
  (bind (_mx _my _ok) (`self.GetMousePosition`))OVER_BINDS
  OVER_TESTS)

(fn `SlotOffset`
  (params (Id :type Name))
  (returns (Y :type "Float (double-precision)"))
  (locals (N :type "Float (double-precision)") (I :type "Float (double-precision)"))
  (set `local.N` (+ (+ (+ RES_Glass RES_Wheel) RES_Great) RES_Crank))
  (if (== (`local.Id`) "Glass")
    (set `local.I` 0.0)
    (elif (== (`local.Id`) "Wheel")
      (set `local.I` RES_Glass)
      (elif (== (`local.Id`) "Great")
        (set `local.I` (+ RES_Glass RES_Wheel))
        (elif (== (`local.Id`) "Crank")
          (set `local.I` (+ (+ RES_Glass RES_Wheel) RES_Great))
          (else
            (set `local.I` (* (- (`local.N`) 1.0) 0.5)))))))
  (return (* (- (`local.I`) (* (- (`local.N`) 1.0) 0.5)) 108.0)))
''', MEDSCALE=scale(var('SlotAlpha'), var('SlotHotA')), TICK_ITEMS=''.join(tick), LIFTED_ITEMS='\n'.join(lifted), BEGIN_ITEMS=''.join(begin),
                 OVER_BINDS=''.join(over_binds), OVER_TESTS=over_tests, SLOT_ItemSlot=SLOT % 'ItemSlot',
                 RES_Glass=res('Glass'), RES_Wheel=res('Wheel'), RES_Great=res('Great'), RES_Crank=res('Crank'))


CONTROLLER_DSL = _controller_dsl()
# Written first: the new events exist, and both functions have their pins, before anything calls them.
CONTROLLER_STUB_DSL = r'''
(event `TakeInHand`
  (params (Id :type Name)))

(event `WheelSeated`
  (params (Id :type Name)))

(event `TrainStiff`)
'''
CONTROLLER_VARS = {
    'object': {'GreatWidget': UI + 'WBP_Inventory.WBP_Inventory_C', 'CrankWidget': UI + 'WBP_Inventory.WBP_Inventory_C',
               'GreatIcon': '/Script/Engine.Texture2D', 'CrankIcon': '/Script/Engine.Texture2D', 'HandSound': '/Script/Engine.SoundBase'},
    'float': ('GreatA', 'CrankA', 'GreatY', 'CrankY', 'GreatHot', 'CrankHot', 'GreatHotA', 'CrankHotA', 'StiffAt'),
    'bool': ('HasGreat', 'HasCrank', 'GreatRes', 'CrankRes', 'PlacedSmall', 'PlacedGreat', 'TrainWhole', 'HandSaid'),
    'name': ('InHand',),
}
CONTROLLER_DEFAULTS = {'GreatIcon': UI + 'T_Item_Great', 'CrankIcon': UI + 'T_Item_Crank', 'HandSound': SND + 'S_Pickup'}


# ---- BP_Train.
#   Track()         follows the controller's InHand: which wheel, if any, the player holds
#   Hold()          the held wheel floats HoldOut cm in front of the train, under the pointer; over a bare spindle
#                   it lines itself up with it
#   Offer(At)       the player clicked spindle At with a wheel in hand: FlyKind 1 it fits, 2 too small, 3 too large
#   Fly()           those three little flights; the first ends with the wheel seated
#   Kin()           the ratchet behind the first wheel, the stiff whole train, the pawl, and every wheel's angle
# The tick also draws Cam (the back view's camera) in from its own lens to FClose once the back doors are open.
# Test without a pointer: controller.TakeInHand("Wheel") (the wheel must be in the inventory), then
# Puzzle_Train.Offer("A"); to turn the first wheel as a finger would, set Mech_TrainD.Target and Grabbed = True,
# and Grabbed = False to let go (pie_harness.hold / let_go).
def _train_dsl():
    wheels = []
    # A wheel answers to the one before it as soon as both are on their spindles, whether or not anything turns
    # them: that is what brings a wheel's teeth into its neighbours' as it drops in (and nudges the ones after it).
    there = {'A': '(`self.PlacedA`)', 'B': '(`self.PlacedB`)'}
    for prev, k in zip(ORDER, ORDER[1:]):
        n_prev, n_k = TEETH[prev], TEETH[k]
        loose = k in 'AB'
        wheels.append(_swap(r'''
  (set `local.Id` (* (`local.Prev`) RATIO))
  (if (and LINKED (not (`self.DrK`)))
    (set `self.DrK` true)
    (set `self.PhK` (- (`self.ThK`) (`local.Id`)))
    (set `self.TgK` (* (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.Round` (/ (`self.PhK`) PITCH))) PITCH)))
  (if (`self.DrK`)
    (set `self.PhK` (`KismetMathLibrary.FInterpTo_Constant` (`self.PhK`) (`self.TgK`) (`self.Dt`) 1.6))
    (set `self.ThK` (+ (`local.Id`) (`self.PhK`))))
  (if (and PLACED (`KismetSystemLibrary.IsValid` (`self.WheelK`)))
    (`self.K2_SetActorRotation` (`self.WheelK`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Out`) (`KismetMathLibrary.RadiansToDegrees` (`self.ThK`))) false))
  (set `local.Prev` (`self.ThK`))''',
                            LINKED=there.get(k) or there.get(prev) or 'true',
                            RATIO=repr(-n_prev / n_k), PITCH=repr(math.tau / n_k), PLACED='(`self.Placed%s`)' % k if loose else 'true',
                            DrK='Dr' + k, PhK='Ph' + k, ThK='Th' + k, TgK='Tg' + k, WheelK='Wheel' + k))
    return _swap(r'''
(event `self.ReceiveBeginPlay`
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (`self.EnableInput` _pc)
  (bind _ctl (cast `/Game/Vesper/Blueprints/BP_VesperController` _pc))
  (set `self.Ctl` _ctl)
  (if (`KismetSystemLibrary.IsValid` (`self.WheelD`))
    (set `self.CD` (`self.K2_GetActorLocation` (`self.WheelD`))))
  (if (`KismetSystemLibrary.IsValid` (`self.WheelA`))
    (set `self.CA` (`self.K2_GetActorLocation` (`self.WheelA`)))
    (`self.SetActorHiddenInGame` (`self.WheelA`) true)
    (`self.SetActorEnableCollision` (`self.WheelA`) false))
  (if (`KismetSystemLibrary.IsValid` (`self.WheelB`))
    (set `self.CB` (`self.K2_GetActorLocation` (`self.WheelB`)))
    (`self.SetActorHiddenInGame` (`self.WheelB`) true)
    (`self.SetActorEnableCollision` (`self.WheelB`) false))
  (if (`KismetSystemLibrary.IsValid` (`self.Pawl`))
    (`self.K2_SetActorLocation` (`self.Pawl`) (+ (`self.K2_GetActorLocation` (`self.Pawl`)) (* (`self.Out`) (`self.PawlLift`))) false true))
  (if (`KismetSystemLibrary.IsValid` (`self.Cam`))
    (set `self.FWide` (`CineCameraComponent.CurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`))))))

(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (bind _pc (`GameplayStatics.GetPlayerController` 0))
  (set `self.Dt` (`KismetMathLibrary.FClamp` DeltaSeconds 0.0 0.05))
  (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
    (set `self.AtBack` (and (== (CTL_ViewTag (`self.Ctl`)) "Cam.Back") (CTL_BackOpen (`self.Ctl`)) (not (CTL_Inspecting (`self.Ctl`)))))
    (if (== (`self.FlyKind`) 0)
      (`self.Track` (CTL_InHand (`self.Ctl`))))
    (if (and (`KismetSystemLibrary.IsValid` (`self.Cam`)) (> (`self.FWide`) 1.0))
      (set `self.Zoom` (`KismetMathLibrary.FInterpTo` (`self.Zoom`) (select `bool` (CTL_BackOpen (`self.Ctl`)) :`true` 1.0) (`self.Dt`) 1.3))
      (`CineCameraComponent.SetCurrentFocalLength` (`CineCameraActor.GetCineCameraComponent` (`self.Cam`)) (`KismetMathLibrary.Lerp` (`self.FWide`) (`self.FClose`) (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Zoom`) 2.0)))))
  (if (`KismetSystemLibrary.IsValid` (`self.MechD`))
    (set MECH_Suspended (or (!= (`self.HeldId`) "None") (> (`self.FlyKind`) 0) (not (`self.AtBack`))) (`self.MechD`)))
  (`self.Hold`)
  (`self.Fly`)
  (`self.Kin`)
  (bind _at (`self.OverSpindle` (!= (`self.HeldId`) "None")))
  (if (and (`self.AtBack`) (== (`self.FlyKind`) 0) (!= _at "None"))
    (set `PlayerController.CurrentMouseCursor` "Hand" _pc)
    (set `self.Hovered` true)
    (elif (`self.Hovered`)
      (set `self.Hovered` false)
      (set `PlayerController.CurrentMouseCursor` "Default" _pc))))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (and (`self.AtBack`) (== (`self.FlyKind`) 0) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
      (bind _at (`self.OverSpindle` (!= (`self.HeldId`) "None")))
      (if (!= _at "None")
        (if (== (`self.HeldId`) "None")
          (CTL_ShowCaption (`self.Ctl`) "A bare spindle. A wheel is missing here." 5.0)
          (else
            (`self.Offer` _at)))))))

(fn `Track`
  (params (Id :type Name))
  (if (!= (`local.Id`) (`self.HeldId`))
    (if (and (`self.HeldShown`) (`KismetSystemLibrary.IsValid` (`self.HeldActor`)))
      (`self.SetActorHiddenInGame` (`self.HeldActor`) true)
      (`self.SetActorScale3D` (`self.HeldActor`) (1.0 1.0 1.0)))
    (set `self.HeldShown` false)
    (set `self.HeldLive` false)
    (set `self.HeldAmt` 0.0)
    (set `self.HeldId` (`local.Id`))
    (if (and (== (`local.Id`) "Wheel") (not (`self.PlacedA`)))
      (set `self.HeldActor` (`self.WheelA`))
      (elif (and (== (`local.Id`) "Great") (not (`self.PlacedB`)))
        (set `self.HeldActor` (`self.WheelB`))
        (else
          (set `self.HeldActor` null))))))

(fn `PointerPlane`
  (params (Depth :type "Float (double-precision)"))
  (returns (Hit :type Boolean) (P :type "Vector Structure"))
  (locals (Den :type "Float (double-precision)") (K :type "Float (double-precision)"))
  (bind (_loc _dir _ok) (`PlayerController.DeprojectMousePositionToWorld` (`GameplayStatics.GetPlayerController` 0)))
  (if _ok
    (set `local.Den` (`KismetMathLibrary.Dot_VectorVector` _dir (`self.Out`)))
    (if (< (`KismetMathLibrary.Abs` (`local.Den`)) 0.0001)
      (return false (0.0 0.0 0.0))
      (else
        (set `local.K` (/ (- (`local.Depth`) (`KismetMathLibrary.Dot_VectorVector` (- _loc (`self.CD`)) (`self.Out`))) (`local.Den`)))
        (return (> (`local.K`) 0.0) (+ _loc (* _dir (`local.K`))))))
    (else
      (return false (0.0 0.0 0.0)))))

(fn `OverSpindle`
  (params (Wide :type Boolean))
  (returns (At :type Name))
  (bind (_hit _p) (`self.PointerPlane` 0.0))
  (if _hit
    (if (and (not (`self.PlacedA`)) (< (`KismetMathLibrary.VSize` (- _p (`self.CA`))) (select `bool` (`local.Wide`) :`true` (`self.RA`) :`false` 1.0)))
      (return "A")
      (elif (and (not (`self.PlacedB`)) (< (`KismetMathLibrary.VSize` (- _p (`self.CB`))) (select `bool` (`local.Wide`) :`true` (`self.RB`) :`false` 1.0)))
        (return "B")
        (else
          (return "None"))))
    (else
      (return "None"))))

(fn `Hold`
  (locals (Tgt :type "Vector Structure"))
  (set `self.HeldAmt` (`KismetMathLibrary.FInterpTo` (`self.HeldAmt`) (select `bool` (and (!= (`self.HeldId`) "None") (`self.AtBack`)) :`true` 1.0) (`self.Dt`) 10.0))
  (if (and (== (`self.FlyKind`) 0) (`KismetSystemLibrary.IsValid` (`self.HeldActor`)))
    (if (> (`self.HeldAmt`) 0.02)
      (bind (_hit _p) (`self.PointerPlane` (`self.HoldOut`)))
      (bind _at (`self.OverSpindle` true))
      (if (`self.HeldLive`)
        (set `local.Tgt` (`self.HeldPos`))
        (else
          (set `local.Tgt` (+ (+ (* (+ (`self.CA`) (`self.CB`)) 0.5) (* (`self.Out`) (`self.HoldOut`))) (0.0 0.0 5.0)))))
      (if _hit
        (set `local.Tgt` _p))
      (if (== _at "A")
        (set `local.Tgt` (+ (`self.CA`) (* (`self.Out`) (`self.HoldOut`))))
        (elif (== _at "B")
          (set `local.Tgt` (+ (`self.CB`) (* (`self.Out`) (`self.HoldOut`))))))
      (if (`self.HeldLive`)
        (set `self.HeldPos` (`KismetMathLibrary.VInterpTo` (`self.HeldPos`) (`local.Tgt`) (`self.Dt`) 14.0))
        (else
          (set `self.HeldLive` true)
          (set `self.HeldPos` (`local.Tgt`))))
      (set `self.Spin` (+ (`self.Spin`) (* (`self.Dt`) 0.6)))
      (`self.K2_SetActorLocationAndRotation` (`self.HeldActor`) (`self.HeldPos`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Out`) (`KismetMathLibrary.RadiansToDegrees` (`self.Spin`))) false true)
      (`self.SetActorScale3D` (`self.HeldActor`) (`KismetMathLibrary.MakeVector` (`self.HeldAmt`) (`self.HeldAmt`) (`self.HeldAmt`)))
      (if (not (`self.HeldShown`))
        (set `self.HeldShown` true)
        (`self.SetActorHiddenInGame` (`self.HeldActor`) false))
      (elif (`self.HeldShown`)
        (set `self.HeldShown` false)
        (set `self.HeldLive` false)
        (`self.SetActorHiddenInGame` (`self.HeldActor`) true)
        (`self.SetActorScale3D` (`self.HeldActor`) (1.0 1.0 1.0))))))

(fn `Offer`
  (params (At :type Name))
  (if (and (== (`self.FlyKind`) 0) (`KismetSystemLibrary.IsValid` (`self.HeldActor`))
           (or (and (== (`local.At`) "A") (not (`self.PlacedA`))) (and (== (`local.At`) "B") (not (`self.PlacedB`)))))
    (set `self.FlyAt` (`local.At`))
    (set `self.FlyId` (`self.HeldId`))
    (set `self.FlyT` 0.0)
    (set `self.Stage` 0)
    (set `self.FlyTurn` 0.0)
    (set `self.FlySpin0` (`self.Spin`))
    (set `self.FlyDep0` (`KismetMathLibrary.Dot_VectorVector` (- (`self.HeldPos`) (`self.CD`)) (`self.Out`)))
    (set `self.FlyFlat` (- (`self.HeldPos`) (* (`self.Out`) (`self.FlyDep0`))))
    (if (or (and (== (`self.HeldId`) "Wheel") (== (`local.At`) "A")) (and (== (`self.HeldId`) "Great") (== (`local.At`) "B")))
      (set `self.FlyKind` 1)
      (elif (== (`self.HeldId`) "Wheel")
        (set `self.FlyKind` 2)
        (else
          (set `self.FlyKind` 3))))
    (`GameplayStatics.PlaySound2D` (`self.WhooshSound`) 0.3 1.35)))

(fn `Fly`
  (locals (C :type "Vector Structure") (U :type "Float (double-precision)") (Dep :type "Float (double-precision)") (Ang :type "Float (double-precision)") (K :type "Float (double-precision)") (S :type "Float (double-precision)") (Pos :type "Vector Structure") (Done :type Boolean))
  (if (and (> (`self.FlyKind`) 0) (`KismetSystemLibrary.IsValid` (`self.HeldActor`)))
    (set `self.FlyT` (+ (`self.FlyT`) (`self.Dt`)))
    (set `local.C` (`KismetMathLibrary.SelectVector` (`self.CA`) (`self.CB`) (== (`self.FlyAt`) "A")))
    (set `local.U` (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (`self.FlyT`) 0.4) 0.0 1.0) 2.0))
    (set `local.Dep` (`KismetMathLibrary.Lerp` (`self.FlyDep0`) 1.8 (`local.U`)))
    (set `local.Ang` (+ (`self.FlySpin0`) (* (`local.U`) 2.0)))
    (set `local.Done` false)
    (if (== (`self.FlyKind`) 1)
      (if (> (`self.FlyT`) 0.4)
        (set `local.K` (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 0.4) 0.22) 0.0 1.0))
        (set `local.Dep` (* 1.8 (- 1.0 (* (`local.K`) (`local.K`))))))
      (set `local.Done` (>= (`self.FlyT`) 0.62))
      (elif (== (`self.FlyKind`) 2)
        (if (> (`self.FlyT`) 0.4)
          (set `local.K` (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 0.4) 0.22) 0.0 1.0))
          (set `local.Dep` (* 1.8 (- 1.0 (* (`local.K`) (`local.K`))))))
        (if (> (`self.FlyT`) 0.62)
          (if (== (`self.Stage`) 0)
            (set `self.Stage` 1)
            (`GameplayStatics.PlaySound2D` (`self.TickSound`) 0.7 0.8)
            (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
              (CTL_ShowCaption (`self.Ctl`) "Too small. It turns on the spindle and touches nothing." 6.0)))
          (set `local.S` (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 0.62) 1.08) 0.0 1.0))
          (set `self.FlyTurn` (+ (`self.FlyTurn`) (* (`self.Dt`) (* 11.0 (* (- 1.0 (`local.S`)) (- 1.0 (`local.S`))))))))
        (set `local.Ang` (+ (`local.Ang`) (`self.FlyTurn`)))
        (if (> (`self.FlyT`) 1.7)
          (set `local.K` (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 1.7) 0.35) 0.0 1.0) 2.0))
          (set `local.Dep` (* (`self.HoldOut`) (`local.K`))))
        (set `local.Done` (>= (`self.FlyT`) 2.05))
        (else
          (if (> (`self.FlyT`) 0.4)
            (set `local.K` (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 0.4) 0.16) 0.0 1.0))
            (set `local.Dep` (`KismetMathLibrary.Lerp` 1.8 0.52 (* (`local.K`) (`local.K`)))))
          (if (> (`self.FlyT`) 0.56)
            (if (== (`self.Stage`) 0)
              (set `self.Stage` 1)
              (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.8 0.7)
              (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
                (CTL_ShowCaption (`self.Ctl`) "Too large. Its teeth jam against the wheels either side." 6.0)))
            (if (and (== (`self.Stage`) 1) (> (`self.FlyT`) 0.8))
              (set `self.Stage` 2)
              (`GameplayStatics.PlaySound2D` (`self.KnockSound`) 0.45 0.62))
            (set `local.S` (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 0.56) 0.69) 0.0 1.0))
            (set `local.Dep` (+ 0.52 (* (* 0.14 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Sin` (* (- (`self.FlyT`) 0.56) 13.0)))) (* (- 1.0 (`local.S`)) (- 1.0 (`local.S`))))))
            (set `local.Ang` (+ (`local.Ang`) (* (* 0.035 (`KismetMathLibrary.Sin` (* (- (`self.FlyT`) 0.56) 31.0))) (- 1.0 (`local.S`))))))
          (if (> (`self.FlyT`) 1.25)
            (set `local.K` (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`KismetMathLibrary.FClamp` (/ (- (`self.FlyT`) 1.25) 0.35) 0.0 1.0) 2.0))
            (set `local.Dep` (`KismetMathLibrary.Lerp` 0.52 (`self.HoldOut`) (`local.K`))))
          (set `local.Done` (>= (`self.FlyT`) 1.6)))))
    (set `local.Pos` (+ (`KismetMathLibrary.VLerp` (`self.FlyFlat`) (`local.C`) (`local.U`)) (* (`self.Out`) (`local.Dep`))))
    (`self.K2_SetActorLocationAndRotation` (`self.HeldActor`) (`local.Pos`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Out`) (`KismetMathLibrary.RadiansToDegrees` (`local.Ang`))) false true)
    (`self.SetActorScale3D` (`self.HeldActor`) (1.0 1.0 1.0))
    (`self.SetActorHiddenInGame` (`self.HeldActor`) false)
    (set `self.HeldPos` (`local.Pos`))
    (if (`local.Done`)
      (set `self.Spin` (`local.Ang`))
      (if (== (`self.FlyKind`) 1)
        (`GameplayStatics.PlaySound2D` (`self.LatchSound`) 0.9)
        (`self.K2_SetActorLocation` (`self.HeldActor`) (`local.C`) false true)
        (if (== (`self.FlyAt`) "A")
          (set `self.ThA` (`local.Ang`))
          (set `self.PlacedA` true)
          (else
            (set `self.ThB` (`local.Ang`))
            (set `self.PlacedB` true)))
        (set `self.HeldShown` false)
        (set `self.HeldLive` false)
        (set `self.HeldAmt` 0.0)
        (set `self.HeldId` "None")
        (set `self.HeldActor` null)
        (set `self.FlyKind` 0)
        (if (`KismetSystemLibrary.IsValid` (`self.Ctl`))
          (CTL_WheelSeated (`self.Ctl`) (`self.FlyId`)))
        (else
          (set `self.HeldShown` true)
          (set `self.HeldLive` true)
          (set `self.FlyKind` 0))))))

(fn `Kin`
  (locals (Prev :type "Float (double-precision)") (Id :type "Float (double-precision)") (Tooth :type Integer) (H :type "Float (double-precision)") (Line :type "Float (double-precision)"))
  (if (`KismetSystemLibrary.IsValid` (`self.MechD`))
    (set `self.X` (MECH_X (`self.MechD`)))
    (set `local.Tooth` (MECH_Idx (`self.MechD`)))
    (if (> (`local.Tooth`) (`self.LastTooth`))
      (set `self.PawlV` (- (`self.PawlV`) (`self.PawlKick`))))
    (set `self.LastTooth` (`local.Tooth`))
    (set `local.Line` (* (- (`KismetMathLibrary.Conv_IntToDouble` (`local.Tooth`)) RATCHET_BACK) PITCH_D))
    (if (and (>= (`self.X`) (`local.Line`)) (> (`local.Line`) (MECH_MinX (`self.MechD`))))
      (set MECH_MinX (`local.Line`) (`self.MechD`)))
    (if (and (`self.PlacedA`) (`self.PlacedB`) (not (`self.Cranked`)))
      (if (not (`self.Whole`))
        (set `self.Whole` true)
        (set `self.WholeAt` (* (`KismetMathLibrary.Conv_IntToDouble` (`local.Tooth`)) PITCH_D)))
      (set MECH_MaxX (+ (`self.WholeAt`) (`self.Give`)) (`self.MechD`))
      (if (and (> (`self.X`) (+ (`self.WholeAt`) (* (`self.Give`) 0.8))) (`KismetSystemLibrary.IsValid` (`self.Ctl`)))
        (CTL_TrainStiff (`self.Ctl`)))
      (else
        (set MECH_MaxX 1000000000.0 (`self.MechD`)))))
  (set `local.H` (`KismetMathLibrary.FMin` (`self.Dt`) 0.02))
  (set `self.PawlV` (+ (`self.PawlV`) (* (- (* (`self.PawlA`) -900.0) (* (`self.PawlV`) 16.0)) (`local.H`))))
  (set `self.PawlA` (`KismetMathLibrary.FClamp` (+ (`self.PawlA`) (* (`self.PawlV`) (`local.H`))) -0.5 0.5))
  (if (`KismetSystemLibrary.IsValid` (`self.Pawl`))
    (`self.K2_SetActorRotation` (`self.Pawl`) (`KismetMathLibrary.RotatorFromAxisAndAngle` (`self.Out`) (`KismetMathLibrary.RadiansToDegrees` (`self.PawlA`))) false))
  (set `local.Prev` (`self.X`))WHEELS)
''', WHEELS=''.join(wheels), PITCH_D=repr(math.tau / TEETH['D']), RATCHET_BACK=repr(RATCHET_BACK),
                 MECH_Suspended=MECH % 'Suspended', MECH_MinX=MECH % 'MinX', MECH_MaxX=MECH % 'MaxX', MECH_Idx=MECH % 'Idx', MECH_X=MECH % 'X',
                 CTL_ViewTag=CTL % 'ViewTag', CTL_BackOpen=CTL % 'BackOpen', CTL_Inspecting=CTL % 'Inspecting', CTL_InHand=CTL % 'InHand',
                 CTL_ShowCaption=CTL % 'ShowCaption', CTL_WheelSeated=CTL % 'WheelSeated', CTL_TrainStiff=CTL % 'TrainStiff')


TEETH = {k: v['teeth'] for k, v in manifest()['back']['train'].items()}
TRAIN_DSL = _train_dsl()
TRAIN_SIGNATURES_DSL = r'''
(fn `Track`
  (params (Id :type Name)))

(fn `Offer`
  (params (At :type Name)))

(fn `PointerPlane`
  (params (Depth :type "Float (double-precision)"))
  (returns (Hit :type Boolean) (P :type "Vector Structure"))
  (return false (0.0 0.0 0.0)))

(fn `OverSpindle`
  (params (Wide :type Boolean))
  (returns (At :type Name))
  (return "None"))
'''
TRAIN_VARS = {
    'object': {
        'WheelD': '/Script/Engine.Actor', 'WheelA': '/Script/Engine.Actor', 'WheelM': '/Script/Engine.Actor', 'WheelB': '/Script/Engine.Actor',
        'WheelE': '/Script/Engine.Actor', 'Pawl': '/Script/Engine.Actor', 'HeldActor': '/Script/Engine.Actor',
        'MechD': BP + 'BP_DialMech.BP_DialMech_C', 'Ctl': BP + 'BP_VesperController.BP_VesperController_C',
        'Cam': '/Script/CinematicCamera.CineCameraActor',
        'LatchSound': '/Script/Engine.SoundBase', 'WhooshSound': '/Script/Engine.SoundBase', 'TickSound': '/Script/Engine.SoundBase',
        'KnockSound': '/Script/Engine.SoundBase'},
    'vector': ('CD', 'CA', 'CB', 'Out', 'HeldPos', 'FlyFlat'),
    'float': ('Dt', 'X', 'ThA', 'ThM', 'ThB', 'ThE', 'PhA', 'PhM', 'PhB', 'PhE', 'TgA', 'TgM', 'TgB', 'TgE', 'PawlA', 'PawlV', 'PawlKick', 'PawlLift',
              'HoldOut', 'RA', 'RB', 'HeldAmt', 'Spin', 'FlyT', 'FlyDep0', 'FlySpin0', 'FlyTurn', 'WholeAt', 'Give', 'Zoom', 'FWide', 'FClose'),
    'bool': ('PlacedA', 'PlacedB', 'DrA', 'DrM', 'DrB', 'DrE', 'AtBack', 'Hovered', 'HeldShown', 'HeldLive', 'Whole', 'Cranked'),
    'int': ('FlyKind', 'Stage', 'LastTooth'),
    'name': ('HeldId', 'FlyAt', 'FlyId'),
}
TRAIN_FUNCTIONS = ('Track', 'PointerPlane', 'OverSpindle', 'Hold', 'Offer', 'Fly', 'Kin')
KINDS = (('vector', 'Vector'), ('float', 'float'), ('bool', 'bool'), ('int', 'int'), ('name', 'name'))


async def _add_vars(ref, spec, category, notes):
    async def add(tool, **kw):
        try:
            await call_tool(BT + tool, **kw)
        except Exception as e:
            notes.append(kw.get('name', kw.get('variableName', '?')) + ': ' + str(e)[:90])
    names = list(spec.get('object', {}))
    for n, cls in spec.get('object', {}).items():
        await add('AddObjectVariable', blueprint=ref, name=n, objectClass={'refPath': cls}, options={'category': category})
    for kind, tn in KINDS:
        for n in spec.get(kind, ()):
            await add('AddVariable', blueprint=ref, name=n, typeName=tn, options={'category': category})
            names.append(n)
    for n in names:
        await add('SetVariableInstanceEditable', blueprint=ref, variableName=n, bInstanceEditable=True)


async def build_blueprints(pickup=True, controller=True, train=True, mech=True):
    """Controller before BP_Train (which calls its events). Run outside Play mode."""
    out = {}
    if mech:
        # BP_DialMech's Target (where the hand wants the part) can now be set on an instance, so a test can drag
        # any mech without a pointer: set Target, then Grabbed = True; Grabbed = False lets go.
        ref = {'refPath': BP + 'BP_DialMech.BP_DialMech'}
        try:
            await call_tool(BT + 'SetVariableInstanceEditable', blueprint=ref, variableName='Target', bInstanceEditable=True)
            out['mech_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:120]
            EAL.save_asset(BP + 'BP_DialMech', only_if_is_dirty=False)
        except Exception as e:
            out['mech_error'] = str(e)[:300]
    if pickup:
        path = BP + 'BP_Pickup'
        notes = []
        await _add_vars({'refPath': path + '.BP_Pickup'}, PICKUP_VARS, 'Pickup', notes)
        out['pickup_notes'] = notes[:4]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=PICKUP_STUB_DSL)
            out['pickup_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=PICKUP_DSL))[:200]
        except Exception as e:
            out['pickup_write_error'] = str(e)[:3000]
            return out
        out['pickup_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint={'refPath': path + '.BP_Pickup'}))[:200]
        EAL.save_asset(path, only_if_is_dirty=False)
    if controller:
        path = BP + 'BP_VesperController'
        ref = {'refPath': path + '.BP_VesperController'}
        notes = []
        await _add_vars(ref, CONTROLLER_VARS, 'Train', notes)
        out['controller_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=CONTROLLER_STUB_DSL)
            out['controller_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=CONTROLLER_DSL))[:200]
        except Exception as e:
            out['controller_write_error'] = str(e)[:6000]
            return out
        out['controller_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:300]
        # class defaults reach spawned controllers only after another compile
        cdo = unreal.get_default_object(unreal.load_asset(path).generated_class())
        for k, v in CONTROLLER_DEFAULTS.items():
            cdo.set_editor_property(k, unreal.load_asset(v))
        out['controller_compile_2'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:120]
        cdo = unreal.get_default_object(unreal.load_asset(path).generated_class())
        out['controller_defaults'] = {k: (cdo.get_editor_property(k).get_name() if cdo.get_editor_property(k) else None) for k in CONTROLLER_DEFAULTS}
        EAL.save_asset(path, only_if_is_dirty=False)
    if train:
        path = BP + 'BP_Train'
        ref = {'refPath': path + '.BP_Train'}
        if unreal.load_asset(path) is None:
            f = unreal.BlueprintFactory()
            f.set_editor_property('parent_class', unreal.Actor)
            out['create'] = AT.create_asset('BP_Train', '/Game/Vesper/Blueprints', unreal.Blueprint, f).get_path_name()
        notes = []
        await _add_vars(ref, TRAIN_VARS, 'Train', notes)
        for fn in TRAIN_FUNCTIONS:
            try:
                await call_tool(BT + 'AddFunctionGraph', blueprint=ref, graphName=fn)
            except Exception as e:
                notes.append(fn + ': ' + str(e)[:90])
        out['train_notes'] = notes[:8]
        try:
            await call_tool(DSL + 'Write', assetPath=path, dsl=TRAIN_SIGNATURES_DSL)
            out['train_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=TRAIN_DSL))[:200]
        except Exception as e:
            out['train_write_error'] = str(e)[:6000]
            return out
        out['train_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:400]
        EAL.save_asset(path, only_if_is_dirty=False)
    return out
