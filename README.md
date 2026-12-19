# Her Telden TV — 3D render

Her Telden TV kanalının oyuncak tarzı 3D "Shorts" sahneleri için açık render deposu.
Yalnızca sahne kodu ve ücretsiz (CC0) varlık indiricisi içerir; şifre, token veya yayın bilgisi içermez.

- `her3d.py` — Blender (bpy) sahne kütüphanesi: karakterler, sevimli yüzler, ağız senkronu (Türkçe vizem), HDRI/PBR, kamera kesimleri
- `sahneler/<KOD>.py` — her videonun sahne betiği; `veri/<KOD>/` kelime zamanlamaları
- `render.py` — kare aralığı işler; `kurgu3d.py` — altyazı, kanca, ilerleme çubuğu, ses efektleri
- İş akışları: **Varliklar** (Poly Haven, ambientCG, Kenney, Quaternius — CC0 — indirip `varliklar` Release'ine koyar),
  **Render 3D (paralel)** (parçalara bölüp `render3d` Release'ine `<KOD>_3d_ham.mp4` yükler), **Birlestir 3D**

Varlık lisansları: Poly Haven, ambientCG, Kenney ve Quaternius içerikleri CC0 (kamu malı). Blender GPL.
