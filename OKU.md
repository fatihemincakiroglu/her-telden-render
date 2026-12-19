# 3D "nasıl yapılır" videoları (ücretsiz yol)

Bu klasör, oyuncak görünümlü 3D ustalı Shorts üretimi içindir. Hepsi ücretsiz.

## Kurulum
`bash uretim/3d/kur3d.sh`, ardından kod `/home/claude/w3d`, varlıklar `/home/claude/varlik3d` altında.

## İçerik
| Parça | Kaynak | Lisans |
|---|---|---|
| Blender 5.3 (`pip install bpy`) | blender.org | GPL (çıktı videolar serbest) |
| Usta iskeleti + 254 animasyon (UAL1, UAL2) | Quaternius Universal Animation Library 1-2 | CC0 |
| Doğa (ağaç, çalı, çiçek, kaya, çim) | Quaternius Stylized Nature MegaKit + Nature Pack | CC0 |
| Şehir (bina parçaları, kaldırım, sokak, tabela) | Quaternius Downtown City MegaKit + Street Pack | CC0 |
| Mobilya, çiftlik hayvanları | Quaternius Furniture Pack, Farm Animals | CC0 |
| Küçük evler, çim karo, platform objeleri, arena | Kenney Starter Kit'leri | CC0 (kod MIT) |

Quaternius dosyaları `tilakpatell/tilakverse-assets` aynasından alınır (sadece glTF/FBX; `.blend` alınmaz). Star Wars klasörü telifli olduğu için **asla** kullanılmaz.

## her3d.py
- `sifirla(540,960,fps)`: Cycles CPU, 8 örnek + gürültü giderme. 540×960 kare ≈ 5 sn (2 çekirdek). Çıkış 1080×1920'ye büyütülür, altyazı 1080'de çizilir.
- `usta()`: kanal ustası. Sarı baret, lacivert tulum, mor gömlek, büyük oyuncak kafa, bıyık. Yüzü −Y yönüne bakar.
- `oynat(usta, [(aksiyon, k1, k2), ...])`: NLA ile animasyon sıralar.
- `yuru(usta, a, b, k1, k2)`: yürüyerek yer değiştirir (`Walk_Loop` ile birlikte kullanılır).
- `koy('nature/CommonTree_1', konum, olcek, don)`: model koyar.
- `zemin`, `kutu`, `isik`, `gokyuzu`, `kamera`, `kamera_hareket`, `render_kare`, `render_video`.

Kullanışlı animasyonlar: Walk_Loop, Walk_Carry_Loop, Idle_Talking_Loop, Idle_FoldArms_Loop, Fixing_Kneeling, PickUp_Kneeling, Mining_Loop (kazma), TreeChopping_Loop, Farm_Watering, Farm_PlantSeed, Push_Loop, Interact, Surprise, Celebration, Yes, Idle_No_Loop, Crying, Idle_TalkingPhone_Loop.

## Akış
1. Ses → ASR (`uretim/kur.sh` ortamı).
2. Sahne listesi: her cümle bir adım.
3. Her adım için bir `.py` sahnesi → kısa mp4.
4. Birleştirme + ses + kelime kelime altyazı + logo (mevcut sistem).

Render süresi: 40 sn video ≈ 1–1,5 saat CPU. Taslakta önce birkaç kare kontrol edilir, tam render bir kez yapılır.

## Ek ücretsiz paketler (Aralık 2026) — "varliklar" Release'i
`varliklar.yml` iş akışı indirir (GitHub sunucusunun açık interneti), `kur3d.sh` buraya kurar:
| Klasör | İçerik | Lisans |
|---|---|---|
| `polyhaven/hdri` | 13 gökyüzü/stüdyo/karlı ışık haritası (2K HDR) | CC0 |
| `polyhaven/doku` | 40 PBR doku: parke, sıva, halı, kumaş, deri, tuğla, kar, asfalt… | CC0 |
| `polyhaven/model` | ~100 gerçekçi eşya: tüplü TV, kanepeler, çay takımı, avize, saat, bitkiler, lambalar… | CC0 |
| `ambientcg` | 60 popüler PBR doku | CC0 |
| `kenney_oga` | 14 kit: Furniture, Food, Car, City, Nature, Holiday, Mini Characters (20 karakter, 32 animasyon)… | CC0 |
| `quaternius_oga` | Ultimate Animated Character Pack (50 insan: yaşlı amca/teyze, gündelik, işçi, aşçı, doktor…), mobilya, yiyecek, araba, köy | CC0 |

her3d: `hdri()`, `doku_mat()`, `kutu_doku()`, `qkarakter()` + `qoynat()`, `konus_kelime()` (Türkçe harften ağız şekli).
