"""Compose the ads. python ads.py <ad|all> <fmt|all> [--draft]"""
import os, sys, json, subprocess, html, re, numpy as np, cv2
from PIL import Image
import engrave as E, press as P
from series import ADS, LIST, SIZE, FOOT, layout, LISTL
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')); GB = WORK + '/gb/'; TY = WORK + '/type/'
os.makedirs(GB, exist_ok=True); os.makedirs(TY, exist_ok=True)
FONTS = WORK + '/fonts/'
LOGO = open(os.path.join(HERE, '../../../brand/dantes-liquors-logo.svg')).read()
def logo(col, w):
    s = re.sub(r'<linearGradient.*?</linearGradient>', '', LOGO, flags=re.S)
    s = re.sub(r'fill="(?!none)[^"]*"', f'fill="{col}"', s); s = re.sub(r'stroke="[^"]*"', f'stroke="{col}"', s)
    return s.replace('<svg ', f'<svg width="{w}" ', 1)
CSS = f"""@font-face{{font-family:GG;src:url({FONTS}grenze-gotisch/files/grenze-gotisch-latin-wght-normal.woff2);font-weight:100 900}}
@font-face{{font-family:G;src:url({FONTS}grenze/files/grenze-latin-wght-normal.woff2);font-weight:100 900}}
@font-face{{font-family:G;font-style:italic;src:url({FONTS}grenze/files/grenze-latin-wght-italic.woff2);font-weight:100 900}}
*{{margin:0;padding:0;box-sizing:border-box;font-variant-numeric:lining-nums!important}}body{{background:transparent;font-family:G;font-variant-numeric:lining-nums;-webkit-font-smoothing:antialiased}}
.b{{position:absolute;white-space:nowrap}}.h{{font:850 100px/.80 GG;letter-spacing:-.012em}}.n{{font:800 60px/1 G;letter-spacing:-.012em}}.d{{font:600 34px/1.15 G}}
.p{{font:850 200px/.74 GG;font-variant-numeric:lining-nums;display:flex;align-items:flex-start;letter-spacing:-.02em}}.p i{{font-style:normal;font-size:.50em;line-height:.80;margin:.02em .05em 0 0}}.p i:last-child{{margin:.02em 0 0 .06em}}
.p b{{font:750 .34em/1 GG;letter-spacing:0;margin:.10em .38em 0 0}}.f,.r{{font:600 25px/1 G}}.r{{font-style:italic;font-weight:600;font-size:27px}}"""
def price_html(pr): pre, d, c = pr; return (f'<b>{pre}</b>' if pre else '') + f'<i>$</i>{d}<i>{c:02d}</i>'

def type_html(ad, f):
    W, H = SIZE[f]; L = layout(ad, f); ink, band, pr = ad['ink'], ad['band'], ad['pr']; m = L['m']; o = []
    top = {'st': 168, 'win': 60}.get(f, 44); hc = ad.get('hc', ink)
    if ad.get('low'): hc = band
    big = f in ('wide', 'win', 'st'); lw = 196 if big else 168; topc = ad.get('topc', ink)
    if f == 'wide' and ad.get('low'): topc = band
    o.append(f'<div class="b logo" style="left:{m}px;top:{top}px">{logo(topc, lw)}</div>')
    rc = ink if f == 'wide' and ad.get('low') else topc
    o.append(f'<div class="b r" style="right:{m}px;top:{top + 30}px;color:{rc}">{ad["ref"]}</div>')
    x, y, w, s = L['head']; o.append(f'<div class="b h" data-fit="{w}" style="left:{x}px;top:{y}px;font-size:{s}px;color:{hc}">' + '<br>'.join(L['lines']) + '</div>')
    x, y = L['name']; k = (1.0 if not ad.get('low') else 1.04) if f == 'wide' else .80 if f == 'sq' else 1
    o.append(f'<div class="b nm" style="left:{x}px;top:{y}px;color:{band}"><div class="n" style="font-size:{60 * k}px">{ad["name"]}</div><div class="d" style="font-size:{34 * k}px;margin-top:{6 * k}px">{ad["det"]}</div></div>')
    x, y, s = L['price']; side = f'left:{x}px' if f == 'wide' else f'right:{W - x}px'
    o.append(f'<div class="b p" style="{side};top:{y}px;font-size:{s}px;color:{pr}">{price_html(ad["price"])}</div>')
    y = L['foot']; fs = 27 if big else 25 if f == 'p45' else 22
    o.append(f'<div class="b f" style="left:{m}px;top:{y}px;font-size:{fs}px;color:{band}">{FOOT[0]}</div>')
    rx = f'right:{m}px' if f != 'wide' else 'left:%dpx' % (m + 560); o.append(f'<div class="b f f2" style="{rx};top:{y}px;font-size:{fs}px;color:{band}">{FOOT[1]}</div>')
    return f'<!doctype html><meta charset=utf8><style>{CSS}</style><body style="width:{W}px;height:{H}px">' + ''.join(o)

def list_html(ad, f):
    W, H = SIZE[f]; L = LISTL(f); m = L['m']; o = []; ink, band, pr = ad['ink'], ad['band'], ad['pr']; big = f in ('wide', 'win', 'st'); top = {'st': 168, 'win': 60}.get(f, 44); w = f == 'wide'
    o.append(f'<div class="b logo" style="left:{m}px;top:{top}px">{logo(band if w else ink, 196 if big else 168)}</div><div class="b r" style="right:{m}px;top:{top + 30}px;color:{ink}">{ad["ref"]}</div>')
    x, y, s = L['t']; lines = ['All ye', 'who enter here', 'pay these prices.']
    o.append(f'<div class="b h" style="{f"left:{x}px" if w else f"left:0;width:{W}px;text-align:center"};top:{y}px;font-size:{s}px;line-height:.84;color:{band}">' + '<br>'.join(lines) + '</div>')
    x0, x1, y0, st, fs = L['r']
    for i, (n, d, tg, pre, dol, c) in enumerate(ad['rows']):
        t = f'<span style="font:750 {fs * .74}px/1 GG;color:{pr};margin-left:{fs * .32}px">{tg}</span>' if tg else ''; q = f'<span style="font:750 {fs * .74}px/1 GG;margin-right:{fs * .28}px">{pre}</span>' if pre else ''
        o.append(f'<div class="b row" style="left:{x0}px;top:{y0 + i * st}px;width:{x1 - x0}px;height:{st}px;display:flex;align-items:center;justify-content:space-between;color:{band};border-top:{2 if i else 0}px solid {pr}66">'
                 f'<div style="font:800 {fs}px/1 G;letter-spacing:-.012em">{n}<span style="font:600 {fs * .66}px/1 G;letter-spacing:0;margin-left:{fs * .3}px;opacity:.86">{d}</span>{t}</div><div style="font:850 {fs * 1.36}px/1 GG;color:{pr};letter-spacing:-.01em">{q}<span style="font-size:.62em;vertical-align:.36em;line-height:0">$</span>{dol}<span style="font-size:.56em;vertical-align:.48em;line-height:0;margin-left:.04em">{c:02d}</span></div></div>')
    y = L['foot']; fz = 27 if big else 25 if f == 'p45' else 22
    o.append(f'<div class="b f" style="left:{m}px;top:{y}px;font-size:{fz}px;color:{band}">{FOOT[0]}</div><div class="b f f2" style="right:{m}px;top:{y}px;font-size:{fz}px;color:{band}">{FOOT[1]}</div>')
    return f'<!doctype html><meta charset=utf8><style>{CSS}</style><body style="width:{W}px;height:{H}px">' + ''.join(o)

def typeset(jobs):
    js = []
    for ad, f, sc in jobs:
        a = LIST if ad == 'list' else ADS[ad]; h = f'{TY}{ad}_{f}.html'; open(h, 'w').write((list_html if ad == 'list' else type_html)(a, f))
        js.append(dict(html=h, out=f'{TY}{ad}_{f}.png', w=SIZE[f][0], h=SIZE[f][1], scale=sc, split=['h', 'nm', 'p', 'row', 'x'] if f == 'st' else []))
    j = f'{TY}jobs_{os.getpid()}.json'; open(j, 'w').write(json.dumps(js)); r = subprocess.run(['node', os.path.join(HERE, 'typeset.js'), j], capture_output=True, text=True); print(r.stdout, r.stderr[-800:], end='')

# ---- skies: hatch fields + tone for everything behind the geometry ------------------------------------
def fields(ad, f, X, Y, k, t=0.):
    """X, Y in layout px. Returns hu, hv, tone, light(0..1)"""
    sc = ad['scene']; W, H = SIZE[f]
    if sc == 'portal': return Y / 40, X / 40, np.ones_like(X), np.zeros_like(X)
    L = layout(ad, f); bx, by, bh = L['prod']; tau = 2 * np.pi * t
    if sc in ('gate', 'key'):
        cx, cy = bx, by - bh * (.62 if sc == 'gate' else .74); r = np.hypot(X - cx, Y - cy) / bh; th = np.arctan2(Y - cy, X - cx)
        return th / (2 * np.pi) * 64, np.log(r + .05) * 5, E.smoothstep(.12, 1.25, r) * .62, np.ones_like(X)
    if sc == 'wind':
        cx, cy = bx, by - bh * .50; dx, dy = (X - cx) / bh, (Y - cy) / bh * 1.12; r = np.hypot(dx, dy) + 1e-4; th = np.arctan2(dy, dx)
        wx = .10 * np.sin(5 * r + 2 * th + 1.3) + .05 * np.sin(9 * r - 3 * th); lr = np.log(r + .06)
        arm = th * 3 + lr * 5.2 + wx * 9 - tau; arm2 = th * 5 + lr * 7.5 + wx * 14 + 1.7 - tau * 2
        T = .46 + .46 * np.sin(arm) + .22 * np.sin(arm2); T = np.clip(T, .02, .9) * E.smoothstep(.12, .62, r) + .04
        T = T * (.70 + .30 * E.smoothstep(.5, 1.3, r)) * (.55 + .45 * E.smoothstep(by - bh * 1.02, by - bh * .72, Y)); return lr * 9 + th / (2 * np.pi) * 16 + wx * 6, th / (2 * np.pi) * 64 - lr * 4, T, E.smoothstep(.50, .10, r) * .95
    if sc == 'agave':
        cx, cy, R = bx, by - bh * .86, bh * .56; r = np.hypot(X - cx, Y - cy) / R; th = np.arctan2(Y - cy, X - cx)
        ray = .5 + .5 * np.sin(th * 22 - tau * 2); T = np.where(r < 1, 0, .10 + .24 * ray * E.smoothstep(1, 1.5, r) * E.smoothstep(4.2, 1.3, r)); return th / (2 * np.pi) * 64, r * 9, T, (r < 1).astype(np.float32)
    if sc == 'island':
        hy = by - bh * .69; cx, cy = bx + bh * .36, hy - bh * .02; r = np.hypot(X - cx, Y - cy) / bh; T = .34 * E.smoothstep(hy, H * .05, Y) ** 1.2 + .03 + .10 * np.sin(Y / bh * 34 + 1.6 * np.sin(X / bh * 3)) * E.smoothstep(hy - bh * .9, hy, Y)
        T = np.maximum(T, 0) * E.smoothstep(.16, .5, r); return Y / bh * 12 + .06 * np.sin(X / bh * 5), X / bh * 9, T, (r < .155).astype(np.float32) + E.smoothstep(.6, .155, r) * .35
    if sc == 'clouds':
        cx, cy = bx, by - bh * .80; dx, dy = (X - cx) / bh, (Y - cy) / bh; r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        ph = r * 7.2 - t; ring = .5 + .5 * np.cos(2 * np.pi * ph); T = (.10 + .62 * ring ** 1.6) * E.smoothstep(.10, .34, r) * (1.02 - .42 * E.smoothstep(.2, 1.7, r)); T = np.maximum(T, E.smoothstep(.32, .05, r))
        return th / (2 * np.pi) * 64, r * 14, T, E.smoothstep(.52, .20, r)
    if sc == 'ice':
        hy = by - bh * .62; return Y / bh * 12 + .10 * np.sin(X / bh * 2.2 + Y / bh * 3), X / bh * 9, .30 * E.smoothstep(hy - bh * .62, hy, Y), np.zeros_like(X)
    if sc == 'pit': return Y / bh * 12, X / bh * 9, 0 * X, np.zeros_like(X)

EXPO = {'gate': (.62, .60), 'key': (.55, .60), 'portal': (.62, .60), 'agave': (.60, .75), 'island': (.55, .85), 'clouds': (.95, .9), 'ice': (.72, .95), 'pit': (.60, .92)}

def cutout(name, bh, extra=0.):
    im = Image.open(os.path.join(HERE, 'cutouts', name + '.png')); w = round(im.width * bh / im.height); a = np.asarray(im.resize((w, round(bh)), Image.LANCZOS), np.float32) / 255
    return a[..., :3], a[..., 3]

def paste(dst, col, a, x, y):
    h, w = a.shape; H, W = dst.shape[:2]; x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return
    c, m = col[y0 - y:y1 - y, x0 - x:x1 - x], a[y0 - y:y1 - y, x0 - x:x1 - x, None]; dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - m) + c * m

def product_layer(ad, f, S, W, H, t=0.):
    """Colour + alpha canvas (output px) holding the product(s), relit for the scene."""
    L = layout(ad, f); bx, by, bh = [v * S for v in L['prod']]; C = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32); hi = P.hexc(ad['hi'])
    def put(name, cx, base, h, rot=0.):
        c, a = cutout(name, h); p = int(h * .12); c = np.pad(c, ((p, p), (p, p), (0, 0)), 'edge'); a = np.pad(a, p)
        # light from behind catches the glass edge
        d = cv2.GaussianBlur(a, (0, 0), h * .016); rim = np.clip((a - d) * 1.7, 0, 1) * a; k = {'gate': .85, 'key': .85, 'wind': .35, 'clouds': .6, 'ice': .5, 'agave': .25, 'island': .4, 'pit': .35}[ad['scene']]
        if ad.get('tint'):                            # clear glass picks up the colour of the world around it
            tc, ta = ad['tint']; lu = c @ np.float32([.3, .59, .11]); sat = c.max(2) - c.min(2); w = cv2.GaussianBlur(E.smoothstep(.16, .05, sat) * E.smoothstep(.97, .75, lu), (0, 0), h * .003)[..., None] * ta
            c = c * (1 - w) + (np.sqrt(np.clip(lu, 0, 1))[..., None] * P.hexc(tc)) * w
        c = c + (1 - c) * hi * (rim * k)[..., None]; hh, ww = a.shape
        if rot:
            M = cv2.getRotationMatrix2D((ww / 2, hh / 2), rot, 1); q = int(h * .10); M[:, 2] += q; sz = (ww + 2 * q, hh + 2 * q)
            c = cv2.warpAffine(c, M, sz, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); a = cv2.warpAffine(a, M, sz, flags=cv2.INTER_LINEAR); hh, ww = a.shape; p += q
        x, y = int(round(cx - ww / 2)), int(round(base - hh + p)); A3 = np.repeat(A[..., None], 3, 2); paste(C, c, a, x, y); paste(A3, np.ones_like(c), a, x, y); A[:] = A3[..., 0]
    if ad['scene'] == 'wind':
        s = np.sin(2 * np.pi * t); u = .74 * bh * L.get('pk', 1); g = .285 * bh * L.get('pk', 1)
        put('patron', bx - g, by - .20 * bh + s * .012 * bh, u, 9 + s); put('patron', bx + g, by - .02 * bh - s * .012 * bh, u, -9 - s)
    else: put(ad['cut'], bx, by, bh)
    return C, np.clip(A, 0, 1)

def stockmap(ad, X, Y, W, H):
    s = ad['stock']
    if isinstance(s, str): return np.broadcast_to(P.hexc(s), X.shape + (3,)).copy()
    y = Y[:, 0] / H; c = np.stack([P.hexc(h) for h in s]); return np.repeat(np.stack([np.interp(y, ad['stops'], c[:, i]) for i in range(3)], -1)[:, None].astype(np.float32), X.shape[1], 1)

class Scene:
    def __init__(s, name, f, scale=1, ss=2):
        s.name, s.f, s.S, s.ss = name, f, scale, ss; ad = s.ad = LIST if name == 'list' else ADS[name]; W0, H0 = SIZE[f]; s.W, s.H = W, H = W0 * scale, H0 * scale; w, h = W * ss, H * ss; s.L = layout(ad, f) if name != 'list' else LISTL(f)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); s.X, s.Y = (xx + .5) / (scale * ss), (yy + .5) / (scale * ss); s.k = 1.
        p = f'{GB}{name}_{f}.npz'
        g = dict(np.load(p)) if os.path.exists(p) else {k: np.zeros((h, w), np.float32) for k in ('lum', 'a', 'z', 'hu', 'hv', 'mat')}
        hu, hv, s.T0, s.L0 = fields(ad, f, s.X, s.Y, 1.); s.pl = P.Plate(g, W0 * scale, H0 * scale, ss, pitch=ad.get('pitch', 7.0), sky=(hu, hv)); s.sky = s.pl.sky
        ty = np.asarray(Image.open(f'{TY}{name}_{f}.png').resize((W, H), Image.LANCZOS) if Image.open(f'{TY}{name}_{f}.png').size != (W, H) else Image.open(f'{TY}{name}_{f}.png'), np.float32) / 255; s.type = ty
        r = 11 * scale; m = cv2.dilate((ty[..., 3] > .4).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))); s.halo = cv2.resize(cv2.GaussianBlur(m, (0, 0), 1.2 * scale), (w, h), interpolation=cv2.INTER_LINEAR)
        s.soft = cv2.GaussianBlur(s.pl.g['lum'], (0, 0), 26 * scale * ss) if ad['scene'] == 'pit' else None      # an even pool of light on the floor
        s.stock = stockmap(ad, s.X, s.Y, W0, H0); s.front = cv2.resize(((s.pl.mat > 4.5) & s.pl.mask).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
        s.grain = P.paper(H, W, scale); a, b = s.L['shade']; s.sh = E.smoothstep(a, b, s.Y + 9 * E.noise(h, w, 60 * ss * scale, 3) * 0)
        if 'left' in s.L: q = s.L['left']; s.sh = np.maximum(s.sh, E.smoothstep(q[1], q[0], s.X))
        if ad['scene'] == 'portal': s.sh = np.maximum(s.sh, s.sky.astype(np.float32))
        s.prod = product_layer(ad, f, scale, W, H) if name != 'list' else None
    def frame(s, t=0., gain=1., grow=1., phase=0., typ=None, prod=None, sky=None):
        """t: sky loop phase, gain: light (scalar or map), grow: 0..1 how much of the plate is inked, typ: override type layer"""
        ad = s.ad; inv = ad.get('invert'); lum = s.pl.g['lum'] * gain
        if t: _, _, T0, L0 = fields(ad, s.f, s.X, s.Y, 1., t)
        else: T0, L0 = s.T0, s.L0
        if ad['scene'] in EXPO:
            e, gm = EXPO[ad['scene']]; q = np.clip(lum / e, 0, 1)
            T = np.clip(q ** 1.25 * .98, 0, 1) if inv else 1 - q ** gm; Lg = E.smoothstep(e * .92, e * 1.9, lum if s.soft is None else s.soft * gain)
        else: T = T0; Lg = L0
        T = np.where(s.sky, T0, T); Lg = np.where(s.sky, L0, 0 if inv else Lg)
        if inv: T = T * (1 - .0 * s.sh)
        if sky is not None: T, Lg = sky(T, Lg)
        if np.ndim(grow) or grow < 1: T = T * grow; Lg = Lg * np.minimum(1, grow * 1.3)
        T = np.maximum(T, s.sh); T = T * (1 - s.halo * (1 - s.sh)); T = np.where(s.sh > .97, 1, T); Lg = Lg * (1 - s.halo * .0) * (1 - s.sh)
        ink = s.pl.ink(T.astype(np.float32), phase, cross=.58 if not inv else .8, edge=(.9 if not inv else 0.) * (float(np.clip(np.min(grow) * 1.5 - .3, 0, 1)) if not np.ndim(grow) else np.clip(grow * 1.5 - .3, 0, 1))); ink = ink * (1 - s.halo * (1 - s.sh)); ink = np.maximum(ink, E.smoothstep(.93, 1., s.sh))
        if not inv: Lg = np.where(s.sky, Lg, np.maximum(E.lines(s.pl.F, np.clip(Lg, 0, 1).astype(np.float32) * (s.pl.wob if s.soft is None else 1), .5), E.smoothstep(.80, .97, Lg)))   # light prints as gold lines between the black
        im = P.mix(s.stock, P.hexc(ad['hi']), Lg.astype(np.float32) * (.96 if not inv else .0))
        ic = P.hexc(ad['ink']); ic = ic if not inv else ic * (1 - Lg[..., None] * .75) + P.hexc(ad['hi']) * Lg[..., None] * .75
        im = im * (1 - ink[..., None]) + ic * ink[..., None]; im = P.down(im.astype(np.float32), s.ss)
        pr = prod or s.prod
        if pr:
            C, A = pr; bg = im; k = max(1, round(2.2 * s.S)); con = cv2.dilate(A, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
            if not inv: im = P.mix(im, P.hexc(ad['ink']), con * .9)
            im = im * (1 - A[..., None]) + C * A[..., None]; fr = s.front[..., None]; im = im * (1 - fr) + bg * fr
        ty = s.type if typ is None else typ; a = ty[..., 3:]; im = im * (1 - a) + ty[..., :3] * a
        return np.clip(im + s.grain[..., None] * .012, 0, 1)

def save(im, path, q=95):
    os.makedirs(os.path.dirname(path), exist_ok=True); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(path, quality=q, subsampling=0, optimize=True)
if __name__ == '__main__':
    a, f = sys.argv[1:3]; names = list(ADS) + ['list'] if a == 'all' else a.split(','); fs = ['p45', 'sq', 'st', 'wide'] if f == 'all' else f.split(',')
    typeset([(n, x, 1) for n in names for x in fs])
    for n in names:
        for x in fs: save(Scene(n, x, 1, 2).frame(), f'{WORK}/out/{n}_{x}.jpg'); print(n, x, flush=True)
