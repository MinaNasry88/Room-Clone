# Run inside Blender (vesper.blend). Writes what the Godot build reads:
#   godot/assets/vesper.glb    every mesh of the scene as its own node, Y up, materials by name only (no images)
#   godot/assets/vesper.json   the material table, the lights, the cameras, the pivots and the letter's frame
#   godot/assets/textures/     the photographic textures and the painted masks
# Materials are rebuilt in Godot from the table, so the tints and clear coats stay in one place.
import bpy, os, json, shutil
from mathutils import Vector

D = bpy.data
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else r"C:\Users\mina-\Downloads\Compressed\Room-Clone\blender\tools"
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, 'blender', 'export')
OUT = os.path.join(ROOT, 'godot', 'assets')
SKIP_COLLECTIONS = {'Archive', 'Stage'}
PRINCIPLED = {'Base Color': 'color', 'Metallic': 'metallic', 'Roughness': 'rough', 'Alpha': 'alpha',
              'Transmission Weight': 'transmission', 'IOR': 'ior', 'Coat Weight': 'coat',
              'Coat Roughness': 'coat_rough', 'Emission Color': 'emit_color', 'Emission Strength': 'emit'}


def r(v, n=5):
    return [round(x, n) for x in v] if hasattr(v, '__len__') else round(v, n)


def flat(mat):
    out = {'kind': 'flat'}
    nt = mat.node_tree
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) if nt else None
    if p:
        for s in p.inputs:
            if s.name in PRINCIPLED:
                out[PRINCIPLED[s.name]] = r(s.default_value)
    else:
        out['color'] = r(mat.diffuse_color)
    img = next((n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image), None) if nt else None
    if img:
        out['mask'] = os.path.basename(bpy.path.abspath(img.filepath))
    return out


def run():
    man = json.load(open(os.path.join(SRC, 'manifest.json'), encoding='utf-8'))
    sc = D.scenes['Scene']
    objs = [o for o in sc.objects if o.type == 'MESH' and not (SKIP_COLLECTIONS & {c.name for c in o.users_collection})]

    os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    missed = [o.name for o in objs if not o.select_get()]
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, 'vesper.glb'), export_format='GLB', use_selection=True, export_apply=True,
        export_yup=True, export_materials='EXPORT', export_image_format='NONE', export_cameras=False, export_lights=False,
        export_extras=False, export_tangents=False, export_texcoords=True, export_normals=True,
        export_animations=False, export_skins=False, export_morph=False)
    bpy.ops.object.select_all(action='DESELECT')

    used = sorted({m.name for o in objs for m in o.data.materials if m})
    mats, files = {}, set()
    for name in used:
        if name in man['materials']:
            e = dict(man['materials'][name]); e['kind'] = 'tex'
            # two late materials share a source's maps without an entry of their own
            e['maps'] = man['textures'].get(name) or next(v for k, v in man['textures'].items() if man['materials'][k]['src'] == e['src'])
            files.update(e['maps'].values())
        else:
            e = flat(D.materials[name])
            if name in man.get('flats', {}): e['unreal'] = man['flats'][name]
        mats[name] = e
    for f in sorted(files):
        if f.endswith('_Color.jpg'):
            # Godot cannot read the colour maps as they stand (Blender wrote them with a colour profile
            # its JPEG reader refuses), so they are written out again as WebP
            w = f[:-4] + '.webp'
            im = D.images.load(os.path.join(SRC, 'tex', f), check_existing=False)
            _ = im.pixels[0]                    # make Blender read the file before it is pointed elsewhere
            im.file_format = 'WEBP'; im.save(filepath=os.path.join(OUT, 'textures', w), quality=92)
            D.images.remove(im)
            for e in mats.values():
                if e.get('maps', {}).get('Color') == f:
                    e['maps'] = dict(e['maps'], Color=w)
        else:
            shutil.copy2(os.path.join(SRC, 'tex', f), os.path.join(OUT, 'textures', f))
    masks = sorted({e['mask'] for e in mats.values() if e.get('mask')} | {f for f in os.listdir(SRC) if f.startswith('T_') and f != 'T_Letter_Hidden.png'})
    for f in masks:
        if os.path.exists(os.path.join(SRC, f)):
            shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'textures', f))

    L = D.objects['Letter']
    lens = D.objects['Glass_Lens']
    restyle = {}
    try:
        import runpy
        g = runpy.run_path(os.path.join(HERE, 'letter_restyle.py'), run_name='consts')
        restyle = {'centre': list(g['HID_C']), 'size': g['HID_SIZE'], 'lines': [l[0] for l in g['LINES']] + [g['PS'][0]]}
    except Exception as e:
        restyle = {'error': str(e)}
    data = {
        'frame': 'Blender scene: metres, Z up. Godot = (x, z, -y).',
        'objects': {o.name: {'collection': o.users_collection[0].name, 'origin': r(o.matrix_world.translation),
                             'materials': [m.name if m else None for m in o.data.materials]} for o in objs},
        'materials': mats,
        'lights': man['lights'],
        'light_shapes': {o.name: {'spot_size': getattr(o.data, 'spot_size', None), 'spot_blend': getattr(o.data, 'spot_blend', None),
                                  'radius': getattr(o.data, 'shadow_soft_size', None),
                                  'area': [getattr(o.data, 'size', None), getattr(o.data, 'size_y', None)] if o.data.type == 'AREA' else None}
                         for o in sc.objects if o.type == 'LIGHT'},
        'cameras': man['cameras'],
        'pivots': {k: v['pivot'] for k, v in man['units'].items()},
        'letter': {'origin': r(L.matrix_world.translation), 'rot_z': round(L.rotation_euler.z, 5), 'page_cm': [21.0, 14.8],
                   'hidden': dict(restyle, texture='T_Letter_Hidden.png', signs=['comet', 'moon', 'saturn'])},
        'sign_dials': man['sign_dials'], 'maze': man['maze'], 'back': man['back'], 'lift': man['lift'], 'orrery': man['orrery'],
    }
    json.dump(data, open(os.path.join(OUT, 'vesper.json'), 'w', encoding='utf-8'), indent=1)
    return {'objects': len(objs), 'missed': missed, 'materials': len(mats), 'textures': len(files), 'masks': masks,
            'glb_mb': round(os.path.getsize(os.path.join(OUT, 'vesper.glb')) / 1e6, 2), 'restyle': restyle.get('error')}


if __name__ != 'consts':
    result = run()
