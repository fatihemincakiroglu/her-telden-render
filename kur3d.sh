#!/usr/bin/env bash
# Her Telden TV 3D üretim ortamı: Blender (bpy) + ücretsiz CC0 model paketleri.
# Kullanım: bash kur3d.sh
# Hepsi ücretsiz: Blender (GPL), Kenney + Quaternius modelleri (CC0, ticari kullanım serbest).
set -e
R=$(cd "$(dirname "$0")" && pwd)
I=${VARLIK_INDIR:-/home/claude/varlik_indir}
V=${HER3D_VARLIK:-/home/claude/varlik3d}
mkdir -p "$I" "$V/quaternius" "$V/kenney"
if [ -d /home/claude ] && [ ! -e /home/claude/w3d ]; then ln -s "$R" /home/claude/w3d; fi

# 1) Blender (Python modülü olarak; ekransız render)
python3 -c "import bpy" 2>/dev/null || pip install -q --break-system-packages bpy 2>&1 | tail -1

# 2) Kenney paketleri (CC0 modeller)
cek() { # depo  commit  klasör
  [ -d "$I/$3" ] && return
  for d in 1 2 3 4; do
    rm -rf "$I/$3"
    timeout 240 git clone -q --filter=blob:none "https://github.com/$1.git" "$I/$3" && git -C "$I/$3" checkout -q "$2" && return
    echo "indirme denemesi $d basarisiz, tekrar"; sleep $((d * 10))
  done
  return 1
}
cek KenneyNL/Starter-Kit-City-Builder   4535092b740b378b700efd9df9e27a631815b84a Starter-Kit-City-Builder
cek KenneyNL/Starter-Kit-3D-Platformer  3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0 Starter-Kit-3D-Platformer
cek KenneyNL/Starter-Kit-Basic-Scene    a6927e66ff8dd8e173660ce4825abe773c65f683 Starter-Kit-Basic-Scene

# 3) Quaternius paketleri (CC0) — sadece model dosyaları (.blend dosyaları alınmaz)
if [ ! -d "$I/tv/quaternius" ]; then
  git clone -q --filter=blob:none --no-checkout https://github.com/tilakpatell/tilakverse-assets.git "$I/tv"
  cd "$I/tv"
  git sparse-checkout set --no-cone '*License*' '*README*' \
    '/quaternius/stylized-nature-megakit/glTF/*' '/quaternius/stylized-nature-pack/glTF/*' \
    '/quaternius/downtown-city-megakit/Exports/glTF (Godot)/*' \
    '/quaternius/universal-animation-library/Unreal-Godot/UAL1.glb' \
    '/quaternius/universal-animation-library-2/Unreal-Godot/UAL2.glb' \
    '/quaternius/furniture-pack/FBX/*' '/quaternius/street-pack/FBX/*' '/quaternius/farm-animals/FBX/*'
  git checkout -q 85064399bbdacc0e8cc50807179490314bc4ff1c
  cd - >/dev/null
fi

# 4) Kısa yollar: $V/quaternius/{nature,nature2,city,furniture,street,animals,UAL1.glb,UAL2.glb}, $V/kenney/{city,platformer,arena}
Q="$I/tv/quaternius"
cp -n "$Q/universal-animation-library/Unreal-Godot/UAL1.glb" "$Q/universal-animation-library-2/Unreal-Godot/UAL2.glb" "$V/quaternius/"
ln -sfn "$Q/stylized-nature-megakit/glTF"            "$V/quaternius/nature"
ln -sfn "$Q/stylized-nature-pack/glTF"               "$V/quaternius/nature2"
ln -sfn "$Q/downtown-city-megakit/Exports/glTF (Godot)" "$V/quaternius/city"
ln -sfn "$Q/furniture-pack/FBX"                      "$V/quaternius/furniture"
ln -sfn "$Q/street-pack/FBX"                         "$V/quaternius/street"
ln -sfn "$Q/farm-animals/FBX"                        "$V/quaternius/animals"
ln -sfn "$I/Starter-Kit-City-Builder/models"         "$V/kenney/city"
ln -sfn "$I/Starter-Kit-3D-Platformer/models"        "$V/kenney/platformer"
ln -sfn "$I/Starter-Kit-Basic-Scene/sample/Mini Arena/Models/GLB format" "$V/kenney/arena"

# 5) Ucretsiz CC0 paketler (GitHub "varliklar" Release'inden): Poly Haven, ambientCG, Kenney, Quaternius
Y="$I/yeni"; mkdir -p "$Y"
TOKEN="${GH_TOKEN:-$(gh auth token 2>/dev/null)}"
DEPO="${GITHUB_REPOSITORY:-fatihemincakiroglu/her-telden-render}"
for z in polyhaven ambientcg kenney quaternius; do
  hedef="$Y/$z"; [ "$z" = quaternius ] && hedef="$Y/qoga/quaternius"
  [ -d "$hedef" ] && continue
  id=$(curl -s -H "Authorization: Bearer $TOKEN" "https://api.github.com/repos/$DEPO/releases/tags/varliklar" | python3 -c "import sys,json; print(next((a['id'] for a in json.load(sys.stdin).get('assets',[]) if a['name']=='$z.zip'),''))")
  [ -z "$id" ] && { echo "varlik bulunamadi: $z"; continue; }
  curl -sL -H "Authorization: Bearer $TOKEN" -H "Accept: application/octet-stream" -o "$Y/$z.zip" "https://api.github.com/repos/$DEPO/releases/assets/$id"
  if [ "$z" = quaternius ]; then mkdir -p "$Y/qoga"; unzip -q -o "$Y/$z.zip" -d "$Y/qoga"; else unzip -q -o "$Y/$z.zip" -d "$Y"; fi
  rm -f "$Y/$z.zip"
done
ln -sfn "$Y/polyhaven" "$V/polyhaven"; ln -sfn "$Y/ambientcg" "$V/ambientcg"
ln -sfn "$Y/kenney" "$V/kenney_oga"; ln -sfn "$Y/qoga/quaternius" "$V/quaternius_oga"

python3 -c "import bpy; print('Blender', bpy.app.version_string, 'hazir')"
echo "3D ortam hazir: kod /home/claude/w3d (her3d.py), varliklar $V"
