"""Kullanım: python3 render.py KOD k1 k2 CIKIS_DIR [gen yuk]   |   python3 render.py KOD kontrol 10,200,... CIKIS_DIR"""
import sys, os, importlib, time
KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK); sys.path.insert(0, os.path.join(KOK, 'sahneler'))
import bpy
kod, a, b, cik = sys.argv[1:5]
gen, yuk = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (720, 1280)
os.makedirs(cik, exist_ok=True)
sc = importlib.import_module(kod).kur(gen, yuk)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
kareler = [int(x) for x in b.split(',')] if a == 'kontrol' else range(int(a), int(b) + 1)
for f in kareler:
    yol = os.path.join(cik, f'k_{f:05d}.jpg')
    if os.path.exists(yol): continue
    t = time.time(); sc.frame_set(f); sc.render.filepath = yol + '.tmp.jpg'
    bpy.ops.render.render(write_still=True)
    os.replace(yol + '.tmp.jpg', yol)
    print(f'KARE {f} {time.time() - t:.1f}s', flush=True)
