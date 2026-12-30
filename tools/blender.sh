#!/usr/bin/env bash
# Runs a model script in a fresh background Blender and compresses what it publishes.
#   tools/blender.sh models/gear.py [texture size, default 1024]
# Files land in assets/ under the published name. Previews and .blend files stay in
# models/out/, which git ignores. Set KEEP=1 to skip the copy into assets/.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
script=$(realpath "$1"); size=${2:-1024}
out="$root/models/out/$(basename "$script" .py)"; mkdir -p "$out"
blender=${BLENDER:-$(command -v blender || ls -d "/mnt/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)}
sources=${EMBERFALL_SOURCES:-$HOME/.cache/emberfall}
at() { case "$blender" in *.exe) wslpath -w "$1" ;; *) echo "$1" ;; esac; }
export EMBERFALL_OUT=$(at "$out") EMBERFALL_SOURCES=$(at "$sources") PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$(at "$root/models")
export WSLENV="EMBERFALL_OUT:EMBERFALL_SOURCES:PYTHONDONTWRITEBYTECODE:PYTHONPATH${WSLENV:+:$WSLENV}"
touch "$out/.start"
cd "$out"
log="$out/log.txt"; status=0
"$blender" --background --factory-startup --python-use-system-env --python-exit-code 1 --python "$(at "$script")" >"$log" 2>&1 || status=$?
grep -vE 'WARNING Path|HIPEW|^$|Blender quit|^Info: (Baking|Saved)|^Fra:|\| INFO' "$log" || true
[ "$status" = 0 ] || exit "$status"
[ -n "${KEEP:-}" ] && exit
find "$out" -name '*.glb' -not -name '*.packed.glb' -newer "$out/.start" | while read -r file; do
  name=${file#"$out"/}; name=${name%.glb}
  mkdir -p "$(dirname "$root/assets/$name")"
  npx --yes @gltf-transform/cli@4.5.1 optimize "$file" "$out/tmp.packed.glb" --compress meshopt --texture-compress webp --texture-size "$size" --simplify false --join false --flatten false --instance false --palette false >/dev/null
  mv "$out/tmp.packed.glb" "$root/assets/$name.glb"
  echo "assets/$name.glb $(stat -c %s "$root/assets/$name.glb")"
done
