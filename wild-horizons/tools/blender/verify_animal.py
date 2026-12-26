"""Re-import check of a raw animal GLB (tools/.cache/animals/<name>_raw.glb) in a clean Blender scene.
Reports nodes, bones, clips, triangle count, orientation, and renders two frames of imported clips.

    python3 -I tools/blender/verify_animal.py deer
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import animal_common as ac  # noqa: E402

name = sys.argv[1]
ac.reset_scene()
bpy.ops.import_scene.gltf(filepath=os.path.join(ac.CACHE, name + '_raw.glb'))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
tris = sum(len(p.vertices) - 2 for m in meshes for p in m.data.polygons)
P = np.concatenate([np.array([m.matrix_world @ v.co for v in m.data.vertices]) for m in meshes])
infl = max(len([g for g in v.groups if g.weight > 1e-4]) for m in meshes for v in m.data.vertices)
head = arm.matrix_world @ arm.data.bones['head'].head_local
acts = sorted(a.name for a in bpy.data.actions)
ac.log('objects', [(o.name, o.type) for o in bpy.data.objects])
ac.log('bones', len(arm.data.bones), 'tris', tris, 'max influences', infl)
ac.log('bbox min', P.min(0).round(3), 'max', P.max(0).round(3), '| head bone at', np.array(head).round(2), '(nose must be toward -Y)')
ac.log('materials', sorted({s.material.name for m in meshes for s in m.material_slots}))
ac.log('actions', {a.name: tuple(int(x) for x in a.frame_range) for a in bpy.data.actions})
lo, hi = P.min(0), P.max(0)
ac.setup_preview_scene(samples=16)
paths, labels = [], []
ad = arm.animation_data
for tr in ad.nla_tracks:
    tr.mute = True
for clip, fr in ((sys.argv[2] if len(sys.argv) > 2 else 'run', 0.43), ('eat', 0.3), ('death', 1.0)):
    act = bpy.data.actions.get(clip) or next((a for a in bpy.data.actions if a.name.startswith(clip)), None)
    if act is None:
        continue
    ad.action = act
    try:
        ad.action_slot = act.slots[0]
    except Exception:
        pass
    a, b = act.frame_range
    bpy.context.scene.frame_set(int(round(a + fr * (b - a))))
    m = 0.35 * (hi[2] - lo[2])
    paths += ac.render_views('%s_verify_%s' % (name, clip), ['side'], (lo[0], -hi[1] - m, 0.0), (hi[0], -lo[1] + m, hi[2] * 1.05), res=(640, 400))
    labels.append('reimported %s' % clip)
ac.contact_sheet(paths, os.path.join(ac.PREVIEWS, name + '_verify.png'), cols=3, labels=labels)
