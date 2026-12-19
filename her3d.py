"""Her Telden TV 3D sahne kütüphanesi (Blender bpy, ücretsiz CC0 varlıklar).

Kullanım (python3 içinde):
    import her3d as h
    h.sifirla()
    usta = h.usta()                      # kanal ustası (sarı baret, lacivert tulum)
    h.zemin(); h.isik(); h.gokyuzu()
    h.koy('nature/CommonTree_1', (3,2,0), olcek=1.2)
    h.oynat(usta, [('Walk_Loop',0,60), ('Fixing_Kneeling',60,150)])
    h.kamera((0,-7,2.2),(0,0,1))
    h.render_kare(30,'/tmp/k.png')
"""
import bpy, math, os, glob, mathutils

VARLIK = os.environ.get('HER3D_VARLIK', '/home/claude/varlik3d')
UAL = [f'{VARLIK}/quaternius/UAL1.glb', f'{VARLIK}/quaternius/UAL2.glb']

RENK = {
    'lacivert': (0.035, 0.045, 0.16), 'mor': (0.22, 0.09, 0.45), 'sari': (1.0, 0.72, 0.02),
    'ten': (0.86, 0.48, 0.30), 'bot': (0.12, 0.07, 0.04), 'beyaz': (0.95, 0.95, 0.95),
    'siyah': (0.01, 0.01, 0.01), 'biyik': (0.10, 0.06, 0.03), 'cim': (0.16, 0.42, 0.08),
}


def mat(ad, renk, puruz=0.55, metal=0.0):
    m = bpy.data.materials.get(ad) or bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    c = RENK.get(renk, renk) if isinstance(renk, str) else renk
    b.inputs['Base Color'].default_value = (*c[:3], 1)
    b.inputs['Roughness'].default_value = puruz
    b.inputs['Metallic'].default_value = metal
    return m


def sifirla(gen=1080, yuk=1920, fps=30):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y, s.render.fps = gen, yuk, fps
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 8
    s.render.use_persistent_data = True
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.view_settings.view_transform = 'AgX'
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    return s


# ---------------------------------------------------------------- karakter
def _ual_aksiyonlar():
    """UAL1+UAL2 animasyonlarını bir kez yükler (aynı iskelet)."""
    if bpy.data.actions.get('Walk_Loop'):
        return
    onceki = set(bpy.data.actions)
    for i, f in enumerate(UAL):
        once = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f)
        yeni = set(bpy.data.objects) - once
        if i == 0:
            continue  # ilk dosyanın iskeleti/mesh'i usta() içinde kullanılır
        for o in yeni:  # ikinci dosyanın sadece aksiyonları lazım
            bpy.data.objects.remove(o, do_unlink=True)
    for a in bpy.data.actions:
        if a not in onceki:
            a['her3d_ual'] = True


def _ual_adlari():
    return {a.name for a in bpy.data.actions if a.get('her3d_ual')}


def _baskin_grup(ob, v):
    best, w = None, 0
    for g in v.groups:
        if g.weight > w:
            best, w = ob.vertex_groups[g.group].name, g.weight
    return best or ''


STILLER = {
    # govde: alt (pantolon/etek/tulum), ust (gomlek/ceket), kol, ten, ayakkabi | kafa aksesuarlari
    'usta':   dict(alt='lacivert', ust='lacivert', kol='mor', ten='ten', bot='bot', kafa=['baret'], biyik='biyik', sac=None, tombul=0.028),
    'baba':   dict(alt=(0.18, 0.16, 0.14), ust=(0.42, 0.30, 0.18), kol=(0.42, 0.30, 0.18), ten='ten', bot='bot', kafa=['kasket'], biyik=(0.55, 0.55, 0.55), sac=(0.6, 0.6, 0.6), tombul=0.04),
    'teyze1': dict(alt=(0.35, 0.05, 0.12), ust=(0.55, 0.15, 0.25), kol=(0.55, 0.15, 0.25), ten='ten', bot=(0.1, 0.1, 0.1), kafa=['basortusu'], ortu=(0.95, 0.85, 0.3), etek=True, biyik=None, sac=None, tombul=0.05),
    'teyze2': dict(alt=(0.08, 0.2, 0.35), ust=(0.15, 0.45, 0.55), kol=(0.15, 0.45, 0.55), ten='ten', bot=(0.1, 0.1, 0.1), kafa=['basortusu'], ortu=(0.92, 0.92, 0.92), etek=True, biyik=None, sac=None, tombul=0.05),
    'teyze3': dict(alt=(0.2, 0.3, 0.1), ust=(0.45, 0.55, 0.2), kol=(0.45, 0.55, 0.2), ten='ten', bot=(0.1, 0.1, 0.1), kafa=['basortusu'], ortu=(0.75, 0.3, 0.55), etek=True, biyik=None, sac=None, tombul=0.05),
    'genc1':  dict(alt=(0.1, 0.12, 0.25), ust=(0.85, 0.25, 0.15), kol=(0.85, 0.25, 0.15), ten='ten', bot=(0.9, 0.9, 0.9), kafa=[], biyik=None, sac=(0.08, 0.05, 0.03), tombul=0.025),
    'genc2':  dict(alt=(0.25, 0.22, 0.18), ust=(0.15, 0.4, 0.75), kol=(0.15, 0.4, 0.75), ten=(0.78, 0.5, 0.33), bot=(0.15, 0.15, 0.15), kafa=['bere'], bere=(0.2, 0.55, 0.3), biyik=None, sakal=(0.08, 0.05, 0.03), sac=None, tombul=0.03),
    'genc3':  dict(alt=(0.12, 0.12, 0.12), ust=(0.95, 0.75, 0.1), kol=(0.95, 0.75, 0.1), ten='ten', bot=(0.6, 0.1, 0.1), kafa=[], biyik=None, sac=(0.3, 0.15, 0.05), tombul=0.03),
    'berber': dict(alt=(0.12, 0.12, 0.14), ust=(0.95, 0.95, 0.95), kol=(0.95, 0.95, 0.95), ten='ten', bot=(0.1, 0.1, 0.1), kafa=[], biyik='biyik', sac=(0.06, 0.04, 0.03), tombul=0.03),
    'dadas':  dict(alt=(0.12, 0.12, 0.12), ust=(0.1, 0.1, 0.1), kol=(0.1, 0.1, 0.1), ten='ten', bot=(0.06, 0.06, 0.06), kafa=[], biyik=(0.05, 0.03, 0.02), biyik_buyuk=True, sac=(0.05, 0.03, 0.02), tombul=0.035),
    'alman':  dict(alt=(0.3, 0.25, 0.2), ust=(0.25, 0.45, 0.3), kol=(0.25, 0.45, 0.3), ten=(0.95, 0.68, 0.55), bot=(0.3, 0.18, 0.08), kafa=['sapka'], sapka=(0.25, 0.35, 0.2), biyik=None, sac=(0.95, 0.8, 0.35), tombul=0.03),
    'hoca':   dict(alt=(0.92, 0.92, 0.9), ust=(0.92, 0.92, 0.9), kol=(0.92, 0.92, 0.9), ten='ten', bot=(0.1, 0.1, 0.1), kafa=['takke'], biyik=(0.92, 0.92, 0.92), sakal=(0.92, 0.92, 0.92), sac=None, tombul=0.035),
}

_SABLON = {}


def _sablon():
    """Mannequin iskelet + gövdeyi bir kez yükler; sonraki karakterler bunun kopyasıdır."""
    if 'arm' in _SABLON:
        return _SABLON['arm'], _SABLON['govde']
    once = set(bpy.data.objects)
    _ual_aksiyonlar()
    yeni = [o for o in bpy.data.objects if o not in once]
    arm = next(o for o in yeni if o.type == 'ARMATURE')
    for o in yeni:
        if o.type == 'MESH' and o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o, do_unlink=True)
    govde = next(o for o in arm.children if o.type == 'MESH')
    if arm.animation_data:
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
    arm.name, govde.name = '_sablon', '_sablon_govde'
    arm.hide_render = govde.hide_render = True
    arm.hide_viewport = govde.hide_viewport = True
    _SABLON['arm'], _SABLON['govde'] = arm, govde
    return arm, govde


def kontur_mat():
    m = bpy.data.materials.get('kontur')
    if m: return m
    m = bpy.data.materials.new('kontur'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
    geo = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.01, 0.01, 0.03, 1)
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])  # ön yüz siyah, arka yüz şeffaf
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def kontur(ob=None, kalinlik=1.8):
    """Çizgi film konturu: Freestyle (sahne genelinde siluet + sınır çizgileri)."""
    sc = bpy.context.scene
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = kalinlik * sc.render.resolution_x / 1080
    vl = bpy.context.view_layer
    ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new('cizgi')
    ls.select_by_visibility = True
    ls.select_silhouette = True; ls.select_border = False; ls.select_crease = False; ls.select_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new('cizgi')
    ls.linestyle.color = (0.02, 0.02, 0.06)
    ls.linestyle.thickness = kalinlik


def karakter(ad, stil='usta', konum=(0, 0, 0), yon=0.0, boy=1.0, K=1.0, cizgi=True):
    """Oyuncak karakter. stil: STILLER anahtarı veya sözlük. Yüzü yon=0'da -Y'ye bakar."""
    S = dict(STILLER[stil]) if isinstance(stil, str) else dict(stil)
    sa, sg = _sablon()
    arm = sa.copy(); arm.data = sa.data.copy(); arm.name = ad
    govde = sg.copy(); govde.data = sg.data.copy(); govde.name = ad + '_govde'
    for o in (arm, govde):
        bpy.context.scene.collection.objects.link(o)
        o.hide_render = o.hide_viewport = False
    govde.parent = arm
    for md in govde.modifiers:
        if md.type == 'ARMATURE': md.object = arm
    arm.animation_data_clear()
    arm.location, arm.rotation_euler, arm.scale = konum, (0, 0, yon), (boy,) * 3
    on = ad + '_'
    mats = {'alt': mat(on + 'alt', S['alt'], .75), 'ust': mat(on + 'ust', S['ust'], .7), 'kol': mat(on + 'kol', S['kol'], .7),
            'ten': mat(on + 'ten', S['ten'], .45), 'bot': mat(on + 'bot', S['bot'], .5)}
    govde.data.materials.clear(); sira = list(mats)
    for m in mats.values(): govde.data.materials.append(m)

    def bolge(g):
        if g.startswith(('hand', 'index', 'middle', 'pinky', 'ring', 'thumb', 'Head')): return 'ten'
        if g.startswith(('foot', 'ball')): return 'bot'
        if g.startswith(('upperarm', 'lowerarm')): return 'kol'
        if g.startswith(('spine', 'clavicle', 'neck')): return 'ust'
        return 'alt'
    vb = [bolge(_baskin_grup(govde, v)) for v in govde.data.vertices]
    for p in govde.data.polygons:
        ss = [vb[i] for i in p.vertices]
        p.material_index = sira.index(max(set(ss), key=ss.count))
    d = govde.modifiers.new('tombul', 'DISPLACE'); d.strength = S.get('tombul', 0.03); d.mid_level = 0
    arm.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    O = arm.matrix_world
    parcalar = []

    def ekle(ob, m, kemik='Head'):
        ob.data.materials.append(m)
        for p in ob.data.polygons: p.use_smooth = True
        mw = ob.matrix_world.copy()
        ob.parent, ob.parent_type, ob.parent_bone = arm, 'BONE', kemik
        bpy.context.view_layer.update(); ob.matrix_world = mw
        parcalar.append(ob)
        return ob

    def L(x, y, z): return O @ mathutils.Vector((x, y, z))

    def kure(r, loc, sc=(1, 1, 1), m=None, nm='parca', kemik='Head', seg=32):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
        o = bpy.context.object; o.name = on + nm; o.scale = sc
        return ekle(o, m, kemik)

    def yarim(r, loc, sc, m, nm, alt=-0.005):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=40, ring_count=20)
        o = bpy.context.object; o.name = on + nm
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < alt * r / 0.18], context='VERTS')
        bm.to_mesh(o.data); bm.free(); o.scale = sc
        return ekle(o, m)

    ten = mats['ten']
    kure(0.165 * K, L(0, -0.005, 1.71), (1, 0.95, 1.05), ten, 'kafa', seg=40)
    kure(0.035 * K, L(0, -0.165 * K, 1.69), m=ten, nm='burun')
    gozler = []
    for x in (-0.058, 0.058):
        g1 = kure(0.04 * K, L(x * K, -0.128 * K, 1.74), m=mat('gozak', 'beyaz', .2), nm='gozak')
        g2 = kure(0.022 * K, L(x * K, -0.16 * K, 1.735), m=mat('goz', 'siyah', .15), nm='goz')
        gozler += [g1, g2]
    agiz = kure(0.034 * K, L(0, -0.155 * K, 1.612), (1.35, 0.55, 0.25), mat('agiz', (0.25, 0.03, 0.04), .5), 'agiz')
    kaslar = []
    kas_r = S.get('kas') or S.get('sac') or S.get('biyik') or (0.12, 0.07, 0.04)
    if isinstance(kas_r, str): kas_r = RENK.get(kas_r, (0.12, 0.07, 0.04))
    for x in (-0.058, 0.058):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012 * K, depth=0.075 * K, location=L(x * K, -0.15 * K, 1.795), rotation=(0, math.pi / 2, 0))
        kb = bpy.context.object; kb.name = on + 'kas'; ekle(kb, mat(on + 'kas', kas_r, .8)); kaslar.append(kb)
    if S.get('biyik'):
        bs = (3.0, 0.8, 0.75) if S.get('biyik_buyuk') else (2.4, 0.7, 0.6)
        kure(0.04 * K, L(0, -0.158 * K, 1.655), bs, mat(on + 'biyik', S['biyik'], .85), 'biyik')
    if S.get('sakal'):
        kure(0.13 * K, L(0, -0.06 * K, 1.6), (1.05, 0.9, 0.85), mat(on + 'sakal', S['sakal'], .9), 'sakal')
    if S.get('sac'):
        yarim(0.172 * K, L(0, 0.01, 1.725), (1.0, 1.0, 0.95), mat(on + 'sac', S['sac'], .8), 'sac')
    sari = mat('baret', 'sari', .28)
    for k in S.get('kafa', []):
        if k == 'baret':
            yarim(0.18 * K, L(0, 0, 1.765), (1.0, 1.05, 0.82), sari, 'baret')
            bpy.ops.mesh.primitive_cylinder_add(radius=0.2 * K, depth=0.018, location=L(0, -0.03 * K, 1.765), vertices=48)
            o = bpy.context.object; o.scale = (1.0, 1.15, 1.0); ekle(o, sari)
            kure(0.04 * K, L(0, 0, 1.765 + 0.135 * K), (0.7, 4.2, 0.9), sari, 'sirt')
        elif k == 'kasket':
            km = mat(on + 'kasket', (0.25, 0.22, 0.2), .9)
            yarim(0.178 * K, L(0, 0.01, 1.76), (1.03, 1.08, 0.6), km, 'kasket')
            bpy.ops.mesh.primitive_cylinder_add(radius=0.12 * K, depth=0.014, location=L(0, -0.15 * K, 1.775), vertices=32)
            o = bpy.context.object; o.name = on + 'siper'; o.scale = (1.15, 0.75, 1.0); ekle(o, km)
        elif k == 'basortusu':
            om = mat(on + 'ortu', S.get('ortu', (0.9, 0.9, 0.9)), .8)
            o = kure(0.188 * K, L(0, 0.025, 1.715), (1.04, 1.0, 1.08), om, 'ortu', seg=40)
            import bmesh  # yüz açıklığı: önden oval kesik
            bm = bmesh.new(); bm.from_mesh(o.data)
            r = 0.188 * K
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.35 * r and (v.co.x ** 2 / (0.8 * r) ** 2 + (v.co.z + 0.05 * r) ** 2 / (0.75 * r) ** 2) < 1], context='VERTS')
            bm.to_mesh(o.data); bm.free()
            kure(0.11 * K, L(0, 0.06, 1.52), (1.5, 1.2, 0.9), om, 'ortu_alt')
        elif k == 'takke':
            yarim(0.17 * K, L(0, 0.01, 1.77), (1.0, 1.0, 0.55), mat('takke', 'beyaz', .9), 'takke')
        elif k == 'bere':
            yarim(0.178 * K, L(0, 0.02, 1.75), (1.02, 1.05, 0.9), mat(on + 'bere', S.get('bere', (0.3, 0.3, 0.6)), .95), 'bere')
        elif k == 'sapka':
            sm = mat(on + 'sapka', S.get('sapka', (0.3, 0.3, 0.2)), .8)
            yarim(0.15 * K, L(0, 0.01, 1.79), (1.0, 1.0, 0.9), sm, 'sapka')
            bpy.ops.mesh.primitive_cylinder_add(radius=0.25 * K, depth=0.015, location=L(0, 0.01, 1.79), vertices=48)
            ekle(bpy.context.object, sm)
    if S.get('etek'):
        bpy.ops.mesh.primitive_cone_add(radius1=0.36, radius2=0.2, depth=0.78, location=L(0, 0, 0.62), vertices=40)
        o = bpy.context.object; o.name = on + 'etek'; ekle(o, mats['alt'], kemik='pelvis')
    arm.data.pose_position = 'POSE'
    if cizgi:
        kontur()
    arm['agiz'] = agiz.name
    arm['kaslar'] = [k.name for k in kaslar]
    arm['gozler'] = [g.name for g in gozler]
    return arm


def usta(ad='Usta', konum=(0, 0, 0), yon=0.0, buyuk_kafa=1.0):
    return karakter(ad, 'usta', konum, yon, K=buyuk_kafa)


def konus(arm, ses_egri, fps, k1=None, k2=None, kaydir=0):
    """Ağız: ses_egri[i] (0..1, kare başına) -> ağız açıklığı. k1..k2 dışında kapalı."""
    a = bpy.data.objects[arm['agiz']]
    if 'z0' not in a: a['z0'] = a.scale.z
    z0 = a['z0']
    n = len(ses_egri)
    k1 = 0 if k1 is None else k1; k2 = n - 1 if k2 is None else k2
    onceki = None
    for f in range(max(0, k1 - 1), min(n, k2 + 2), 2):
        v = float(ses_egri[f]) if k1 <= f <= k2 else 0.0
        z = z0 * (0.7 + 1.5 * v)
        if onceki is not None and abs(z - onceki) < 0.02 * z0 * 10: continue
        a.scale.z = z; a.keyframe_insert('scale', index=2, frame=f + kaydir); onceki = z


def kas(arm, k1, k2, mod='kizgin', gecis=4):
    """Kaş ifadesi: 'kizgin' (içe çatık) veya 'saskin' (yukarı). k1-k2 arası."""
    for i, n in enumerate(arm['kaslar']):
        o = bpy.data.objects[n]
        r0, z0 = o.rotation_euler.copy(), o.location.z
        isaret = -1 if i == 0 else 1
        for f, aktif in ((k1 - gecis, False), (k1, True), (k2, True), (k2 + gecis, False)):
            o.rotation_euler = r0.copy()
            o.location.z = z0
            if aktif:
                if mod == 'kizgin':
                    o.rotation_euler.rotate_axis('Y', isaret * 0.45)
                else:
                    o.location.z = z0 + 0.025
            o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('location', frame=f)
        o.rotation_euler, o.location.z = r0, z0


def goz_kirp(arm, k1, k2, aralik=95, tohum=0):
    import random
    r = random.Random(tohum + hash(arm.name) % 1000)
    f = k1 + r.randint(10, aralik)
    gz = [bpy.data.objects[n] for n in arm['gozler']]
    while f < k2:
        for g in gz:
            sz = g.scale.z
            for df, v in ((0, sz), (2, sz * 0.08), (4, sz)):
                g.scale.z = v; g.keyframe_insert('scale', index=2, frame=f + df)
            g.scale.z = sz
        f += r.randint(int(aralik * 0.6), int(aralik * 1.4))


def oynat(arm, parcalar, karisim=6):
    """parcalar: [(aksiyon_adi, baslangic_kare, bitis_kare), ...] — döngü aksiyonları tekrar eder."""
    ad_ = arm.animation_data_create()
    for t in list(ad_.nla_tracks):
        if not t.name.startswith('her3d'): ad_.nla_tracks.remove(t)
    if ad_.action and ad_.action.name in _ual_adlari():
        ad_.action = None  # içe aktarıcının bıraktığı A_TPose vb.; yuru() konum anahtarları korunur
    tr = None
    for ad, b, e in parcalar:
        a = bpy.data.actions[ad]
        tr = ad_.nla_tracks.new(); tr.name = 'her3d_' + ad  # her parça üstteki yeni izde: geçişler üst üste binebilir
        st = tr.strips.new(ad, int(b), a)
        try: st.action_slot = a.slots[0]
        except Exception: pass
        uz = a.frame_range[1] - a.frame_range[0]
        st.repeat = max(1.0, (e - b) / max(uz, 1))
        st.frame_end = e
        st.blend_in = st.blend_out = min(karisim, (e - b) / 3)
        st.use_auto_blend = False
        st.extrapolation = 'HOLD_FORWARD' if (ad, b, e) == parcalar[-1] else 'NOTHING'
    return tr


def yuru(arm, a, b, k1, k2):
    """k1..k2 karelerinde a noktasından b noktasına yürüt (konum + yön)."""
    ax, ay = a[0], a[1]; bx, by = b[0], b[1]
    yon = math.atan2(bx - ax, -(by - ay))  # model -Y yönüne bakıyor
    arm.location = (ax, ay, 0); arm.rotation_euler.z = yon
    arm.keyframe_insert('location', frame=k1); arm.keyframe_insert('rotation_euler', frame=k1)
    arm.location = (bx, by, 0); arm.keyframe_insert('location', frame=k2)


# ---------------------------------------------------------------- dünya
_onbellek = {}


ESYA_RENK = {'darkwood': (0.28, 0.16, 0.08), 'darkbrown': (0.28, 0.16, 0.08), 'wood': (0.62, 0.40, 0.20),
             'sofa': (0.55, 0.12, 0.15), 'red': (0.75, 0.12, 0.10), 'green': (0.20, 0.55, 0.18), 'metal': (0.55, 0.55, 0.58),
             'top': (0.98, 0.92, 0.70), 'pages': (0.95, 0.93, 0.85), 'cover2': (0.15, 0.35, 0.7), 'cover3': (0.8, 0.6, 0.1),
             'cover4': (0.2, 0.55, 0.3), 'sheets': (0.92, 0.92, 0.95), 'white': (0.93, 0.93, 0.93), 'vase': (0.2, 0.4, 0.75)}


def _renklendir(obs, renkler=None):
    for o in obs:
        if o.type != 'MESH': continue
        for i, m in enumerate(o.data.materials):
            if not m: continue
            ad = m.name.split('.')[0].lower()
            r = (renkler or {}).get(ad) or ESYA_RENK.get(ad)
            if r is None: continue
            yeni = mat('esya_' + ad + ('_' + str(abs(hash(r)) % 997) if renkler else ''), r, .7)
            o.data.materials[i] = yeni


def koy(yol, konum=(0, 0, 0), olcek=1.0, don=0.0, renkler=None):
    """VARLIK altındaki .glb/.gltf/.fbx dosyasını koyar. yol: 'nature/CommonTree_1' gibi (uzantısız olabilir)."""
    adaylar = glob.glob(f'{VARLIK}/**/{yol}*', recursive=True)
    adaylar = [a for a in adaylar if a.lower().endswith(('.glb', '.gltf', '.fbx'))]
    if not adaylar:
        raise FileNotFoundError(yol)
    f = sorted(adaylar, key=len)[0]
    once = set(bpy.data.objects)
    if f.lower().endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=f)
    else:
        bpy.ops.import_scene.gltf(filepath=f)
    yeni = [o for o in bpy.data.objects if o not in once]
    kok = [o for o in yeni if o.parent is None]
    bpy.ops.object.empty_add(location=konum)
    e = bpy.context.object; e.name = 'koy_' + os.path.basename(yol)
    e.scale = (olcek,) * 3; e.rotation_euler.z = don
    for o in kok:
        o.parent = e
    if f.lower().endswith('.fbx'):
        _renklendir(yeni, renkler)
    return e


def zemin(boyut=60, renk='cim'):
    bpy.ops.mesh.primitive_plane_add(size=boyut)
    z = bpy.context.object; z.name = 'zemin'
    z.data.materials.append(mat('zemin', renk, .9))
    return z


def kutu(ad, konum, boyut, renk, puruz=.6):
    bpy.ops.mesh.primitive_cube_add(location=konum)
    o = bpy.context.object; o.name = ad; o.scale = [x / 2 for x in boyut]
    o.data.materials.append(mat(ad + '_m', renk, puruz))
    return o


def isik(guc=4.0, aci=(50, 0, 35)):
    bpy.ops.object.light_add(type='SUN', rotation=[math.radians(a) for a in aci])
    g = bpy.context.object; g.data.energy = guc; g.data.angle = math.radians(3)
    return g


def gokyuzu(ust=(0.35, 0.6, 0.95), guc=1.0):
    w = bpy.data.worlds.new('dunya'); bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*ust, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = guc


def kamera(konum, hedef, lens=32):
    bpy.ops.object.camera_add(location=konum)
    c = bpy.context.object; c.data.lens = lens
    bpy.context.scene.camera = c
    bak(c, hedef)
    return c


def bak(ob, hedef):
    d = mathutils.Vector(hedef) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def kamera_hareket(c, kareler):
    """kareler: [(kare, konum, hedef), ...]"""
    for f, k, h in kareler:
        c.location = k; bak(c, h)
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)


def render_kare(f, yol):
    s = bpy.context.scene; s.frame_set(f); s.render.filepath = yol
    bpy.ops.render.render(write_still=True)


def render_video(yol, k1, k2, kalite=92):
    """Kareleri JPEG olarak işler (bpy paketinde FFmpeg yok), sonra ffmpeg ile mp4 yapar."""
    import subprocess, tempfile, shutil
    s = bpy.context.scene
    d = tempfile.mkdtemp(prefix='kare_')
    s.frame_start, s.frame_end = k1, k2
    s.render.image_settings.file_format = 'JPEG'
    s.render.image_settings.quality = kalite
    s.render.filepath = d + '/k_'
    bpy.ops.render.render(animation=True)
    gecici = yol[:-4] + '.yarim.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(s.render.fps), '-start_number', str(k1),
                    '-i', d + '/k_%04d.jpg', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', gecici], check=True)
    os.replace(gecici, yol)
    shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------- yardımcı sahne parçaları
def oda(gen=8, der=7, yuk=3.2, duvar=(0.93, 0.86, 0.72), zemin_r=(0.55, 0.36, 0.2), merkez=(0, 0)):
    """Arka ve iki yan duvar + ahşap zemin + halı. Kamera -Y tarafında."""
    x0, y0 = merkez
    kutu('oda_zemin', (x0, y0, -0.05), (gen, der, 0.1), zemin_r, .8)
    kutu('oda_arka', (x0, y0 + der / 2, yuk / 2), (gen, 0.1, yuk), duvar, .9)
    kutu('oda_sol', (x0 - gen / 2, y0, yuk / 2), (0.1, der, yuk), duvar, .9)
    kutu('oda_sag', (x0 + gen / 2, y0, yuk / 2), (0.1, der, yuk), duvar, .9)
    kutu('oda_supurgelik', (x0, y0 + der / 2 - 0.06, 0.06), (gen, 0.03, 0.12), (0.4, 0.25, 0.12), .7)


def ekran_mat(ad='ekran'):
    """Emisyonlu TV ekranı; 'guc' anahtarlanabilir. Görüntü: soğuk mavi-beyaz kar gürültüsü."""
    m = bpy.data.materials.new(ad); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.45, 0.62, 0.85, 1); ramp.color_ramp.elements[1].color = (0.95, 0.97, 1, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs[0])
    em.inputs['Strength'].default_value = 2.0
    return m, em


def tv(konum=(0, -2, 0), yon=0.0):
    """Sehpa + televizyon; ekran +Y yönüne (kanepeye) bakar. Dönen: (ekran_emisyon_düğümü)."""
    bpy.ops.object.empty_add(location=konum); kok = bpy.context.object; kok.name = 'tv'; kok.rotation_euler.z = yon
    p = [kutu('tv_sehpa', (0, 0, 0.25), (1.6, 0.5, 0.5), (0.3, 0.18, 0.1), .6),
         kutu('tv_kasa', (0, 0, 0.95), (1.4, 0.1, 0.82), (0.06, 0.06, 0.07), .4)]
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.052, 0.95), rotation=(math.pi / 2, 0, 0))
    e = bpy.context.object; e.name = 'tv_ekran'; e.scale = (1.3, 0.72, 1)
    m, em = ekran_mat(); e.data.materials.append(m); p.append(e)
    for o in p: o.parent = kok
    return em


def araba(konum=(0, 0, 0), yon=0.0, renk=(0.75, 0.1, 0.1)):
    bpy.ops.object.empty_add(location=konum); kok = bpy.context.object; kok.name = 'araba'; kok.rotation_euler.z = yon
    p = [kutu('araba_govde', (0, 0, 0.55), (1.8, 3.6, 0.6), renk, .35),
         kutu('araba_kabin', (0, -0.2, 1.1), (1.6, 1.9, 0.55), renk, .35),
         kutu('araba_cam', (0, -1.16, 1.1), (1.45, 0.05, 0.45), (0.35, 0.5, 0.6), .1)]
    for x in (-0.85, 0.85):
        for y in (-1.15, 1.15):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.33, depth=0.25, location=(x, y, 0.33), rotation=(0, math.pi / 2, 0))
            t = bpy.context.object; t.data.materials.append(mat('teker', (0.03, 0.03, 0.03), .8)); p.append(t)
    for o in p: o.parent = kok
    return kok


def kar_yagisi(merkez, alan=(14, 10), yuk=7, adet=1500, k1=1, k2=1000):
    """Düşen kar taneleri (parçacık sistemi)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(merkez[0], merkez[1], yuk))
    em = bpy.context.object; em.name = 'kar_kaynak'; em.scale = (alan[0], alan[1], 1)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.025, subdivisions=1, location=(merkez[0], merkez[1], -50))
    tane = bpy.context.object; tane.name = 'kar_tane'; tane.data.materials.append(mat('kar', (1, 1, 1), .5))
    ps = em.modifiers.new('kar', 'PARTICLE_SYSTEM').particle_system.settings
    ps.count = adet; ps.frame_start = k1 - 200; ps.frame_end = k2; ps.lifetime = 260
    ps.render_type = 'OBJECT'; ps.instance_object = tane; ps.particle_size = 1; ps.size_random = 0.6
    ps.normal_factor = 0; ps.effector_weights.gravity = 0.03; ps.brownian_factor = 0.4
    em.show_instancer_for_render = False
    return em


def ele_ver(arm, ob, kemik='hand_r', ofset=(0, 0, 0), don=(0, 0, 0)):
    """Nesneyi kemiğin ucuna bağla. Nesnenin yerel ekseni kemiğe göre: ofset (m), don (radyan, XYZ)."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[kemik]
    Mb = arm.matrix_world @ pb.matrix @ mathutils.Matrix.Translation((0, pb.length, 0))
    ob.parent, ob.parent_type, ob.parent_bone = arm, 'BONE', kemik
    ob.matrix_parent_inverse = Mb.inverted()
    ob.matrix_basis = Mb @ mathutils.Matrix.Translation(ofset) @ mathutils.Euler(don).to_matrix().to_4x4()


def mikrofon(arm):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.22, location=(0, 0, 0))
    s = bpy.context.object; s.data.materials.append(mat('mik_sap', (0.05, 0.05, 0.05), .4))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(0, 0, 0.13))
    b = bpy.context.object; b.data.materials.append(mat('mik_bas', (0.35, 0.35, 0.38), .3)); b.parent = s
    ele_ver(arm, s, 'hand_r', (0, 0.02, 0.05))
    return s


def kesimler(liste):
    """liste: [(kare, kamera_objesi), ...] — kamera geçişleri (zaman çizelgesi işaretleri)."""
    sc = bpy.context.scene
    for i, (f, c) in enumerate(liste):
        mk = sc.timeline_markers.new(f'k{i}', frame=int(f)); mk.camera = c
    sc.camera = liste[0][1]


def kam(konum, hedef, lens=35, ad='kam'):
    bpy.ops.object.camera_add(location=konum)
    c = bpy.context.object; c.name = ad; c.data.lens = lens; bak(c, hedef)
    c.data.dof.use_dof = False
    return c


def kam_hareket(c, k1, k2, konum2, hedef2=None, hedef1=None):
    """k1'deki mevcut konumdan k2'de konum2'ye yumuşak kamera kayması (dolly)."""
    c.keyframe_insert('location', frame=k1); c.keyframe_insert('rotation_euler', frame=k1)
    c.location = konum2
    if hedef2: bak(c, hedef2)
    c.keyframe_insert('location', frame=k2); c.keyframe_insert('rotation_euler', frame=k2)


def bas_salla(arm, k1, k2, siddet=0.15, hiz=6):
    """Kafa kemiğine ek sallanma (sinir, inkar vb.) — NLA üstüne eklenen aksiyon."""
    pb = arm.pose.bones['Head']; pb.rotation_mode = 'XYZ'
    for f in range(k1, k2, 2):
        pb.rotation_euler.z = siddet * math.sin((f - k1) / hiz * 2 * math.pi) if f < k2 - 2 else 0
        pb.keyframe_insert('rotation_euler', index=2, frame=f)


# ---------------------------------------------------------------- Türkçe vizem (harften ağız şekli)
# (genişlik_x, açıklık_z) — karakterin dinlenik ağız ölçeğine göre çarpan
VIZEM = {
    'kapali': (1.0, 0.5), 'a': (1.15, 3.2), 'e': (1.25, 2.4), 'i': (1.35, 1.4), 'o': (0.72, 2.6), 'u': (0.62, 1.9),
    'f': (1.1, 0.9), 'sessiz': (1.0, 1.3), 'l': (1.05, 1.8),
}
_HARF = {**{c: 'a' for c in 'aâ'}, **{c: 'e' for c in 'e'}, **{c: 'i' for c in 'iıî'}, **{c: 'o' for c in 'oö'},
         **{c: 'u' for c in 'uüû'}, **{c: 'kapali' for c in 'mbp'}, **{c: 'f' for c in 'fv'}, **{c: 'l' for c in 'lrny'}}


def konus_kelime(arm, kelimeler, fps, t1=0.0, t2=1e9, guc=1.0):
    """kelimeler: [[kelime, bas_sn, bit_sn], ...]. Harfleri süreye yayar, her harfe ağız şekli verir."""
    a = bpy.data.objects[arm['agiz']]
    if 'z0' not in a: a['z0'] = a.scale.z
    if 'x0' not in a: a['x0'] = a.scale.x
    z0, x0 = a['z0'], a['x0']

    def anahtar(f, sekil):
        x, z = VIZEM[sekil]
        z = 0.5 + (z - 0.5) * guc
        a.scale.x = x0 * x; a.scale.z = z0 * z
        a.keyframe_insert('scale', index=0, frame=f); a.keyframe_insert('scale', index=2, frame=f)
    son = None
    for w, b, e in kelimeler:
        if b < t1 or b > t2: continue
        harfler = [c for c in w.lower() if c.isalpha()]
        if not harfler: continue
        if son is not None and b - son > 0.18:
            anahtar(int(round((son + 0.06) * fps)), 'kapali'); anahtar(int(round((b - 0.04) * fps)), 'kapali')
        adim = (e - b) / len(harfler)
        onceki_f = None
        for i, c in enumerate(harfler):
            f = int(round((b + adim * (i + 0.5)) * fps))
            if f == onceki_f: continue
            anahtar(f, _HARF.get(c, 'sessiz')); onceki_f = f
        son = e
    if son is not None:
        anahtar(int(round((son + 0.08) * fps)), 'kapali')


# ---------------------------------------------------------------- HDRI ışık ve PBR doku
def bul(desen):
    """VARLIK altında desene uyan ilk dosya (örn. 'polyhaven/hdri/*sky*')."""
    g = sorted(glob.glob(f'{VARLIK}/**/{desen}', recursive=True), key=len)
    return g[0] if g else None


def hdri(desen='*puresky*', guc=1.0, don=0.0):
    """Gökyüzü/iç mekân ışık haritası. Bulunamazsa düz gökyüzüne döner."""
    yol = bul(desen + '.hdr') or bul(desen)
    if not yol:
        print('HDRI bulunamadi:', desen); gokyuzu(); return None
    w = bpy.data.worlds.new('hdri'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(yol)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value[2] = don
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = guc
    return w


def doku_mat(ad, desen, olcek=1.0, renk_carp=None):
    """PBR malzeme: VARLIK altında '<desen>' klasöründeki diff/nor/rough haritalarını bağlar (Poly Haven veya ambientCG)."""
    m = bpy.data.materials.get('doku_' + ad)
    if m: return m
    kl = None
    for d in sorted(glob.glob(f'{VARLIK}/**/{desen}', recursive=True), key=len):
        if os.path.isdir(d): kl = d; break
    if not kl:
        print('doku bulunamadi:', desen); return mat('doku_' + ad, renk_carp or (0.6, 0.6, 0.6))
    dos = os.listdir(kl)
    sec = lambda *k: next((os.path.join(kl, f) for f in dos if any(x in f.lower() for x in k) and f.lower().endswith(('.jpg', '.png'))), None)
    m = bpy.data.materials.new('doku_' + ad); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (olcek, olcek, olcek)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])

    def tex(yol, renkli=True):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(yol)
        if not renkli: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = sec('_diff', 'color', 'albedo')
    if d:
        t = tex(d)
        if renk_carp:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
            nt.links.new(t.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*renk_carp, 1)
            nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        else:
            nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    r = sec('_rough', 'roughness')
    if r: nt.links.new(tex(r, False).outputs['Color'], b.inputs['Roughness'])
    n = sec('_nor', 'normalgl', 'normal_gl', 'normal')
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(n, False).outputs['Color'], nm.inputs['Color'])
        nm.inputs['Strength'].default_value = 0.7
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def uv_kutu(o, olcek=1.0):
    """Kutu izdüşümü UV (ekransız çalışır): her yüz baskın eksenine göre, 1 m = 1 doku tekrarı * olcek."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = o.matrix_world @ l.vert.co
            u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]
            l[uv].uv = (u * olcek, v * olcek)
    bm.to_mesh(o.data); bm.free()


def kutu_doku(ad, konum, boyut, desen, olcek=1.0, renk_carp=None):
    """Doku kaplanmış kutu (UV'ler gerçek boyuta göre ölçeklenir: 1 doku = 1 metre * olcek)."""
    bpy.ops.mesh.primitive_cube_add(location=konum)
    o = bpy.context.object; o.name = ad; o.scale = [x / 2 for x in boyut]
    bpy.ops.object.transform_apply(scale=True)
    uv_kutu(o, olcek)
    o.data.materials.append(doku_mat(ad, desen, 1.0, renk_carp))
    return o


# ---------------------------------------------------------------- Quaternius "Ultimate Animated Character Pack" (CC0)
QPAKET = 'quaternius_oga/animated-characters-pack/Ultimate Animated Character Pack - Nov 2019/FBX'


def qkarakter(ad, tip='Casual_Male', konum=(0, 0, 0), yon=0.0, boy=1.65, ten=(0.86, 0.55, 0.38), renkler=None):
    """Hazır animasyonlu oyuncak insan (OldClassy_Male/Female, Casual*, Worker_*, Chef_*, Doctor_*, Suit_* ...).
    Animasyonlar: Idle, Walk, Walk_Carry, SitDown, StandUp, Victory, PickUp, Punch, Defeat, RecieveHit, Shoot_OneHanded."""
    yol = f'{VARLIK}/{QPAKET}/{tip}.fbx'
    o0 = set(bpy.data.objects); a0 = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=yol)
    yeni = [o for o in bpy.data.objects if o not in o0]
    bpy.ops.object.empty_add(location=konum); kok = bpy.context.object; kok.name = ad; kok.rotation_euler.z = yon
    for o in yeni:
        if o.parent is None: o.parent = kok
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in yeni if o.type == 'MESH' for c in o.bound_box]
    yuk = max(p.z for p in pts) - min(p.z for p in pts)
    kok.scale = (boy / yuk,) * 3
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in yeni if o.type == 'MESH' for c in o.bound_box]
    kok.location.z -= min(p.z for p in pts)
    for o in yeni:
        if o.type != 'MESH': continue
        for i, m in enumerate(o.data.materials):
            if not m: continue
            kisa = m.name.split('.')[0].lower()
            m = m.copy(); o.data.materials[i] = m; m.name = f'{ad}__{kisa}'
            b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
            if not b: continue
            for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value = 1.0
            if kisa == 'skin': b.inputs['Base Color'].default_value = (*ten, 1)
            if renkler and kisa in renkler: b.inputs['Base Color'].default_value = (*renkler[kisa], 1)
            b.inputs['Roughness'].default_value = 0.6
    arm = next(o for o in yeni if o.type == 'ARMATURE')
    arm['q_aksiyonlar'] = {x.name.split('|')[-1]: x.name for x in bpy.data.actions if x not in a0}
    if arm.animation_data: arm.animation_data.action = None
    return kok, arm


def qoynat(arm, parcalar, karisim=6):
    """qkarakter için: [(Idle|Walk|SitDown..., k1, k2), ...]"""
    harita = arm['q_aksiyonlar']
    return oynat(arm, [(harita[a], b, e) for a, b, e in parcalar], karisim)


# ---------------------------------------------------------------- sevimli yüz (hazır karakterlere)
def sevimli_yuz(kok, arm, kemik='Head', grup=None, goz=1.0, yanak=True, agiz=True, kas=True, kas_r=(0.15, 0.09, 0.05)):
    """Hazır karakterin kafasına büyük parlak gözler, pembe yanaklar, gülümseyen ağız ve kaş ekler.
    Kafa boyutu, kemiğe ağırlıklı köşelerden ölçülür; yüz -Y (kameraya) bakar varsayılır."""
    bpy.context.view_layer.update()
    pts = []
    for o in [c for c in kok.children_recursive if c.type == 'MESH']:
        vg = o.vertex_groups.get(grup or kemik)
        if vg is None: continue
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in o.data.vertices:
            if any(g.group == vg.index and g.weight > 0.5 for g in v.groups):
                pts.append(o.matrix_world @ me.vertices[v.index].co)
        oe.to_mesh_clear()
    if not pts:
        print('sevimli_yuz: kafa köşeleri bulunamadı'); return
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    gen = max(xs) - min(xs); yuk = max(zs) - min(zs); on = min(ys)
    r = gen * 0.13 * goz
    parcalar = []

    def kure(rr, loc, sc, m):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rr, location=loc, segments=32, ring_count=16)
        o = bpy.context.object; o.scale = sc; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        parcalar.append(o); return o
    beyaz = mat('sevimli_beyaz', (1, 1, 1), .15); siyah = mat('sevimli_siyah', (0.02, 0.02, 0.04), .1)
    isik = bpy.data.materials.get('sevimli_isik') or bpy.data.materials.new('sevimli_isik')
    isik.use_nodes = True; isik.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1)
    isik.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.0
    gz = cz + yuk * 0.05
    gozler = []
    for sx in (-1, 1):
        x = cx + sx * gen * 0.2
        g1 = kure(r, (x, on + r * 0.35, gz), (1, 0.55, 1.2), beyaz)
        g2 = kure(r * 0.72, (x + sx * r * 0.05, on - r * 0.12, gz - r * 0.12), (1, 0.5, 1.15), siyah)
        g3 = kure(r * 0.24, (x - r * 0.25, on - r * 0.45, gz + r * 0.3), (1, 0.5, 1), isik)
        kure(r * 0.12, (x + r * 0.2, on - r * 0.45, gz - r * 0.35), (1, 0.5, 1), isik)
        gozler += [g1, g2, g3]
    if yanak:
        pem = mat('sevimli_yanak', (1.0, 0.45, 0.5), .6)
        for sx in (-1, 1):
            kure(r * 0.55, (cx + sx * gen * 0.33, on + r * 0.25, gz - r * 1.55), (1.2, 0.3, 0.7), pem)
    agiz_o = None
    if agiz:
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.55, minor_radius=r * 0.11, location=(cx, on + r * 0.05, gz - r * 2.0),
                                         rotation=(math.pi / 2, 0, 0))
        t = bpy.context.object; t.data.materials.append(mat('sevimli_agiz', (0.35, 0.05, 0.08), .5)); parcalar.append(t)
        import bmesh  # alt yarım halka = gülümseme
        bm = bmesh.new(); bm.from_mesh(t.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -0.15 * r], context='VERTS')
        bm.to_mesh(t.data); bm.free()
        agiz_o = kure(r * 0.42, (cx, on + r * 0.15, gz - r * 2.35), (1.3, 0.45, 0.2), mat('agiz', (0.3, 0.03, 0.05), .5))
    kaslar = []
    if kas:
        km = mat('sevimli_kas', kas_r, .8)
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.16, depth=r * 1.2, location=(cx + sx * gen * 0.2, on + r * 0.2, gz + r * 1.55),
                                                rotation=(0, math.pi / 2, sx * 0.12))
            k = bpy.context.object; k.data.materials.append(km); parcalar.append(k); kaslar.append(k)
    # kafa kemiğine bağla (şimdiki pozda)
    pb = arm.pose.bones[kemik]
    Mb = arm.matrix_world @ pb.matrix @ mathutils.Matrix.Translation((0, pb.length, 0))
    for o in parcalar:
        mw = o.matrix_world.copy()
        o.parent, o.parent_type, o.parent_bone = arm, 'BONE', kemik
        o.matrix_parent_inverse = Mb.inverted(); o.matrix_basis = Mb @ (Mb.inverted() @ mw)
    if agiz_o: arm['agiz'] = agiz_o.name
    arm['gozler'] = [g.name for g in gozler]
    arm['kaslar'] = [k.name for k in kaslar]
    return parcalar
