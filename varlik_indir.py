"""Ücretsiz (CC0) 3D varlıkları indirir ve kaynak başına zip yapar. GitHub Actions'ta çalışır (açık internet).

Kaynaklar (hepsi CC0):
  - Poly Haven: HDRI gökyüzü/iç mekân ışıkları, PBR dokular, mobilya/ev eşyası modelleri (glTF)
  - ambientCG: popüler PBR dokular (1K JPG)
  - Kenney: Furniture Kit, Food Kit, Car Kit, City Kit (Suburban/Commercial), Nature Kit, Holiday Kit
  - Quaternius: Universal Base Characters ve diğer paketler (site sayfasındaki indirme bağlantılarından)
Yalnızca model/doku/görüntü dosyaları alınır; .blend ve çalıştırılabilir dosyalar atlanır.
"""
import os, re, sys, json, zipfile, io, shutil, time
import requests

CIK = sys.argv[1] if len(sys.argv) > 1 else 'varlik_cikis'
os.makedirs(CIK, exist_ok=True)
S = requests.Session()
S.headers['User-Agent'] = 'HerTeldenTV-varlik-indirici/1.0 (+https://fatihemincakiroglu.com)'
RAPOR = {}
IZINLI_UZANTI = ('.glb', '.gltf', '.bin', '.fbx', '.obj', '.mtl', '.png', '.jpg', '.jpeg', '.hdr', '.exr', '.txt', '.md', '.webp')


def al(url, **kw):
    for d in range(4):
        try:
            r = S.get(url, timeout=120, **kw)
            if r.status_code == 200:
                return r
            print('  ', r.status_code, url)
        except Exception as e:
            print('  hata', e, url)
        time.sleep(3 * (d + 1))
    return None


def kaydet(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, 'wb') as f:
        f.write(veri)


def zip_ac_filtreli(veri, hedef):
    n = 0
    with zipfile.ZipFile(io.BytesIO(veri)) as z:
        for m in z.infolist():
            if m.is_dir() or not m.filename.lower().endswith(IZINLI_UZANTI): continue
            if '..' in m.filename or m.filename.startswith('/'): continue
            kaydet(os.path.join(hedef, m.filename), z.read(m)); n += 1
    return n


# ------------------------------------------------------------- Poly Haven
def polyhaven():
    d = os.path.join(CIK, 'polyhaven'); n = 0
    hd = al('https://api.polyhaven.com/assets?t=hdris').json()
    tx = al('https://api.polyhaven.com/assets?t=textures').json()
    md = al('https://api.polyhaven.com/assets?t=models').json()
    pop = lambda dct, f: sorted([k for k, v in dct.items() if f(k, v)], key=lambda k: -dct[k].get('download_count', 0))
    secim_h = []
    for kat in ('skies', 'indoor', 'urban', 'nature', 'sunrise-sunset', 'night'):
        secim_h += pop(hd, lambda k, v: kat in v.get('categories', []))[:3]
    secim_h += pop(hd, lambda k, v: 'snow' in k or 'winter' in k)[:3]
    for a in dict.fromkeys(secim_h):
        f = al(f'https://api.polyhaven.com/files/{a}').json()
        u = f['hdri']['2k']['hdr']['url']; r = al(u)
        if r: kaydet(f'{d}/hdri/{a}_2k.hdr', r.content); n += 1
    anahtar = ['wood_floor', 'laminate', 'plaster', 'painted_plaster', 'wallpaper', 'fabric', 'carpet', 'rug', 'snow', 'grass',
               'asphalt', 'brick', 'tiles', 'concrete', 'leather', 'marble', 'cobblestone', 'dirt', 'sand', 'roof', 'metal', 'wood_planks']
    secim_t = []
    for k in anahtar:
        secim_t += pop(tx, lambda a, v: k in a)[:2]
    for a in dict.fromkeys(secim_t):
        f = al(f'https://api.polyhaven.com/files/{a}').json()
        for harita, ad in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough'), ('AO', 'ao')):
            try:
                u = f[harita]['1k']['jpg']['url']
            except KeyError:
                continue
            r = al(u)
            if r: kaydet(f'{d}/doku/{a}/{a}_{ad}_1k.jpg', r.content); n += 1
    secim_m = []
    for kat in ('furniture', 'seating', 'table', 'appliances', 'decorative', 'lighting', 'props', 'food', 'kitchen', 'plants', 'containers', 'electronics'):
        secim_m += pop(md, lambda a, v: kat in v.get('categories', []))[:12]
    for a in dict.fromkeys(secim_m):
        f = al(f'https://api.polyhaven.com/files/{a}').json()
        try:
            g = f['gltf']['1k']['gltf']
        except KeyError:
            continue
        r = al(g['url'])
        if not r: continue
        kaydet(f'{d}/model/{a}/{a}.gltf', r.content); n += 1
        for yol, bilgi in g.get('include', {}).items():
            r2 = al(bilgi['url'])
            if r2: kaydet(f'{d}/model/{a}/{yol}', r2.content)
    RAPOR['polyhaven'] = n


# ------------------------------------------------------------- ambientCG
def ambientcg():
    d = os.path.join(CIK, 'ambientcg'); n = 0
    r = al('https://ambientcg.com/api/v2/full_json?type=Material&sort=Popular&limit=60&include=downloadData')
    if not r: RAPOR['ambientcg'] = 0; return
    for a in r.json().get('foundAssets', []):
        aid = a['assetId']
        ind = [x for kat in a.get('downloadFolders', {}).values() for t in kat.get('downloadFiletypeCategories', {}).values()
               for x in t.get('downloads', []) if x.get('attribute') == '1K-JPG']
        if not ind: continue
        z = al(ind[0]['downloadLink'])
        if z: n += zip_ac_filtreli(z.content, f'{d}/{aid}')
    RAPOR['ambientcg'] = n


# ------------------------------------------------------------- OpenGameArt (Kenney + Quaternius CC0 paketleri)
OGA_ARAMA = ['kenney furniture kit', 'kenney food kit', 'kenney car kit', 'kenney city kit suburban', 'kenney city kit commercial',
             'kenney nature kit', 'kenney holiday kit', 'kenney building kit', 'kenney mini characters', 'kenney survival kit',
             'quaternius modular characters', 'quaternius animated character', 'quaternius furniture', 'quaternius home interior',
             'quaternius house', 'quaternius food', 'quaternius cars', 'quaternius village', 'quaternius farm', 'quaternius women', 'quaternius men',
             'quaternius ultimate modular', 'quaternius characters', 'quaternius people', 'quaternius base characters', 'quaternius casual',
             'quaternius rigged character', 'quaternius human', 'quaternius ultimate animated', 'quaternius chibi']


def oga(kaynak_adi, aramalar, d_ad):
    d = os.path.join(CIK, d_ad); n = 0; gorulen = set()
    for q in aramalar:
        r = al('https://opengameart.org/art-search-advanced?keys=' + requests.utils.quote(q) + '&field_art_type_tid%5B%5D=10')
        if not r: continue
        sayfalar = list(dict.fromkeys(re.findall(r'href="(/content/[a-z0-9\-]+)"', r.text)))[:3]
        for sp in sayfalar:
            if sp in gorulen: continue
            gorulen.add(sp)
            p = al('https://opengameart.org' + sp)
            if not p: continue
            metin = p.text
            if 'CC0' not in metin: print('  CC0 degil, atlandi', sp); continue
            yazar = re.search(r'field-name-author-submitter.*?<a[^>]*>([^<]+)</a>', metin, re.S)
            yazar = yazar.group(1).strip() if yazar else ''
            if kaynak_adi.lower() not in (yazar + sp + q).lower(): continue
            for z in dict.fromkeys(re.findall(r'(https://opengameart\.org/sites/default/files/[^"\']+\.zip)', metin)):
                zr = al(z)
                if not zr or len(zr.content) > 600_000_000: continue
                try:
                    k = zip_ac_filtreli(zr.content, f'{d}/{sp.split("/")[-1]}')
                except zipfile.BadZipFile:
                    continue
                n += k; print('  ', d_ad, sp, yazar, k)
    RAPOR[d_ad] = n


def kenney():
    oga('kenney', [x for x in OGA_ARAMA if x.startswith('kenney')], 'kenney')


def quaternius():
    oga('quaternius', [x for x in OGA_ARAMA if x.startswith('quaternius')], 'quaternius')


SADECE = os.environ.get('SADECE', '').split(',') if os.environ.get('SADECE') else None
for fn in (polyhaven, ambientcg, kenney, quaternius):
    if SADECE and fn.__name__ not in SADECE: continue
    try:
        print('==', fn.__name__); fn()
    except Exception as e:
        print('HATA', fn.__name__, e); RAPOR[fn.__name__] = f'hata: {e}'
print('RAPOR', json.dumps(RAPOR))
json.dump(RAPOR, open(os.path.join(CIK, 'rapor.json'), 'w'))
