"""Cut the store's own bottles out of the in-store photos: clean outline, straight axis, neutral glass."""
import numpy as np, cv2, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SC = os.environ.get('WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')) + '/w/'
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'cutouts'); os.makedirs(OUT, exist_ok=True)

def catmull(P, n=16, closed=True):
    P = np.array(P, float); N = len(P); o = []
    for i in range(N if closed else N - 1):
        p0, p1, p2, p3 = (P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]) if closed else (P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, N - 1)])
        d = np.linalg.norm(p2 - p1)
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        o.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.vstack(o)

def poly_mask(shape, segs, soft=1.2):
    """segs: list of ('s'|'l', points): smooth or straight runs, joined in order."""
    pts = []
    for kind, p in segs: pts += list(catmull(p, 14, False)) + [p[-1]] if kind == 's' else list(map(tuple, p))
    h, w = shape; m = np.zeros((h * 4, w * 4), np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts) * 4).astype(np.int32)], 255)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), soft)

def rgb(p): return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255
def save(a, m, name):
    ys, xs = np.where(m > .5); y0, y1, x0, x1 = max(ys.min() - 2, 0), ys.max() + 3, max(xs.min() - 2, 0), xs.max() + 3
    o = np.dstack([a, m])[y0:y1, x0:x1]; Image.fromarray((o.clip(0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name + '.png')); print(name, o.shape[:2])

def warp(a, m, M, size):
    f = lambda x: cv2.warpAffine(x, M, size, flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    return f(a).clip(0, 1), cv2.warpAffine(m, M, size, flags=cv2.INTER_LINEAR)

def straighten(a, m, y0f=.06, y1f=.9, taper=0., keep=1.):
    """Rotate so the mask's centre line is vertical; optionally undo the wide-angle taper of the body."""
    ys = np.where((m > .5).any(1))[0]; lo, hi = ys[0], ys[-1]; Y = np.arange(int(lo + (hi - lo) * y0f), int(lo + (hi - lo) * y1f), 4)
    c = [(np.where(m[y] > .5)[0][[0, -1]]).mean() for y in Y]; k = np.polyfit(Y, c, 1)[0]
    ang = -np.degrees(np.arctan(k)) * keep; h, w = m.shape; pad = 80
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1); M[:, 2] += pad
    a, m = warp(a, m, M, (w + 2 * pad, h + 2 * pad)); print('  rot %.2f' % ang)
    if taper:
        ys = np.where((m > .5).any(1))[0]; lo, hi = ys[0], ys[-1]; H, W = m.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = np.median([(np.where(m[y] > .5)[0][[0, -1]]).mean() for y in range(lo + (hi - lo) // 3, hi - 60, 5)])
        t = np.clip((yy - lo) / (hi - lo), 0, 1); s = 1 + taper * (t - .5) * 2
        mx = (cx + (xx - cx) / s).astype(np.float32)
        a = cv2.remap(a, mx, yy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).clip(0, 1); m = cv2.remap(m, mx, yy, cv2.INTER_LINEAR)
    return a, m

def lumi(a): return a @ np.float32([.299, .587, .114])
def neutral(a, w, tint=(1, 1, 1), amt=1., gain=1., gamma=1., lift=0.):
    """Take the shop's colour casts out of the glass (weight map w), leaving highlights and refraction."""
    g = np.clip(lumi(a), 0, 1)[..., None] ** gamma * gain + lift
    b = a * (1 - amt) + g * np.float32(tint) * amt; w = w[..., None]
    return (a * (1 - w) + b * w).clip(0, 1)
def soft(m, s): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
def sharpen(a, r=1.6, k=.5): return (a + (a - cv2.GaussianBlur(a, (0, 0), r)) * k).clip(0, 1)
def curve(a, c): return (a + c * (a - .5) * a * (1 - a) * 4).clip(0, 1)
FONT = os.environ.get('WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')) + '/fonts/ttf/'
def text(a, s, xy, px, col, font='Jost-600.ttf', ang=0, track=0, cover=None, blur=.6, op=.95, fe=1.5):
    """Re-set a line of small label print the upscaler could not read (wording checked against the photo)."""
    a = a.clip(0, 1); im = Image.fromarray((a * 255).astype(np.uint8))
    if cover is not None:
        (x0, y0, x1, y1), q = cover; r = a[int(y0):int(y1), int(x0):int(x1)].reshape(-1, 3); l = r @ np.float32([.3, .59, .11]); lo, hi = np.quantile(l, q)
        c = tuple(int(v * 255) for v in r[(l >= lo) & (l <= hi)].mean(0)); mm = Image.new('L', im.size, 0); ImageDraw.Draw(mm).polygon(rotbox(x0, y0, x1, y1, ang), fill=255)
        im.paste(Image.new('RGB', im.size, c), (0, 0), mm.filter(ImageFilter.GaussianBlur(fe)))
    f = ImageFont.truetype(FONT + font, px * 4); w = sum(f.getlength(ch) + track * 4 for ch in s) - track * 4
    L = Image.new('L', (int(w) + 40, px * 8), 0); d = ImageDraw.Draw(L); x = 20
    for ch in s: d.text((x, px * 4), ch, font=f, fill=int(255 * op), anchor='lm'); x += f.getlength(ch) + track * 4
    L = L.resize((L.width // 4, L.height // 4), Image.LANCZOS).rotate(ang, expand=True, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.new('RGB', L.size, col), (int(xy[0] - L.width / 2), int(xy[1] - L.height / 2)), L)
    return np.asarray(im, np.float32) / 255
def rotbox(x0, y0, x1, y1, ang):
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); t = np.radians(-ang); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    return [tuple(R @ (np.array(p) - c) + c) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]

def dbg(a, m, name):
    o = a * m[..., None] + np.float32([1, 0, .8]) * (1 - m[..., None]); Image.fromarray((o * 255).astype(np.uint8)).save(SC + 'd_' + name + '.png')

# ------------------------------------------------------------------------------------------------
def reposado():
    a = rgb(SC + 'c_repo.png'); m = np.asarray(Image.open(SC + 'm_repo.png'), np.float32) / 255
    a, m = straighten(a, m, .25, .9, .035)
    H, W = m.shape; sat = a.max(2) - a.min(2); L = lumi(a)
    glass = soft((sat > .16) & (m > .5), 5)                        # the liquid: let it glow
    b = a ** .66 * np.float32([1.24, 1.02, .66]); a = a * (1 - glass[..., None] * .8) + b.clip(0, 1) * glass[..., None] * .8
    save(sharpen(curve((a * 1.06).clip(0, 1), .28), 1.8, .35), m, 'reposado')
def blanco():
    a = rgb(SC + 'c_blanco.png'); m = np.asarray(Image.open(SC + 'm_blanco.png'), np.float32) / 255
    a, m = straighten(a, m, .25, .9, .03)
    sat = a.max(2) - a.min(2); blue = ((a[..., 2] - a[..., 0]) > .16)
    w = soft(((~blue) & (m > .3)).astype(np.float32), 3) * .75
    a = neutral(a, w, (.96, 1.0, 1.05), 1., 1.04)
    save(sharpen(curve(a, .35), 1.8, .35), m, 'blanco')
def patron():
    a = rgb(SC + 'x4_patron.png'); m = np.asarray(Image.open(SC + 'm_patron.png'), np.float32) / 255
    m = cv2.resize(m[135:885, 50:570], (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    src = np.float32([(392, 1007), (862, 1035), (822, 1715), (424, 1660)]); src = (src - np.float32([380, 985])) * 4   # box face -> square-on
    w, h = 1500, 2160; dst = np.float32([(0, 0), (w, 0), (w, h), (0, h)]); M = cv2.getPerspectiveTransform(src, dst)
    a = cv2.warpPerspective(a, M, (w, h), flags=cv2.INTER_LANCZOS4).clip(0, 1); m = cv2.warpPerspective(m, M, (w, h))
    m = np.clip((m - .35) / .5, 0, 1); m = cv2.GaussianBlur(m, (0, 0), 1.5)
    # orange printed around the glass edge bleeds in: pull it toward the liquid colour near the rim
    rim = np.clip(1 - cv2.erode(m, np.ones((15, 15))), 0, 1) * ((a[..., 0] - a[..., 2]) > .45) * (a[..., 1] < .55)
    rim[: int(h * .43)] = 0; g = lumi(a)[..., None] * np.float32([1.15, 1.05, .72]) * 1.25
    a = a * (1 - soft(rim, 2)[..., None]) + g.clip(0, 1) * soft(rim, 2)[..., None]
    save(sharpen(curve(a, .3), 2, .3), m, 'patron')
def absolut():
    a = rgb(SC + 'x4_absolut.png'); S = a.shape[0] / 900 * 1.0
    P = lambda *p: [((x) * S, y * S) for x, y in p]
    k = 1.019
    seg = [('s', P(*[(x * k, y * k) for x, y in ((158, 92), (163, 77), (190, 66), (238, 62), (285, 66), (313, 77), (318, 92))])),
           ('l', P(*[(x * k, y * k) for x, y in ((318, 163), (302, 172), (303, 312))])),
           ('s', P(*[(x * k, y * k) for x, y in ((305, 318), (345, 332), (400, 362), (438, 405), (455, 455), (459, 520), (458, 700), (457, 812))])),
           ('l', P(*[(x * k, y * k) for x, y in ((38, 812),)])),
           ('s', P(*[(x * k, y * k) for x, y in ((38, 812), (38, 700), (41, 520), (45, 455), (62, 405), (98, 362), (145, 333), (172, 318))])),
           ('l', P(*[(x * k, y * k) for x, y in ((174, 312), (174, 172), (160, 163))]))]
    m = poly_mask(a.shape[:2], seg); blue = soft((a[..., 2] - a[..., 0]) > .14, 1.5)
    L = lumi(a); a = neutral(a, 1 - blue, (.95, 1.0, 1.06), 1, 1.18, 1.0, .03)
    a = a * (1 - blue[..., None]) + np.float32([.07, .13, .55]) * (.75 + .9 * L[..., None]) * blue[..., None]
    dbg(a, m, 'absolut'); a, m = straighten(a, m, .02, .3); save(sharpen(curve(a, .15), 2, .3), m, 'absolut')
def barton():
    b = rgb(SC + 'x4_barton_b.png'); a = rgb(SC + 'x4_barton_a.png'); H, W = b.shape[:2]
    pad = 170; b = np.vstack([np.repeat(b[:1], pad, 0), b]); H += pad; k = 1 / .975
    d = lambda *p: [((x - 462) * k, y * k + pad) for x, y in p]
    # cap: hidden under the shelf lip here, so take the same cap from the bottle beside it
    q = 1260 / 1150; c = a[int(66 * q):int(236 * q), int(180 * q):int(318 * q)]
    s = 1.085; c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC).clip(0, 1); ch, cw = c.shape[:2]
    R = cv2.getRotationMatrix2D((cw / 2, ch / 2), -2.5, 1); c = cv2.warpAffine(c, R, (cw, ch), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 1)
    X0, Y0 = d((655, 94))[0]; X0, Y0 = int(X0) + 1, int(Y0) - ch + 26
    mm = np.ones((ch, cw), np.float32); mm[-14:] = np.linspace(1, 0, 14)[:, None]
    g = lumi(c)[..., None]; c = c * .4 + g * .6
    b[Y0:Y0 + ch, X0:X0 + cw] = b[Y0:Y0 + ch, X0:X0 + cw] * (1 - mm[..., None]) + c * mm[..., None]
    capx = lambda *p: [(X0 + (x - 180) * q * s, Y0 + (y - 66) * q * s) for x, y in p]
    seg = [('s', capx((190, 100), (196, 84), (215, 75), (250, 71), (285, 75), (304, 86), (309, 103))), ('l', capx((308, 205),)),
           ('l', d((790, 96), (799, 245))), ('s', d((799, 252), (830, 275), (868, 308), (898, 348), (911, 398), (906, 440), (897, 480), (894, 560), (893, 700), (893, 850), (886, 930), (872, 985), (832, 1035), (765, 1060), (695, 1066), (620, 1058), (565, 1030), (533, 985), (522, 920), (520, 850), (521, 700), (524, 560), (528, 470), (519, 430), (517, 395), (530, 355), (560, 318), (600, 285), (636, 258))),
           ('l', d((638, 250), (658, 96)) + capx((191, 205),))]
    m = poly_mask((H, W), seg); L = lumi(b); R_, G_, B_ = b[..., 0], b[..., 1], b[..., 2]
    lab = np.zeros((H, W), np.uint8); cv2.fillPoly(lab, [np.int32(d((600, 520), (858, 512), (858, 925), (720, 965), (585, 930)))], 1); cv2.fillPoly(lab, [np.int32(d((655, 95), (792, 95), (800, 275), (640, 262)))], 1)
    glass = soft(1 - lab, 3); b = neutral(b, glass, (.98, 1, 1.03), .9, 1.12, .92, .03)
    b = np.where((lab[..., None] > 0), (b * 1.12).clip(0, 1), b)
    # base: the shipping case shows through on the lower left; mirror the clean right-hand side
    cx = int(d((707, 0))[0][0]); y0 = int(d((0, 975))[0][1]); fl = b[:, ::-1]; off = 2 * cx - W + 1
    fl = np.roll(fl, off, 1); w = np.zeros((H, W), np.float32); w[y0:, :cx - 30] = 1; w *= soft(1 - lab, 2) > .9; w = soft(w, 7)[..., None]; b = b * (1 - w) + fl * w
    x, y = d((733, 582))[0]
    b = text(b, 'BARTON', (x + 2, y), 36, (240, 236, 228), 'Vesper-700.ttf', 1.5, 1, ((x - 74, y - 20, x + 77, y + 19), (.15, .4)), .8)
    x, y = d((735, 740))[0]; b = text(b, 'PRODUCT OF', (x - 6, y - 9), 17, (225, 220, 210), 'Vesper-700.ttf', 1, 1, ((x - 66, y - 20, x + 62, y + 23), (.1, .4)), .7)
    b = text(b, 'THE U.S.A.', (x - 6, y + 12), 17, (225, 220, 210), 'Vesper-700.ttf', 1, 1, None, .7)
    x, y = d((727, 127))[0]; b = text(b, 'BARTON', (x, y), 21, (225, 220, 212), 'Vesper-700.ttf', 1, 1, ((x - 50, y - 15, x + 52, y + 13), (.1, .5)), .8)
    x, y = d((722, 260))[0]; b = text(b, '1.75 LITER', (x, y), 15, (244, 226, 222), 'Jost-600.ttf', 1, 1, ((x - 38, y - 11, x + 38, y + 11), (.1, .6)), .7)
    x0, y0 = d((612, 874))[0]; x1, y1 = d((842, 912))[0]; r = b[int(y0):int(y1), int(x0):int(x1)]; b[int(y0):int(y1), int(x0):int(x1)] = cv2.GaussianBlur(r, (0, 0), 3.2)   # fine print stays soft rather than invented
    dbg(b, m, 'barton'); b, m = straighten(b, m, .3, .85); save(sharpen(curve(b, .45), 1.8, .3), m, 'barton')
def fris():
    a = rgb(SC + 'x4_fris_b.png'); k = 1 / .8456; d = lambda *p: [((x - 1460) * k, y * k) for x, y in p]
    seg = [('s', d((1708, 78), (1722, 64), (1755, 55), (1790, 53), (1828, 58), (1852, 70), (1857, 85))), ('l', d((1853, 262),)),
           ('s', d((1861, 285), (1864, 335), (1878, 385), (1910, 434), (1950, 472), (1982, 500), (1990, 535), (1986, 620), (1983, 760), (1980, 920), (1970, 1088))),
           ('s', d((1521, 1088), (1520, 920), (1522, 760), (1520, 620), (1518, 535), (1526, 502), (1556, 474), (1604, 434), (1645, 388), (1664, 335), (1677, 285), (1697, 262)))]
    m = poly_mask(a.shape[:2], seg); L = lumi(a)
    warm = soft(((a[..., 0] - a[..., 2]) > -.01) & (L < .75), 6); a = neutral(a, warm, (.62, .84, 1.08), .85, 1.15)
    a = (a ** .88 * np.float32([.98, 1.12, 1.16])).clip(0, 1); x, y = d((1789, 646))[0]
    a = text(a, 'SMOOTH', (x, y - 11), 19, (28, 34, 62), 'Jost-600.ttf', 1, 3, ((x - 50, y - 18, x + 50, y + 17), (.35, .75)), .7, .95, 5); a = text(a, 'AS ICE', (x, y + 11), 19, (28, 34, 62), 'Jost-600.ttf', 1, 3, None, .7)
    dbg(a, m, 'fris'); a, m = straighten(a, m, .3, .9); save(sharpen(curve(a.clip(0, 1), .45), 2, .35), m, 'fris')
def teremana():
    a = rgb(SC + 'x4_tere_a.png'); k = 1 / .9583; d = lambda *p: [((x - 974) * k, y * k) for x, y in p]
    seg = [('l', d((1203, 92), (1213, 86), (1300, 82), (1306, 88), (1334, 94), (1331, 178), (1323, 208), (1325, 330), (1322, 430), (1318, 520))),
           ('s', d((1318, 526), (1352, 540), (1388, 572), (1408, 612), (1417, 662), (1418, 760), (1414, 900), (1404, 1050))),
           ('s', d((1047, 1050), (1044, 900), (1045, 760), (1047, 670), (1058, 620), (1082, 578), (1118, 546), (1164, 526))),
           ('l', d((1167, 430), (1176, 380), (1192, 300), (1206, 214), (1202, 180)))]
    m = poly_mask(a.shape[:2], seg); H, W = m.shape
    lab = np.zeros((H, W), np.uint8); cv2.fillPoly(lab, [np.int32(d((1057, 738), (1200, 762), (1330, 765), (1406, 752), (1395, 1060), (1040, 1060)))], 1)
    cv2.fillPoly(lab, [np.int32(d((1240, 82), (1303, 82), (1288, 432), (1220, 428)))], 1)
    glass = soft(1 - lab, 2.5); or_ = soft((a[..., 0] - a[..., 2] > .3).astype(np.float32), 4)
    a = neutral(a, np.maximum(glass, or_ > .3).astype(np.float32), (.90, 1.0, 1.10), 1, 1.5, .82, .06)
    a = np.where(lab[..., None] > 0, (a * np.float32([1.03, 1.05, 1.1])).clip(0, 1), a)
    red = soft(((a[..., 0] - a[..., 1]) > .12) & (np.arange(H)[:, None] > d((0, 1000))[0][1]), 5); a = neutral(a, red, (1, 1, 1), 1)
    navy = (62, 84, 118); c = (228, 230, 234)
    x, y = d((1249, 806))[0]; a = text(a, 'BLANCO', (x, y), 17, navy, 'Jost-600.ttf', 1, 3, ((x - 42, y - 12, x + 44, y + 12), (.6, .95)), .7)
    x, y = d((1154, 898))[0]; a = text(a, 'SMALL', (x, y - 10), 17, navy, 'Jost-600.ttf', 2, 3, ((x - 36, y - 23, x + 36, y + 23), (.6, .95)), .7); a = text(a, 'BATCH', (x, y + 12), 17, navy, 'Jost-600.ttf', 2, 3, None, .7)
    x, y = d((1262, 284))[0]; a = text(a, 'BLANCO', (x, y), 21, (90, 100, 120), 'Jost-600.ttf', 86, 4, ((x - 52, y - 13, x + 52, y + 13), (.6, .95)), .7)
    dbg(a, m, 'teremana'); a, m = straighten(a, m, .45, .95); save(sharpen(curve(a, .4), 1.8, .3), m, 'teremana')
def casamigos():
    hi = rgb(SC + 'x4_casa.png'); im = Image.open(os.path.join(HERE, '../../_build/photos/IMG_6718.JPEG')).convert('RGB').crop((575, 520, 940, 1045))
    lo = np.asarray(im.resize((hi.shape[1], hi.shape[0]), Image.LANCZOS), np.float32) / 255; lo = sharpen(lo, 4, .9)
    src = np.float32([(576, 26), (1119, 22), (1084, 1000), (549, 1014)]) + np.float32([300, 1020]); w, h = 1100, 2000
    M = cv2.getPerspectiveTransform(src, np.float32([(0, 0), (w, 0), (w, h), (0, h)])); f = lambda a: cv2.warpPerspective(a, M, (w, h), flags=cv2.INTER_CUBIC).clip(0, 1)
    hi, lo = f(hi), f(lo); w8 = np.zeros((h, w), np.float32); w8[1000:1675, 135:960] = 1; w8[640:760, 150:950] = 1; w8 = soft(w8, 6)[..., None] * .7; a = hi * (1 - w8) + lo * w8
    gold = (226, 206, 150)                            # small print re-set; wording read off the box in IMG_6666 / IMG_6718
    for cx, t in ((338, 'TEQUILA BLANCO'), (770, 'TEQUILA REPOSADO')): a = text(a, t, (cx, 690), 31, gold, 'Jost-600.ttf', 0, 3, ((cx - 170, 662, cx + 175, 716), (.2, .8)), .9)
    grad = np.median(a[1690:, 5:22], 1)[:, None]; fill = np.repeat(grad, 545, 1); mk = np.zeros((h, w), np.float32); mk[1712:2000, 24:530] = 1    # event emblem off: that promotion is over
    mk = soft(mk, 5)[1690:, 0:545, None]; ball = soft((np.hypot((np.arange(545) - 790) / 225, (np.arange(1690, h)[:, None] - 1960) / 190) < 1).astype(np.float32), 2)[..., None]; mk = mk * (1 - ball)
    a[1690:, :545] = a[1690:, :545] * (1 - mk) + fill * mk
    a = text(a, '2 x 375 mL BOTTLES', (232, 1868), 40, (240, 250, 246), 'Jost-600.ttf', 0, 2, None, .9); a = text(a, '40% ALC./VOL. (80 PROOF)', (262, 1926), 34, (240, 250, 246), 'Jost-600.ttf', 0, 1, None, .9)
    a = curve(sharpen((a * 1.1).clip(0, 1), 2, .3), .4)
    # stand it up as a real box: square-on front, turned a little, with a shaded side
    CW, CH = 1190, 2120; Q = lambda x0, x1, s0, s1: np.float32([(x0, 990 - 930 * s0), (x1, 990 - 930 * s1), (x1, 990 + 1070 * s1), (x0, 990 + 1070 * s0)])
    side = np.repeat(np.median(a[:, 1040:1095], 1)[:, None], 300, 1) * np.linspace(.62, .42, 300)[None, :, None]; side = side.astype(np.float32)
    put = lambda im, q: (cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32([(0, 0), (im.shape[1], 0), (im.shape[1], im.shape[0]), (0, im.shape[0])]), q), (CW, CH), flags=cv2.INTER_AREA).clip(0, 1),
                         cv2.warpPerspective(np.ones(im.shape[:2], np.float32), cv2.getPerspectiveTransform(np.float32([(0, 0), (im.shape[1], 0), (im.shape[1], im.shape[0]), (0, im.shape[0])]), q), (CW, CH)))
    a = a * np.linspace(.86, 1.06, w)[None, :, None]; F_, Fm = put(a.clip(0, 1).astype(np.float32), Q(6, 1000, .925, 1.)); S_, Sm = put(side, Q(1000, 1180, 1., .93))
    o = F_ + S_ * (1 - Fm[..., None]); save(o, np.maximum(Fm, Sm), 'casamigos')
if __name__ == '__main__':
    for n in (sys.argv[1:] or 'reposado blanco patron absolut barton fris teremana casamigos'.split()):
        globals()[n]()
        if n == 'casamigos': import relabel
