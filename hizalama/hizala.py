"""Zorunlu hizalama (forced alignment): ses + bilinen metin -> her kelimenin kesin başlangıç/bitişi.
Model: torchaudio MMS_FA (Meta MMS, çok dilli, CTC). Kullanım: python hizala.py ses16.wav kelime.json cikis.json
kelime.json biçimi: [{"w": [[kelime, bas, bit], ...]}, ...] — sadece kelimeler kullanılır, zamanlar yeniden ölçülür."""
import sys, json, re
import torch, torchaudio
import soundfile as sf

ses, giris, cikis = sys.argv[1:4]
seg = json.load(open(giris))
kelimeler = [w[0] for s in seg for w in s['w']]
TR = str.maketrans({'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u', 'İ': 'i', 'I': 'i'})


BIR = ['', 'bir', 'iki', 'uc', 'dort', 'bes', 'alti', 'yedi', 'sekiz', 'dokuz']
ON = ['', 'on', 'yirmi', 'otuz', 'kirk', 'elli', 'altmis', 'yetmis', 'seksen', 'doksan']


def sayi(n):
    n = int(n)
    if n == 0: return 'sifir'
    s = ''
    if n >= 1000: s += ('' if n // 1000 == 1 else sayi(n // 1000)) + 'bin'; n %= 1000
    if n >= 100: s += ('' if n // 100 == 1 else BIR[n // 100]) + 'yuz'; n %= 100
    return s + ON[n // 10] + BIR[n % 10]


def norm(w):
    w = re.sub(r'\d+', lambda m: sayi(m.group()), w)
    w = w.replace('İ', 'i').replace('I', 'ı').lower().translate(TR)
    return re.sub(r"[^a-z']", '', w)


bundle = torchaudio.pipelines.MMS_FA
model = bundle.get_model(with_star=False).eval()
tok = bundle.get_tokenizer(); aligner = bundle.get_aligner()
y, sr = sf.read(ses, dtype='float32', always_2d=True)
wav = torch.from_numpy(y.T.copy())
wav = torchaudio.functional.resample(wav.mean(0, keepdim=True), sr, bundle.sample_rate)
nk = [norm(w) for w in kelimeler]
idx = [i for i, n in enumerate(nk) if n]
with torch.inference_mode():
    em, _ = model(wav)
    spans = aligner(em[0], tok([nk[i] for i in idx]))
oran = wav.size(1) / em.size(1) / bundle.sample_rate
zaman = {}
for i, sp in zip(idx, spans):
    zaman[i] = (round(sp[0].start * oran, 3), round(sp[-1].end * oran, 3))
# boş normalize olanlar (yalnız noktalama) komşuya yapışır
k = 0; out = []
for s in seg:
    yeni = []
    for w in s['w']:
        if k in zaman:
            a, b = zaman[k]
        else:
            a = b = zaman.get(k - 1, (0, 0))[1]
        yeni.append([w[0], a, b]); k += 1
    out.append({**{x: y for x, y in s.items() if x != 'w'}, 'w': yeni})
json.dump(out, open(cikis, 'w'), ensure_ascii=False, indent=1)
fark = [abs(a - b) for s0, s1 in zip(seg, out) for (_, a, _), (_, b, _) in zip(s0['w'], s1['w'])]
print('kelime', len(fark), 'ortalama fark (eski-yeni) sn', round(sum(fark) / len(fark), 3), 'en büyük', round(max(fark), 3))
