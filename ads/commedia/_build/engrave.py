"""Line engraving: tone -> swelling ink lines that follow a scalar field at constant screen-space pitch."""
import numpy as np, cv2
from numba import njit, prange

def prep(u, pitch, smooth=3.):
    """Pre-compute, per pixel, the octave-snapped phase of field u so lines stay `pitch` px apart anywhere."""
    u = u.astype(np.float32)
    gx = cv2.Sobel(u, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(u, cv2.CV_32F, 0, 1, ksize=3) / 8
    g = np.sqrt(gx * gx + gy * gy) + 1e-7
    gm = cv2.medianBlur(g.astype(np.float32), 5); g = np.where(g > gm * 3, gm, g)      # angular fields jump at +-pi: no seam there
    lg = np.log2(g); lg = np.clip(lg, np.percentile(lg[::7, ::7], .5), np.percentile(lg[::7, ::7], 98.5))
    med = cv2.medianBlur(lg.astype(np.float32), 5); lg = cv2.GaussianBlur(med, (0, 0), smooth) if smooth else med
    L = -np.log2(pitch) - lg; l0 = np.floor(L)
    return u, g.astype(np.float32), l0.astype(np.float32), (L - l0).astype(np.float32)

@njit(parallel=True, fastmath=True, cache=True)
def _lines(u, g, l0, t, tone, phase, aa):
    H, W = u.shape; o = np.zeros((H, W), np.float32)
    for y in prange(H):
        for x in range(W):
            T = tone[y, x]
            if T <= .015: continue
            if T >= .97: o[y, x] = 1.; continue
            k = 2. ** l0[y, x]; pxs = g[y, x] * k                      # cycles per px at this octave
            if pxs < 1e-6: o[y, x] = T; continue
            s = 1. / pxs; tt = t[y, x]; tt = tt * tt * (3 - 2 * tt)
            p = u[y, x] * k + phase * k
            wm = T * s / (1 + tt)
            d = abs(p - np.floor(p + .5)) * s
            c = wm / 2 - d
            if tt > .02:
                q = p + .5; c2 = wm * tt / 2 - abs(q - np.floor(q + .5)) * s
                if c2 > c: c = c2
            c = c / aa + .5
            o[y, x] = 0. if c < 0 else (1. if c > 1 else c)
    return o

def lines(F, tone, phase=0., aa=1.1): return _lines(F[0], F[1], F[2], F[3], tone.astype(np.float32), np.float32(phase), np.float32(aa))

def smoothstep(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

_noise = {}
def noise(H, W, scale, seed=0):
    k = (H, W, scale, seed)
    if k not in _noise:
        r = np.random.default_rng(seed); n = r.standard_normal((max(2, int(H / scale) + 3), max(2, int(W / scale) + 3))).astype(np.float32)
        _noise[k] = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    return _noise[k]

def edges(z, mat, px):
    """Contour ink where depth or material jumps."""
    lz = np.log(np.clip(z, .01, 1e4)).astype(np.float32)
    k = np.ones((3, 3), np.uint8); e = cv2.dilate(lz, k) - cv2.erode(lz, k)
    m = cv2.dilate(mat, k) - cv2.erode(mat, k)
    b = ((e > .035) | (m > .4)).astype(np.float32)
    r = max(1, int(round(px))); b = cv2.dilate(b, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    return cv2.GaussianBlur(b, (0, 0), max(.5, px * .3))
