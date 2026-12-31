#!/usr/bin/env bash
# Compresses what models/people.py built and cuts it into the files of assets/people. The
# people share one range of numbers for their vertices, so that all the meshes of a person
# can share one skin.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out="$root/models/out/people"
tool() { npx --yes @gltf-transform/cli@4.5.1 "$@" >/dev/null; }
tool optimize "$out/people.glb" "$out/a.packed.glb" --compress false --texture-compress webp --texture-size "${1:-1024}" --simplify false --join false --flatten false --instance false --palette false
tool meshopt "$out/a.packed.glb" "$out/b.packed.glb" --level high --quantization-volume scene --quantize-position 13 --quantize-normal 8 --quantize-texcoord 12 --quantize-weight 8 --quantize-color 8
npm install --silent --no-save --prefix "$out/tools" @gltf-transform/{core,extensions,functions}@4.5.1 meshoptimizer@1.3.0
node "$root/models/people_split.mjs" "$out/b.packed.glb" "$root/assets/people" "$out/tools"
cp "$out/people_clips.bin" "$root/assets/"
ls -l "$root"/assets/people*
