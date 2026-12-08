# Helpers for driving the Vesper Play session from execute_python (exec this file, then await the coroutines).
import unreal, asyncio, time, base64, math

SI = 'SlateInspectorToolset.SlateInspectorToolset.'
IN = 'InputToolset.InputToolset.'
SC = 'SceneCaptureToolset.SceneCaptureToolset.'
ED = 'EditorToolset.EditorAppToolset.'
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
GS = unreal.GameplayStatics
ML = unreal.MathLibrary
OFF = [0.0, 0.0]
SCRATCH = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/unreal/renders/'


def world():
    return ues.get_game_world()


def pc():
    return GS.get_player_controller(world(), 0)


def actors():
    return {a.get_actor_label(): a for a in GS.get_all_actors_of_class(world(), unreal.Actor)}


async def move(x, y):
    await call_tool(SI + 'MouseMove', x=int(round(x)), y=int(round(y)))


async def _calibrate_once():
    for _ in range(3):
        await move(900, 600)
        await asyncio.sleep(0.05)
    mp = pc().get_mouse_position()
    if mp is None:
        return None
    return [900 - mp[0], 600 - mp[1]]


async def calibrate():
    """Measure the viewport's screen offset. Right after Play starts the layout is still settling and a
    single reading can be ~12 px off, so read until two in a row agree. Returns None if the viewport
    cannot see the pointer (editor minimised, or another editor window on top of the viewport)."""
    await call_tool(SI + 'Windows', action='select', ref='w_1')
    last = None
    for _ in range(8):
        cur = await _calibrate_once()
        if cur is not None and last is not None and abs(cur[0] - last[0]) < 0.6 and abs(cur[1] - last[1]) < 0.6:
            OFF[0], OFF[1] = cur
            return [OFF[0], OFF[1]]
        last = cur
        await asyncio.sleep(0.35)
    return None


def proj(v):
    p = GS.project_world_to_screen(pc(), v, False)
    if p is None:
        return None
    if isinstance(p, tuple):
        p = p[0]
    return (p.x + OFF[0], p.y + OFF[1])


def vp(x, y):
    """Viewport pixel -> absolute screen pixel."""
    return (x + OFF[0], y + OFF[1])


async def drag(pointfn, seconds, before=0.15, after=0.2, step=0.012, button='LeftMouseButton'):
    """Hold a button while the pointer follows pointfn(u), u in 0..1, re-evaluated every step."""
    p = pointfn(0.0)
    for _ in range(8):
        await move(*p)
        await asyncio.sleep(step)
    total = before + seconds + after
    fut = asyncio.ensure_future(call_tool(IN + 'ApplyInput', entries=[{'key': {'keyName': button}, 'value': {'x': 1, 'y': 0, 'z': 0}}], durationSeconds=total))
    t0 = time.monotonic()
    while not fut.done():
        u = (time.monotonic() - t0 - before) / max(seconds, 1e-3)
        u = min(1.0, max(0.0, u))
        q = pointfn(u)
        if q is not None:
            p = q
        await move(*p)
        await asyncio.sleep(step)
    await fut
    for _ in range(3):
        await move(*p)
        await asyncio.sleep(step)


async def click(x, y, button='LeftMouseButton'):
    await drag(lambda u: (x, y), 0.06, before=0.08, after=0.06, button=button)


async def key(name, seconds=0.08):
    await call_tool(IN + 'ApplyInput', entries=[{'key': {'keyName': name}, 'value': {'x': 1, 'y': 0, 'z': 0}}], durationSeconds=seconds)


def hold(mech, target):
    """A hand on a BP_DialMech, with no pointer: the mech's own hand spring pulls the part towards target (in the
    mech's units), against its detents and stops, until let_go(). Works with the editor minimised."""
    mech.set_editor_property('Target', float(target))
    mech.set_editor_property('Grabbed', True)


def let_go(mech):
    mech.set_editor_property('Grabbed', False)


async def shot(name, res=1280):
    r = await call_tool(SC + 'CaptureGameViewport', world={'refPath': world().get_path_name()}, maxResolution=res)
    path = name if (':' in name) else SCRATCH + name
    with open(path, 'wb') as fh:
        fh.write(base64.b64decode(r['image']['data']))
    return path


def slot_point(dy=0.0):
    """Centre of an inventory slot in absolute screen pixels; dy is the slot's vertical offset in UI units
    (0 for a lone item, -48 / +48 for the glass / wheel when both are held)."""
    sx, sy = pc().get_viewport_size()
    s = unreal.WidgetLayoutLibrary.get_viewport_scale(world())
    return vp(sx - (18 + 39) * s, sy * 0.5 + dy * s)


def caption():
    """Text of the caption line currently set (it may already have faded)."""
    try:
        w = pc().get_editor_property('CaptionWidget')
        return str(w.get_editor_property('CaptionText').get_text())
    except Exception as e:
        return 'ERR ' + str(e)[:120]


def items_state(a):
    """Inventory / pickup state for the cupboard items."""
    c = pc()
    g = lambda o, n: o.get_editor_property(n)
    r = lambda v: round(v, 3)
    return {'HasGlass': g(c, 'HasGlass'), 'HasWheel': g(c, 'HasWheel'), 'GlassRes': g(c, 'GlassRes'), 'WheelRes': g(c, 'WheelRes'),
            'Lifting': g(c, 'Lifting'), 'GlassA': r(g(c, 'GlassA')), 'WheelA': r(g(c, 'WheelA')), 'GlassY': r(g(c, 'GlassY')), 'WheelY': r(g(c, 'WheelY')),
            'GlassHot': g(c, 'GlassHot'), 'WheelHot': g(c, 'WheelHot'), 'DoorOpen': g(c, 'DoorOpen'), 'ViewTag': str(g(c, 'ViewTag')),
            'glass': [g(a['Pickup_Glass'], 'Taking'), g(a['Pickup_Glass'], 'Taken'), g(a['Pickup_Glass'], 'Hovered')],
            'gear': [g(a['Pickup_Gear'], 'Taking'), g(a['Pickup_Gear'], 'Taken'), g(a['Pickup_Gear'], 'Hovered')]}


def leaf_point(a, deg, r=1.25):
    """Screen point on the inspected medallion's face: deg clockwise from the bail, r cm from the pin."""
    body = a['Insp_Body']
    rot = body.get_actor_rotation()
    c = body.get_actor_location()
    xw = ML.get_forward_vector(rot)
    yw = ML.get_right_vector(rot)
    k = body.get_actor_scale3d().x
    t = math.radians(deg)
    return proj(c + xw * (r * k * math.sin(t)) - yw * (r * k * math.cos(t)))


def insp_state(a):
    i = a['Inspector']
    m = a['Mech_Leaf']
    c = pc()
    g = lambda o, n: o.get_editor_property(n)
    return {'Open': g(i, 'Open'), 'A': round(g(i, 'A'), 3), 'T': round(g(i, 'T'), 2), 'Revealing': g(i, 'Revealing'), 'Revealed': g(i, 'Revealed'),
            'KeyA': round(g(i, 'KeyA'), 3), 'ArmDeg': round(g(i, 'ArmDeg'), 1), 'leafX': round(g(m, 'X'), 4), 'leafLocked': g(m, 'Locked'),
            'leafSusp': g(m, 'Suspended'), 'leafGrab': g(m, 'Grabbed'), 'Inspecting': g(c, 'Inspecting'), 'HasMed': g(c, 'HasMedallion'), 'HasKey': g(c, 'HasKey'),
            'ViewTag': str(g(c, 'ViewTag')), 'view': c.get_view_target().get_actor_label()}
