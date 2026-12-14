#!/bin/bash
# One-time setup for the realistic 3D reel pipeline in a fresh cloud container. Safe to run again (skips what exists).
# Installs: Blender 4.2.3, GL/EGL libs, MPFB 2 (MakeHuman for Blender) + CC0 asset packs, Kokoro TTS + Python libs,
# a base set of CC0 Poly Haven assets and CMU motion-capture clips.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; TC="$ROOT/.toolchain"; mkdir -p "$TC"
B="$TC/blender/blender-4.2.3-linux-x64/blender"
echo "== system libs"; (apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgl1 libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libegl-mesa0 libgl1-mesa-dri libgl1 libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6 >/dev/null)) || echo "WARN: apt failed"
command -v ffmpeg >/dev/null || apt-get install -y -q ffmpeg >/dev/null
echo "== blender"
if [ ! -x "$B" ]; then mkdir -p "$TC/blender"; curl -sfL https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz | tar -xJ -C "$TC/blender"; fi
echo "== mpfb + makehuman packs"
MP="$TC/mpfb"; mkdir -p "$MP/packs"
[ -f "$MP/mpfb.zip" ] || curl -sfL -o "$MP/mpfb.zip" https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip
[ -d /root/.config/blender/4.2/extensions/user_default/mpfb ] || "$B" -b --command extension install-file -r user_default -e "$MP/mpfb.zip" 2>&1 | tail -1
UD=/root/.config/blender/4.2/extensions/.user/user_default/mpfb/data; mkdir -p "$UD"
for p in makehuman_system_assets skins01 hair01 shirts01 pants01 shoes01 eyebrows01 eyelashes01; do
  [ -f "$MP/packs/$p.zip" ] || curl -sfL -o "$MP/packs/$p.zip" "https://files.makehumancommunity.org/asset_packs/$p/${p}_cc0.zip"
  [ -f "$UD/.done_$p" ] || { unzip -oq "$MP/packs/$p.zip" -d "$UD" && touch "$UD/.done_$p"; }
done
echo "== python libs + kokoro voice"
pip install -q kokoro-onnx soundfile faster-whisper opencv-python-headless pycairo pillow numpy 2>&1 | tail -1 || true
mkdir -p "$TC/kokoro"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -f "$TC/kokoro/$f" ] || curl -sfL -o "$TC/kokoro/$f" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"; done
echo "== poly haven base assets (CC0)"
P="python3 $ROOT/tools3d/phget.py"
for t in brown_mud_02 brown_mud_leaves_01 green_metal_rust rusty_painted_metal bark_brown_02 metal_plate; do $P tex $t >/dev/null; done
for m in grass_medium_01 old_tyre island_tree_01 rusted_wheel_rim_01 tree_stump_01 barrel_03 wooden_crate_01 rock_09; do $P model $m >/dev/null; done
$P hdri farmland_overcast 4k >/dev/null; $P hdri farm_field 2k >/dev/null
echo "== cmu mocap (free, no account)"
MC="$TC/mocap"; mkdir -p "$MC"
for c in 02_01 02_02 07_01 07_05 08_01 35_01 02_03 09_01 09_02 09_06 16_35 16_36 35_17 35_22 35_26; do s=${c%%_*}; [ -s "$MC/$c.bvh" ] || curl -sfL -o "$MC/$c.bvh" "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/$(printf %03d $((10#$s)))/$c.bvh" || rm -f "$MC/$c.bvh"; done
ls "$MC" | tr '\n' ' '; echo
echo "SETUP3D OK"
