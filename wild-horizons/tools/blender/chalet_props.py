# Wild Horizons — chalet: placement of the loose (CC0 Poly Haven) furniture.
# The props are separate GLBs (assets/models/props/*.glb, built from tools/models.chalet.json); they are
# imported here only for the preview renders and as occluders for the baked ambient occlusion.
import json
import math
import os

import bpy
from mathutils import Matrix

from chalet_lib import TOOLS, CACHE, collection
from chalet_plan import FL, GS, DECK_Z, IY0, IY1, IX0, GIY0, GIY1, GIX1, PXW0


def placements():
    """(model, (x, y, z) Blender, rotZ deg, scale, room, bake-as-occluder)"""
    k = IY0          # kitchen counter runs along the south wall
    top = FL + 0.90
    ds = 0.82
    tt = FL + 0.87 * ds
    L = [
        # --- living room
        ('sofa_leather', (6.30, 4.60, FL), 180, 1.0, 'living', True),
        ('throw_pillows', (6.30, 4.50, FL + 0.38), 180, 0.9, 'living', False),
        ('coffee_table', (6.30, 5.62, FL + 0.012), 0, 0.7, 'living', True),
        ('lounge_chair', (8.70, 5.20, FL), -120, 1.0, 'living', True),
        ('sideboard', (6.30, 3.72, FL), 0, 1.0, 'living', True),
        ('bookshelf', (4.80, 5.75, FL), 90, 1.0, 'living', True),
        ('plant_tall', (9.25, 3.10, FL), 30, 1.0, 'living', False),
        ('wicker_basket', (6.05, 3.72, FL + 0.83), 10, 1.0, 'living', False),
        ('lantern', (6.72, 3.74, FL + 0.83), 0, 1.0, 'living', False),
        ('picture_landscape', (4.502, 4.47, FL + 1.62), 90, 1.0, 'living', False),
        ('wooden_bucket', (8.35, 6.95, FL + 0.07), 0, 0.8, 'living', False),
        # --- kitchen / dining
        ('dining_table', (2.70, 2.90, FL), 0, ds, 'kitchen', True),
        ('dining_chair', (2.25, 3.62, FL), 0, 1.0, 'kitchen', True),
        ('dining_chair', (3.15, 3.62, FL), 0, 1.0, 'kitchen', True),
        ('dining_chair', (2.25, 2.16, FL), 180, 1.0, 'kitchen', True),
        ('dining_chair', (3.15, 2.16, FL), 172, 1.0, 'kitchen', True),
        ('wooden_bowl', (2.70, 2.92, tt), 0, 1.0, 'kitchen', False),
        ('apple', (2.67, 2.93, tt + 0.03), 0, 1.0, 'kitchen', False),
        ('apple', (2.75, 2.89, tt + 0.03), 70, 1.0, 'kitchen', False),
        ('apple', (2.70, 2.98, tt + 0.035), 200, 1.0, 'kitchen', False),
        ('milk_jug', (-0.25, k + 0.30, top), 200, 1.0, 'kitchen', False),
        ('cutting_board', (1.64, k + 0.34, top), 90, 1.0, 'kitchen', False),
        ('croissant', (1.64, k + 0.36, top + 0.04), 30, 1.0, 'kitchen', False),
        ('kettle', (2.00, k + 0.30, top), 150, 1.0, 'kitchen', False),
        ('pan', (2.74, k + 0.17, FL + 0.932), 25, 1.0, 'kitchen', False),
        ('enamel_pot', (2.40, k + 0.44, FL + 0.932), 0, 1.0, 'kitchen', False),
        ('radio_boombox', (3.27, k + 0.24, top), 180, 0.85, 'kitchen', False),
        ('plant_succulent', (1.10, k + 0.035, FL + 1.10), 0, 1.0, 'kitchen', False),
        # --- bedroom
        ('bed_double', (3.30, 6.00, FL), -90, 1.0, 'bedroom', True),
        ('nightstand', (4.06, 4.86, FL), -90, 1.0, 'bedroom', True),
        ('nightstand', (4.06, 7.16, FL), -90, 1.0, 'bedroom', True),
        ('bedside_lamp', (4.08, 4.86, FL + 0.70), -90, 1.0, 'bedroom', False),
        ('alarm_clock', (4.02, 7.16, FL + 0.70), -90, 1.0, 'bedroom', False),
        ('desk_table', (1.00, 7.57, FL), 0, 1.0, 'bedroom', True),
        ('dining_chair', (1.00, 6.92, FL), 180, 1.0, 'bedroom', True),
        ('desk_lamp', (0.56, 7.74, FL + 0.80 + 0.09), 200, 1.0, 'bedroom', False),
        # --- entrance
        ('rubber_boots', (IX0 + 0.21, 1.75, FL + 0.05), 90, 1.0, 'entrance', False),
        ('hat', (IX0 + 0.12, 1.30, FL + 1.855), 0, 1.0, 'entrance', False),
        ('binoculars', (IX0 + 0.12, 2.20, FL + 1.835), 90, 1.0, 'entrance', False),
        ('hunting_rifle', (IX0 + 0.065, 1.75, FL + 2.165), 90, 1.0, 'entrance', False),
        ('ammo_box', (-1.47, 3.50, FL + 1.018), 0, 1.0, 'entrance', False),
        # --- bathroom
        ('plant_succulent', (PXW0 - 0.36, 5.72, FL + 0.835), 0, 1.0, 'bathroom', False),
        # --- garage
        ('tool_chest', (-7.55, GIY1 - 0.30, GS + 0.90), 180, 1.0, 'garage', False),
        ('cordless_drill', (-6.45, GIY1 - 0.40, GS + 0.90), 160, 1.0, 'garage', False),
        ('hammer', (-7.20, GIY1 - 0.04, GS + 1.30), 0, 1.0, 'garage', False),
        ('handsaw', (-8.06, GIY1 - 0.045, GS + 1.28), 90, 1.0, 'garage', False),
        ('toolbox', (-9.35, GIY1 - 0.26, GS + 0.65), 180, 1.0, 'garage', False),
        ('thermos', (-10.65, GIY1 - 0.25, GS + 1.15), 0, 1.0, 'garage', False),
        ('jerrycan', (-8.45, GIY1 - 0.22, GS), 90, 1.0, 'garage', False),
        ('old_tyre', (-9.50, GIY0 + 0.10, GS + 0.30), 0, 1.0, 'garage', False),
        ('old_tyre', (-8.82, GIY0 + 0.12, GS + 0.30), 8, 1.0, 'garage', False),
        ('step_ladder', (-10.90, GIY0 + 0.32, GS), 0, 1.0, 'garage', False),
        ('life_jacket', (-7.80, GIY0 + 0.11, GS + 1.50), 0, 1.0, 'garage', False),
        ('dartboard', (GIX1 - 0.005, 6.00, GS + 1.75), -90, 1.0, 'garage', False),
        # --- porch, deck, yard
        ('garden_bench', (-1.50, 0.13, DECK_Z), 0, 0.8, 'porch', True),
        ('plant_pot', (-3.55, -0.80, DECK_Z), 40, 0.8, 'porch', False),
        ('lantern', (-1.25, -1.00, DECK_Z), 0, 1.2, 'porch', False),
        ('rocking_chair', (11.55, 6.70, DECK_Z - 0.10), 70, 1.0, 'deck', True),
        ('deck_table_set', (11.90, 4.30, DECK_Z), 0, 1.0, 'deck', True),
        ('planter_box', (10.55, 7.92, DECK_Z), 0, 1.0, 'deck', False),
        ('planter_box', (12.95, 7.40, DECK_Z), 90, 1.0, 'deck', False),
        ('watering_can', (10.70, 7.35, DECK_Z), 140, 1.0, 'deck', False),
        ('lantern', (10.45, 0.62, DECK_Z), 0, 1.3, 'deck', False),
        ('fire_pit', (7.50, -6.50, 0.193), 0, 1.0, 'yard', False),
        ('garden_bench', (7.50, -8.60, 0.0), 180, 1.0, 'yard', False),
        ('wooden_bucket', (-8.00, 2.10, 0.0), 0, 1.0, 'yard', False),
    ]
    return [dict(model='props/' + m, pos=p, rot=r, scale=s, room=room, bake=b) for (m, p, r, s, room, b) in L]


def manifest():
    with open(os.path.join(TOOLS, 'models.chalet.json')) as f:
        return {e['out']: e for e in json.load(f)}


def import_props(only_bake=False):
    """Imports the source glTFs (full resolution) at their placements -> collection 'props'."""
    man = manifest()
    coll = collection('props')
    lib = collection('props_lib')
    lib.hide_render = True
    lib.hide_viewport = True
    tpl = {}
    out = []
    for pl in placements():
        if only_bake and not pl['bake']:
            continue
        e = man.get(pl['model'])
        if e is None:
            print('!! prop missing from manifest:', pl['model'])
            continue
        mid = e['id']
        if mid not in tpl:
            path = os.path.join(CACHE, 'models', mid + '_1k', mid + '.gltf')
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=path)
            new = [o for o in bpy.data.objects if o not in before]
            for o in new:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                lib.objects.link(o)
            tpl[mid] = new
        root = bpy.data.objects.new('prop_' + pl['model'].split('/')[-1], None)
        root.location = pl['pos']
        root.rotation_euler = (0, 0, math.radians(pl['rot']))
        root.scale = (pl['scale'],) * 3
        coll.objects.link(root)
        copies = {}
        for o in tpl[mid]:
            c = o.copy()
            coll.objects.link(c)
            copies[o] = c
        for o, c in copies.items():
            if o.parent in copies:
                c.parent = copies[o.parent]
                c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
            else:
                c.parent = root
                c.matrix_parent_inverse = Matrix.Identity(4)
        out.append(root)
    bpy.context.view_layer.update()
    return out
