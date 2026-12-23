#!/bin/sh
# One-time setup. Python 3.13 (the Blender module needs it), Node with Playwright, ffmpeg.
#   sh setup.sh          packages + the two ad fonts: enough to change a price and rebuild
#   sh setup.sh photos   also the upscaler, the outline model (1 GB) and the label fonts, for new bottle photos
set -e
cd "$(dirname "$0")"; mkdir -p work/fonts/ttf work/models work/w; H=$(pwd)
python3 -m pip install bpy==5.2.6 numba opencv-python-headless pillow OpenEXR
font() { d="work/fonts/$2"; [ -d "$d" ] || { t=$(npm pack "$1" --silent --pack-destination work/fonts); mkdir -p "$d"; tar -xzf "work/fonts/$t" -C "$d" --strip-components 1; rm "work/fonts/$t"; }; }
font @fontsource-variable/grenze-gotisch grenze-gotisch
font @fontsource-variable/grenze grenze
if [ "$1" = photos ]; then
  python3 -m pip install onnx onnxruntime fonttools brotli
  font @fontsource/jost jost; font @fontsource/vesper-libre vesper-libre
  python3 -c "
from fontTools.ttLib import TTFont
for s, d in (('jost/files/jost-latin-500-normal', 'Jost-500'), ('jost/files/jost-latin-600-normal', 'Jost-600'), ('vesper-libre/files/vesper-libre-latin-700-normal', 'Vesper-700')):
    f = TTFont('work/fonts/%s.woff2' % s); f.flavor = None; f.save('work/fonts/ttf/%s.ttf' % d)"
  [ -f work/models/RealESRGAN_x4plus.pth ] || curl -fL -o work/models/RealESRGAN_x4plus.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
  [ -f work/models/BiRefNet-general-epoch_244.onnx ] || curl -fL -o work/models/BiRefNet-general-epoch_244.onnx https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-epoch_244.onnx
fi
