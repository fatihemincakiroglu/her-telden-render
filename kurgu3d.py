"""Her Telden TV 3D kurgu: ham 3D görüntü + ses + yeni altyazı + kanca + ilerleme çubuğu + ses efektleri.

python3 kurgu3d.py ayar.json
ayar.json:
{ "kod": "TV1", "ham": "TV1_3d_ham.mp4", "ses": "orijinal_ses.m4a", "kelime": "kelime.json",
  "kanca": "BABAM BELGESEL İZLERSE...", "kanca_sure": 2.6,
  "kesimler": [4.6, 8.45, ...],                 # whoosh
  "efekt": [[22.1, "tv_kapat"], [20.9, "vurgu"]],
  "ortam": [[10.1, 19.55, "ruzgar"]],
  "alinti_renk": true,                           # tırnak içindeki konuşmalar farklı renk
  "cikis": "TV1_3d.mp4" }
"""
import sys, os, json, math, subprocess, re
import numpy as np
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
LOGO = os.environ.get('HER_LOGO', '/home/claude/ref/logo.png')
SARI = (1.0, 0.82, 0.12)
LACI = (0.07, 0.06, 0.22)
MOR = (0.36, 0.18, 0.62)
CAMGOBEGI = (0.55, 0.92, 1.0)
FONT = 'Baloo 2'

# ------------------------------------------------------------------ ses efektleri (kendi sentezimiz, telifsiz)
SR = 48000


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(r, 1e-4))
    return e


def sfx(ad, rs=np.random.RandomState(7)):
    if ad == 'whoosh':
        n = int(0.42 * SR); x = rs.randn(n)
        t = np.arange(n) / SR
        # süpürülen bant geçiren: basit çift kutuplu filtre, frekans 300->3000->600
        f = 300 + 2700 * np.sin(np.pi * t / t[-1]) ** 2
        y = np.zeros(n); y1 = y2 = 0.0
        for i in range(n):
            w0 = 2 * np.pi * f[i] / SR; al = np.sin(w0) / 4
            b0 = al; a0 = 1 + al; a1 = -2 * np.cos(w0); a2 = 1 - al
            yi = (b0 * x[i] - a1 * y1 - a2 * y2) / a0
            y2, y1 = y1, yi; y[i] = yi
        y *= np.sin(np.pi * t / t[-1]) ** 1.5
        return 0.5 * y / (np.abs(y).max() + 1e-9)
    if ad == 'pop':
        n = int(0.12 * SR); t = np.arange(n) / SR
        y = np.sin(2 * np.pi * (900 - 2500 * t) * t) * _env(n, 0.002, 0.03)
        return 0.6 * y
    if ad == 'tv_kapat':
        n = int(0.5 * SR); t = np.arange(n) / SR
        klik = rs.randn(n) * _env(n, 0.001, 0.008)
        zip_ = np.sin(2 * np.pi * (4000 * np.exp(-t * 9)) * t) * _env(n, 0.002, 0.12) * 0.5
        return 0.7 * (klik + zip_)
    if ad == 'vurgu':  # davul vuruşu
        n = int(0.5 * SR); t = np.arange(n) / SR
        y = np.sin(2 * np.pi * (120 * np.exp(-t * 6) + 45) * t) * _env(n, 0.002, 0.18)
        y += rs.randn(n) * _env(n, 0.001, 0.02) * 0.3
        return 0.9 * y
    if ad == 'ding':
        n = int(0.9 * SR); t = np.arange(n) / SR
        y = (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 2640 * t)) * _env(n, 0.002, 0.35)
        return 0.35 * y
    raise ValueError(ad)


def ruzgar(sure, rs=np.random.RandomState(3)):
    n = int(sure * SR); x = rs.randn(n)
    # düşük geçiren + yavaş genlik dalgası
    k = 0.02; y = np.zeros(n); p = 0.0
    for i in range(n):
        p += k * (x[i] - p); y[i] = p
    t = np.arange(n) / SR
    y *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.07 * t + 1)
    y /= np.abs(y).max() + 1e-9
    kenar = np.minimum(1, np.minimum(t, t[-1] - t) / 0.4)
    return 0.22 * y * kenar


def efekt_izi(sure, ayar):
    iz = np.zeros(int((sure + 1) * SR))

    def koy(t, y):
        i = int(t * SR); j = min(len(iz), i + len(y)); iz[i:j] += y[:j - i]
    for t in ayar.get('kesimler', []):
        koy(max(0, t - 0.2), sfx('whoosh') * 0.55)
    for t, ad in ayar.get('efekt', []):
        koy(t, sfx(ad))
    for a, b, ad in ayar.get('ortam', []):
        if ad == 'ruzgar': koy(a, ruzgar(b - a))
    if ayar.get('kanca'):
        koy(0.05, sfx('pop'))
    return iz[:int(sure * SR)]


# ------------------------------------------------------------------ altyazı
def kelimeler(yol):
    k = json.load(open(yol))
    out = []
    alinti = False
    for s in k:
        for w, a, b in s['w']:
            bas = w.startswith(('"', '“'))
            if bas: alinti = True
            out.append(dict(w=w.replace('"', '').replace('“', '').replace('”', ''), a=a, b=b, alinti=alinti))
            if w.rstrip('.,!?:;').endswith(('"', '”')): alinti = False
    return out


def obekler(kel, en_fazla=3, en_uzun=16):
    """Kelimeleri 1-3 kelimelik öbeklere böl (noktalama ve uzunlukta keser)."""
    ob, cur = [], []
    for k in kel:
        cur.append(k)
        uz = sum(len(x['w']) for x in cur) + len(cur) - 1
        son = k['w'][-1:] in ('.', ',', '!', '?', ':', ';')
        if len(cur) >= en_fazla or uz >= en_uzun or son:
            ob.append(cur); cur = []
    if cur: ob.append(cur)
    for i, o in enumerate(ob):
        o_b = o[-1]['b']; sonraki = ob[i + 1][0]['a'] if i + 1 < len(ob) else o_b + 0.6
        for k in o: k['ob_son'] = min(sonraki, o_b + 0.6)
    return ob


def tr_upper(s):
    return s.replace('i', 'İ').replace('ı', 'I').upper()


def yazi_ciz(cr, metin, x, y, boyut, dolgu, kontur=LACI, kalinlik=14, olcek=1.0, golge=True):
    cr.save()
    cr.translate(x, y); cr.scale(olcek, olcek)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(boyut)
    ext = cr.text_extents(metin)
    cr.move_to(-ext[4] / 2, 0)
    cr.text_path(metin)
    if golge:
        cr.save(); cr.translate(0, 9); cr.set_source_rgba(0, 0, 0, 0.35); cr.set_line_width(kalinlik + 6)
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve(); cr.fill(); cr.restore()
        cr.move_to(-ext[4] / 2, 0); cr.text_path(metin)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_source_rgb(*kontur); cr.set_line_width(kalinlik); cr.stroke_preserve()
    cr.set_source_rgb(*dolgu); cr.fill()
    cr.restore()
    return ext[4] * olcek


def genislik(cr, metin, boyut):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(boyut)
    return cr.text_extents(metin)[4]


def zipla(u):
    """0..1 -> taşmalı büyüme (pop)."""
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 1 + 0.18 * math.sin(u * math.pi) * (1 - u) * 3 - 0.0 if u > 0.35 else (u / 0.35) * 1.15


def altyazi_ciz(cr, ob_list, t, alinti_renk=True):
    for ob in ob_list:
        if not (ob[0]['a'] - 0.05 <= t < ob[-1]['ob_son']): continue
        boyut = 112
        parca = [tr_upper(k['w']) for k in ob]
        gen = [genislik(cr, p, boyut) for p in parca]
        bos = 44
        toplam = sum(gen) + bos * (len(gen) - 1)
        if toplam > W - 120:
            boyut = boyut * (W - 120) / toplam; gen = [g * (W - 120) / toplam for g in gen]; toplam = W - 120
        x = W / 2 - toplam / 2; y = H * 0.72
        u0 = (t - ob[0]['a'] + 0.05) / 0.16
        giris = zipla(u0)
        for k, p, g in zip(ob, parca, gen):
            aktif = k['a'] <= t < k['b'] + 0.05
            gecti = t >= k['a']
            if alinti_renk and k['alinti']:
                renk = SARI if aktif else CAMGOBEGI
            else:
                renk = SARI if aktif else (1, 1, 1)
            ol = giris * (1.12 if aktif else 1.0)
            if not gecti: renk = tuple(0.92 * c for c in (1, 1, 1)) if not (alinti_renk and k['alinti']) else CAMGOBEGI
            yazi_ciz(cr, p, x + g / 2, y, boyut, renk, olcek=max(0.01, ol))
            x += g + bos
        return


def kanca_ciz(cr, metin, t, sure):
    if t >= sure: return
    gir = min(1, t / 0.22); cik = min(1, (sure - t) / 0.25)
    s = max(0.01, (1.0 + 0.12 * math.sin(min(1, t / 0.3) * math.pi)) * gir)
    a = cik
    satirlar = metin.split('\n')
    cr.save(); cr.translate(W / 2, H * 0.24); cr.scale(s, s); cr.rotate(-0.035)
    boyut = 96
    gmax = max(genislik(cr, tr_upper(x), boyut) for x in satirlar)
    kh = boyut * 1.05 * len(satirlar) + 60
    _yuvarlak(cr, -gmax / 2 - 50, -kh / 2, gmax + 100, kh, 34)
    cr.set_source_rgba(*SARI, a); cr.fill_preserve()
    cr.set_source_rgba(*LACI, a); cr.set_line_width(10); cr.stroke()
    for i, x in enumerate(satirlar):
        yy = -kh / 2 + 30 + boyut * 0.85 + i * boyut * 1.05
        cr.push_group()
        yazi_ciz(cr, tr_upper(x), 0, yy, boyut, LACI, kontur=(1, 1, 1), kalinlik=6, golge=False)
        cr.pop_group_to_source(); cr.paint_with_alpha(a)
    cr.restore()


def _yuvarlak(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def ilerleme_ciz(cr, t, sure):
    u = min(1, t / sure)
    cr.rectangle(0, H - 16, W, 16); cr.set_source_rgba(0, 0, 0, 0.35); cr.fill()
    cr.rectangle(0, H - 16, W * u, 16); cr.set_source_rgb(*SARI); cr.fill()


def logo_yukle():
    if not os.path.exists(LOGO): return None
    from PIL import Image
    im = Image.open(LOGO).convert('RGBA'); g = 190
    im = im.resize((g, int(im.height * g / im.width)))
    arr = np.array(im)
    # PIL RGBA -> cairo ARGB32 (önceden çarpılmış BGRA)
    a = arr[..., 3:4].astype(np.float32) / 255
    bgra = np.concatenate([arr[..., 2:3] * a, arr[..., 1:2] * a, arr[..., 0:1] * a, arr[..., 3:4]], axis=2).astype(np.uint8)
    bgra = bytearray(np.ascontiguousarray(bgra).tobytes())
    yuz = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)
    return yuz, bgra


# ------------------------------------------------------------------ ana akış
def main(ayar_yolu):
    A = json.load(open(ayar_yolu))
    kok = os.path.dirname(os.path.abspath(ayar_yolu))
    yol = lambda x: x if os.path.isabs(x) else os.path.join(kok, x)
    sure = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', yol(A['ses'])]).decode())
    n = int(round(sure * FPS))
    kel = kelimeler(yol(A['kelime'])); obs = obekler(kel)
    # 1) ses: konuşma (-14 LUFS'e yakın) + efektler
    efekt = efekt_izi(sure, A)
    import soundfile as sf
    sf.write('/tmp/_efekt.wav', efekt.astype(np.float32), SR)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', yol(A['ses']), '-i', '/tmp/_efekt.wav', '-filter_complex',
                    '[0:a]aresample=48000,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120[k];'
                    '[k][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]',
                    '-map', '[a]', '-c:a', 'aac', '-b:a', '192k', '/tmp/_ses_son.m4a'], check=True)
    # 2) görüntü katmanı: cairo -> ffmpeg (rawvideo) üstüne bindir
    lg = logo_yukle()
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-i', yol(A['ham']),
           '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', '/tmp/_ses_son.m4a',
           '-filter_complex', f'[0:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS}[v];[v][1:v]overlay=0:0:format=auto[o]',
           '-map', '[o]', '-map', '2:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
           '-c:a', 'copy', '-shortest', '-movflags', '+faststart', yol(A['cikis']) + '.yarim.mp4']
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    yuz = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for f in range(n):
        t = f / FPS
        cr = cairo.Context(yuz)
        cr.set_operator(cairo.OPERATOR_CLEAR); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        if lg:
            cr.set_source_surface(lg[0], W - lg[0].get_width() - 36, 48); cr.paint_with_alpha(0.92)
        altyazi_ciz(cr, obs, t, A.get('alinti_renk', True))
        if A.get('kanca'): kanca_ciz(cr, A['kanca'], t, A.get('kanca_sure', 2.5))
        ilerleme_ciz(cr, t, sure)
        yuz.flush()
        p.stdin.write(bytes(yuz.get_data()))
    p.stdin.close(); p.wait()
    if p.returncode != 0: raise SystemExit('ffmpeg hata')
    os.replace(yol(A['cikis']) + '.yarim.mp4', yol(A['cikis']))
    print('hazir', yol(A['cikis']), round(sure, 2), 'sn')


if __name__ == '__main__':
    main(sys.argv[1])
