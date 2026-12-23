"""Casamigos box, last pass: the bottle labels behind the window are ~40 px wide in the photo, so their logo is re-set from the
box's own large logo; the patches around TEQUILA BLANCO / TEQUILA REPOSADO are blended out. python relabel.py"""
import os, numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, 'cutouts/casamigos.png')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
im = np.asarray(Image.open(F), np.float32) / 255; c, a = im[..., :3].copy(), im[..., 3:]
# --- flavour lines: rebuild the card between two clean rows, keep only the cream lettering
def clean(x0, y0, x1, y1, tx):
    r = c[y0:y1, x0:x1].copy(); top = cv2.GaussianBlur(c[y0 - 16:y0 - 4, x0:x1].mean(0, keepdims=True), (0, 0), 14, borderType=cv2.BORDER_REPLICATE); bot = cv2.GaussianBlur(c[y1 + 4:y1 + 16, x0:x1].mean(0, keepdims=True), (0, 0), 14, borderType=cv2.BORDER_REPLICATE)
    t = np.linspace(0, 1, y1 - y0)[:, None, None]; bg = top * (1 - t) + bot * t; bg = bg + np.random.default_rng(1).normal(0, .006, bg.shape)
    m = ss(.62, .78, r[..., 0]); m[tx[1] - y0:] = 0; m[:tx[0] - y0] = 0; m = m[..., None]; o = bg * (1 - m) + r * m
    e = np.zeros(o.shape[:2]); e[8:-8, 14:-14] = 1; e = cv2.GaussianBlur(e, (0, 0), 5)[..., None]; c[y0:y1, x0:x1] = r * (1 - e) + o * e
clean(130, 662, 868, 778, (676, 726))
# --- logo as two masks from the front of the box
L = c[118:604, 258:722]; lu = L @ np.float32([.3, .59, .11])
fan = ss(.60, .72, L[..., 1]); fan[284:] *= 0; fan = cv2.morphologyEx(fan, cv2.MORPH_CLOSE, np.ones((3, 3))); word = ss(.70, .86, lu); word[:284] = 0
def put(cx, top, w, tone):
    k = w / L.shape[1]; h = int(L.shape[0] * k); x0 = int(cx - w / 2); R = c[top:top + h, x0:x0 + w]; f = cv2.resize(fan, (w, h), interpolation=cv2.INTER_AREA)[..., None]; t = cv2.resize(word, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    # paper: the label's own colour, taken from its clean pixels around the logo
    H, W = R.shape[:2]; p = np.sort(R.reshape(-1, 3), 0); lum = R @ np.float32([.3, .59, .11]); ok = (lum > np.quantile(lum, .50)) & (R[..., 0] > R[..., 1] + .004) & (R[..., 0] > R[..., 2] + .01); wgt = ok.astype(np.float32)[..., None]
    pap = cv2.GaussianBlur(R * wgt, (0, 0), 26) / np.maximum(cv2.GaussianBlur(ok.astype(np.float32), (0, 0), 26), 1e-3)[..., None]; pap = pap + np.random.default_rng(2).normal(0, .012, pap.shape[:2])[..., None]
    n = pap * (1 - f) + np.float32([.10, .62, .55]) * tone * f; n = n * (1 - t) + np.float32([.10, .10, .09]) * t
    e = np.zeros((H, W)); e[7:-7, 7:-7] = 1; e = cv2.GaussianBlur(e, (0, 0), 4)[..., None]; c[top:top + h, x0:x0 + w] = R * (1 - e) + n * e
put(94 + 176, 962 + 288, 212, .95); put(94 + 578, 962 + 306, 240, .86)
Image.fromarray((np.clip(np.concatenate([c, a], 2), 0, 1) * 255 + .5).astype(np.uint8)).save(F)
