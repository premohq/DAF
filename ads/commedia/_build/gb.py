"""Render the 3D worlds to G-buffers. python gb.py <ads|all> <p45,sq,st,wide,win> [res-scale=2] [samples=10]"""
import sys, os, time, numpy as np
import scene as S, scenes as G
from series import ADS, LIST, SIZE, layout, LISTL
WORK = os.environ.get('WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')); os.makedirs(WORK + '/gb', exist_ok=True)
BUILD = {'gate': G.gate, 'key': lambda: G.gate(keyhole=True, key=1.5), 'agave': G.agave_field, 'island': G.island, 'clouds': G.clouds, 'ice': G.ice, 'pit': G.pit}
names, fs = (list(ADS) + ['list'] if sys.argv[1] == 'all' else sys.argv[1].split(',')), sys.argv[2].split(','); sc = float(sys.argv[3]) if len(sys.argv) > 3 else 2; sp = int(sys.argv[4]) if len(sys.argv) > 4 else 10
for n in names:
    if n == 'list':
        for f in fs:
            W, H = SIZE[f]; cx, fy, k, h = LISTL(f)['g']; S.reset(); G.gate(doors=False, h=h, back=.22, key=2.6); S.camera((0, -13, 1.9), (0, 14, 0), 1., W, H, (cx, fy, k))
            p = f'{WORK}/gb/{n}_{f}'; g = S.render(p + '.exr', W, H, sc, sp); np.savez(p + '.npz', **{k: g[k] for k in ('lum', 'a', 'z', 'hu', 'hv', 'mat')}); os.remove(p + '.exr'); print('GB', n, f, flush=True)
        continue
    ad = ADS[n]
    if ad['scene'] not in BUILD: continue
    S.reset(); BUILD[ad['scene']](); G.bottle_proxy(ad['h'], ad['r'])
    for f in fs:
        t = time.time(); W, H = SIZE[f]; S.camera((0, -13, ad['eye']), (0, 0, 0), ad['h'], W, H, layout(ad, f)['prod'])
        p = f'{WORK}/gb/{n}_{f}'; g = S.render(p + '.exr', W, H, sc, sp); np.savez(p + '.npz', **{k: g[k] for k in ('lum', 'a', 'z', 'hu', 'hv', 'mat')}); os.remove(p + '.exr'); print('GB', n, f, round(time.time() - t, 1), flush=True)
