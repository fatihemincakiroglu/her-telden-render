"""TV1 — Babam Sibirya belgeselini izledi: "Taşının lan!" (31,7 sn, 30 fps)"""
import os, math, json
import numpy as np
import bpy
import her3d as h

FPS = 30
SURE = 31.70
VERI = os.path.join(os.path.dirname(__file__), '..', 'veri', 'TV1')


def F(t):
    return int(round(t * FPS))


def kur(gen=720, yuk=1280):
    h.sifirla(gen, yuk, FPS)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, F(SURE)
    agiz = np.load(os.path.join(VERI, 'agiz.npy'))
    h.isik(guc=3.5, aci=(55, 0, 25)); h.gokyuzu((0.55, 0.7, 0.95), 0.8)
    h.kontur()

    # ---------------- oturma odası (merkez 0,0)
    h.oda(gen=9, der=8, yuk=6, duvar=(0.80, 0.66, 0.48), merkez=(0, 0.8))
    h.koy('furniture/SofaDouble', (0, 1.6, 0), olcek=1.5, don=-math.pi / 2)
    h.koy('furniture/Lamp', (2.0, 3.6, 0), olcek=1.6)
    h.koy('furniture/Plant', (-2.0, 4.2, 0), olcek=2.2)
    h.koy('furniture/BookCaseBooks', (-3.9, 2.2, 0), olcek=1.5, don=-math.pi / 2)
    h.koy('furniture/CoffeeTable', (0, -0.2, 0), olcek=1.3, don=math.pi / 2)
    h.kutu('hali', (0, 0.3, 0.005), (3.6, 2.6, 0.01), (0.55, 0.15, 0.18), .95)
    h.kutu('tablo', (0, 4.74, 2.0), (1.3, 0.04, 0.8), (0.95, 0.75, 0.2), .5)
    h.kutu('tablo_ic', (0, 4.71, 2.0), (1.1, 0.04, 0.6), (0.25, 0.55, 0.75), .5)
    ekran = h.tv(konum=(0, -2.6, 0))
    on_duvar = h.kutu('oda_on', (0, -3.25, 3.0), (9, 0.1, 6), (0.80, 0.66, 0.48), .9)
    on_duvar.hide_render = True; on_duvar.keyframe_insert('hide_render', frame=0)
    on_duvar.hide_render = False; on_duvar.keyframe_insert('hide_render', frame=F(8.45))
    on_duvar.hide_render = True; on_duvar.keyframe_insert('hide_render', frame=F(10.1))
    # ekran: belgesel sırasında açık, "kapattı" (22,1 sn) anında sönük
    ekran.inputs['Strength'].default_value = 0.0; ekran.inputs['Strength'].keyframe_insert('default_value', frame=F(22.15))

    baba = h.karakter('baba', dict(h.STILLER['baba'], kas=(0.25, 0.25, 0.27)), konum=(-0.45, 1.25, 0))
    ogul = h.karakter('ogul', 'genc1', konum=(0.5, 1.25, 0))
    h.oynat(baba, [('Sitting_Idle_Loop', 0, F(4.6)), ('Sitting_Talking_Loop', F(4.6), F(8.4)),
                   ('Sitting_Idle_Loop', F(8.4), F(20.8)), ('Sitting_Talking_Loop', F(20.8), F(22.4)),
                   ('Sitting_Nodding_Loop', F(22.4), F(SURE) + 2)])
    h.oynat(ogul, [('Sitting_Talking_Loop', 0, F(8.4)), ('Sitting_Idle02_Loop', F(8.4), F(22.4)),
                   ('Sitting_Idle03_Loop', F(22.4), F(28.8)), ('Sitting_Talking_Loop', F(28.8), F(SURE) + 2)])
    h.konus(ogul, agiz, FPS, 0, F(20.6))
    h.konus(ogul, agiz, FPS, F(28.9), F(SURE))
    h.konus(baba, agiz, FPS, F(20.88), F(22.0))
    for a in (baba, ogul):
        h.goz_kirp(a, 0, F(SURE))
    h.kas(baba, F(19.6), F(22.4), 'kizgin')
    h.kas(ogul, F(28.9), F(SURE), 'saskin')
    h.kas(ogul, F(10.0), F(12.0), 'saskin')

    # ---------------- Sibirya köyü (x=80): belgesel
    X = 80.0
    bpy.ops.mesh.primitive_plane_add(size=80, location=(X, 0, 0))
    kar = bpy.context.object; kar.data.materials.append(h.mat('kar_zemin', (0.92, 0.95, 1.0), .6))
    for i, (dx, dy, ad) in enumerate([(-6, 9, 'building-small-a'), (5, 11, 'building-small-c'), (-13, 15, 'building-small-b'), (13, 17, 'building-small-d')]):
        h.koy('kenney/city/' + ad, (X + dx, dy, 0), olcek=3.2, don=0.25 * (-1) ** i)
    for i, (dx, dy) in enumerate([(-9, 4), (8, 5), (-3, 16), (2, 21), (-16, 8), (15, 10), (10, 2.5), (-11, 1)]):
        h.koy(f'nature/Pine_{1 + i % 5}', (X + dx, dy, 0), olcek=1.2 + 0.2 * (i % 3))
    h.kar_yagisi((X, 3), alan=(30, 26), yuk=9, adet=3500, k1=F(8.0), k2=F(20))
    koylu = h.karakter('koylu', dict(h.STILLER['genc2'], ust=(0.45, 0.28, 0.12), kol=(0.45, 0.28, 0.12), bere=(0.75, 0.1, 0.1), sakal=(0.55, 0.55, 0.5)), konum=(X + 0.6, 0.6, 0), yon=0.35)
    muhabir = h.karakter('muhabir', 'genc3', konum=(X - 0.7, 0.4, 0), yon=-0.6)
    h.mikrofon(muhabir)
    h.oynat(koylu, [('Idle_Talking_Loop', 0, F(15.2)), ('Crying', F(15.2), F(17.4)), ('Idle_Tired_Loop', F(17.4), F(SURE) + 2)])
    h.oynat(muhabir, [('Idle_Loop', 0, F(SURE) + 2)])
    h.konus(koylu, (agiz * 0.8), FPS, F(11.9), F(17.3))
    h.goz_kirp(koylu, 0, F(SURE))
    # araba sahnesi (x=80, y=-14): itilen araba
    araba = h.araba(konum=(X + 0.5, -14, 0), yon=0.0, renk=(0.2, 0.35, 0.65))
    itici = h.karakter('itici', dict(h.STILLER['genc2'], ust=(0.45, 0.28, 0.12), kol=(0.45, 0.28, 0.12), bere=(0.75, 0.1, 0.1), sakal=(0.55, 0.55, 0.5)), konum=(X + 0.5, -11.75, 0), yon=0.0)
    h.oynat(itici, [('Push_Loop', 0, F(SURE) + 2)])
    # tarla sahnesi (x=80, y=-28): donmuş toprak kazma
    kazici = h.karakter('kazici', dict(h.STILLER['genc2'], ust=(0.45, 0.28, 0.12), kol=(0.45, 0.28, 0.12), bere=(0.75, 0.1, 0.1), sakal=(0.55, 0.55, 0.5)), konum=(X, -28, 0), yon=0.5)
    h.oynat(kazici, [('Mining_Loop', 0, F(SURE) + 2)])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.9, location=(0, 0, 0))
    sap = bpy.context.object; sap.data.materials.append(h.mat('kazma_sap', (0.45, 0.28, 0.12), .7))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.45)); bas = bpy.context.object
    bas.scale = (0.035, 0.32, 0.05); bas.data.materials.append(h.mat('kazma_bas', (0.5, 0.5, 0.55), .3)); bas.parent = sap
    h.ele_ver(kazici, sap, 'hand_r', (0, 0, 0.0))
    for i in range(7):
        h.kutu(f'buz{i}', (X - 1.6 + i * 0.55, -28.9 - (i % 2) * 0.4, 0.04), (0.5, 0.35, 0.08), (0.7, 0.85, 0.95), .15)

    # ---------------- TV ekranına belgesel görüntüsü (yatay ön-render, bir kez)
    ekran_resmi = os.path.join(VERI, 'ekran_belgesel.jpg')
    if not os.path.exists(ekran_resmi):
        kT = h.kam((X - 1.5, -5.5, 2.0), (X, 3, 1.6), 30, 'T_ekran')
        eski = (sc.render.resolution_x, sc.render.resolution_y, sc.camera)
        sc.render.resolution_x, sc.render.resolution_y, sc.camera = 640, 360, kT
        sc.render.image_settings.file_format = 'JPEG'
        h.render_kare(F(12), ekran_resmi)
        sc.render.resolution_x, sc.render.resolution_y, sc.camera = eski
    img = bpy.data.images.load(ekran_resmi)
    nt = bpy.data.materials['ekran'].node_tree
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    nt.links.new(tx.outputs['Color'], ekran.inputs['Color'])
    ekran.inputs['Strength'].default_value = 1.0
    ekran.inputs['Strength'].keyframe_insert('default_value', frame=F(22.05))

    # ---------------- kameralar ve kesimler
    kA = h.kam((1.2, -5.2, 2.1), (0, 1.3, 0.85), 30, 'A_genis')
    h.kam_hareket(kA, 0, F(4.6), (0.6, -3.6, 1.7), (0, 1.3, 0.9))
    kB = h.kam((-0.2, -1.2, 1.25), (-0.45, 1.2, 1.15), 40, 'B_baba')
    kC = h.kam((0.9, 3.6, 1.9), (0, -2.6, 0.95), 30, 'C_omuz')
    h.kam_hareket(kC, F(8.45), F(10.1), (0.5, 2.9, 1.7), (0, -2.6, 0.95))
    kD = h.kam((X - 3, -6, 2.4), (X, 6, 2.0), 28, 'D_koy')
    h.kam_hareket(kD, F(10.1), F(11.8), (X + 1.5, -5, 2.2), (X, 6, 2.0))
    kE = h.kam((X - 0.2, -2.9, 1.5), (X, 0.5, 1.3), 34, 'E_roportaj')
    kF = h.kam((X + 0.15, -0.8, 1.68), (X + 0.6, 0.6, 1.62), 40, 'F_yakin')
    kG = h.kam((X + 4.2, -8.6, 1.9), (X + 0.3, -12.8, 0.9), 30, 'G_araba')
    kH = h.kam((X + 2.8, -31.5, 1.8), (X, -28, 0.8), 32, 'H_tarla')
    kI = h.kam((-0.3, -0.6, 1.35), (-0.45, 1.25, 1.2), 46, 'I_baba_yakin')
    kJ = h.kam((-0.35, -0.2, 1.42), (-0.45, 1.25, 1.25), 50, 'J_tasinin')
    h.kam_hareket(kJ, F(20.9), F(21.9), (-0.38, 0.25, 1.42), (-0.45, 1.25, 1.27))
    kK = h.kam((1.9, -1.6, 1.55), (0, 1.3, 1.0), 30, 'K_genis')
    kL = h.kam((0.45, -0.4, 1.32), (0.5, 1.25, 1.2), 46, 'L_ogul')
    h.kam_hareket(kL, F(28.9), F(SURE), (0.47, 0.0, 1.3), (0.5, 1.25, 1.2))
    h.kesimler([(0, kA), (F(4.6), kB), (F(8.45), kC), (F(10.1), kD), (F(11.8), kE), (F(15.3), kF),
                (F(17.48), kG), (F(18.38), kH), (F(19.55), kI), (F(20.9), kJ), (F(22.4), kK), (F(28.9), kL)])
    return sc
