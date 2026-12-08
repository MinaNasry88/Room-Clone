# Builds /Game/Vesper/Materials/M_VesperGlassHeld: the lens of the Vesper Glass while it is held up.
# Run with exec() inside the editor's Python (execute_python). Sets VESPER_GLASS_BUILD.
#
# The lens magnifies what is behind it by a fixed factor (scene colour sampled at the screen position of a
# point pulled toward the lens axis), cools and dims it, and draws the "starlight" writing: a mask texture
# projected straight down onto whatever opaque surface lies inside the letter's slab, at the very surface
# point each lens pixel shows. Nothing of that writing exists outside this shader.
# The lens mesh (SM_Niche_Glass_Lens) has its pivot at the lens centre and its axis along local X.
#
# The caller sets, in the namespace this runs in: SAVE, HID_GAIN, HID_SHADE, EDGE_GLOW, GLINT_W, GLINT_C, REFLECT,
# ROUGH (build_orrery.build_lens() reads them back from the material as it stands, so tuned values survive).
# MPC_Vesper and T_Orrery_Hidden must exist (build_orrery.py makes them).
import unreal

ORR_ORIGIN = globals().get('ORR_ORIGIN', (0.0, 0.0, 33.65))      # the middle of the orrery's table top, once it is up
ORR_SIZE = globals().get('ORR_SIZE', 23.6)                       # side of the square T_Orrery_Hidden covers, cm
ORR_GAIN = globals().get('ORR_GAIN', 9.0)
ORR_SHADE = globals().get('ORR_SHADE', 0.45)
GHOST_PX = globals().get('GHOST_PX', 1.5)                        # half-width of a ghost's outline, pixels
GHOST_RIM = globals().get('GHOST_RIM', 5.0)
GHOST_FILL = globals().get('GHOST_FILL', 1.1)

EAL = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MDIR = '/Game/Vesper/Materials/'
NAME = 'M_VesperGlassHeld'

# letter frame in Unreal world (cm): Blender (x, y, z) m -> Unreal (x, -y, z) * 100
LETTER_X = (0.9563, 0.2924, 0.0)        # along the handwriting
LETTER_Y = (0.2924, -0.9563, 0.0)       # up the page
LETTER_O = (36.0, 17.0, 0.0)
HID_C = (6.85, -0.25)                   # centre of the mask square on the page
HID_SIZE = 7.2
PAPER_HALF = (10.5, 7.4)
hid_world = tuple(LETTER_O[i] + LETTER_X[i] * HID_C[0] + LETTER_Y[i] * HID_C[1] for i in range(3))

out = {}
if EAL.does_asset_exist(MDIR + NAME):
    mat = unreal.load_asset(MDIR + NAME)
    mel.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset(NAME, '/Game/Vesper/Materials', unreal.Material, unreal.MaterialFactoryNew())
props = {
    'blend_mode': unreal.BlendMode.BLEND_TRANSLUCENT,
    'translucency_lighting_mode': unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,
    'two_sided': False,
    'refraction_method': unreal.RefractionMode.RM_NONE,
    'translucency_pass': unreal.MaterialTranslucencyPass.MTP_BEFORE_DOF,
    'tangent_space_normal': False,
    'use_translucency_vertex_fog': False,
    'apply_cloud_fogging': False,
}
perr = {}
for k, v in props.items():
    try:
        mat.set_editor_property(k, v)
    except Exception as e:
        perr[k] = str(e)[:120]
out['prop_errors'] = perr


def E(cls, x, y, **kw):
    e = mel.create_material_expression(mat, cls, x, y)
    for k, v in kw.items():
        e.set_editor_property(k, v)
    return e


def C(a, ao, b, bi):
    ok = mel.connect_material_expressions(a, ao, b, bi)
    if not ok:
        out.setdefault('connect_fail', []).append([a.get_name(), ao, b.get_name(), bi])
    return ok


def Ctry(a, ao, b, names):
    for n in names:
        if mel.connect_material_expressions(a, ao, b, n):
            return n
    out.setdefault('connect_fail', []).append([a.get_name(), ao, b.get_name(), list(names)])
    return None


def P(pname, val, x, y):
    return E(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=pname, default_value=val)


def V(pname, val, x, y):
    v = tuple(val) + (0.0,) * (4 - len(val))
    return E(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=pname, default_value=unreal.LinearColor(*v))


def Mul(a, b, x, y):
    e = E(unreal.MaterialExpressionMultiply, x, y); C(a, '', e, 'A'); C(b, '', e, 'B'); return e


def Add(a, b, x, y):
    e = E(unreal.MaterialExpressionAdd, x, y); C(a, '', e, 'A'); C(b, '', e, 'B'); return e


def Div(a, b, x, y):
    e = E(unreal.MaterialExpressionDivide, x, y); C(a, '', e, 'A'); C(b, '', e, 'B'); return e


def Custom(desc, code, otype, inputs, x, y):
    cu = E(unreal.MaterialExpressionCustom, x, y)
    ins = []
    for n, _ in inputs:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    cu.set_editor_property('output_type', otype)
    cu.set_editor_property('code', code)
    cu.set_editor_property('description', desc)
    for n, src in inputs:
        C(src, '', cu, n)
    return cu


CM = unreal.CustomMaterialOutputType
VT = unreal.MaterialVectorCoordTransform
VS = unreal.MaterialVectorCoordTransformSource
PS = unreal.MaterialPositionTransformSource

one = E(unreal.MaterialExpressionConstant, -1500, 420, r=1.0)
zero = E(unreal.MaterialExpressionConstant, -1500, -120, r=0.0)

# radial coordinate in the lens plane (local Y, Z; the axis is local X)
wp = E(unreal.MaterialExpressionWorldPosition, -1900, 0)
lp = E(unreal.MaterialExpressionTransformPosition, -1700, 0, transform_source_type=PS.TRANSFORMPOSSOURCE_WORLD, transform_type=PS.TRANSFORMPOSSOURCE_LOCAL)
C(wp, '', lp, 'Input')
yz = E(unreal.MaterialExpressionComponentMask, -1500, 0, r=False, g=True, b=True, a=False)
C(lp, '', yz, 'Input')
rad = P('LensRadius', 1.86, -1500, 150)
rn = Div(yz, rad, -1300, 60)
r2 = E(unreal.MaterialExpressionDotProduct, -1100, 60); C(rn, '', r2, 'A'); C(rn, '', r2, 'B')
r2s = E(unreal.MaterialExpressionSaturate, -950, 60); C(r2, '', r2s, 'Input')
rl = E(unreal.MaterialExpressionAppendVector, -1300, -100); C(zero, '', rl, 'A'); C(yz, '', rl, 'B')
rw = E(unreal.MaterialExpressionTransform, -1100, -100, transform_source_type=VS.TRANSFORMSOURCE_LOCAL, transform_type=VT.TRANSFORM_WORLD)
C(rl, '', rw, 'Input')

# magnification, easing off a little toward the rim
mag = P('Magnify', 1.25, -950, 220)
dist = P('RimDistort', -0.05, -950, 320)
mr = Mul(mag, Add(Mul(dist, r2s, -780, 300), one, -640, 300), -500, 240)
k = E(unreal.MaterialExpressionOneMinus, -220, 240); C(Div(one, mr, -360, 240), '', k, 'Input')

sd = E(unreal.MaterialExpressionSceneDepth, -780, 560)
pd = E(unreal.MaterialExpressionPixelDepth, -780, 660)
ratio = Div(sd, pd, -560, 600)
tw = E(unreal.MaterialExpressionWorldPosition, -780, -260, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
UV_CODE = ('float3 Cam = ResolvedView.TranslatedWorldCameraOrigin;\n'
           'float3 Behind = Cam + (TW - Cam) * Ratio;\n'
           'float3 Q = Behind - Rw * K;\n'
           'float4 Clip = mul(float4(Q, 1.0), ResolvedView.TranslatedWorldToClip);\n'
           'return Clip.xy / Clip.w * float2(0.5, -0.5) + 0.5;')


def lens_uv(kexpr, x, y, desc):
    cu = Custom(desc, UV_CODE, CM.CMOT_FLOAT2, [('TW', tw), ('Ratio', ratio), ('Rw', rw), ('K', kexpr)], x, y)
    sc = E(unreal.MaterialExpressionSceneColor, x + 260, y, input_mode=unreal.MaterialSceneAttributeInputMode.COORDINATES)
    C(cu, '', sc, 'UVs')
    return cu, sc


fr = P('Fringe', 0.012, -220, 420)
fk = Mul(fr, r2s, -60, 420)
om = E(unreal.MaterialExpressionOneMinus, 80, 420); C(fk, '', om, 'Input')
op1 = Add(fk, one, 80, 520)
k_r = Mul(k, om, 220, 400)
k_b = Mul(k, op1, 220, 520)
uv_g, sc_g = lens_uv(k, 420, 0, 'LensUV_G')
uv_r, sc_r = lens_uv(k_r, 420, 220, 'LensUV_R')
uv_b, sc_b = lens_uv(k_b, 420, 440, 'LensUV_B')
mr_ = E(unreal.MaterialExpressionComponentMask, 960, 220, r=True, g=False, b=False, a=False); C(sc_r, '', mr_, 'Input')
mg_ = E(unreal.MaterialExpressionComponentMask, 960, 0, r=False, g=True, b=False, a=False); C(sc_g, '', mg_, 'Input')
mb_ = E(unreal.MaterialExpressionComponentMask, 960, 440, r=False, g=False, b=True, a=False); C(sc_b, '', mb_, 'Input')
rg = E(unreal.MaterialExpressionAppendVector, 1120, 100); C(mr_, '', rg, 'A'); C(mg_, '', rg, 'B')
rgb = E(unreal.MaterialExpressionAppendVector, 1280, 200); C(rg, '', rgb, 'A'); C(mb_, '', rgb, 'B')

# what the glass does to the view: colder, dimmer, darker toward the rim
cool = V('Cool', (0.42, 0.68, 1.30), 1120, 400)
coolmix = P('CoolMix', 0.74, 1120, 600)
dim = P('Dim', 0.82, 1120, 700)
rimdark = P('RimDark', 0.7, 1120, 800)
GRADE = ('float l = dot(Col, float3(0.3, 0.6, 0.1));\n'
         'float3 c = lerp(Col, l * Cool, Mix) * Dim;\n'
         'float r = sqrt(R2);\n'
         'return c * (1.0 - RimDark * smoothstep(0.80, 1.0, r));')
graded = Custom('Grade', GRADE, CM.CMOT_FLOAT3, [('Col', rgb), ('Cool', cool), ('Mix', coolmix), ('Dim', dim), ('R2', r2s), ('RimDark', rimdark)], 1500, 300)

# the starlight writing on the letter
sd2 = E(unreal.MaterialExpressionSceneDepth, 420, 760, input_mode=unreal.MaterialSceneAttributeInputMode.COORDINATES)
out['sd2_pin'] = Ctry(uv_g, '', sd2, ('UVs', 'Input', 'Coordinates', ''))
hido = V('HiddenOrigin', hid_world, 420, 900)
camp = E(unreal.MaterialExpressionCameraPositionWS, 420, 1100)
oc = E(unreal.MaterialExpressionSubtract, 640, 960); C(hido, '', oc, 'A'); C(camp, '', oc, 'B')
hu = V('HiddenU', LETTER_X, 420, 1200)
hv = V('HiddenV', LETTER_Y, 420, 1400)
hsz = P('HiddenSize', HID_SIZE, 420, 1600)
hcl = V('HiddenCentreOnPage', (HID_C[0], HID_C[1], 0.0), 420, 1700)
phalf = V('PaperHalf', (PAPER_HALF[0], PAPER_HALF[1], 0.0), 420, 1900)
zr = V('PaperZ', (-0.2, 1.05, 0.0), 420, 2100)
HID_A = ('float3 Cam = ResolvedView.TranslatedWorldCameraOrigin;\n'
         'float3 Behind = Cam + (TW - Cam) * Ratio;\n'
         'float3 Q = Behind - Rw * K;\n'
         'float4 Clip = mul(float4(Q, 1.0), ResolvedView.TranslatedWorldToClip);\n'
         'float3 Wp = Cam + (Q - Cam) * (SD2 / max(Clip.w, 0.001));\n'
         'float3 rel = (Wp - Cam) - OC;\n'
         'float du = dot(rel, U);\n'
         'float dv = dot(rel, V);\n'
         'float u = du / Size + 0.5;\n'
         'float v = 0.5 - dv / Size;\n'
         'float zg = step(Zr.x, rel.z) * step(rel.z, Zr.y);\n'
         'float gate = zg * step(0.0, u) * step(u, 1.0) * step(0.0, v) * step(v, 1.0);\n'
         'float lx = abs(du + Ctr.x);\n'
         'float ly = abs(dv + Ctr.y);\n'
         'float paper = zg * (1.0 - smoothstep(Half.x - 0.6, Half.x, lx)) * (1.0 - smoothstep(Half.y - 0.6, Half.y, ly));\n'
         'return float4(u, v, gate, paper);')
hid_a = Custom('HiddenUV', HID_A, CM.CMOT_FLOAT4, [('TW', tw), ('Ratio', ratio), ('Rw', rw), ('K', k), ('SD2', sd2), ('OC', oc), ('U', hu), ('V', hv), ('Size', hsz), ('Ctr', hcl), ('Half', phalf), ('Zr', zr)], 900, 1100)
huv = E(unreal.MaterialExpressionComponentMask, 1180, 1000, r=True, g=True, b=False, a=False); C(hid_a, '', huv, 'Input')
htex = E(unreal.MaterialExpressionTextureSampleParameter2D, 1340, 1000, parameter_name='HiddenTex')
htex.set_editor_property('texture', unreal.load_asset('/Game/Vesper/Textures/T_Letter_Hidden'))
htex.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
out['tex_pin'] = Ctry(huv, '', htex, ('UVs', 'Coordinates'))
hcol = V('HiddenColor', (0.56, 0.88, 1.0), 1340, 1300)
hgain = P('HiddenGain', HID_GAIN, 1340, 1500)
hhalo = P('HiddenHalo', 0.45, 1340, 1600)
hshade = P('HiddenShade', HID_SHADE, 1340, 1700)
tm = E(unreal.MaterialExpressionTime, 1340, 1800)
HID_B = ('float pulse = 0.82 + 0.18 * sin(T * 2.2 + G.x * 9.0 + G.y * 5.0);\n'
         'float ink = (Tex.r + Tex.g * Halo) * G.z;\n'
         'return float4(Col * (ink * pulse * Gain), 1.0 - Shade * G.w);')
hid_b = Custom('HiddenInk', HID_B, CM.CMOT_FLOAT4, [('G', hid_a), ('Tex', htex), ('Col', hcol), ('Gain', hgain), ('Halo', hhalo), ('Shade', hshade), ('T', tm)], 1700, 1200)
glow = E(unreal.MaterialExpressionComponentMask, 1960, 1150, r=True, g=True, b=True, a=False); C(hid_b, '', glow, 'Input')
shade = E(unreal.MaterialExpressionComponentMask, 1960, 1300, r=False, g=False, b=False, a=True); C(hid_b, '', shade, 'Input')
base = Mul(graded, shade, 2150, 300)

# ---- the orrery (puzzle 9). Two things only the glass shows there, both scaled by MPC_Vesper.OrreryGhost (the
# game raises it once the lid is up):
#   the marks on its table: T_Orrery_Hidden laid flat over the table (texture right = world +X, down = world +Y),
#   on whatever opaque surface lies in the slab OrreryZ about OrreryOrigin;
#   the ghosts: anything drawn into custom depth and nowhere else (the three ghost arms) shows as a pale shape with
#   a bright outline, dimmer where something real stands in front of it.
mpc = unreal.load_asset(MDIR + 'MPC_Vesper')
og = E(unreal.MaterialExpressionCollectionParameter, 420, 3500)
og.set_editor_property('collection', mpc)
og.set_editor_property('parameter_name', 'OrreryGhost')
oro = V('OrreryOrigin', ORR_ORIGIN, 420, 3600)
ooc = E(unreal.MaterialExpressionSubtract, 640, 3600); C(oro, '', ooc, 'A'); C(camp, '', ooc, 'B')
osz = P('OrrerySize', ORR_SIZE, 420, 3800)
ozr = V('OrreryZ', (-0.3, 0.5, 0.0), 420, 3900)
ORR_A = ('float3 Cam = ResolvedView.TranslatedWorldCameraOrigin;\n'
         'float3 Behind = Cam + (TW - Cam) * Ratio;\n'
         'float3 Q = Behind - Rw * K;\n'
         'float4 Clip = mul(float4(Q, 1.0), ResolvedView.TranslatedWorldToClip);\n'
         'float3 Wp = Cam + (Q - Cam) * (SD2 / max(Clip.w, 0.001));\n'
         'float3 rel = (Wp - Cam) - OC;\n'
         'float gate = step(Zr.x, rel.z) * step(rel.z, Zr.y) * step(length(rel.xy), Size * 0.5);\n'
         'return float3(rel.x / Size + 0.5, rel.y / Size + 0.5, gate);')
orr_a = Custom('OrreryUV', ORR_A, CM.CMOT_FLOAT3, [('TW', tw), ('Ratio', ratio), ('Rw', rw), ('K', k), ('SD2', sd2), ('OC', ooc), ('Size', osz), ('Zr', ozr)], 900, 3600)
ouv = E(unreal.MaterialExpressionComponentMask, 1180, 3600, r=True, g=True, b=False, a=False); C(orr_a, '', ouv, 'Input')
otex = E(unreal.MaterialExpressionTextureSampleParameter2D, 1340, 3600, parameter_name='OrreryTex')
otex.set_editor_property('texture', unreal.load_asset('/Game/Vesper/Textures/T_Orrery_Hidden'))
otex.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
out['orrery_tex_pin'] = Ctry(ouv, '', otex, ('UVs', 'Coordinates'))
ogain = P('OrreryGain', ORR_GAIN, 1340, 3900)
oshade = P('OrreryShade', ORR_SHADE, 1340, 4000)
ORR_B = ('float pulse = 0.85 + 0.15 * sin(T * 1.9 + G.x * 7.0 + G.y * 4.0);\n'
         'float ink = (Tex.r + Tex.g * Halo) * G.z * On;\n'
         'return float4(Col * (ink * pulse * Gain), 1.0 - Shade * G.z * On);')
orr_b = Custom('OrreryInk', ORR_B, CM.CMOT_FLOAT4, [('G', orr_a), ('Tex', otex), ('Col', hcol), ('Gain', ogain), ('Halo', hhalo), ('Shade', oshade), ('On', og), ('T', tm)], 1700, 3700)
oglow = E(unreal.MaterialExpressionComponentMask, 1960, 3650, r=True, g=True, b=True, a=False); C(orr_b, '', oglow, 'Input')
oshd = E(unreal.MaterialExpressionComponentMask, 1960, 3800, r=False, g=False, b=False, a=True); C(orr_b, '', oshd, 'Input')

vsz = E(unreal.MaterialExpressionViewSize, 420, 4300)
one2 = E(unreal.MaterialExpressionConstant2Vector, 420, 4400, r=1.0, g=1.0)
texel = Div(one2, vsz, 600, 4350)


def custom_depth(dx, dy, x, y):
    st = E(unreal.MaterialExpressionSceneTexture, x + 260, y, scene_texture_id=unreal.SceneTextureId.PPI_CUSTOM_DEPTH)
    uv = uv_g
    if dx or dy:
        off = E(unreal.MaterialExpressionConstant2Vector, x - 200, y + 80, r=float(dx), g=float(dy))
        uv = Add(uv_g, Mul(texel, off, x - 40, y + 80), x + 100, y)
    out.setdefault('cd_pins', []).append(Ctry(uv, '', st, ('UVs', 'Coordinates')))
    m = E(unreal.MaterialExpressionComponentMask, x + 480, y, r=True, g=False, b=False, a=False)
    out.setdefault('cd_out', []).append(mel.connect_material_expressions(st, 'Color', m, ''))
    return m


cds = [custom_depth(dx, dy, 900, 4300 + i * 220) for i, (dx, dy) in enumerate(((0, 0), (GHOST_PX, 0), (-GHOST_PX, 0), (0, GHOST_PX), (0, -GHOST_PX)))]
gcol = V('GhostColor', (0.60, 0.90, 1.0), 1340, 5500)
grim = P('GhostRim', GHOST_RIM, 1340, 5700)
gfill = P('GhostFill', GHOST_FILL, 1340, 5800)
gbehind = P('GhostBehind', 0.3, 1340, 5900)
GHOST = ('float m0 = step(C0, 50000.0);\n'
         'float m1 = step(C1, 50000.0), m2 = step(C2, 50000.0), m3 = step(C3, 50000.0), m4 = step(C4, 50000.0);\n'
         'float mx = max(max(m0, m1), max(max(m2, m3), m4));\n'
         'float mn = min(min(m0, m1), min(min(m2, m3), m4));\n'
         'float rim = mx - mn;\n'
         'float front = step(C0 + 0.25, SD);\n'
         'float fill = m0 * lerp(Behind, 1.0, front);\n'
         'float pulse = 0.86 + 0.14 * sin(T * 1.7);\n'
         'return Col * ((rim * Rim + fill * Fill) * pulse * On);')
ghost = Custom('Ghosts', GHOST, CM.CMOT_FLOAT3, [('C0', cds[0]), ('C1', cds[1]), ('C2', cds[2]), ('C3', cds[3]), ('C4', cds[4]), ('SD', sd2), ('Col', gcol), ('Rim', grim),
                                                 ('Fill', gfill), ('Behind', gbehind), ('On', og), ('T', tm)], 1960, 4800)

em = Add(Add(Mul(base, oshd, 2150, 500), glow, 2300, 300), Add(oglow, ghost, 2300, 3700), 2400, 300)

# a faint blue bloom in the thick glass at the very rim
eg = V('EdgeGlow', (0.20, 0.42, 0.90), 1500, 520)
egs = P('EdgeGlowStrength', EDGE_GLOW, 1500, 720)
r4 = Mul(r2s, r2s, -800, 60)
em = Add(em, Mul(Mul(eg, egs, 1700, 560), Mul(r4, r2s, 1700, 700), 1900, 600), 2450, 300)

# reflection normal: a domed surface, local X out of the lens
bulge = P('Bulge', 1.2, -1300, -320)
t2 = Mul(rn, bulge, -1100, -320)
nl = E(unreal.MaterialExpressionAppendVector, -950, -320); C(one, '', nl, 'A'); C(t2, '', nl, 'B')
nln = E(unreal.MaterialExpressionNormalize, -800, -320); C(nl, '', nln, 'VectorInput')
nw = E(unreal.MaterialExpressionTransform, -650, -320, transform_source_type=VS.TRANSFORMSOURCE_LOCAL, transform_type=VT.TRANSFORM_WORLD)
C(nln, '', nw, 'Input')
nwn = E(unreal.MaterialExpressionNormalize, -500, -320); C(nw, '', nwn, 'VectorInput')

# painted highlights from the window and the candle
cv = E(unreal.MaterialExpressionCameraVectorWS, 1120, 2300)
wdir = V('WindowDir', (0.393, -0.864, 0.314), 1120, 2400)
wdn = E(unreal.MaterialExpressionNormalize, 1340, 2400); C(wdir, '', wdn, 'VectorInput')
cpos = V('CandlePos', (-47.0, 3.0, 24.5), 1120, 2600)
csub = E(unreal.MaterialExpressionSubtract, 1340, 2600); C(cpos, '', csub, 'A'); C(wp, '', csub, 'B')
cdn = E(unreal.MaterialExpressionNormalize, 1480, 2600); C(csub, '', cdn, 'VectorInput')
wcol = V('WindowGlint', (0.78, 0.88, 1.0), 1120, 2800)
ccol = V('CandleGlint', (1.0, 0.58, 0.22), 1120, 3000)
wstr = P('WindowGlintStrength', GLINT_W, 1120, 3200)
cstr = P('CandleGlintStrength', GLINT_C, 1120, 3300)
GLINT = ('float3 H1 = normalize(WinDir + V);\n'
         'float d1 = saturate(dot(N, H1));\n'
         'float3 H2 = normalize(CanDir + V);\n'
         'float d2 = saturate(dot(N, H2));\n'
         'float g1 = pow(d1, 150.0) * 0.22 + pow(d1, 1400.0) * 1.2;\n'
         'float g2 = pow(d2, 420.0) * 0.35 + pow(d2, 3500.0) * 1.8;\n'
         'return WinCol * (g1 * WinStr) + CanCol * (g2 * CanStr);')
gl = Custom('Glints', GLINT, CM.CMOT_FLOAT3, [('N', nwn), ('V', cv), ('WinDir', wdn), ('CanDir', cdn), ('WinCol', wcol), ('CanCol', ccol), ('WinStr', wstr), ('CanStr', cstr)], 1700, 2500)
em = Add(em, gl, 2600, 300)

MP = unreal.MaterialProperty
res = {}
res['em'] = mel.connect_material_property(em, '', MP.MP_EMISSIVE_COLOR)
refl = P('Reflectance', REFLECT, 2300, -200); res['bc'] = mel.connect_material_property(refl, '', MP.MP_BASE_COLOR)
met = E(unreal.MaterialExpressionConstant, 2300, -100, r=1.0); res['me'] = mel.connect_material_property(met, '', MP.MP_METALLIC)
ro = P('Roughness', ROUGH, 2300, 500); res['ro'] = mel.connect_material_property(ro, '', MP.MP_ROUGHNESS)
op = P('Opacity', 1.0, 2300, 700); res['op'] = mel.connect_material_property(op, '', MP.MP_OPACITY)
res['n'] = mel.connect_material_property(nwn, '', MP.MP_NORMAL)
out['prop_connect'] = res
mel.recompile_material(mat)
if SAVE:
    EAL.save_asset(MDIR + NAME, only_if_is_dirty=False)
out['n_expr'] = mel.get_num_material_expressions(mat)
out['hidden_origin'] = [round(v, 3) for v in hid_world]
VESPER_GLASS_BUILD = out
