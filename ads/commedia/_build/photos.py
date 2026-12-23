"""Only needed for new photos: crop each bottle out of the store photos, upscale 4x, find its outline. Then run products.py.
python photos.py [names]     (needs the two models from `sh setup.sh photos`)"""
import os, sys, numpy as np
from PIL import Image
import sr
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('WORK', os.path.join(HERE, 'work')); W = WORK + '/w/'; os.makedirs(W, exist_ok=True)
photo = lambda n: Image.open(os.path.join(HERE, f'../../_build/photos/IMG_{n}.JPEG')).convert('RGB')
UP = {'barton_a': (6718, (840, 1700, 965, 2015)), 'barton_b': (6718, (715, 1465, 845, 1760)), 'fris_b': (6717, (910, 1260, 1075, 1600)), 'absolut': (6717, (370, 1155, 625, 1395)),
      'tere_a': (6717, (895, 760, 1020, 1060)), 'casa': (6718, (575, 520, 940, 1045)), 'patron': (6713, (380, 985, 900, 1735))}      # small in the photo: upscale first
BIG = {'repo': (6667, (290, 0, 1020, 2160)), 'blanco': (6665, (270, 0, 1020, 2230)), 'patron': (6713, (330, 850, 960, 1760))}           # big enough as shot

def upscale(im, T=270, O=24):                                    # in overlapping tiles, to stay inside memory
    w, h = im.size; o = np.zeros((h * 4, w * 4, 3)); wt = np.zeros((h * 4, w * 4, 1)); r = lambda n: np.minimum(np.minimum(np.arange(n) + 1, np.arange(n)[::-1] + 1) / (O * 2), 1)
    for y in range(0, max(h - O, 1), T - O):
        for x in range(0, max(w - O, 1), T - O):
            t = np.asarray(sr.up(im.crop((x, y, min(x + T, w), min(y + T, h)))), float); m = np.outer(r(t.shape[0]), r(t.shape[1]))[..., None]
            o[y * 4:y * 4 + t.shape[0], x * 4:x * 4 + t.shape[1]] += t * m; wt[y * 4:y * 4 + t.shape[0], x * 4:x * 4 + t.shape[1]] += m
    return Image.fromarray((o / wt).clip(0, 255).astype(np.uint8))

_s = None
def outline(im):
    global _s
    import onnxruntime as ort
    if _s is None: k = ort.SessionOptions(); k.enable_cpu_mem_arena = False; k.enable_mem_pattern = False; _s = ort.InferenceSession(WORK + '/models/BiRefNet-general-epoch_244.onnx', k, providers=['CPUExecutionProvider'])
    a = ((np.asarray(im.resize((1024, 1024), 3), np.float32) / 255 - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32).transpose(2, 0, 1)[None]
    m = 1 / (1 + np.exp(-_s.run(None, {_s.get_inputs()[0].name: a})[-1].squeeze())); return Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, 3)

if __name__ == '__main__':
    want = sys.argv[1:] or sorted(set(UP) | set(BIG))
    if not os.path.exists(sr.D + 'x4.onnx'): sr.build()
    for k in want:
        if k in UP: n, b = UP[k]; upscale(photo(n).crop(b)).save(f'{W}x4_{k}.png'); print('x4', k, flush=True)
    for k in want:
        if k == 'casa': continue                                 # the box is a flat shape: its corners are set by hand in products.py
        im = photo(BIG[k][0]).crop(BIG[k][1]) if k in BIG else Image.open(f'{W}x4_{k}.png'); im.save(f'{W}c_{k}.png'); outline(im).save(f'{W}m_{k}.png'); print('mask', k, flush=True)
