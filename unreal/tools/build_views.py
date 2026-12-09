# Getting about the casket with the mouse alone. exec() this inside the editor's Python (execute_python), then
# call the functions; each one can be run again safely. Run after build_orrery.py's.
#
#   tag_actors()              actor tags the controller's click reads: "Casket" on every part of the box, "Letter"
#                             on the letter and the reading glass lying on it
#   await build_hud()         WBP_HudButton: one round button in the screen's top right corner
#   await build_note()        WBP_Note: the letter opened out, as a sheet of its own words over the screen
#   await build_blueprints()  the controller's share (below), and one condition in BP_Inspector
#   strays()                  as build_orrery.strays()
#
# What the controller gains:
#
#   Click a side        A press and release with the pointer still (under 7 px of travel) on a part of the casket
#                       leans in to the view that belongs to the place clicked: front -> Cam.Dial (its drawer, once
#                       loose -> Cam.Drawer), right -> Cam.Lock, left -> Cam.Signs (its drawer, once the pins are
#                       down -> Cam.SignsDrawer), back -> Cam.Back, top -> Cam.Top, the orrery under the raised lid
#                       -> Cam.Orrery, the letter -> Cam.Letter (a trace passes through the sheet itself, so a hit
#                       on the table inside the letter's footprint counts). A click that would lead to the view already shown
#                       does nothing, so clicks on the face being worked stay with its mechanisms. ViewFor(P, Box,
#                       Letter) is the whole rule; GoSide(P, Box, Letter) acts on it and needs no pointer, so a test
#                       can call it.
#   Walk round          In the whole-casket views (Cam.Hero, Cam.Open) a drag that starts off the casket turns the
#                       camera about the casket's own axis: Orbit degrees, 240 to the viewport's width. Both wide
#                       cameras are posed from their level transforms turned by OrbitShown (PoseWide).
#   Step back           Scroll out, the arrow button, or 1: to the wide view, turned first to stand before the side
#                       just left (StepBack), so the way out of a face never passes through the box. From the dial's
#                       close-up it is one step to the front view, and from over the maze one step to the top view.
#   Scroll in           From the wide view: to the side the camera stands before (the orrery, once the lid is up).
#                       From the front view: the dial's close-up. From the top view: over the maze.
#   Two buttons         "?" in the top right corner gives the hint (the event Hint, which H also calls); an arrow in
#                       the top left steps back, and shows only where there is somewhere to step back to. Both are
#                       instances of WBP_HudButton, never hit-tested by Slate: the controller compares the pointer
#                       with where they are drawn (OverButton), as it does for the inventory. BP_Inspector leaves the
#                       medallion in hand when the click that would put it away is on the hint button.
#   The letter opened   A click on the letter leans in to it and opens it: WBP_Note fades in over the view with
#                       the letter's words at a size that can be read (ReadLetter), and the next click folds it
#                       away (CloseNote). Not while the Vesper Glass is raised: what the glass shows is on the
#                       sheet on the table, so then the click only leans in. Any change of view folds it away.
#
# With these every action has a mouse way; the keys stay as they were.
import unreal, re

TOOLS = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/tools/'
_or = {'__name__': 'build_orrery', 'call_tool': globals().get('call_tool')}
exec(compile(open(TOOLS + 'build_orrery.py').read(), 'build_orrery.py', 'exec'), _or)
EAL, AT, BP, BT, DSL, UI, UMG = (_or[n] for n in ('EAL', 'AT', 'BP', 'BT', 'DSL', 'UI', 'UMG'))
level_actors, _forms, _once, _doc = (_or[n] for n in ('level_actors', '_forms', '_once', '_doc'))
call_tool = _or['call_tool']

# Static-mesh actors that are not part of the box.
NOT_CASKET = ('SM_Table', 'SM_Letter', 'SM_Candlestick', 'SM_Candle_Flame', 'SM_SkyCard', 'SM_Books', 'SM_ReadingGlass',
              'SM_ReadingGlass_Lens', 'SM_Gears', 'SM_Globe', 'Held_Glass', 'Held_Glass_Lens')
NOT_CASKET_PREFIX = ('SM_Room_', 'Insp_', 'Ghost_')
LETTER = ('SM_Letter', 'SM_ReadingGlass', 'SM_ReadingGlass_Lens')


def strays(tol=0.05):
    return _or['strays'](tol)


def tag_actors():
    sub, acts = level_actors()
    out = {'Casket': 0, 'Letter': 0}
    for label, a in acts.items():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        want = None
        if label in LETTER:
            want = 'Letter'
        elif label not in NOT_CASKET and not label.startswith(NOT_CASKET_PREFIX):
            want = 'Casket'
        tags = [str(t) for t in a.tags]
        keep = [t for t in tags if t not in ('Casket', 'Letter')]
        new = keep + ([want] if want else [])
        if new != tags:
            a.modify()
            a.set_editor_property('tags', [unreal.Name(t) for t in new])
        if want:
            out[want] += 1
    return out


# ---------------------------------------------------------------------------------------------- the button
BUTTON = 46.0     # its size, and its margin from the screen's top and right edges, in UI units
MARGIN = 18.0


async def build_hud():
    """WBP_HudButton: a dark disc in a brass ring (the inventory slot's own brushes) with one glyph on it."""
    out = {}
    path = UI + 'WBP_HudButton'
    ref = {'refPath': path + '.WBP_HudButton'}
    if unreal.load_asset(path) is None:
        f = unreal.WidgetBlueprintFactory()
        f.set_editor_property('parent_class', unreal.UserWidget)
        out['created'] = AT.create_asset('WBP_HudButton', '/Game/Vesper/UI', unreal.WidgetBlueprint, f).get_path_name()
    have = {w['widgetName']: w for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']}

    async def add(name, cls, parent):
        if name not in have:
            kw = {'parentWidget': {'refPath': have[parent]['widget']['refPath']}} if parent else {}
            have[name] = await call_tool(UMG + 'CreateAndAddWidget', widgetBlueprint=ref, widgetClass={'refPath': '/Script/UMG.' + cls}, widgetDisplayName=name, **kw)
            out.setdefault('added', []).append(name)
        w = have[name]
        return unreal.load_object(None, w['widget']['refPath']), (unreal.load_object(None, w['slot']['refPath']) if parent else None)

    await add('Root', 'CanvasPanel', None)
    btn, slot = await add('Btn', 'Overlay', 'Root')
    ld = slot.get_editor_property('layout_data')
    ld.anchors = unreal.Anchors(minimum=unreal.Vector2D(1.0, 0.0), maximum=unreal.Vector2D(1.0, 0.0))
    ld.offsets = unreal.Margin(-MARGIN, MARGIN, BUTTON, BUTTON)
    ld.alignment = unreal.Vector2D(1.0, 0.0)
    slot.set_editor_property('layout_data', ld)
    slot.set_editor_property('auto_size', False)
    inv = UI + 'WBP_Inventory.WBP_Inventory:WidgetTree.'
    for name, src in (('Ring', 'SlotRing'), ('Disc', 'SlotBack')):
        img, slot = await add(name, 'Image', 'Btn')
        from_ = unreal.load_object(None, inv + src)
        img.set_editor_property('brush', from_.get_editor_property('brush'))
        slot.set_editor_property('padding', from_.slot.get_editor_property('padding'))
        slot.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_FILL)
        slot.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_FILL)
    glyph, slot = await add('Glyph', 'TextBlock', 'Btn')
    slot.set_editor_property('horizontal_alignment', unreal.HorizontalAlignment.H_ALIGN_CENTER)
    slot.set_editor_property('vertical_alignment', unreal.VerticalAlignment.V_ALIGN_CENTER)
    f = unreal.load_object(None, UI + 'WBP_Caption.WBP_Caption:WidgetTree.CaptionText').get_editor_property('font')
    f.typeface_font_name = 'Regular'
    f.size = 21
    f.letter_spacing = 0
    glyph.set_editor_property('font', f)
    glyph.set_editor_property('text', unreal.Text('?'))
    glyph.set_editor_property('justification', unreal.TextJustify.CENTER)
    glyph.set_editor_property('color_and_opacity', unreal.SlateColor(unreal.LinearColor(0.80, 0.62, 0.36, 1.0)))
    # The controller sets each instance's glyph, so it has to be a member.
    await call_tool(UMG + 'ToggleWidgetAsVariable', widgetBlueprint=ref, widget={'refPath': have['Glyph']['widget']['refPath']}, bIsVariable=True)
    out['compiled'] = str(await call_tool(UMG + 'CompileWidgetBlueprint', widgetBlueprint=ref))[:80]
    EAL.save_asset(path, only_if_is_dirty=False)
    out['widgets'] = [w['widgetName'] for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']]
    return out


# ------------------------------------------------------------------------------------------------ the note
# The words on the sheet in the level (blender/tools/letter_glass_layer.py set them there).
NOTE_INK = (0.03, 0.017, 0.008, 1.0)
NOTE_PAPER = (0.84, 0.69, 0.45, 1.0)     # the sheet's own colour: parchment under the lamp
NOTE_GRAIN = 0.3                         # how much of the letter's paper texture lies over it (a tint cannot go past 1)
# name: (text, size, typeface, justification, colour, top offset from the middle of the screen)
NOTE_LINES = {
    'Salute': ('Vesper,', 27, 'Italic', 'LEFT', NOTE_INK, -196.0),
    'Body': ('What you hold once kept the first star of every evening. Set the hours as she rose, and it will remember.',
             21, 'Italic', 'LEFT', NOTE_INK, -132.0),
    'Sign': ('\u2014 A.', 21, 'Italic', 'RIGHT', NOTE_INK, -18.0),
    'PS': ('P.S.  The rest I have written for the glass alone.', 17, 'Italic', 'LEFT', (0.10, 0.055, 0.03, 1.0), 96.0),
}
NOTE_SHEET = (660.0, 440.0)     # the sheet, in UI units, a little above the middle of the screen
NOTE_TEXT_W = 520.0


async def build_note():
    """WBP_Note: the screen dimmed, a parchment sheet with the grain of the scene's own paper, the letter's words,
    and how to fold it away."""
    out = {}
    path = UI + 'WBP_Note'
    ref = {'refPath': path + '.WBP_Note'}
    if unreal.load_asset(path) is None:
        f = unreal.WidgetBlueprintFactory()
        f.set_editor_property('parent_class', unreal.UserWidget)
        out['created'] = AT.create_asset('WBP_Note', '/Game/Vesper/UI', unreal.WidgetBlueprint, f).get_path_name()
    have = {w['widgetName']: w for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']}

    async def add(name, cls):
        if name not in have:
            kw = {'parentWidget': {'refPath': have['Root']['widget']['refPath']}} if name != 'Root' else {}
            have[name] = await call_tool(UMG + 'CreateAndAddWidget', widgetBlueprint=ref, widgetClass={'refPath': '/Script/UMG.' + cls}, widgetDisplayName=name, **kw)
            out.setdefault('added', []).append(name)
        w = have[name]
        return unreal.load_object(None, w['widget']['refPath']), (unreal.load_object(None, w['slot']['refPath']) if name != 'Root' else None)

    def lay(slot, anchors, offsets, align, auto):
        ld = slot.get_editor_property('layout_data')
        ld.anchors = unreal.Anchors(minimum=unreal.Vector2D(anchors[0], anchors[1]), maximum=unreal.Vector2D(anchors[2], anchors[3]))
        ld.offsets = unreal.Margin(*offsets)
        ld.alignment = unreal.Vector2D(*align)
        slot.set_editor_property('layout_data', ld)
        slot.set_editor_property('auto_size', auto)

    def text(tb, body, size, face, just, colour, spacing=0):
        f = unreal.load_object(None, UI + 'WBP_Caption.WBP_Caption:WidgetTree.CaptionText').get_editor_property('font')
        f.typeface_font_name = face
        f.size = size
        f.letter_spacing = spacing
        tb.set_editor_property('font', f)
        tb.set_editor_property('text', unreal.Text(body))
        tb.set_editor_property('justification', getattr(unreal.TextJustify, just))
        tb.set_editor_property('color_and_opacity', unreal.SlateColor(unreal.LinearColor(*colour)))

    await add('Root', 'CanvasPanel')
    dim, slot = await add('Dim', 'Image')
    lay(slot, (0, 0, 1, 1), (0, 0, 0, 0), (0, 0), False)
    dim.set_editor_property('color_and_opacity', unreal.LinearColor(0.0, 0.0, 0.0, 0.74))
    dim_slot = slot
    back, slot = await add('Backing', 'Image')
    lay(slot, (0.5, 0.5, 0.5, 0.5), (0.0, -24.0, NOTE_SHEET[0], NOTE_SHEET[1]), (0.5, 0.5), False)
    back.set_editor_property('color_and_opacity', unreal.LinearColor(*NOTE_PAPER))
    dim_slot.set_editor_property('z_order', -2)      # drawn first, then the backing, then the rest in order
    slot.set_editor_property('z_order', -1)
    sheet, slot = await add('Sheet', 'Image')
    lay(slot, (0.5, 0.5, 0.5, 0.5), (0.0, -24.0, NOTE_SHEET[0], NOTE_SHEET[1]), (0.5, 0.5), False)
    found = [a for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Vesper', True) if str(a.asset_name) == 'Paper006_1K-JPG_Color']
    paper = found[0].get_asset() if found else None      # the letter's own paper
    out['paper'] = paper.get_path_name() if paper else None
    if paper is not None:
        sheet.set_brush_from_texture(paper, False)
    sheet.set_editor_property('color_and_opacity', unreal.LinearColor(1.0, 1.0, 1.0, NOTE_GRAIN))
    for name, (body, size, face, just, colour, top) in NOTE_LINES.items():
        tb, slot = await add(name, 'TextBlock')
        lay(slot, (0.5, 0.5, 0.5, 0.5), (0.0, top, NOTE_TEXT_W, 120.0), (0.5, 0.0), False)
        text(tb, body, size, face, just, colour)
        tb.set_editor_property('auto_wrap_text', True)
    tb, slot = await add('Prompt', 'TextBlock')
    lay(slot, (0.5, 0.5, 0.5, 0.5), (0.0, NOTE_SHEET[1] * 0.5 + 6.0, 600.0, 24.0), (0.5, 0.0), True)
    text(tb, 'CLICK TO FOLD IT AWAY', 8.5, 'Regular', 'CENTER', (0.62, 0.55, 0.44, 0.8), 240)
    out['compiled'] = str(await call_tool(UMG + 'CompileWidgetBlueprint', widgetBlueprint=ref))[:80]
    EAL.save_asset(path, only_if_is_dirty=False)
    out['widgets'] = [w['widgetName'] for w in (await call_tool(UMG + 'GetWidgets', widgetBlueprint=ref))['widgets']]
    return out


# ------------------------------------------------------------------------------------------ the controller
VIEW_VARS = {
    'object': {'HeroCam': '/Script/Engine.Actor', 'OpenCam': '/Script/Engine.Actor', 'HintWidget': '/Script/UMG.UserWidget',
               'BackWidget': '/Script/UMG.UserWidget', 'NoteWidget': '/Script/UMG.UserWidget'},
    'vector': ('HeroLoc0', 'OpenLoc0'),
    'float': ('Orbit', 'OrbitShown', 'OrbitDone', 'Orbit0', 'PressX', 'PressY', 'HintHot', 'BackHot', 'HintA', 'BackA', 'NoteA'),
    'bool': ('Orbiting', 'PressLive', 'WideSaid', 'HintOn', 'BackOn', 'Reading'),
}
VIEW_ROTATORS = ('HeroRot0', 'OpenRot0')
VIEW_FUNCTIONS = ('ViewFor', 'OverButton')
HIT = '(_bblockinghit _binitialoverlap _time _distance _location _impactpoint _normal _impactnormal _physmat _hitactor)'

STUB_DSL = r'''
(event `BeginOrbit`)

(event `PickSide`)

(event `GoSide`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean)))

(event `PoseWide`)

(event `StepBack`)

(event `SetOrbit`
  (params (Deg :type "Float (double-precision)")))

(event `Hint`)

(event `ReadLetter`)

(event `CloseNote`)

(fn `ViewFor`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean))
  (returns (Tag :type Name))
  (return "None"))

(fn `OverButton`
  (params (Left :type Boolean))
  (returns (Over :type Boolean))
  (return false))
'''

NEW_DSL = r'''
(fn `ViewFor`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean))
  (returns (Tag :type Name))
  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` (`local.P`)))
  (if (`local.Letter`)
    (return "Cam.Letter")
    (elif (not (`local.Box`))
      (return "None")
      (elif (and (`self.LidUp`) (> _z 34.0))
        (return "None")
        (elif (and (`self.LidUp`) (> _z 20.0) (< (`KismetMathLibrary.Abs` _x) 19.0) (< (`KismetMathLibrary.Abs` _y) 19.0))
          (return "Cam.Orrery")
          (elif (and (not (`self.LidUp`)) (>= _z 32.8))
            (return "Cam.Top")
            (elif (>= (`KismetMathLibrary.Abs` _y) (`KismetMathLibrary.Abs` _x))
              (if (< _y 0.0)
                (return "Cam.Back")
                (elif (and (`self.Solved`) (< _z 13.0))
                  (return "Cam.Drawer")
                  (else
                    (return "Cam.Dial"))))
              (elif (> _x 0.0)
                (return "Cam.Lock")
                (elif (and (`self.PinsDown`) (< _z 13.0))
                  (return "Cam.SignsDrawer")
                  (else
                    (return "Cam.Signs")))))))))))

(fn `OverButton`
  (params (Left :type Boolean))
  (returns (Over :type Boolean))
  (bind (_mx _my _ok) (`self.GetMousePosition`))
  (bind (_sx _sy) (`self.GetViewportSize`))
  (bind _s (`WidgetLayoutLibrary.GetViewportScale`))
  (if (`local.Left`)
    (return (and _ok (>= _my (* @M@ _s)) (<= _my (* @MB@ _s)) (>= _mx (* @M@ _s)) (<= _mx (* @MB@ _s))))
    (else
      (return (and _ok (>= _my (* @M@ _s)) (<= _my (* @MB@ _s)) (>= _mx (- (`KismetMathLibrary.Conv_IntToDouble` _sx) (* @MB@ _s))) (<= _mx (- (`KismetMathLibrary.Conv_IntToDouble` _sx) (* @M@ _s))))))))

(event `GoSide`
  (params (P :type "Vector Structure") (Box :type Boolean) (Letter :type Boolean))
  (bind _tag (`self.ViewFor` P Box Letter))
  (if (== _tag "Cam.Letter")
    (if (!= (`self.ViewTag`) "Cam.Letter")
      (`self.GoToView` "Cam.Letter" 1.4))
    (`self.ReadLetter`)
    (elif (or (== _tag "None") (== _tag (`self.ViewTag`)) (and (== _tag "Cam.Dial") (== (`self.ViewTag`) "Cam.Close")) (and (== _tag "Cam.Top") (== (`self.ViewTag`) "Cam.Maze")))
      _
      (elif (== _tag "Cam.Orrery")
        (`self.OrreryView`)
        (else
          (`self.GoToView` _tag 1.4))))))

(event `ReadLetter`
  (if (and (== (`self.ViewTag`) "Cam.Letter") (not (`self.GlassOn`)) (not (`self.Inspecting`)) (not (`self.Lifting`)) (not (`self.Ended`)) (not (`self.Reading`)))
    (set `self.Reading` true)
    (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.3 0.8)))

(event `CloseNote`
  (if (`self.Reading`)
    (set `self.Reading` false)
    (`GameplayStatics.PlaySound2D` (`self.HandSound`) 0.25 0.7)))

(event `PickSide`
  (bind (_hitresult _returnvalue) (`self.GetHitResultUnderCursorByChannel` "TraceTypeQuery1" true))
  (bind @HIT@ (`GameplayStatics.BreakHitResult` _hitresult))
  (bind (_lx _ly _lz) (`KismetMathLibrary.BreakVector` _impactpoint))
  (if _returnvalue
    (if (`KismetSystemLibrary.IsValid` _hitactor)
      (`self.GoSide` _impactpoint (`self.ActorHasTag` _hitactor "Casket") (or (`self.ActorHasTag` _hitactor "Letter") (and (> _lx 24.0) (< _lx 48.0) (> _ly 7.0) (< _ly 27.0) (< _lz 3.0)))))))

(event `BeginOrbit`
  (if (or (== (`self.ViewTag`) "Cam.Hero") (== (`self.ViewTag`) "Cam.Open"))
    (bind (_hitresult _returnvalue) (`self.GetHitResultUnderCursorByChannel` "TraceTypeQuery1" true))
    (bind @HIT@ (`GameplayStatics.BreakHitResult` _hitresult))
    (set `self.Orbit0` (`self.Orbit`))
    (set `self.Orbiting` true)
    (if _returnvalue
      (if (`KismetSystemLibrary.IsValid` _hitactor)
        (if (`self.ActorHasTag` _hitactor "Casket")
          (set `self.Orbiting` false))))
    (if (`self.Orbiting`)
      (set `self.CurrentMouseCursor` "GrabHandClosed"))))

(event `PoseWide`
  (if (`KismetSystemLibrary.IsValid` (`self.HeroCam`))
    (`self.K2_SetActorLocation` (`self.HeroCam`) (`KismetMathLibrary.RotateAngleAxis` (`self.HeroLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0)) false true)
    (`self.K2_SetActorRotation` (`self.HeroCam`) (`KismetMathLibrary.ComposeRotators` (`self.HeroRot0`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.OrbitShown`))) false))
  (if (`KismetSystemLibrary.IsValid` (`self.OpenCam`))
    (`self.K2_SetActorLocation` (`self.OpenCam`) (`KismetMathLibrary.RotateAngleAxis` (`self.OpenLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0)) false true)
    (`self.K2_SetActorRotation` (`self.OpenCam`) (`KismetMathLibrary.ComposeRotators` (`self.OpenRot0`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (`self.OrbitShown`))) false)))

(event `SetOrbit`
  (params (Deg :type "Float (double-precision)"))
  (set `self.Orbit` Deg)
  (set `self.OrbitShown` Deg)
  (set `self.OrbitDone` Deg)
  (set `self.Orbiting` false)
  (`self.PoseWide`))

(event `StepBack`
  (if (== (`self.ViewTag`) "Cam.Close")
    (`self.GoToView` "Cam.Dial" 1.2)
    (elif (and (== (`self.ViewTag`) "Cam.Maze") (not (`self.LidUp`)))
      (`self.GoToView` "Cam.Top" 1.2)
      (else
        (if (or (== (`self.ViewTag`) "Cam.Signs") (== (`self.ViewTag`) "Cam.SignsDrawer"))
          (`self.SetOrbit` 90.0)
          (elif (== (`self.ViewTag`) "Cam.Back")
            (`self.SetOrbit` 180.0)
            (elif (== (`self.ViewTag`) "Cam.Lock")
              (`self.SetOrbit` -90.0)
              (elif (or (== (`self.ViewTag`) "Cam.Dial") (== (`self.ViewTag`) "Cam.Drawer"))
                (`self.SetOrbit` 0.0)))))
        (if (`self.LidUp`)
          (`self.GoToView` "Cam.Open" 1.4)
          (else
            (`self.GoToView` "Cam.Hero" 1.4)))
        (if (and (not (`self.WideSaid`)) (not (`self.Inspecting`)) (not (`self.Ended`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.CaptionUntil`)))
          (set `self.WideSaid` true)
          (`self.ShowCaption` "Drag the bare table to walk round the casket. Click any side of it to lean in." 8.0))))))

(event `Key|One`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.StepBack`)))

(event `Key|MouseScrollDown`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.StepBack`)))

(event `Key|MouseScrollUp`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (if (or (== (`self.ViewTag`) "Cam.Hero") (== (`self.ViewTag`) "Cam.Open"))
      (if (`self.LidUp`)
        (`self.OrreryView`)
        (else
          (bind (_fx _fy _fz) (`KismetMathLibrary.BreakVector` (`KismetMathLibrary.RotateAngleAxis` (`self.HeroLoc0`) (`self.OrbitShown`) (0.0 0.0 1.0))))
          (`self.GoSide` (`KismetMathLibrary.MakeVector` _fx _fy 20.0) true false)))
      (elif (== (`self.ViewTag`) "Cam.Dial")
        (`self.GoToView` "Cam.Close" 1.2)
        (elif (and (== (`self.ViewTag`) "Cam.Top") (not (`self.LidUp`)))
          (`self.GoToView` "Cam.Maze" 1.2))))))

(event `Key|H`
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (`self.Hint`)))

(event `Key|LeftMouseButton` :consume false
  (params (Key :type "Key Structure"))
  (:`Pressed`
    (bind (_px _py _pok) (`self.GetMousePosition`))
    (set `self.PressX` _px)
    (set `self.PressY` _py)
    (set `self.PressLive` (and _pok (not (`self.Inspecting`)) (<= (`self.GlassHot`) 0.5) (<= (`self.WheelHot`) 0.5) (<= (`self.GreatHot`) 0.5) (<= (`self.CrankHot`) 0.5) (<= (`self.HintHot`) 0.5) (<= (`self.BackHot`) 0.5) (not (`self.Reading`))))
    (if (`self.PressLive`)
      (`self.BeginOrbit`))
    (if (`self.Reading`)
      (`self.CloseNote`)
      (elif (> (`self.HintHot`) 0.5)
        (`self.Hint`)
        (elif (> (`self.BackHot`) 0.5)
          (`self.StepBack`)
          (elif (`self.Inspecting`)
            _
            (elif (> (`self.GlassHot`) 0.5)
              (`self.ToggleGlass`)
              (elif (> (`self.WheelHot`) 0.5)
                (`self.TakeInHand` "Wheel")
                (elif (> (`self.GreatHot`) 0.5)
                  (`self.TakeInHand` "Great")
                  (elif (> (`self.CrankHot`) 0.5)
                    (`self.TakeInHand` "Crank"))))))))))
  (:`Released`
    (bind (_rx _ry _rok) (`self.GetMousePosition`))
    (if (`self.Orbiting`)
      (set `self.Orbiting` false)
      (set `self.CurrentMouseCursor` "Default"))
    (if (and (`self.PressLive`) _rok (not (`self.Lifting`)) (not (`self.Inspecting`)) (< (+ (`KismetMathLibrary.Abs` (- _rx (`self.PressX`))) (`KismetMathLibrary.Abs` (- _ry (`self.PressY`)))) 7.0))
      (`self.PickSide`))
    (set `self.PressLive` false)))
'''.replace('@HIT@', HIT).replace('@MB@', repr(MARGIN + BUTTON)).replace('@M@', repr(MARGIN))

# Appended to the controller's tick: the drag that walks round, and the wide cameras following it.
TICK_MORE = r'''
  (if (`self.Orbiting`)
    (bind (_ox _oy _ook) (`self.GetMousePosition`))
    (bind (_vx _vy) (`self.GetViewportSize`))
    (if _ook
      (set `self.Orbit` (+ (`self.Orbit0`) (* (- _ox (`self.PressX`)) (/ 240.0 (`KismetMathLibrary.Conv_IntToDouble` _vx)))))))
  (set `self.OrbitShown` (`KismetMathLibrary.FInterpTo` (`self.OrbitShown`) (`self.Orbit`) DeltaSeconds 14.0))
  (if (> (`KismetMathLibrary.Abs` (- (`self.OrbitShown`) (`self.OrbitDone`))) 0.002)
    (set `self.OrbitDone` (`self.OrbitShown`))
    (`self.PoseWide`)))'''

# Appended after that: the two buttons. The arrow is the same widget as the hint button, carried across to the
# left corner; it shows only where StepBack has somewhere to go.
TICK_HUD = r'''
  (bind _overhint (`self.OverButton` false))
  (bind _overback (`self.OverButton` true))
  (bind (_hw _hh) (`self.GetViewportSize`))
  (set `self.HintOn` (and (not (`self.Ended`)) (not (`self.Reading`))))
  (set `self.BackOn` (and (!= (`self.ViewTag`) "Cam.Hero") (!= (`self.ViewTag`) "Cam.Open") (not (`self.Inspecting`)) (not (`self.Ended`)) (not (`self.Reading`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`))))
  (set `self.HintHot` (select `bool` (and (`self.HintOn`) _overhint) :`true` 1.0))
  (set `self.BackHot` (select `bool` (and (`self.BackOn`) _overback) :`true` 1.0))
  (if (`KismetSystemLibrary.IsValid` (`self.HintWidget`))
    (set `self.HintA` (`KismetMathLibrary.FInterpTo` (`self.HintA`) (* (select `bool` (`self.HintOn`) :`true` 1.0) (+ 0.72 (* 0.28 (`self.HintHot`)))) DeltaSeconds 8.0))
    (`Widget.SetRenderOpacity` (`self.HintWidget`) (`self.HintA`)))
  (if (`KismetSystemLibrary.IsValid` (`self.BackWidget`))
    (set `self.BackA` (`KismetMathLibrary.FInterpTo` (`self.BackA`) (* (select `bool` (`self.BackOn`) :`true` 1.0) (+ 0.72 (* 0.28 (`self.BackHot`)))) DeltaSeconds 8.0))
    (`Widget.SetRenderOpacity` (`self.BackWidget`) (`self.BackA`))
    (`Widget.SetRenderTranslation` (`self.BackWidget`) (`KismetMathLibrary.MakeVector2D` (- @SPAN@ (/ (`KismetMathLibrary.Conv_IntToDouble` _hw) (`WidgetLayoutLibrary.GetViewportScale`))) 0.0))))'''.replace('@SPAN@', repr(2 * MARGIN + BUTTON))
# (What those two lines were before the letter could be opened, for a Blueprint built then.)
ON_OLD = (('(set `self.HintOn` (not (`self.Ended`)))', '(set `self.HintOn` (and (not (`self.Ended`)) (not (`self.Reading`))))'),
          ('(not (`self.Ended`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`))))',
           '(not (`self.Ended`)) (not (`self.Reading`)) (>= (`GameplayStatics.GetTimeSeconds`) (`self.ViewLock`))))'))
# Appended after the buttons: the opened letter fading in and out.
TICK_NOTE = r'''
  (if (`KismetSystemLibrary.IsValid` (`self.NoteWidget`))
    (set `self.NoteA` (`KismetMathLibrary.FInterpTo` (`self.NoteA`) (select `bool` (`self.Reading`) :`true` 1.0) DeltaSeconds 9.0))
    (`Widget.SetRenderOpacity` (`self.NoteWidget`) (`self.NoteA`))))'''
# Put before the buttons in BeginPlay: the note, above everything but the closing card.
NOTE_BEFORE = r'\(bind \S+ \(`\|CreateWidget` "/Game/Vesper/UI/WBP_HudButton\.WBP_HudButton_C" self\)\)'
NOTE_NEW = r'''(bind _notew (`|CreateWidget` "/Game/Vesper/UI/WBP_Note.WBP_Note_C" self))
  (set `self.NoteWidget` _notew)
  (`UserWidget.AddToViewport` _notew 40)
  (`Widget.SetRenderOpacity` _notew 0.0)
  (`Widget.SetVisibility` _notew "HitTestInvisible")
  '''
# Any change of view folds the letter away.
GOTO_OLD = '(set `self.ViewTag` Tag)'
GOTO_NEW = '(set `self.Reading` false)\n    (set `self.ViewTag` Tag)'
HOVER_OLD = '(if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5) (> (`self.GreatHot`) 0.5) (> (`self.CrankHot`) 0.5))'
HOVER_NEW = '(if (or (> (`self.GlassHot`) 0.5) (> (`self.WheelHot`) 0.5) (> (`self.GreatHot`) 0.5) (> (`self.CrankHot`) 0.5) (> (`self.HintHot`) 0.5) (> (`self.BackHot`) 0.5))'

# Put before the wide cameras in BeginPlay: the two buttons.
HUD_BEFORE = r'\(bind \S+ \(`GameplayStatics\.GetAllActorsWithTag` "Cam\.Hero"\)\)'    # (read back, the bind is renamed)
HUD_NEW = r'''(bind _hintw (`|CreateWidget` "/Game/Vesper/UI/WBP_HudButton.WBP_HudButton_C" self))
  (set `self.HintWidget` _hintw)
  (`UserWidget.AddToViewport` _hintw 2)
  (`Widget.SetRenderOpacity` _hintw 0.0)
  (`Widget.SetVisibility` _hintw "HitTestInvisible")
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_HudButton.Glyph` _hintw) "?")
  (bind _backw (`|CreateWidget` "/Game/Vesper/UI/WBP_HudButton.WBP_HudButton_C" self))
  (set `self.BackWidget` _backw)
  (`UserWidget.AddToViewport` _backw 2)
  (`Widget.SetRenderOpacity` _backw 0.0)
  (`Widget.SetVisibility` _backw "HitTestInvisible")
  (`TextBlock.SetText` (`/Game/Vesper/UI/WBP_HudButton.Glyph` _backw) "@BACK@")
  '''.replace('@BACK@', '<')

# BP_Inspector puts the medallion away on a click in empty space: not when that click is on the hint button.
INSPECT_OLD = '''(:`Released`
    (set `self.Down` false)
    (if (and (`self.Open`) (`self.PressLive`)'''
INSPECT_NEW = '''(:`Released`
    (set `self.Down` false)
    (bind _ctl_hint (cast `/Game/Vesper/Blueprints/BP_VesperController` (`GameplayStatics.GetPlayerController` 0)))
    (if (and (<= (`/Game/Vesper/Blueprints/BP_VesperController.HintHot` _ctl_hint) 0.5) (`self.Open`) (`self.PressLive`)'''

# Put before the opening view in BeginPlay: where the two wide cameras stand in the level.
BEGIN_OLD = '(`self.GoToView` "Cam.Hero")'
BEGIN_NEW = r'''(bind _heroes (`GameplayStatics.GetAllActorsWithTag` "Cam.Hero"))
  (for _hero _heroes
    (set `self.HeroCam` _hero)
    (set `self.HeroLoc0` (`self.K2_GetActorLocation` _hero))
    (set `self.HeroRot0` (`self.K2_GetActorRotation` _hero)))
  (bind _opens (`GameplayStatics.GetAllActorsWithTag` "Cam.Open"))
  (for _open _opens
    (set `self.OpenCam` _open)
    (set `self.OpenLoc0` (`self.K2_GetActorLocation` _open))
    (set `self.OpenRot0` (`self.K2_GetActorRotation` _open)))
  (`self.GoToView` "Cam.Hero")'''

LIFT_OLD = '(`self.GoToView` "Cam.Open" 3.0)'
LIFT_NEW = '(`self.SetOrbit` 0.0)\n  (`self.GoToView` "Cam.Open" 3.0)'

# The hint lines that named a key only now name the click first.
HINTS = (
    ('"The star has risen out of the sun. Lean in to it: press O."',
     '"The star has risen out of the sun. Lean in to it: click the orrery, or press O."'),
    ('"The train is whole, and too stiff for a finger. It wants the crank that lies in the drawer under the three dials: press 9."',
     '"The train is whole, and too stiff for a finger. It wants the crank that lies in the drawer under the three dials, on the left side of the casket (or press 9)."'),
    ('"A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials: press 9."',
     '"A train of wheels, with a place still empty. A great wheel lies in the drawer under the three dials, on the left side of the casket (or press 9)."'),
    ('"Two doors have sprung open on the back of the casket: press 0."',
     '"Two doors have sprung open on the back of the casket. Step back, walk round and click its back (or press 0)."'),
    ('"A comet, a moon, a ringed world, in that order. The left face of the casket has three dials: press 8."',
     '"A comet, a moon, a ringed world, in that order. The left side of the casket has three dials: step back, walk round and click it (or press 8)."'),
    ('"Carry the glass over the letter. Press 7 to lean in, and look where the page is bare."',
     '"Carry the glass over the letter. Click the letter to lean in (or press 7), and look where the page is bare."'),
    ('"The letter promised more, for the glass alone. Raise the glass (click it, or press L) and read the letter again: press 7."',
     '"The letter promised more, for the glass alone. Raise the glass (click it, or press L) and read the letter again: click it, or press 7."'),
    ('"A key wants a lock. Try another face of the casket: press 6 for the right-hand side."',
     '"A key wants a lock. Try another side of the casket: step back (scroll out) and click its right-hand side, or press 6."'),
)


async def _controller_dsl():
    """The new events, with four of the controller's own (H, tick, BeginPlay, LiftDone) as they stand in the
    Blueprint and changed in place; each change is left alone if it is already there."""
    now = _forms((await call_tool(DSL + 'Read', assetPath=BP + 'BP_VesperController'))['dsl'])
    forms = {}
    # The hint: H's own lines move into the event Hint (the "?" button calls it too), reworded on the way.
    if '`self.Hint`' in now['Key|H']:
        hint = now['Hint']
    else:
        head, body = now['Key|H'].split('(:`Pressed`', 1)
        assert body.rstrip().endswith('))')
        hint = '(event `Hint`\n  ' + body.rstrip()[:-2].strip() + ')'
    for old, new in HINTS:
        hint = hint.replace(old, new)
    forms['Hint'] = hint
    tick = now['self.ReceiveTick']
    if 'OrbitShown' not in tick:
        assert tick.endswith(')')
        tick = tick[:-1] + TICK_MORE
    if 'HintHot' not in tick:
        assert tick.endswith(')')
        tick = _once(tick, HOVER_OLD, HOVER_NEW)[:-1] + TICK_HUD
    for old, new in ON_OLD:
        if old in tick and new not in tick:
            tick = _once(tick, old, new)
    if 'NoteA' not in tick:
        assert tick.endswith(')')
        tick = tick[:-1] + TICK_NOTE
    if tick != now['self.ReceiveTick']:
        forms['self.ReceiveTick'] = tick
    begin = now['self.ReceiveBeginPlay']
    if 'HeroCam' not in begin:
        begin = _once(begin, BEGIN_OLD, BEGIN_NEW)
    if 'HintWidget' not in begin:
        m = re.search(HUD_BEFORE, begin)
        assert m, 'no wide cameras in BeginPlay'
        begin = begin[:m.start()] + HUD_NEW + begin[m.start():]
    if 'NoteWidget' not in begin:
        m = re.search(NOTE_BEFORE, begin)
        assert m, 'no buttons in BeginPlay'
        begin = begin[:m.start()] + NOTE_NEW + begin[m.start():]
    if begin != now['self.ReceiveBeginPlay']:
        forms['self.ReceiveBeginPlay'] = begin
    if 'self.Reading' not in now['GoToView']:
        forms['GoToView'] = _once(now['GoToView'], GOTO_OLD, GOTO_NEW)
    lift = now['LiftDone']
    if 'SetOrbit' not in lift:
        forms['LiftDone'] = _once(lift, LIFT_OLD, LIFT_NEW)
    forms.update(_forms(NEW_DSL))
    return _doc(forms)


async def build_blueprints():
    """Run outside Play mode."""
    out = {}
    path = BP + 'BP_VesperController'
    ref = {'refPath': path + '.BP_VesperController'}
    notes = []
    await _or['_tr']['_add_vars'](ref, VIEW_VARS, 'Views', notes)
    for n in VIEW_ROTATORS:
        try:
            await call_tool(BT + 'AddVariable', blueprint=ref, name=n, typeName='Rotator', options={'category': 'Views'})
        except Exception as e:
            notes.append(n + ': ' + str(e)[:90])
    for fn in VIEW_FUNCTIONS:
        try:
            await call_tool(BT + 'AddFunctionGraph', blueprint=ref, graphName=fn)
        except Exception as e:
            notes.append(fn + ': ' + str(e)[:90])
    out['notes'] = notes[:10]
    try:
        doc = await _controller_dsl()       # read before the stubs empty the events it carries over
        await call_tool(DSL + 'Write', assetPath=path, dsl=STUB_DSL)
        out['write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=doc))[:200]
    except Exception as e:
        out['write_error'] = str(e)[:6000]
        return out
    out['compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:300]
    EAL.save_asset(path, only_if_is_dirty=False)
    # BP_Inspector reads the controller's HintHot, so it comes after.
    path = BP + 'BP_Inspector'
    ref = {'refPath': path + '.BP_Inspector'}
    click = _forms((await call_tool(DSL + 'Read', assetPath=path))['dsl'])['Key|LeftMouseButton']
    if 'HintHot' in click:
        out['inspector_write'] = 'already there'
    else:
        try:
            out['inspector_write'] = str(await call_tool(DSL + 'Write', assetPath=path, dsl=_doc({'Key|LeftMouseButton': _once(click, INSPECT_OLD, INSPECT_NEW)})))[:120]
        except Exception as e:
            out['inspector_write_error'] = str(e)[:3000]
            return out
    out['inspector_compile'] = str(await call_tool(BT + 'CompileBlueprint', blueprint=ref))[:200]
    EAL.save_asset(path, only_if_is_dirty=False)
    return out
