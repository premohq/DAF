"""Print stage: G-buffers -> a two-ink engraving on coloured stock."""
import numpy as np, cv2
import engrave as E
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

class Plate:
    """Static hatch geometry for one scene at one size; `ink(tone)` re-inks it for any lighting."""
    def __init__(s, g, W, H, ss, pitch=7.6, cross=1.0, sky=None, seed=1):
        s.ss = ss; h, w = H * ss, W * ss; s.h, s.w = h, w; s.k = W / 1080 if W <= H else H / 1080
        g = {k: (v if v.shape == (h, w) else cv2.resize(v, (w, h), interpolation=cv2.INTER_NEAREST if k == 'mat' else cv2.INTER_LINEAR)) for k, v in g.items()}
        s.g = g; s.mask = g['a'] > .5; p = pitch * ss * s.k
        hu, hv = g['hu'].copy(), g['hv'].copy()
        s.sky = ~s.mask
        if sky is not None: hu[s.sky], hv[s.sky] = sky[0][s.sky], sky[1][s.sky]
        s.F = E.prep(hu, p, 2 * ss); s.G = E.prep(hv, p * 1.05, 2 * ss)
        z = np.where(s.mask, g['z'], 3e3); mat = np.where(s.mask, np.round(g['mat']), 0).astype(np.float32)
        s.edge = E.edges(z, mat, 1.5 * ss * s.k); s.mat = mat
        s.wob = 1 + .10 * E.noise(h, w, 9 * ss * s.k, seed) + .07 * E.noise(h, w, 40 * ss * s.k, seed + 1)
    def ink(s, T, phase=0., cross=.52, edge=.9):
        T = np.clip(T, 0, 1) * s.wob
        a = E.lines(s.F, np.minimum(T * .93, 1), phase, 1.1)
        c = E.smoothstep(cross, 1., T) * .62
        b = E.lines(s.G, c, 0., 1.1)
        return np.maximum(np.maximum(a, b), s.edge * edge)

def down(a, ss):
    return cv2.resize(a, (a.shape[1] // ss, a.shape[0] // ss), interpolation=cv2.INTER_AREA) if ss > 1 else a

def paper(H, W, k, seed=5):
    n = E.noise(H, W, 1.2 * k, seed) * .5 + E.noise(H, W, 3 * k, seed + 1) * .3 + E.noise(H, W, 90 * k, seed + 2) * .5
    return n

def mix(bg, col, a): a = a[..., None] if a.ndim == 2 else a; return bg * (1 - a) + np.asarray(col, np.float32) * a
