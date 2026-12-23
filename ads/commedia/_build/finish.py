"""Put the finished files into ads/commedia/<ad>/. python finish.py [stills|window|reels|overview] [ads]"""
import os, sys, shutil, numpy as np
from PIL import Image
import ads as A
from series import ADS, LIST
ROOT = os.path.dirname(A.HERE); NAMES = {'p45': 'feed_4x5', 'sq': 'square_1x1', 'st': 'story_9x16', 'wide': 'wide_16x9'}
ALL = list(ADS) + ['list']; folder = lambda n: os.path.join(ROOT, (LIST if n == 'list' else ADS[n])['dir'])
what = sys.argv[1].split(','); names = sys.argv[2].split(',') if len(sys.argv) > 2 else ALL
for n in names:
    os.makedirs(folder(n), exist_ok=True)
    if 'stills' in what:
        for f, o in NAMES.items(): Image.open(f'{A.WORK}/out/{n}_{f}.jpg').save(f'{folder(n)}/{o}.jpg', quality=92, subsampling=0, optimize=True, progressive=True)
    if 'reels' in what: shutil.copy(f'{A.WORK}/out/{n}_reel.mp4', f'{folder(n)}/reel_9x16.mp4')
    if 'window' in what:                                         # the store's monitors hang sideways: portrait art, turned clockwise
        A.typeset([(n, 'win', 2)]); s = A.Scene(n, 'win', 2, 1); s.grain = s.grain * 0; im = (s.frame() * 255 + .5).astype(np.uint8); assert im.shape == (3840, 2160, 3)
        Image.fromarray(np.rot90(im, -1)).save(f'{folder(n)}/window_display_3840x2160.png', optimize=True); print('window', n, flush=True)
if 'overview' in what:
    w, h, g = 720, 900, 24; S = Image.new('RGB', (w * 3 + g * 4, h * 3 + g * 4), '#160809')
    for i, n in enumerate(ALL): S.paste(Image.open(f'{folder(n)}/feed_4x5.jpg').resize((w, h), Image.LANCZOS), (g + i % 3 * (w + g), g + i // 3 * (h + g)))
    S.save(f'{ROOT}/overview.jpg', quality=90, optimize=True, progressive=True)
