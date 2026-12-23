"""The eight engraved worlds. Each function builds geometry around a product whose base sits at (0,0,0)."""
import numpy as np, math
import scene as S
from scene import mesh, grid_faces, fbm, box, lathe, light, ambient

def bottle_proxy(h, r, neck=.3, c=(0, 0, 0)):
    lathe([(0.001, 0), (r, 0), (r, h * .55), (r * .9, h * .63), (r * neck, h * .75), (r * neck, h), (0.001, h)], c, val=.7, cam=False)

# ---------- La Puerta Negra: the gate -------------------------------------------------
RHO = 1.6                                             # arch radius / half-width: how pointed the arch is
def arch_path(w, h, o, n=44):
    R = RHO * w + o; c = RHO * w - w; a1 = math.atan2(math.sqrt(R * R - c * c), -c)
    a = np.linspace(math.pi, a1, n); L = np.stack([c + R * np.cos(a), h + R * np.sin(a)], 1)
    up = np.stack([np.full(24, -(w + o)), np.linspace(-.6, h, 24, endpoint=False)], 1)
    left = np.vstack([up, L]); right = left[::-1].copy(); right[:, 0] *= -1
    return np.vstack([left, right[1:]])
def top_z(x, w, h, o=0): return h + np.sqrt(np.maximum((RHO * w + o) ** 2 - (np.abs(x) + (RHO - 1) * w) ** 2, 0))

def sweep(path, prof, **k):
    """prof: function(o) -> path at that offset; prof list of (o, y)."""
    P = [path(a) for a, _ in prof]; m = len(P[0])
    V = np.concatenate([np.stack([p[:, 0], np.full(m, yy), p[:, 1]], 1) for p, (_, yy) in zip(P, prof)])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[0], axis=0).T))]); s = s - s[-1] / 2
    q = np.array(prof); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    mesh(V, grid_faces(len(prof), m), np.tile(s, len(prof)), np.repeat(l, m), k.get('val', .82), k.get('mat', 1))

def key_path(o, c=4.35, r=1.32, zb=-.3):
    """giant keyhole outline, offset by o"""
    a = np.radians(np.linspace(-62, 242, 80))[::-1]; R = r + o
    L = np.stack([R * np.cos(a), c + R * np.sin(a)], 1); xb = 1.55 + o
    l = np.stack([np.linspace(-xb, L[0, 0], 30, endpoint=False), np.linspace(zb, L[0, 1], 30, endpoint=False)], 1)
    rr = l[::-1].copy(); rr[:, 0] *= -1
    return np.vstack([l, L, rr])
def in_key(x, z, o=0., c=4.35, r=1.32, zb=-.3):
    R = r + o; zn = c + R * math.sin(math.radians(-62)); xn = R * math.cos(math.radians(-62)); xb = 1.55 + o
    t = np.clip((z - zb) / (zn - zb), 0, 1)
    return (np.hypot(x, z - c) < R) | ((z < zn) & (np.abs(x) < xb + (xn - xb) * t))

def gate(open_deg=62, gy=14., w=2.6, h=3.0, back=1., key=2.2, amb=.16, doors=True, keyhole=False):
    prof, o, y = [], 0., gy + 1.5
    for i in range(6):
        prof += [(o, y), (o, y - .16)]
        for k in np.linspace(-90, 120, 9): prof.append((o + .10 + .10 * math.sin(math.radians(k)), y - .18 - .11 * math.cos(math.radians(k))))
        o += .235; prof += [(o, y - .16)]; y -= .27; prof += [(o, y)]
    prof += [(o + .35, y), (o + .42, y - .12), (o + .6, y - .12), (o + .66, y + .5)]
    sweep(lambda a: arch_path(w, h, a), prof); oo = o + .5
    nx, nz = 380, 380; x = np.linspace(-13, 13, nx); z = np.linspace(-2, 16, nz)
    X, Z = np.meshgrid(x, z, indexing='ij'); A = np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1)
    n1 = fbm(A * [1, 1, .5], .30, 6, 3, True); n2 = fbm(A, 1.1, 4, 7)
    d = np.clip(np.abs(A[:, 0]) - (w + oo), 0, 9) + np.clip(A[:, 2] - top_z(0, w, h, oo), 0, 9) * .5
    A[:, 1] = gy + .25 - n1 * .8 * np.clip(.3 + d * .5, 0, 1.6) - n2 * .25 - np.clip(np.abs(A[:, 0]) - 4.6, 0, 20) * .55
    inside = (np.abs(X) < w + oo) & (Z < np.where(np.abs(X) < w + oo, top_z(X, w, h, oo), -9))
    F = grid_faces(nx, nz); F = F[~inside.ravel()[F].any(1)]
    mesh(A, F, A[:, 2] * .8 + A[:, 0] * .35 * np.sign(A[:, 0]) + n1 * .9 + A[:, 1] * .7, A[:, 0] - A[:, 2] * .4 + n2, .62, 1, smooth=True)
    for sgn in ((-1, 1) if doors else ()):
        nu, nv = 260, 620; u = np.linspace(0, w - .012, nu); v = np.linspace(0, 1, nv)
        U, VV = np.meshgrid(u, v, indexing='ij'); ZZ = VV * (top_z(w - U, w, h) + .25) - .25; pw = w / 6
        H = -.05 * (np.abs(((U / pw) % 1) - .5) > .455)
        for zc in (.7, 2.1, 3.5, 4.9, 6.1):
            H = np.where(np.abs(ZZ - zc) < .15, .075, H)
            for uc in np.arange(pw / 2, w, pw):
                r2 = (U - uc) ** 2 + (ZZ - zc) ** 2; H = np.where(r2 < .07 ** 2, .075 + np.sqrt(np.maximum(.07 ** 2 - r2, 0)) * 1.2, H)
        H = np.where(U > w - .14, .09, H); H = np.where(U < .1, .05, H); iron = H > .06
        a = math.radians(0 if keyhole else open_deg)
        px = -w + U * math.cos(a) + H * math.sin(a); py = gy + 1.4 + U * math.sin(a) - H * math.cos(a)
        F = grid_faces(nu, nv)
        if keyhole: F = F[~in_key(px, ZZ, .1).ravel()[F].any(1)]
        mesh(np.stack([sgn * px, py, ZZ], -1).reshape(-1, 3), F, np.where(iron, U + ZZ * .6, ZZ + .05 * np.sin(U * 9)).ravel(), (U - ZZ * .3).ravel(), np.where(iron, .40, .17).ravel(), 2)
    if keyhole:                                       # steel escutcheon around the opening
        yy = gy + 1.3; pr = [(0, yy + .5), (0, yy - .05)]
        for j in range(3):
            b = j * .15; pr += [(b + .075 + .075 * math.sin(math.radians(k)), yy - .06 - .10 * math.cos(math.radians(k))) for k in np.linspace(-80, 80, 8)]
        pr += [(.47, yy - .05), (.52, yy + .1)]; sweep(key_path, pr, val=.9, mat=3)
    box((0, 6.0, -.5), (60, gy + 6.0, 1.), 'y', 'x', .85, 1)            # landing reaches from the door to y=-4
    for i in range(1, 12): box((0, 6.0 - (gy + 6.0) / 2 - .8 * i + .4, -.34 * i - .5), (60, .8, 1.), 'y', 'x', .85, 1)
    if back: light('AREA', (0, gy + 6, 4.2), 5200 * back, (0, 0, .5), 4.2)
    light('SUN', (-7, -10, 11), key, (0, 4, 3), .1); ambient(amb)

# ---------- shared bits -----------------------------------------------------------------
def agave(c, s=1., n=30, seed=0, mat=1, val=.75, lo=-8, hi=84, yaw=0., clear=None):
    """One plant: n curved, channelled blades in a spiral."""
    r = np.random.default_rng(seed); V, F, U, W = [], [], [], []; t = np.linspace(0, 1, 14); q = np.array([-1, -.55, 0, .55, 1])
    for i in range(n):
        az = i * 2.39996 + yaw + r.normal(0, .08); k = i / (n - 1); el = math.radians(lo + (hi - lo) * k ** .85 + r.normal(0, 3)); L = s * (1.05 - .25 * k) * r.uniform(.9, 1.08)
        if clear is not None and abs((az - clear + math.pi) % (2 * math.pi) - math.pi) < .55 and k < .6: continue
        bend = -.35 * (1 - k); e = el + .28 - bend * 0 - (.55 * (1 - k)) * t ** 1.5
        rad = np.concatenate([[0], np.cumsum(np.cos(e[1:]) * L / 13)]) + .05 * s; z = np.concatenate([[0], np.cumsum(np.sin(e[1:]) * L / 13)])
        wd = .105 * s * (np.sin(np.pi * np.clip(t * .82 + .2, 0, 1)) ** .8) * (1 - t ** 6) + .001
        base = len(V)
        for j in range(14):
            for qq in q:
                up = .45 * wd[j] * qq * qq
                rr = rad[j] - up * math.sin(e[j]); zz = z[j] + up * math.cos(e[j]); lat = qq * wd[j]
                V.append((c[0] + rr * math.cos(az) - lat * math.sin(az), c[1] + rr * math.sin(az) + lat * math.cos(az), c[2] + zz)); U.append(t[j] * L + abs(qq) * wd[j] * .9); W.append(qq * wd[j] * 3 + i)
        F.append(grid_faces(14, 5) + base)
    mesh(V, np.vstack(F), U, W, val, mat, smooth=True)

def terrain(xr, yr, fz, nx=300, ny=300, hu=None, hv=None, val=.8, mat=1, power=1.):
    x = np.linspace(*xr, nx); y = yr[0] + (yr[1] - yr[0]) * np.linspace(0, 1, ny) ** power; X, Y = np.meshgrid(x, y, indexing='ij'); X, Y = X.ravel(), Y.ravel()
    Z = fz(X, Y); A = np.stack([X, Y, Z], 1)
    mesh(A, grid_faces(nx, ny), hu(X, Y, Z) if hu else Y, hv(X, Y, Z) if hv else X, val, mat, smooth=True)

def crystal(base, tip, r, seed=0, mat=1, val=.95, sides=6):
    rg = np.random.default_rng(seed); b, t = np.array(base, float), np.array(tip, float); ax = t - b; L = np.linalg.norm(ax); ax /= L
    u = np.cross(ax, [.3, .9, .1]); u /= np.linalg.norm(u); v = np.cross(ax, u); a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + rg.uniform(0, 1); rr = r * rg.uniform(.7, 1.15, sides)
    ring = lambda k, f: [b + ax * L * k + (u * np.cos(x) + v * np.sin(x)) * q * f for x, q in zip(a, rr)]
    R0, R1 = ring(0, 1.), ring(rg.uniform(.62, .8), .82); V, F, U, W = [], [], [], []
    for i in range(sides):
        j = (i + 1) % sides
        for poly in ((R0[i], R0[j], R1[j], R1[i]), (R1[i], R1[j], t)):
            F.append(tuple(range(len(V), len(V) + len(poly))))
            sl = rg.uniform(-.5, .5)
            for p in poly: V.append(p); U.append((p - b) @ ax + sl * ((p - b) @ u)); W.append((p - b) @ u * 1.3 + (p - b) @ v)
    mesh(V, F, U, W, val, mat)

# ---------- Fris: the ninth circle is a frozen lake -------------------------------------
def ice():
    r = np.random.default_rng(4); pts = np.stack([r.uniform(-30, 30, 420), r.uniform(-6, 60, 420)], 1); pts[:, 0] *= .35 + pts[:, 1].clip(0) / 45
    def crack(X, Y):
        d1 = np.full(len(X), 1e9); d2 = d1.copy()
        for p in pts:
            d = np.hypot(X - p[0], (Y - p[1])); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
        return d2 - d1
    st = {}
    def fz(X, Y):
        c = crack(X + .25 * np.sin(Y * 1.7), Y + .25 * np.sin(X * 2.1)); st['c'] = c; return -.30 * np.exp(-(c / .10) ** 2) + .05 * np.sin(X * .7 + Y * .4)
    terrain((-26, 26), (-6, 46), fz, 760, 560, hu=lambda X, Y, Z: Y + .12 * np.sin(X * .8), hv=lambda X, Y, Z: X + Y * .3, val=.95, power=1.7)
    for i in range(150):                              # the far wall of ice
        x = r.uniform(-24, 24); y = r.uniform(17, 34); hgt = (1.2 + 5.2 * abs(x / 13) ** 1.1) * r.uniform(.5, 1.25) + 1.2
        crystal((x, y, -.6), (x + r.normal(0, .9) + x * .07, y + r.normal(0, .5), hgt), .55 + hgt * .13, i, 1, .93, 5)
    for i in range(46):                               # shards thrown up around the bottle
        a = r.uniform(0, 2 * np.pi); d = r.uniform(.84, 1.45); l = r.uniform(.55, 1.25) * (1.25 if math.sin(a) > 0 else .74)
        b = np.array([math.cos(a) * d, math.sin(a) * d * .8, -.25]); t = b + np.array([math.cos(a) * l * .55, math.sin(a) * l * .4, l])
        crystal(b, t, r.uniform(.12, .27), 900 + i, 5 if math.sin(a) < -.05 else 1, .97, 5)
    for i, (x, y, l, lean) in enumerate(((-.42, -.86, .50, -.10), (-.12, -.95, .40, .05), (.22, -.90, .56, .08), (.52, -.82, .44, .14), (-.70, -.72, .62, -.16), (.78, -.66, .66, .20))): crystal((x, y, -.2), (x + lean, y - .10, l), .20, 1500 + i, 5, .97, 5)
    light('SUN', (-8, -1.5, 5), 2.1, (0, 3, 0), .02); ambient(.20)

# ---------- Barton: down the nine circles ------------------------------------------------
def pit():
    n = 1660; a = np.linspace(math.radians(-60), math.radians(240), n); prof = []; r0, z0 = 2.9, 0.
    prof += [(.01, 0.), (r0, 0.)]
    for i in range(9):
        hh = .36 + .035 * i; dd = 1.30 + .12 * i
        prof += [(r0 + .02, z0 + .05), (r0 + .04, z0 + hh * .5), (r0 + .05, z0 + hh * .84), (r0 - .06, z0 + hh * .86), (r0 - .06, z0 + hh)]
        z0 += hh; prof += [(r0 + dd * .5, z0), (r0 + dd, z0)]; r0 += dd
    q = [prof[0]]                                     # refine for relief
    for p in prof[1:]:
        k = max(1, int(np.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) / .05)); s = q[-1]
        q += [(s[0] + (p[0] - s[0]) * j / k, s[1] + (p[1] - s[1]) * j / k) for j in range(1, k + 1)]
    q = np.array(q); m = len(q); R = np.repeat(q[:, 0], n); Z = np.repeat(q[:, 1], n); TH = np.tile(a, m)
    base = np.stack([R * np.cos(TH), R * np.sin(TH), Z], 1); nz = fbm(base, .8, 5, 2); nf = fbm(base, .22, 4, 9)
    R2 = R + (nz * .05 + nf * .5) * np.clip((R - 2.4) / 2, 0, 1); Z2 = Z + nz * .02 * (R > 3)
    val = np.full(len(R), .82); r0, z0 = 2.9, 0.
    for i in range(9):                                # rows of dark cells cut into every riser
        hh = .36 + .035 * i; w = .24 + .012 * i; arc = TH * r0; k = np.round(arc / w); c = np.abs(arc - k * w); zz = Z - z0; ok = (R > r0 - .02) & (R < r0 + .07) & (zz > .03) & (zz < hh * .8)
        q_ = w * .27; dark = ok & (c < q_) & (zz < hh * .42 + np.sqrt(np.maximum(q_ ** 2 - c ** 2, 0)) * 1.4); val[dark] = .03; R2[dark] += .10; r0 += 1.30 + .12 * i; z0 += hh
    V = np.stack([R2 * np.cos(TH), R2 * np.sin(TH), Z2], 1); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    flat = np.repeat(np.concatenate([[1], np.abs(np.diff(q[:, 1])) < .02]), n) > 0
    mesh(V, grid_faces(m, n), np.repeat(l, n) + nz * .1, TH * 7, val, 1)
    lathe([(x, .001) for x in np.linspace(.01, 2.88, 12)], n=128, val=.95)
    box((0, -8, -.52), (60, 14, 1.), 'y', 'x', .8, 1)
    light('SPOT', (0, -1.5, 17), 5200, (0, 0, 0), .4).data.spot_size = math.radians(34); light('SUN', (-11, -5, 9), .80, (0, 6, 3), .05); light('AREA', (0, -3, 7), 420, (0, 8, 0), 1.5); ambient(.055)

# ---------- Casamigos: sunrise over the agave rows ----------------------------------------
def agave_field():
    r = np.random.default_rng(11)
    terrain((-60, 60), (-8, 90), lambda X, Y: .16 * np.cos(X * 2 * np.pi / 2.6) * np.exp(-Y / 40) - .16, 500, 260, hu=lambda X, Y, Z: Y + Z * 2, val=.8, power=1.8)
    for row in range(-9, 10):
        for k in range(18):
            y = 2.5 + k * 2.35 + (row % 2) * .6; x = row * 2.6 + r.normal(0, .08)
            if (abs(x) < 1.5 and y < 9) or abs(x) > 3 + y * .62: continue
            agave((x, y, -.12), r.uniform(1.0, 1.3), 22 if y < 16 else 14, (row + 9) * 40 + k, 1, .7)
    for i, (x, y, s) in enumerate(((-2.35, -1.5, 1.75), (2.45, -1.35, 1.7), (-1.0, -1.75, 1.10), (.95, -1.8, 1.12), (0., -2.1, .95), (-4.2, .2, 1.9), (4.3, .4, 1.9))): agave((x, y, -.25), s, 34, 700 + i, 5, .62, lo=2)
    def hills(X, Y): 
        n = fbm(np.stack([X, Y * 0, Y * 0], 1), .045, 5, 5); n2 = fbm(np.stack([X, Y, Y * 0], 1), .12, 5, 8, True)
        return (3.0 + n * 7 + n2 * .9 + np.abs(X) * .05) * np.exp(-((Y - 100) / 9) ** 2) * 1.35 - .5
    terrain((-75, 75), (82, 112), hills, 420, 90, hu=lambda X, Y, Z: Z * 1. + X * .25 + Y * .3, hv=lambda X, Y, Z: X - Z, val=.62)
    light('SUN', (-10, 16, 9), 3.4, (0, 0, 0), .03); light('SUN', (5, -12, 7), .8, (0, 0, 0), .2); ambient(.22)

# ---------- Teremana: the island mountain at first light -----------------------------------
def island():
    r = np.random.default_rng(3)
    def sea(X, Y): return -.35 + .07 * np.sin(Y * 2.1 + 1.3 * np.sin(X * .35)) * np.exp(-Y / 60) + .05 * np.sin(X * 1.1 + Y * .9)
    terrain((-110, 110), (-9, 160), sea, 420, 700, hu=lambda X, Y, Z: Y * .55 + Z * 2.2, hv=lambda X, Y, Z: X + Y * .4, val=.55, power=2.)
    n = 620; a = np.linspace(0, 2 * np.pi, n, endpoint=False); prof = [(23., -1.), (21.5, .8), (20.0, 2.2)]; R0, Z0 = 17.2, 3.0
    for i in range(7): prof += [(R0, Z0), (R0 - .55, Z0 + 1.9), (R0 - 1.75, Z0 + 2.05)]; R0 -= 1.95; Z0 += 2.35     # seven terraces
    prof += [(R0, Z0 + .2), (R0 - 1.5, Z0 + .9), (.02, Z0 + 1.2)]; q = [prof[0]]
    for p in prof[1:]:
        k = max(1, int(np.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) / .32)); s = q[-1]; q += [(s[0] + (p[0] - s[0]) * j / k, s[1] + (p[1] - s[1]) * j / k) for j in range(1, k + 1)]
    q = np.array(q); m = len(q); R = np.repeat(q[:, 0], n); Z = np.repeat(q[:, 1], n); TH = np.tile(a, m); B = np.stack([R * np.cos(TH), R * np.sin(TH), Z * .6], 1)
    n1 = fbm(B, .16, 6, 4, True); n2 = fbm(B, .5, 4, 6); R2 = R * (1 - .0) - (n1 - 1) * 1.15 * np.clip(R / 8, .15, 1) + n2 * .35; Zs = Z + TH / (2 * np.pi) * 0 + n2 * .25
    mesh(np.stack([R2 * np.cos(TH) * .62, R2 * np.sin(TH) * .62 + 92, Zs * .49], 1), grid_faces(m, n, True), Zs * .9 + n1 * .8, TH * 16 + n2, .72, 1, smooth=False)
    for i in range(26): x = r.normal(0, 2.0); y = 92 + r.normal(0, 1.6); lathe([(.02, 0), (.32, .3), (.42, .6), (.26, 1.0), (.02, 1.3)], (x * .6, y, (Z0 + .9) * .49), 10, .35)
    terrain((-9, 9), (-6, 3.2), lambda X, Y: .02 - .07 * (np.abs(X) / 3) ** 2 - np.clip(Y - .9, 0, 9) * .3 + .10 * fbm(np.stack([X, Y, X * 0], 1), .9, 4, 1) * np.clip(np.hypot(X, Y) - .5, 0, 1), 260, 160, hu=lambda X, Y, Z: Y * .8 + Z * 2 + .2 * X, val=.7)
    for i, (x, y, s) in enumerate(((-1.75, -1.0, 1.45), (1.8, -.9, 1.5), (-.62, -1.2, 1.06), (.60, -1.25, 1.08), (-3.2, .1, 1.7), (3.3, .2, 1.7), (.0, -1.6, .95))): agave((x, y, -.2), s, 34, 800 + i, 5, .62, lo=2)
    light('SUN', (13, 9, 7), 3.6, (0, 0, 0), .02); light('SUN', (-3, -12, 6), .55, (0, 0, 0), .2); ambient(.2)

# ---------- Absolut: clouds under the spheres of light --------------------------------------
def clouds():
    r = np.random.default_rng(8); a = np.linspace(0, 2 * np.pi, 44, endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, 24)
    A, Bb = np.meshgrid(b, a, indexing='ij'); D = np.stack([np.cos(A) * np.cos(Bb), np.cos(A) * np.sin(Bb), np.sin(A)], -1).reshape(-1, 3); F = grid_faces(24, 44, True)
    kinds = [1 + .20 * np.abs(fbm(D, 1.7, 3, j)) for j in range(9)]
    def puff(c, s, mat=1):
        k = kinds[r.integers(9)]; q = r.uniform(0, 6.28); R = np.array([[math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]]); d = D @ R.T
        mesh(d * k[:, None] * np.array([s * 1.06, s, s * .92]) + c, F, (d @ np.array([.30, -.50, .81])) * s + k * .25 * s, np.arctan2(d[:, 2], d[:, 0]) * s, .93, mat, smooth=True)
    def heap(c, s, n, mat):                          # cumulus: big lobes below, small ones crowding the top edge
        for j in range(n):
            q = j / n; th = r.uniform(0, math.pi); rr = s * (1 - .25 * q); z = c[2] + rr * math.sin(th) * .72 * q ** .5
            puff((c[0] + rr * math.cos(th) * 1.15, c[1] - r.uniform(0, .5) * s * q, z), s * (.62 - .38 * q) * r.uniform(.85, 1.15), mat)
    for i in range(24):
        x = -12 + i * 1.05 + r.normal(0, .3); y = r.uniform(5, 12); heap((x, y, -1.2 + abs(x) ** 1.5 * .15 + .09 * y + r.normal(0, .35)), r.uniform(1.0, 1.7), 15, 1)
    for i in range(18): x = -5.4 + i * .63 + r.normal(0, .15); heap((x, r.uniform(1.0, 2.4), -1.0 + abs(x) ** 1.6 * .16 + r.normal(0, .12)), r.uniform(.6, .95), 13, 1)
    for i in range(17): x = -4.6 + i * .57 + r.normal(0, .1); heap((x, r.uniform(-1.9, -1.15), -.12 + abs(x) ** 1.6 * .07 + r.normal(0, .06)), r.uniform(.42, .62), 13, 5)
    for i in range(16): x = -5 + i * .67; heap((x, r.uniform(-3.6, -2.8), -.98 + r.normal(0, .07)), r.uniform(.5, .75), 11, 5)
    light('AREA', (0, 9, 9), 1500, (0, 0, 0), 2); light('SUN', (-8, -2, 7), 1.5, (0, 0, 0), .1); ambient(.07)
