"""9:16 Reels: the plate engraves itself, the bottle lands, the world keeps moving. python reel.py <ad> [seconds]"""
import os, sys, subprocess, numpy as np, cv2, time
os.environ.setdefault('NUMBA_NUM_THREADS', '1')
from multiprocessing import Pool
from PIL import Image
import engrave as E, press as P, ads as A
from series import ADS, LIST
cv2.setNumThreads(1); FPS = 30
def ease(x): x = np.clip(x, 0, 1); return 1 - (1 - x) ** 3
def back(x): x = np.clip(x, 0, 1); c = 1.4; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ramp(t, a, b): return float(np.clip((t - a) / (b - a), 0, 1))

def init(name):
    A.typeset([(name, 'st', 1)]); s = A.Scene(name, 'st', 1, 1)
    s.lay = {}
    for k in ('h', 'nm', 'p', 'row', 'x'): s.lay[k] = np.asarray(Image.open(f'{A.TY}{name}_st_{k}.png').convert('RGBA'), np.float32) / 255
    return s

def over(dst, src, m=1., dy=0):
    a = src[..., 3:] * (m[..., None] if np.ndim(m) else m); c = src[..., :3]
    if dy: a = np.roll(a, dy, 0); c = np.roll(c, dy, 0)
    al = a + dst[..., 3:] * (1 - a); o = np.where(al > 1e-4, (c * a + dst[..., :3] * dst[..., 3:] * (1 - a)) / np.maximum(al, 1e-4), 0); return np.concatenate([o, al], -1).astype(np.float32)

def wipe(s, t, a, b, soft=140):                                 # ink rolls on from the left
    x = s.X; W = s.W; p = ease(ramp(t, a, b)) * (W + soft * 2) - soft; return 1 - E.smoothstep(p - soft, p, x + 26 * E.noise(s.H, s.W, 34, 9)).astype(np.float32)

def draw(s, t, D):
    ad, sc, L = s.ad, s.ad['scene'], s.L; H, W = s.H, s.W; lst = s.name == 'list'
    # engraving spreads outward from behind the bottle
    if lst: cx, cy, R = 540, 900, 1300
    else: bx, by, bh = L['prod']; cx, cy, R = bx, by - bh * .55, 1500
    r = np.hypot(s.X - cx, s.Y - cy) / R; g = ramp(t, 0, 1.25); grow = (.10 + .90 * E.smoothstep(0, .35, g * 1.5 - r)).astype(np.float32) if g < 1 else 1.
    loop = t / D; gain = 1.; phase = 0.; sky = None; ft = loop
    if sc in ('gate', 'portal'): gain = 1 + .10 * np.sin(t * 7.1) * np.sin(t * 2.3 + 1) + .05 * np.sin(t * 13)
    if sc == 'key': gain = 1 + .10 * np.sin(2 * np.pi * loop * 2)
    if sc in ('gate', 'key'):
        th = np.arctan2(s.Y - cy, s.X - cx); q = .5 + .5 * np.sin(th * 9 + 2 * np.pi * loop * (3 if sc == 'gate' else 2)) * np.sin(th * 4 - 2 * np.pi * loop * 2)
        sky = lambda T, Lg: (np.where(s.sky, T * (.55 + .9 * q), T), Lg)
    if sc == 'ice':
        b = (s.X * .8 + s.Y * .5) / 1500 - (((t - 1.2) / 2.4) % 1) * 2.4 + .55; gain = (1 + .85 * np.exp(-(b / .11) ** 2)).astype(np.float32)
    if sc == 'pit':                                              # light falls circle by circle, then rests on the floor
        y0, y1 = by - bh * .98, by; q = ease(ramp(t, .5, 2.6)); yb = y0 + (y1 - y0) * q; w = 90 + 260 * ramp(t, 2.3, 3.0)
        gain = (.55 + .45 * ramp(t, 2.2, 3.0) + 1.0 * np.exp(-((s.Y - yb) / w) ** 2) * (1 - .55 * ramp(t, 2.4, 3.4)) + .05 * np.sin(t * 5)).astype(np.float32)
    if sc in ('agave', 'island'):                                # sunrise
        u = ease(ramp(t, .1, 2.2)); gain = .55 + .45 * u; rise = (1 - u) * bh * (.55 if sc == 'agave' else .22)
        def sky(T, Lg):
            _, _, T1, L1 = A.fields(ad, 'st', s.X, s.Y - rise, 1., loop); return np.where(s.sky, T1, T), np.where(s.sky, L1, Lg)
        if sc == 'agave': q = s.X + s.Y * .5 - (-900 + 3600 * ramp(t, 2.0, 6.0)) + 120 * E.noise(s.H, s.W, 300, 4); gain = (gain * (1 - .50 * np.exp(-(q / 330) ** 2))).astype(np.float32)   # a cloud crosses the field
        if sc == 'island':                                       # light runs over the water
            hy = by - bh * .69; k = E.smoothstep(hy + 2, hy + 60, s.Y) * (s.pl.mat < 1.5); v = np.maximum(s.Y - hy, 0) ** .62
            w = np.sin(v * 1.35 - 2 * np.pi * loop * 4 + 2.2 * np.sin(s.X * .009 + v * .25) + 1.5 * np.sin(s.X * .021 - 2 * np.pi * loop * 2)); gain = (gain * (1 + .55 * k * np.clip(w, -.6, 1))).astype(np.float32)
    if sc == 'clouds': gain = 1 + .06 * np.sin(2 * np.pi * loop); ft = loop * 3
    if sc == 'wind': ft = loop
    # product: drops in and settles
    pr = None
    if not lst:
        k = ramp(t, .55, 1.15); C, Al = A.product_layer(ad, 'st', 1, W, H, ft) if sc == 'wind' else s.prod
        if k <= 0: pr = (C, Al * 0)
        elif k < 1: d = int((1 - back(k)) * -900); pr = (np.roll(C, d, 0), np.roll(Al, d, 0)); pr[1][d:] = 0 if d < 0 else pr[1][d:]
        else: pr = (C, Al)
    # type: headline first (it is the hook), then name, price stamps on
    ty = np.zeros((H, W, 4), np.float32); ty = over(ty, s.lay['x']); ty = over(ty, s.lay['h'], wipe(s, t, -.35, .55))
    if lst:
        y0, st = L['r'][2], L['r'][3]
        for i in range(8):
            q = ramp(t, .9 + i * .30, 1.3 + i * .30)
            if q > 0: m = ((s.Y >= y0 + i * st - 1) & (s.Y < y0 + (i + 1) * st - 1)).astype(np.float32) * wipe(s, t, .9 + i * .30, 1.35 + i * .30); ty = over(ty, s.lay['row'], m)
    else:
        ty = over(ty, s.lay['nm'], wipe(s, t, 1.25, 1.9)); q = ramp(t, 1.75, 2.0)
        if q > 0:
            l = s.lay['p']
            if q < 1:
                ys, xs = np.where(l[..., 3] > .1); c = (float(xs.mean()), float(ys.mean())); z = 1 + .55 * (1 - q) ** 2; l = cv2.warpAffine(l, cv2.getRotationMatrix2D(c, 0, z), (W, H)); l = l * np.float32([1, 1, 1, min(1, q * 1.6)])
            ty = over(ty, l)
    return s.frame(ft if sc in ('wind', 'agave', 'clouds') else 0., gain, grow, 0., ty, pr, sky)

_S = None; _D = 6.
def work(i): return cv2.imencode('.jpg', (draw(_S, i / FPS, _D)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96])[1].tobytes()
if __name__ == '__main__':
    name = sys.argv[1]; _D = float(sys.argv[2]) if len(sys.argv) > 2 else (8. if name == 'list' else 6.); _S = init(name); t0 = time.time()
    if len(sys.argv) > 3:                                        # stills for checking: reel.py ad 6 0,.5,1,2
        for t in sys.argv[3].split(','): open(f'{A.WORK}/out/reel_{name}_{t}.jpg', 'wb').write(work(int(float(t) * FPS)))
        print('stills', time.time() - t0); sys.exit()
    out = f'{A.WORK}/out/{name}_reel.mp4'; N = int(_D * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-maxrate', '10M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(int(os.environ.get('JOBS', 4))) as p:
        for b in p.imap(work, range(N), chunksize=3): ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); print('REEL', name, N, 'frames', round(time.time() - t0), 's', flush=True)
