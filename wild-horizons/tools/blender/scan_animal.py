# Wild Horizons — animaux réalistes à partir de modèles libres (CC0).
#
#   python3 -I tools/blender/scan_animal.py <espèce|all> [--previews] [--no-export] [--fetch]
#
# Le squelette, les animations et la fiche de chaque espèce restent ceux des scripts build_<espèce>.py
# (fichier brut tools/.cache/animals/<espèce>_raw.glb). Ce script ne remplace que la peau :
#   1. le modèle source (≈ 400 000 triangles, texture 1024) est allégé, déplié puis ses textures
#      (couleur + relief) sont recuites du maillage dense vers le maillage léger ;
#   2. il est amené sur le squelette du jeu par une déformation lisse (plaque mince) calée sur des repères
#      mesurés de la même façon sur les deux maillages : axes des pattes, dos, ventre, flancs, museau ;
#   3. les poids de peau sont repris du maillage d'origine, déjà réglé pour les animations ;
#   4. export GLB, optimisation (meshopt + WebP), mise à jour de la fiche JSON.
#
# Sources (CC0 1.0, Grab3D) : https://grab3d.com/dl/<id>/<id>-light.glb, rangées dans tools/.cache/scans/<id>/model.glb
import bpy, bmesh, sys, os, json, math, subprocess, time
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CACHE = os.environ.get('WH_WORK') or os.path.join(HERE, '..', '.cache', 'animals')
SCANS = os.path.join(HERE, '..', '.cache', 'scans')
ASSETS = os.path.join(ROOT, 'assets', 'models', 'animals')
T0 = time.time()
def log(*a): print('[scan %6.1fs]' % (time.time() - T0), *a, flush=True)

# Par espèce : modèle source, maillage remplacé, budget de triangles et réglages de calage.
#   pairs : repères ajoutés à la main, (point du modèle source après mise à l'échelle) -> (point du jeu), en mètres Blender (x, y, z) ;
#   split : sépare les bois (plan horizontal, composantes hautes) dans un maillage à part masqué pour les femelles.
SPECIES = {
    'deer': dict(scan='red-deer-stag', title='Red Deer Stag', body='body', tris=15000, tint=(0.84, 0.8, 0.76), drop=['antlers'], split=dict(name='antlers', mat='antler', bone='head', min_h=0.22)),
    'boar': dict(scan='wild-boar', title='Wild Boar', body=None, tris=13000),
    'fox': dict(scan='fox', title='Fox', body=None, tris=11000),
    'labrador': dict(scan='labrador-retriever', title='Labrador Retriever', body=None, tris=14000, drop=['collar'], normal=0.7),
    # Petites espèces (mode « blob ») : pas d'appuis repérables ; calage par tranches (ventre, flancs, dos) et tête déplacée d'un bloc.
    # Le lapin et l'écureuil sont livrés assis, dressés : le buste est penché vers l'avant, puis la tête remise droite.
    'rabbit': dict(scan='rabbit', title='Rabbit', body='rabbit_body', tris=6000, mode='blob', pre=[
        dict(pivot=(0, 0.08, 0.10), dir=(0, 0, 1), ramp=(-0.05, 0.06), angle=30),
        dict(pivot=(0, -0.06, 0.25), dir=(0, 0, 1), ramp=(-0.02, 0.03), angle=-30)]),
    'squirrel': dict(scan='squirrel', title='Red Squirrel', body=None, tris=6000, mode='blob', voxels=170, smooth=8, wsmooth=5, fit=('bottom', 'rear', 'head'), pre=[
        dict(pivot=(0, 0.03, 0.05), dir=(0, 0, 1), ramp=(-0.01, 0.07), angle=35, where=lambda P: np.clip((0.06 - P[:, 1]) / 0.04, 0, 1)),
        dict(pivot=(0, -0.09, 0.14), dir=(0, -0.6, 0.8), ramp=(0.0, 0.03), angle=-30, where=lambda P: np.clip((0.06 - P[:, 1]) / 0.04, 0, 1))]),
    # Canard : pattes retirées (il nage ou vole), ailes d'origine gardées pour le vol, cane obtenue en reteintant la texture.
    'duck': dict(scan='duck', title='Mallard Duck', body='duck_body', tris=6500, mode='blob', legs=True, wings='wing', keep_as=dict(name='duck_wings', mat='duck_wing', tint=(0.66, 0.56, 0.47)), hen='duck_hen', head_u=0.3),
}


# ------------------------------------------------------------------ outils
def P_of(ob):
    n = len(ob.data.vertices); a = np.empty(n * 3, np.float64); ob.data.vertices.foreach_get('co', a); a = a.reshape(n, 3)
    M = np.array(ob.matrix_world); return a @ M[:3, :3].T + M[:3, 3]
def set_P(ob, P):
    Mi = np.array(ob.matrix_world.inverted()); a = P @ Mi[:3, :3].T + Mi[:3, 3]; ob.data.vertices.foreach_set('co', a.reshape(-1)); ob.data.update()
def activate(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
def tri_count(ob): ob.data.calc_loop_triangles(); return len(ob.data.loop_triangles)
def sample(ob, n=90000, seed=3):
    """Points tirés uniformément sur la surface : les mesures ne dépendent plus de la densité du maillage."""
    P = P_of(ob); me = ob.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1); rng = np.random.default_rng(seed)
    i = rng.choice(len(t), n, p=area / area.sum()); u = rng.random(n); v = rng.random(n); f = u + v > 1; u[f] = 1 - u[f]; v[f] = 1 - v[f]
    return a[i] + (b[i] - a[i]) * u[:, None] + (c[i] - a[i]) * v[:, None]
def cluster_top(z, gap):
    """Haut du premier ensemble continu en partant du bas (ce qui flotte au-dessus, les bois, est ignoré)."""
    z = np.sort(z); i = np.where(np.diff(z) > gap)[0]; return z[i[0]] if len(i) else z[-1]


def split_gap(v):
    """Seuil placé dans la plus grande coupure d'une série de valeurs (deux groupes)."""
    s = np.sort(v); n = len(s); a, b = int(n * 0.1), int(n * 0.9); i = a + int(np.argmax(np.diff(s[a:b + 1]))); return (s[i] + s[i + 1]) / 2


def find_feet(P, tag=''):
    z0 = P[:, 2].min(); low = P[P[:, 2] < z0 + 0.035 * (P[:, 2].max() - z0)]; ys = split_gap(low[:, 1]); feet = {}
    for lab, grp in (('front', low[low[:, 1] < ys]), ('hind', low[low[:, 1] >= ys])):
        xs = split_gap(grp[:, 0])
        for sd, s in (('l', grp[grp[:, 0] >= xs]), ('r', grp[grp[:, 0] < xs])):
            if len(s) < 3: raise RuntimeError('%s : appui %s_%s introuvable' % (tag, lab, sd))
            feet[lab + '_' + sd] = np.median(s[:, :2], axis=0)
    return feet


def analyse(P, tag='', crest=True):
    """Repères géométriques d'un quadrupède debout (x latéral, -y vers l'avant, z vers le haut)."""
    z0 = P[:, 2].min(); feet = find_feet(P, tag)
    yf = (feet['front_l'][1] + feet['front_r'][1]) / 2; yh = (feet['hind_l'][1] + feet['hind_r'][1]) / 2; D = yh - yf
    zb, zv = [], []
    for u in np.linspace(0.3, 0.7, 7):                                  # dos et ventre, entre les pattes
        s = P[np.abs(P[:, 1] - (yf + u * D)) < 0.03 * D]
        if len(s) > 30: zb.append(cluster_top(s[:, 2], 0.07 * D)); zv.append(np.percentile(s[:, 2], 1.0))
    zback, zbelly = float(np.median(zb)), float(np.median(zv)); H = zback - z0; lm = {}
    # Axes des pattes : centre des tranches, du sol jusqu'au ventre, en suivant la patte de proche en proche.
    for k, c in feet.items():
        sx = 1 if k.endswith('_l') else -1; c = c.copy()
        for t in (0.0, 0.14, 0.28, 0.42, 0.56, 0.7, 0.84):
            z = z0 + (0.012 + t) * (zbelly - z0) * 0.96; dz = 0.045 * (zbelly - z0)
            s = P[(np.abs(P[:, 2] - z) < dz) & (P[:, 0] * sx > -0.02 * H) & (np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) < 0.15 * H)]
            if len(s) >= 4: c = np.array([(np.percentile(s[:, 0], 8) + np.percentile(s[:, 0], 92)) / 2, (np.percentile(s[:, 1], 8) + np.percentile(s[:, 1], 92)) / 2])
            lm['%s_%.2f' % (k, t)] = np.array([c[0], c[1], z])
    # Tronc : dos, ventre et flancs à cinq stations entre les antérieurs et les postérieurs.
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = yf + u * D; s = P[(np.abs(P[:, 1] - y) < 0.03 * D) & (P[:, 2] > z0 + 0.9 * (zbelly - z0))]
        if len(s) < 20: continue
        zt = cluster_top(s[:, 2], 0.07 * D); s = s[s[:, 2] <= zt + 1e-4]; top = s[s[:, 2] > zt - 0.06 * H]; xc = float(np.median(top[:, 0]))
        lm['back_%.2f' % u] = np.array([xc, y, zt]); zl = zbelly
        if 0.1 < u < 0.9:
            mid = s[np.abs(s[:, 0] - xc) < 0.08 * H]; zl = float(np.percentile(mid[:, 2], 2)); lm['belly_%.2f' % u] = np.array([xc, y, zl])
        band = s[(s[:, 2] > zl + 0.3 * (zt - zl)) & (s[:, 2] < zt - 0.2 * (zt - zl))]
        if len(band) > 8:
            zc = zl + 0.55 * (zt - zl); lm['flank_l_%.2f' % u] = np.array([np.percentile(band[:, 0], 97), y, zc]); lm['flank_r_%.2f' % u] = np.array([np.percentile(band[:, 0], 3), y, zc])
    # Museau : point le plus en avant, hors bois.
    s = P[P[:, 2] < zback + 0.5 * H]; i = np.argsort(s[:, 1])[:max(3, len(s) // 1500)]; nose = lm['nose'] = s[i].mean(0)
    # Encolure et tête : ligne de la gorge jusqu'au menton, dessus de l'encolure.
    yc = yf - 0.12 * D
    for v in (0.0, 0.2, 0.4, 0.6, 0.78, 0.93):
        y = yc + v * (nose[1] - yc); s = P[(np.abs(P[:, 1] - y) < 0.022 * D) & (P[:, 2] > z0 + 0.9 * (zbelly - z0))]
        if len(s) < 12: continue
        zt = cluster_top(s[:, 2], 0.07 * D); s = s[s[:, 2] <= zt + 1e-4]; lowp = s[s[:, 2] < np.percentile(s[:, 2], 8)]
        lm['throat_%.2f' % v] = np.array([np.median(lowp[:, 0]), y, np.percentile(s[:, 2], 1.5)])
        if crest:                                                       # dessus de l'encolure et du crâne (sans objet pour une tête qui porte des bois)
            top = s[s[:, 2] > zt - 0.05 * H]; lm['crest_%.2f' % v] = np.array([np.median(top[:, 0]), y, np.percentile(s[:, 2], 98.5)])
    # Arrière-train : point le plus reculé au-dessus du ventre.
    s = P[(P[:, 2] > zbelly + 0.35 * (zback - zbelly)) & (P[:, 2] < zback + 0.1 * H)]; i = np.argsort(-s[:, 1])[:max(3, len(s) // 1500)]; lm['rear'] = s[i].mean(0)
    return dict(lm=lm, z0=z0, zback=zback, zbelly=zbelly, H=H, D=D, yf=yf, yh=yh, feet=feet)


def align_matrix(P):
    """Rotation autour de la verticale et translation qui posent l'axe du corps (milieu des appuis avant -> arrière) sur l'axe y."""
    f = find_feet(P); mf = (f['front_l'] + f['front_r']) / 2; mh = (f['hind_l'] + f['hind_r']) / 2; d = mh - mf; a = math.atan2(d[0], d[1])
    R = Matrix.Rotation(a, 4, 'Z'); c = R @ Vector((float(mf[0] + mh[0]) / 2, float(mf[1] + mh[1]) / 2, 0)); return Matrix.Translation((-c.x, 0, 0)) @ R


def unwrap(ob, res):
    """Dépliage en cartes larges (xatlas) : quelques dizaines d'îlots au lieu d'un par facette."""
    import xatlas
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(n, 3)
    F = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', F); F = F.reshape(-1, 3).astype(np.uint32)
    atlas = xatlas.Atlas(); atlas.add_mesh(V, F); co = xatlas.ChartOptions(); co.max_cost = 5.0; co.max_iterations = 2
    po = xatlas.PackOptions(); po.padding = 5; po.resolution = res; po.bilinear = True; po.rotate_charts = True; atlas.generate(co, po)
    vmap, idx, uvs = atlas[0]
    if not np.array_equal(vmap[idx], F): raise RuntimeError('dépliage : ordre des facettes inattendu')
    layer = me.uv_layers.new(name='UVMap'); layer.data.foreach_set('uv', uvs[idx.reshape(-1)].astype(np.float32).reshape(-1)); me.update()
    return '%d cartes' % atlas.chart_count


def prepose(P0, ops):
    """Suite de flexions définies sur la pose d'origine : les poids se lisent sur le modèle tel qu'il est livré, les pivots suivent les flexions précédentes."""
    n = len(P0); R0 = np.vstack([P0, np.array([op['pivot'] for op in ops], float)]); Q = R0.copy()
    for i, op in enumerate(ops):
        d = np.array(op['dir'], float); d /= np.linalg.norm(d); a, b = op['ramp']; w = np.clip(((R0 - R0[n + i]) @ d - a) / (b - a), 0, 1); w = w * w * (3 - 2 * w)
        if 'where' in op: w = w * op['where'](R0)
        w[n + i] = 0; c = Q[n + i].copy(); ax = Vector(op.get('axis', (1, 0, 0))).normalized(); wq = np.round(w, 2)
        for q in np.unique(wq):
            if q == 0: continue
            m = wq == q; R = np.array(Matrix.Rotation(math.radians(op['angle']) * float(q), 3, ax)); Q[m] = (Q[m] - c) @ R.T + c
    return Q[:n]


def bend(P, op):
    """Rotation progressive d'une partie du corps (tête tournée, queue pendante) autour d'un pivot."""
    piv = np.array(op['pivot'], float); d = np.array(op['dir'], float); d /= np.linalg.norm(d); t = (P - piv) @ d
    a, b = op['ramp']; w = np.clip((t - a) / (b - a), 0, 1); w = w * w * (3 - 2 * w)
    if 'where' in op: w = w * op['where'](P)
    ax = Vector(op['axis']).normalized(); out = P.copy(); steps = np.unique(np.round(w, 2))
    for q in steps:
        if q == 0: continue
        m = np.round(w, 2) == q; R = np.array(Matrix.Rotation(math.radians(op['angle']) * float(q), 3, ax)); out[m] = (P[m] - piv) @ R.T + piv
    return out


def analyse_blob(P, head_u=0.3):
    """Repères d'un petit animal ramassé : tête (haut, avant, arrière, côtés) puis ventre, flancs et dos par tranches."""
    y0, y1 = np.percentile(P[:, 1], [0.2, 99.8]); L = y1 - y0; zmin, zmax = np.percentile(P[:, 2], [0.2, 99.9]); lm = {}
    u = (P[:, 1] - y0) / L; mid = P[np.abs(u - 0.6) < 0.04]; zback = float(np.percentile(mid[:, 2], 99)); zh = zback + 0.1 * (zmax - zback)
    head = P[(u < head_u) & (P[:, 2] > zh)]; k = max(3, len(head) // 200)
    if len(head) > 30:
        zt = np.percentile(head[:, 2], [88, 94]); lm['head_top'] = head[(head[:, 2] >= zt[0]) & (head[:, 2] <= zt[1])].mean(0); lm['head_front'] = head[np.argsort(head[:, 1])[:k]].mean(0); lm['head_rear'] = head[np.argsort(-head[:, 1])[:k]].mean(0)
        c = head.mean(0); lm['head_l'] = np.array([np.percentile(head[:, 0], 98), c[1], c[2]]); lm['head_r'] = np.array([np.percentile(head[:, 0], 2), c[1], c[2]])
    for f in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        s = P[np.abs(u - f) < 0.03]
        if f < head_u + 0.06: s = s[s[:, 2] <= zh]
        if len(s) < 12: continue
        xc = float(np.median(s[:, 0])); zb = float(np.percentile(s[:, 2], 1.5)); zt = float(np.percentile(s[:, 2], 98.5)); y = y0 + f * L
        lm['bottom_%.1f' % f] = np.array([xc, y, zb]); zc = (zb + zt) / 2
        lm['side_l_%.1f' % f] = np.array([np.percentile(s[:, 0], 98), y, zc]); lm['side_r_%.1f' % f] = np.array([np.percentile(s[:, 0], 2), y, zc])
        if f >= head_u + 0.06: lm['top_%.1f' % f] = np.array([xc, y, zt])
    k = max(3, len(P) // 1500); lm['rear'] = P[np.argsort(-P[:, 1])[:k]].mean(0)
    return dict(lm=lm, y0=y0, L=L, zmin=zmin, zmax=zmax, zback=zback)


def cut_legs(ob):
    """Retire ce qui pend sous le ventre (pattes d'un oiseau posé) et rebouche."""
    P = P_of(ob); y0, y1 = P[:, 1].min(), P[:, 1].max(); z0, z1 = P[:, 2].min(), P[:, 2].max(); zc = None
    for z in np.arange(z0, z0 + 0.5 * (z1 - z0), 0.004 * (z1 - z0)):
        q = P[np.abs(P[:, 2] - z) < 0.006 * (z1 - z0)]
        if len(q) > 8 and q[:, 1].max() - q[:, 1].min() > 0.4 * (y1 - y0): zc = float(z) + 0.012 * (z1 - z0); break
    if zc is None: log('ATTENTION : dessous du corps introuvable'); return
    bm = bmesh.new(); bm.from_mesh(ob.data); r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, zc), plane_no=(0, 0, 1), clear_inner=True)
    edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if edges: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free(); ob.data.update(); log('pattes retirées sous z = %.3f' % zc)


def split_by_bones(body, key, keep_as):
    """Sépare du maillage du jeu les facettes portées par certains os (les ailes) : elles sont gardées telles quelles."""
    gi = {g.index for g in body.vertex_groups if key in g.name}; me = body.data
    wv = {v.index for v in me.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.5}
    part = body.copy(); part.data = me.copy(); bpy.context.scene.collection.objects.link(part); part.name = keep_as['name']; part.data.name = keep_as['name']
    for ob, keep in ((part, True), (body, False)):
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.index in wv for v in f.verts) != keep], context='FACES'); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    m = part.data.materials[0].copy(); m.name = keep_as['mat']
    for i in range(len(part.data.materials)): part.data.materials[i] = m
    if keep_as.get('tint'):                                            # teinte rapprochée de la nouvelle robe
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and any(l.to_socket.name == 'Base Color' for l in nd.outputs['Color'].links):
                img = nd.image.copy(); img.name = keep_as['mat'] + '_base'; a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4)
                a[:, :3] *= np.array(keep_as['tint'], np.float32); img.pixels.foreach_set(a.reshape(-1)); img.pack(); nd.image = img
    return part


def hen_texture(img, name):
    """Texture de la femelle : la robe du mâle ramenée à des bruns chinés ; le bec reste clair."""
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(h, w, 4); rgb = a[:, :, :3]
    lum = (rgb * np.array([0.3, 0.59, 0.11])).sum(2); rng = np.random.default_rng(5); n = rng.random((h // 8, w // 8)).repeat(8, 0).repeat(8, 1)
    n = (n + np.roll(n, 5, 0) + np.roll(n, 5, 1) + np.roll(n, (3, -4), (0, 1))) / 4; tone = np.clip(lum, 0, 1) ** 0.8 * (0.62 + 0.76 * n)
    out = tone[:, :, None] * np.array([0.60, 0.42, 0.26]) + 0.035; R, G, B = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    bill = (R > 0.45) & (G > 0.6 * R) & (B < 0.45 * R); out[bill] = rgb[bill] * np.array([0.85, 0.62, 0.4])
    a2 = a.copy(); a2[:, :, :3] = np.clip(out, 0, 1); hen = bpy.data.images.new(name, w, h, alpha=False); hen.pixels.foreach_set(a2.reshape(-1))
    hen.filepath_raw = os.path.join(CACHE, name + '.png'); hen.file_format = 'PNG'; hen.save(); return hen


def tps(src, dst, lam):
    """Déformation par plaque mince (noyau r) : src -> dst, régularisée."""
    n = len(src); K = np.linalg.norm(src[:, None] - src[None], axis=2) + lam * np.eye(n)
    Q = np.hstack([np.ones((n, 1)), src]); A = np.zeros((n + 4, n + 4)); A[:n, :n] = K; A[:n, n:] = Q; A[n:, :n] = Q.T
    rhs = np.zeros((n + 4, 3)); rhs[:n] = dst; W = np.linalg.solve(A, rhs)
    def f(X):
        out = np.empty_like(X)
        for i in range(0, len(X), 20000):
            x = X[i:i + 20000]; out[i:i + 20000] = np.linalg.norm(x[:, None] - src[None], axis=2) @ W[:n] + np.hstack([np.ones((len(x), 1)), x]) @ W[n:]
        return out
    return f


# ------------------------------------------------------------------ étapes
def load_game(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '.cache', 'animals', name + '_raw.glb'))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent != arm]: bpy.data.objects.remove(o, do_unlink=True)
    meshes = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    return arm, meshes


def load_scan(cfg):
    path = os.path.join(SCANS, cfg['scan'], 'model.glb')
    if not os.path.exists(path):
        if '--fetch' not in sys.argv: raise RuntimeError('modèle source absent : %s (relancer avec --fetch)' % path)
        import urllib.request
        os.makedirs(os.path.dirname(path), exist_ok=True); url = 'https://grab3d.com/dl/%s/%s-light.glb' % (cfg['scan'], cfg['scan'])
        log('téléchargement', url); urllib.request.urlretrieve(url, path)
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH']
    activate(ms[0])
    for o in ms: o.select_set(True)
    if len(ms) > 1: bpy.ops.object.join()
    hi = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in new:
        if o != hi and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    # Le fichier livre une soupe de facettes (sommets dédoublés à chaque couture de texture) : on recoud la surface.
    bm = bmesh.new(); bm.from_mesh(hi.data); n0 = len(bm.verts); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=max(hi.dimensions) * 2e-6); n1 = len(bm.verts); bm.to_mesh(hi.data); bm.free()
    log('source recousue : %d -> %d sommets' % (n0, n1))
    hi.name = 'scan_high'; return hi


def bake_textures(hi, lo, name, size, tint=None):
    """Couleur et relief du maillage dense recuits sur le dépliage du maillage léger."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 2; sc.render.bake.margin = 16; sc.render.bake.margin_type = 'EXTEND'
    ext = max(lo.dimensions) * 0.016
    mat = bpy.data.materials.new('bake_target'); mat.use_nodes = True; nt = mat.node_tree
    lo.data.materials.clear(); lo.data.materials.append(mat)
    out = {}
    for key, kind, cs in (('base', 'DIFFUSE', 'sRGB'), ('normal', 'NORMAL', 'Non-Color')):
        img = bpy.data.images.new('%s_%s' % (name, key), size, size, alpha=False); img.colorspace_settings.name = cs
        node = nt.nodes.new('ShaderNodeTexImage'); node.image = img; nt.nodes.active = node
        bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
        kw = dict(type=kind, use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=ext * 3, margin=16, margin_type='EXTEND')
        if kind == 'DIFFUSE': kw['pass_filter'] = {'COLOR'}
        else: kw['normal_space'] = 'TANGENT'
        bpy.ops.object.bake(**kw)
        if key == 'base' and tint:                                     # robe ramenée vers la teinte de saison
            a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4); a[:, :3] *= np.array(tint, np.float32); img.pixels.foreach_set(a.reshape(-1))
        img.filepath_raw = os.path.join(CACHE, '%s_scan_%s.png' % (name, key)); img.file_format = 'PNG'; img.save(); out[key] = img
        log('recuit', key)
    return out


KEEP_SHEEN = False


def coat_material(name, imgs, old, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = imgs['base']; nt.links.new(tb.outputs['Color'], b.inputs['Base Color'])
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = imgs['normal']; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = strength
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.84; b.inputs['Metallic'].default_value = 0.0
    ob = old.node_tree.nodes.get('Principled BSDF') if old and old.use_nodes else None
    if ob and KEEP_SHEEN:                                              # velouté du pelage d'origine (essai : il délave les robes photographiées)
        for k in ('Sheen Weight', 'Sheen Roughness', 'Sheen Tint'):
            if k in b.inputs and k in ob.inputs: b.inputs[k].default_value = ob.inputs[k].default_value
    return m


def transfer_weights(src, dst, arm, smooth=2):
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    for g in src.vertex_groups: dst.vertex_groups.new(name=g.name)
    activate(dst)
    mod = dst.modifiers.new('wt', 'DATA_TRANSFER'); mod.object = src; mod.use_vert_data = True; mod.data_types_verts = {'VGROUP_WEIGHTS'}
    mod.vert_mapping = 'POLYINTERP_NEAREST'; mod.layers_vgroup_select_src = 'ALL'; mod.layers_vgroup_select_dst = 'NAME'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Lissage des poids le long de la surface (plis plus doux aux articulations), puis quatre influences au plus, somme à 1.
    me = dst.data; nv, ng = len(me.vertices), len(dst.vertex_groups); W = np.zeros((nv, ng), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); deg = np.bincount(E.reshape(-1), minlength=nv).astype(np.float32)[:, None]
    for _ in range(smooth):
        N = np.zeros_like(W); np.add.at(N, E[:, 0], W[E[:, 1]]); np.add.at(N, E[:, 1], W[E[:, 0]]); W = 0.5 * W + 0.5 * N / np.maximum(deg, 1)
    order = np.argsort(-W, axis=1)[:, :4]; top = np.take_along_axis(W, order, 1); top[top < 0.02] = 0; tot = top.sum(1, keepdims=True); tot[tot == 0] = 1; top /= tot
    for g in dst.vertex_groups: g.remove(list(range(nv)))
    for k in range(4):
        for gi in np.unique(order[:, k]):
            m = (order[:, k] == gi) & (top[:, k] > 0)
            for w in np.unique(np.round(top[m, k], 3)):
                if w > 0: dst.vertex_groups[int(gi)].add(np.nonzero(m & (np.round(top[:, k], 3) == w))[0].tolist(), float(w), 'REPLACE')
    arm.data.pose_position = 'POSE'


def bind(ob, arm):
    ob.parent = arm; ob.matrix_parent_inverse = Matrix.Identity(4)
    m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = arm


def split_thin(ob, arm, cfg):
    """Détache les bois : parties fines (épaisseur mesurée par un rayon vers l'intérieur) qui s'élèvent au-dessus de la tête.
    Les oreilles, fines elles aussi mais courtes, restent sur le corps. Les deux ouvertures sont rebouchées."""
    from mathutils.bvhtree import BVHTree
    sp = cfg['split']; hp = arm.matrix_world @ arm.data.bones[sp['bone']].head_local
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); part = bm.faces.layers.int.new('part'); tree = BVHTree.FromBMesh(bm)
    zmin = hp.z + sp.get('z_from', -0.03); thick = {}
    for v in bm.verts:                                                  # épaisseur : le plus court de sept rayons dans un cône vers l'intérieur
        if v.co.z < zmin: continue
        n = -v.normal; t = n.orthogonal().normalized(); b = n.cross(t); best = 1.0
        for k in range(7):
            d = n if k == 0 else (n * 0.82 + (t * math.cos(k * math.pi / 3) + b * math.sin(k * math.pi / 3)) * 0.57).normalized()
            hit = tree.ray_cast(v.co + n * 1e-4, d, 1.0)
            if hit[0] is not None: best = min(best, hit[3])
        thick[v] = best
    for _ in range(2): thick = {v: (d + sum(thick.get(e.other_vert(v), d) for e in v.link_edges)) / (1 + len(v.link_edges)) for v, d in thick.items()}
    tf = lambda f: sum(thick.get(v, 1.0) for v in f.verts) / len(f.verts)
    zs = hp.z + sp.get('seed', 0.2); core = sp.get('thick', 0.062); sheet = sp.get('sheet', 0.022)
    high = lambda f: min(v.co.z for v in f.verts) > zs
    def islands(marked):                                              # composantes de ce qui reste, de la plus petite à la plus grande
        seen = set(); comps = []
        for f in bm.faces:
            if f in seen or f in marked: continue
            comp, stack = [], [f]; seen.add(f)
            while stack:
                g = stack.pop(); comp.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h not in seen and h not in marked: seen.add(h); stack.append(h)
            comps.append(comp)
        return sorted(comps, key=len)
    def grow(blocked):                                                # des pointes vers la tête, par les parties ni épaisses (crâne) ni en feuille (oreilles)
        marked = {f for f in bm.faces if high(f)}; stack = list(marked)
        while stack:
            g = stack.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h not in marked and h not in blocked and (high(h) or sheet <= tf(h) < core): marked.add(h); stack.append(h)
        return marked
    marked = grow(set())
    if not marked: bm.free(); log('ATTENTION : rien à détacher'); return None
    # Une oreille coupée du crâne au premier passage : on protège son attache et on recommence.
    ears = [c for c in islands(marked)[:-1] if max(v.co.z for f in c for v in f.verts) < zs and len(c) > 12]
    if ears:
        from mathutils.kdtree import KDTree
        pts = [v.co for c in ears for f in c for v in f.verts]; kd = KDTree(len(pts))
        for i, q in enumerate(pts): kd.insert(q, i)
        kd.balance(); r = sp.get('protect', 0.035)
        blocked = {f for f in bm.faces if max(v.co.z for v in f.verts) > zmin and any(kd.find(v.co)[2] < r for v in f.verts)}
        marked = grow(blocked)
    for comp in islands(marked)[:-1]: marked.update(comp)               # éclats et pointes isolés : avec les bois
    # Coupe nette : un plan ajusté sur chaque frontière en dents de scie, puis les facettes voisines reclassées de part et d'autre.
    edges = {e for f in marked for e in f.edges if any(h not in marked for h in e.link_faces)}; loops = []
    while edges:
        e = edges.pop(); loop = [e]; stack = [e]
        while stack:
            g = stack.pop()
            for v in g.verts:
                for h in v.link_edges:
                    if h in edges: edges.discard(h); loop.append(h); stack.append(h)
        loops.append(loop)
    for loop in loops:
        if len(loop) < 6: continue
        pts = np.array([v.co[:] for e in loop for v in e.verts]); c = pts.mean(0); nrm = np.linalg.svd(pts - c)[2][2]; rad = float(np.linalg.norm(pts - c, axis=1).max())
        side = np.mean([np.array(f.calc_center_median()[:]) - c for e in loop for f in e.link_faces if f in marked], axis=0)
        if side @ nrm < 0: nrm = -nrm
        cv, nv = Vector(c), Vector(nrm); near = [f for f in bm.faces if (f.calc_center_median() - cv).length < rad * 1.7 and tf(f) >= sheet and (f in marked or tf(f) < core * 1.6)]
        geom = list({e for f in near for e in f.edges} | {v for f in near for v in f.verts} | set(near)); before = set(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=cv, plane_no=nv)
        for f in bm.faces:
            d = f.calc_center_median() - cv
            if d.length > rad * 1.7: continue
            if f not in before or f in near:
                was = any(h in marked for e in f.edges for h in e.link_faces) or f in marked
                if d @ nv > 1e-5 and was: marked.add(f)
                elif d @ nv <= 1e-5: marked.discard(f)
    marked = {f for f in marked if f.is_valid}
    for comp in islands(marked)[:-1]: marked.update(comp)
    for f in marked: f[part] = 1
    def finish(b, keep):                                              # garde une partie, bouche l'ouverture avec la teinte du bord
        lay = b.faces.layers.int['part']; uv = b.loops.layers.uv.active; was = {e for e in b.edges if e.is_boundary}
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[lay] != keep], context='FACES')
        edges = [e for e in b.edges if e.is_valid and e.is_boundary and e not in was]
        if edges:
            old = set(b.faces); bmesh.ops.holes_fill(b, edges=edges, sides=0); new = [f for f in b.faces if f not in old]
            for face in new:
                ref = next((l2[uv].uv.copy() for l in face.loops for l2 in l.vert.link_loops if l2.face in old), None)
                for l in face.loops: l[uv].uv = ref or (0.5, 0.5)
                face.smooth = True
            bmesh.ops.triangulate(b, faces=new); bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        b.faces.layers.int.remove(lay)
    bm2 = bm.copy(); finish(bm2, 1); finish(bm, 0)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    me = bpy.data.meshes.new(sp['name']); bm2.to_mesh(me); bm2.free()
    top_ob = bpy.data.objects.new(sp['name'], me); bpy.context.scene.collection.objects.link(top_ob)
    for g in ob.vertex_groups: top_ob.vertex_groups.new(name=g.name)   # mêmes groupes, tout le poids sur l'os de la tête
    gi = top_ob.vertex_groups[sp['bone']].index
    for v in me.vertices:
        for g in list(v.groups):
            if g.group != gi: top_ob.vertex_groups[g.group].remove([v.index])
    top_ob.vertex_groups[sp['bone']].add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    log('pièce détachée « %s » : %d facettes ; reste %d facettes, sommet du corps à z = %.3f' % (top_ob.name, len(me.polygons), len(ob.data.polygons), max(v.co.z for v in ob.data.vertices)))
    return top_ob


def export(name, arm, objs):
    raw = os.path.join(CACHE, name + '_scan_raw.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for o in [arm] + objs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_extras=True,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_step=1, export_skins=True, export_def_bones=False,
        export_tangents=False, export_materials='EXPORT', export_image_format='AUTO', export_anim_slide_to_zero=True, export_optimize_animation_size=True,
        export_all_influences=False, export_cameras=False, export_lights=False)
    out = os.path.join(ASSETS, name + '.glb')
    r = subprocess.run(['node', os.path.join(HERE, 'animal_optimize.mjs'), raw, out, '--tex', '1024'], capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError('optimisation : ' + r.stderr[-1500:])
    rep = json.loads(r.stdout.strip().splitlines()[-1]); log('optimisé', rep); return rep


def previews(name, arm, objs, size):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 14; sc.render.resolution_x = 520; sc.render.resolution_y = 390
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.62, 0.68, 0.74, 1); bg.inputs[1].default_value = 0.85
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.rotation_euler = (math.radians(52), 0, math.radians(-140))
    gm = bpy.data.meshes.new('g'); gm.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('ground', gm); sc.collection.objects.link(g)
    mat = bpy.data.materials.new('g'); mat.use_nodes = True; mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.24, 0.16, 1); gm.materials.append(mat)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
    lo, hi = size; ctr = (Vector(lo) + Vector(hi)) / 2; d = max(Vector(hi) - Vector(lo)) * 2.3
    ad = arm.animation_data
    if ad:
        for t in ad.nla_tracks: t.mute = True
    def shot(tag, action, frame, direction, target=None, dist=1.0):
        if ad:
            ad.action = bpy.data.actions.get(action) if action else None
            if ad.action and hasattr(ad, 'action_slot') and ad.action.slots: ad.action_slot = ad.action.slots[0]
        if not action:
            for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
        sc.frame_set(frame); t = Vector(target) if target else ctr
        cam.location = t + Vector(direction).normalized() * d * dist; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(CACHE, 'previews', '%s_scan_%s.png' % (name, tag)); bpy.ops.render.render(write_still=True); return sc.render.filepath
    acts = [a.name for a in bpy.data.actions]; pick = lambda *n: next((x for x in n if x in acts), None)
    hb = arm.data.bones.get('head'); head = (arm.matrix_world @ hb.head_local) if hb else ctr
    def hide(names, h):
        for o in objs:
            if o.name in names: o.hide_render = h
    paths = [shot('side', None, 1, (1, 0, 0.08)), shot('front34', None, 1, (0.7, -1, 0.25)), shot('head', None, 1, (0.8, -1, 0.15), tuple(head), 0.36),
             shot('walk', pick('walk', 'hop', 'swim'), 9, (1, -0.25, 0.1)), shot('run', pick('run', 'fly'), 5, (1, -0.25, 0.1)), shot('eat', pick('eat', 'drink'), 30, (1, -0.3, 0.12))]
    if SPECIES[name].get('split'):
        hide([SPECIES[name]['split']['name']], True); paths[1] = shot('variant', None, 1, (0.5, -1, 0.5), tuple(head), 0.3); hide([SPECIES[name]['split']['name']], False)
    from PIL import Image
    ims = [Image.open(p).convert('RGB') for p in paths]; W, Hh = ims[0].size; sh = Image.new('RGB', (W * 3, Hh * 2))
    for i, im in enumerate(ims): sh.paste(im, ((i % 3) * W, (i // 3) * Hh))
    sh.save(os.path.join(CACHE, 'previews', name + '_scan_sheet.png')); log('aperçus', name)


def overlay(name, tag, a, b):
    """Superposition de contrôle : le maillage du jeu en rouge, le modèle source en vert (jaune = recouvrement)."""
    from PIL import Image
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.render.resolution_x = 560; sc.render.resolution_y = 400; sc.render.film_transparent = True
    cam = bpy.data.objects.new('ocam', bpy.data.cameras.new('ocam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
    em = bpy.data.materials.new('flat'); em.use_nodes = True; nt = em.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    P = np.vstack([P_of(a), P_of(b)]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; ext = float((hi - lo).max()) * 1.08; cam.data.ortho_scale = ext
    hidden = {x: x.hide_render for x in bpy.data.objects}; tiles = []
    for d in ((1, 0, 0), (0, 0, 1), (0, -1, 0)):
        cam.location = Vector(c) + Vector(d) * 20; cam.rotation_euler = (-Vector(d)).to_track_quat('-Z', 'Y').to_euler(); lay = []
        for keep in (a, b):
            for x in bpy.data.objects: x.hide_render = x not in (keep, cam)
            bpy.context.view_layer.material_override = em; sc.render.filepath = os.path.join(CACHE, 'previews', '_ov.png'); bpy.ops.render.render(write_still=True)
            lay.append(np.array(Image.open(sc.render.filepath).convert('RGBA'))[:, :, 3])
        tiles.append(np.dstack([lay[0], lay[1], np.zeros_like(lay[0])]))
    bpy.context.view_layer.material_override = None; sc.render.film_transparent = False
    for x, h in hidden.items(): x.hide_render = h
    bpy.data.objects.remove(cam, do_unlink=True)
    Image.fromarray(np.hstack(tiles)).save(os.path.join(CACHE, 'previews', '%s_overlay_%s.png' % (name, tag))); log('superposition', tag)


def build(name):
    cfg = SPECIES[name]; os.makedirs(os.path.join(CACHE, 'previews'), exist_ok=True)
    if cfg.get('mode') == 'blob': return build_blob(name, cfg)
    arm, meshes = load_game(name)
    body = meshes.get(cfg['body']) if cfg.get('body') else max(meshes.values(), key=lambda o: len(o.data.vertices))
    old_mat = body.data.materials[0]; mat_name = old_mat.name; bname = body.name
    for m in list(bpy.data.materials): m.name = m.name + '_old'          # les noms d'origine sont repris par les nouveaux matériaux
    for n in cfg.get('drop', []):                                       # pièces refaites à partir du modèle source
        if n in meshes: bpy.data.objects.remove(meshes.pop(n), do_unlink=True)
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    crest = not cfg.get('split'); G = analyse(sample(body), name + ' (jeu)', crest)
    hi = load_scan(cfg)
    # Axe du corps sur l'axe y, puis mise à l'échelle d'ensemble : même hauteur de dos, pieds au sol, milieu des appuis aligné.
    hi.matrix_world = align_matrix(sample(hi, 40000)); activate(hi); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    S0 = analyse(sample(hi), name + ' (source)', crest); s = cfg.get('scale', 1.0) * G['H'] / S0['H']
    M = Matrix.Translation((0, (G['yf'] + G['yh']) / 2 - s * (S0['yf'] + S0['yh']) / 2, G['z0'] - s * S0['z0'])) @ Matrix.Scale(s, 4)
    hi.matrix_world = M; activate(hi); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if cfg.get('pre'):
        P = P_of(hi)
        for op in cfg['pre']: P = bend(P, op)
        set_P(hi, P)
    log(name, 'échelle %.3f' % s, 'triangles source', tri_count(hi))
    if '--overlay' in sys.argv: overlay(name, 'avant', body, hi)
    # Maillage léger + dépliage + recuit des textures.
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = 'scan_low'; bpy.context.scene.collection.objects.link(lo); activate(lo)
    while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
    # Surface légère : reconstruction en volume (une seule peau fermée et propre), lissage léger, puis réduction. Le relief fin
    # (mèches, plumes) revient par la carte de relief ; une surface lisse se déplie en grandes cartes de texture.
    m = lo.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = max(lo.dimensions) / cfg.get('voxels', 420); m.adaptivity = 0.0; m.use_smooth_shade = True; bpy.ops.object.modifier_apply(modifier='r')
    m = lo.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = cfg.get('smooth', 5); bpy.ops.object.modifier_apply(modifier='s')
    d = lo.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, cfg['tris'] / tri_count(lo)); bpy.ops.object.modifier_apply(modifier='d')
    log('dépliage', unwrap(lo, 1024), '-', tri_count(lo), 'triangles')
    for p in lo.data.polygons: p.use_smooth = True
    imgs = bake_textures(hi, lo, name, 1024, cfg.get('tint'))
    S = analyse(sample(hi), name + ' (source)', crest)
    bpy.data.objects.remove(hi, do_unlink=True)
    # Calage sur le squelette du jeu.
    keys = [k for k in G['lm'] if k in S['lm']]; src = np.array([S['lm'][k] for k in keys]); dst = np.array([G['lm'][k] for k in keys])
    # La tête garde la forme du modèle source : ses repères sont déplacés d'un seul bloc (rotation + translation ajustées sur ceux du jeu).
    hk = [i for i, k in enumerate(keys) if k == 'nose' or (k.split('_')[0] in ('throat', 'crest') and float(k.split('_')[1]) >= cfg.get('head_from', 0.6))]
    if len(hk) >= 3:
        A, B = src[hk], dst[hk]; ca, cb = A.mean(0), B.mean(0); U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb)); d = np.sign(np.linalg.det(Vt.T @ U.T))
        R = Vt.T @ np.diag([1, 1, d]) @ U.T; dst[hk] = (A - ca) @ R.T + cb
    for a, b in cfg.get('pairs', []): src = np.vstack([src, a]); dst = np.vstack([dst, b])
    if '--landmarks' in sys.argv:
        for k, a, b in zip(keys, src, dst): print('   %-16s %s -> %s' % (k, np.round(a, 3), np.round(b, 3)))
    err = np.linalg.norm(src - dst, axis=1); log('repères', len(src), 'écart moyen %.3f m, max %.3f m (%s)' % (err.mean(), err.max(), (keys + ['manuel'] * 99)[int(err.argmax())]))
    warp = tps(src, dst, cfg.get('lam', 0.02) * G['H']); set_P(lo, warp(P_of(lo)))
    if '--overlay' in sys.argv: overlay(name, 'apres', body, lo)
    transfer_weights(body, lo, arm, cfg.get('wsmooth', 2))
    lo.data.materials.clear(); lo.data.materials.append(coat_material(mat_name, imgs, old_mat, cfg.get('normal', 1.0)))
    extras = []
    if cfg.get('split'):
        top = split_thin(lo, arm, cfg)
        if top:
            m2 = lo.data.materials[0].copy(); m2.name = cfg['split']['mat']; pb = m2.node_tree.nodes.get('Principled BSDF')
            pb.inputs['Roughness'].default_value = 0.58                # l'os est plus lisse que le poil
            top.data.materials.append(m2); bind(top, arm); extras.append(top)
    bind(lo, arm)
    keep = [o for n, o in meshes.items() if o != body]
    bpy.data.objects.remove(body, do_unlink=True)
    lo.name = bname; lo.data.name = bname
    Pl = P_of(lo); bb = (Pl.min(0), Pl.max(0))
    if '--no-export' not in sys.argv:
        rep = export(name, arm, [lo] + extras + keep); sheet_update(name, cfg, rep, bb)
    if '--previews' in sys.argv: previews(name, arm, [lo] + extras + keep, bb)
    log(name, 'terminé')


def build_blob(name, cfg):
    arm, meshes = load_game(name); body = meshes.get(cfg['body']) if cfg.get('body') else max(meshes.values(), key=lambda o: len(o.data.vertices))
    old_mat = body.data.materials[0]; mat_name = old_mat.name; bname = body.name; arm.data.pose_position = 'REST'; bpy.context.view_layer.update(); extras = []
    for m in list(bpy.data.materials): m.name = m.name + '_old'          # les noms d'origine sont repris par les nouveaux matériaux
    if cfg.get('wings'): extras.append(split_by_bones(body, cfg['wings'], cfg['keep_as']))
    G = analyse_blob(sample(body), cfg.get('head_u', 0.3))
    hi = load_scan(cfg); lo = hi.copy(); lo.data = hi.data.copy(); lo.name = 'scan_low'; bpy.context.scene.collection.objects.link(lo); activate(lo)
    while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
    m = lo.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = max(lo.dimensions) / cfg.get('voxels', 420); m.adaptivity = 0.0; m.use_smooth_shade = True; bpy.ops.object.modifier_apply(modifier='r')
    m = lo.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = cfg.get('smooth', 5); bpy.ops.object.modifier_apply(modifier='s')
    if cfg.get('legs'): cut_legs(lo)
    d = lo.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, cfg['tris'] / tri_count(lo)); bpy.ops.object.modifier_apply(modifier='d')
    log('dépliage', unwrap(lo, 1024), '-', tri_count(lo), 'triangles')
    for p in lo.data.polygons: p.use_smooth = True
    imgs = bake_textures(hi, lo, name, 1024, cfg.get('tint')); bpy.data.objects.remove(hi, do_unlink=True)
    # Pose (penché en avant, tête relevée...) en coordonnées du modèle source, puis mise à l'échelle sur la longueur du corps.
    P = P_of(lo)
    if cfg.get('pre'): P = prepose(P, cfg['pre'])
    S0 = analyse_blob(P, cfg.get('head_u', 0.3)); s = cfg.get('scale', 1.0) * G['L'] / S0['L']
    P = P * s + np.array([0.0, G['y0'] - s * S0['y0'], G['zmin'] - s * S0['zmin']]); set_P(lo, P)
    if '--overlay' in sys.argv: overlay(name, 'avant', body, lo)
    S = analyse_blob(sample(lo), cfg.get('head_u', 0.3)); fit = cfg.get('fit'); keys = [k for k in G['lm'] if k in S['lm']]; src = np.array([S['lm'][k] for k in keys]); dst = np.array([G['lm'][k] for k in keys])
    if fit:                                                            # familles non calées : elles suivent le ventre de leur tranche, le volume du modèle source est gardé
        for i, k in enumerate(keys):
            fam, b = k.split('_')[0], 'bottom_' + k.split('_')[-1]
            if fam in ('side', 'top') and fam not in fit and b in G['lm'] and b in S['lm']: dst[i] = src[i] + (G['lm'][b] - S['lm'][b])
    hk = [i for i, k in enumerate(keys) if k.startswith('head_')]
    if len(hk) >= 4:                                                   # la tête garde sa forme : déplacée d'un bloc
        A, B = src[hk], dst[hk]; ca, cb = A.mean(0), B.mean(0); U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb)); dd = np.sign(np.linalg.det(Vt.T @ U.T))
        R = Vt.T @ np.diag([1, 1, dd]) @ U.T; dst[hk] = (A - ca) @ R.T + cb
    if '--landmarks' in sys.argv:
        for k, a, b in zip(keys, src, dst): print('   %-14s %s -> %s' % (k, np.round(a, 3), np.round(b, 3)))
    err = np.linalg.norm(src - dst, axis=1); log('repères', len(src), 'écart moyen %.3f m, max %.3f m (%s)' % (err.mean(), err.max(), keys[int(err.argmax())]))
    set_P(lo, tps(src, dst, cfg.get('lam', 0.03) * G['L'])(P_of(lo)))
    if '--overlay' in sys.argv: overlay(name, 'apres', body, lo)
    transfer_weights(body, lo, arm, cfg.get('wsmooth', 2))
    if cfg.get('wings'):                                               # le corps ne suit pas les os des ailes
        gi = [g.index for g in lo.vertex_groups if cfg['wings'] in g.name]
        for v in lo.data.vertices:
            gs = [(g.group, g.weight) for g in v.groups]; rest = sum(w for i, w in gs if i not in gi)
            for i, w in gs:
                if i in gi: lo.vertex_groups[i].remove([v.index])
                elif rest > 0: lo.vertex_groups[i].add([v.index], w / rest, 'REPLACE')
            if rest <= 0: lo.vertex_groups['chest' if 'chest' in lo.vertex_groups else 0].add([v.index], 1.0, 'REPLACE')
    lo.data.materials.clear(); lo.data.materials.append(coat_material(mat_name, imgs, old_mat, cfg.get('normal', 1.0))); bind(lo, arm)
    keep = [o for n, o in meshes.items() if o != body]
    if cfg.get('hen'):                                                 # matériau de la variante : même dépliage, texture reteintée
        hm = coat_material(cfg['hen'], dict(base=hen_texture(imgs['base'], name + '_scan_hen'), normal=imgs['normal']), old_mat, cfg.get('normal', 1.0))
        for o in keep:
            for i, mt in enumerate(o.data.materials):
                if mt and mt.name.startswith(cfg['hen']) and mt != hm: o.data.materials[i] = hm
    bpy.data.objects.remove(body, do_unlink=True); lo.name = bname; lo.data.name = bname
    Pl = P_of(lo); bb = (Pl.min(0), Pl.max(0))
    if '--no-export' not in sys.argv: sheet_update(name, cfg, export(name, arm, [lo] + extras + keep), bb)
    if '--previews' in sys.argv: previews(name, arm, [lo] + extras + keep, bb)
    log(name, 'terminé')


def sheet_update(name, cfg, rep, bb):
    p = os.path.join(ASSETS, name + '.json'); sh = json.load(open(p))
    gl = lambda v: [round(float(v[0]), 3), round(float(v[2]), 3), round(float(-v[1]), 3)]
    if 'triangles' in sh: sh['triangles'] = rep['triangles']; sh['file_kb'] = rep['ko']
    if isinstance(sh.get('budget'), dict) and 'triangles' in sh['budget']: sh['budget']['triangles'] = rep['triangles']; sh['budget']['kB'] = rep['ko']
    if 'bbox_min' in sh:
        a, b = gl(bb[0]), gl(bb[1]); sh['bbox_min'] = [min(a[i], b[i]) for i in range(3)]; sh['bbox_max'] = [max(a[i], b[i]) for i in range(3)]
    sh['skin_source'] = dict(model='Grab3D « %s »' % cfg['title'], url='https://grab3d.com/dl/%s/%s-light.glb' % (cfg['scan'], cfg['scan']), license='CC0 1.0',
                             process='tools/blender/scan_animal.py : allègement, recuit des textures, calage sur le squelette du jeu')
    json.dump(sh, open(p, 'w'), indent=1, ensure_ascii=False); log('fiche', name + '.json')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for n in (list(SPECIES) if args[0] == 'all' else args): build(n)
