"""Blender side: small mesh helpers + a renderer that writes G-buffers (tone, hatch fields, depth, material id).
Every mesh carries per-vertex attributes: hu / hv = the two scalar fields its engraved lines follow,
val = how light its stone is, mat = material id (which ink it prints in)."""
import bpy, numpy as np, math, os
from mathutils import Vector, noise as mn
FMT = {'p45': (1080, 1350), 'sq': (1080, 1080), 'st': (1080, 1920), 'wide': (1920, 1080)}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    vl = s.view_layers[0]
    for n in ('HU', 'HV', 'MAT'):
        a = vl.aovs.add(); a.name = n; a.type = 'VALUE'
    vl.use_pass_z = True; vl.use_pass_normal = True
    m = bpy.data.materials.new('clay'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); d = nt.nodes.new('ShaderNodeBsdfDiffuse')
    v = nt.nodes.new('ShaderNodeAttribute'); v.attribute_name = 'val'
    nt.links.new(v.outputs['Fac'], d.inputs['Color']); nt.links.new(d.outputs[0], out.inputs[0])
    for n, a in (('HU', 'hu'), ('HV', 'hv'), ('MAT', 'mat')):
        o = nt.nodes.new('ShaderNodeOutputAOV'); o.aov_name = n
        t = nt.nodes.new('ShaderNodeAttribute'); t.attribute_name = a
        nt.links.new(t.outputs['Fac'], o.inputs['Value'])
    return m

def mesh(V, F, hu, hv, val=.8, mat=1, smooth=False, cam=True, shadow=True, name='m'):
    V = np.asarray(V, np.float32); me = bpy.data.meshes.new(name)
    if isinstance(F, np.ndarray):
        F = F.astype(np.int32); n, k = F.shape
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel())
        me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * k)
        me.update(calc_edges=True)
    else: me.from_pydata([tuple(map(float, v)) for v in V], [], [list(map(int, f)) for f in F]); me.update()
    if smooth: me.shade_smooth()
    for n_, a in (('hu', hu), ('hv', hv), ('val', val), ('mat', mat)):
        at = me.attributes.new(n_, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.broadcast_to(np.asarray(a, np.float32), (len(V),)).astype(np.float32).copy())
    me.materials.append(bpy.data.materials['clay'])
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.visible_camera = cam; o.visible_shadow = shadow
    return o

def grid_faces(nu, nv, wrap=False):
    a = np.arange(nu * nv).reshape(nu, nv)
    b = np.roll(a, -1, 1) if wrap else a[:, 1:]; c = a if wrap else a[:, :-1]
    return np.stack([c[:-1], c[1:], b[1:], b[:-1]], -1).reshape(-1, 4)

def fbm(P, scale=1., oct=5, seed=0, ridged=False):
    P = np.asarray(P, float); out = np.empty(len(P))
    f = (lambda v: mn.ridged_multi_fractal(v, 1., 2.1, oct, 1., 2., noise_basis='PERLIN_ORIGINAL')) if ridged else (lambda v: mn.fractal(v, 1., 2.1, oct, noise_basis='PERLIN_ORIGINAL'))
    for i, p in enumerate(P * scale + seed * 13.7): out[i] = f(Vector(p))
    return out

def box(c, s, hu='x', hv='z', val=.8, mat=1, rotz=0, bevel=0, **k):
    c, s = np.array(c, float), np.array(s, float) / 2
    V = np.array([[x, y, z] for x in(-1, 1) for y in(-1, 1) for z in(-1, 1)], float) * s
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    # split verts per face so each face carries its own hatch direction
    VV, FF, U, W = [], [], [], []
    ca, sa = math.cos(rotz), math.sin(rotz)
    for f in F:
        q = V[list(f)]; n = np.abs(np.cross(q[1] - q[0], q[2] - q[0])).argmax()
        ax = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[n]
        want = 'xyz'.index(hu); a = want if want in ax else ax[0]; b = ax[1] if a == ax[0] else ax[0]
        FF.append(tuple(range(len(VV), len(VV) + 4)))
        for p in q:
            U.append(p[a] + c[a]); W.append(p[b] + c[b])
            VV.append([p[0] * ca - p[1] * sa + c[0], p[0] * sa + p[1] * ca + c[1], p[2] + c[2]])
    return mesh(VV, FF, U, W, val, mat, **k)

def lathe(prof, c=(0, 0, 0), n=64, val=.8, mat=1, cam=True, **k):
    """prof: [(r, z)...] revolved around z."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); pr = np.array(prof, float)
    V = np.stack([pr[:, 0, None] * np.cos(a) + c[0], pr[:, 0, None] * np.sin(a) + c[1], np.repeat(pr[:, 1, None], n, 1) + c[2]], -1).reshape(-1, 3)
    return mesh(V, grid_faces(len(pr), n, True), V[:, 2], np.tile(a, len(pr)), val, mat, smooth=True, cam=cam, **k)

def light(kind, loc, energy, look=(0, 0, 0), size=1., spread=None):
    l = bpy.data.lights.new('l', kind); l.energy = energy
    if kind == 'AREA': l.size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(o); return o

def ambient(v): bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (v, v, v, 1)

def camera(eye, base, height, W, H, target):
    """Put `base` (3D point) at pixel target[:2] and make a `height`-tall upright object there target[2] px tall."""
    s = bpy.context.scene
    cam = bpy.data.objects.get('cam')
    if not cam:
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); s.camera = cam
    eye, base = np.array(eye, float), np.array(base, float)
    d = cam.data; d.sensor_fit = 'HORIZONTAL'; d.sensor_width = 36; d.clip_end = 5000; d.clip_start = .05
    cam.location = eye; cam.rotation_euler = (math.pi / 2, 0, 0)   # level camera, looks along +Y: verticals stay vertical
    dy = base[1] - eye[1]; bx, by, bh = target
    f = bh * dy / height                                          # focal length in px
    d.lens = f / W * 36
    px, py = f * (base[0] - eye[0]) / dy, f * (base[2] - eye[2]) / dy
    d.shift_x = -(bx - W / 2 - px) / W; d.shift_y = (by - H / 2 + py) / W
    def proj(p):
        k = f / (p[1] - eye[1]); return (bx - px + k * (p[0] - eye[0]), by + py - k * (p[2] - eye[2]))
    return proj

def render(path, W, H, scale=2, samples=24):
    s = bpy.context.scene; r = s.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(W * scale), int(H * scale), 100
    s.cycles.samples = samples; s.cycles.use_adaptive_sampling = False; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 2; r.use_persistent_data = True
    s.view_settings.view_transform = 'Standard'
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'
    r.image_settings.exr_codec = 'ZIP'; r.use_compositing = False; r.use_sequencer = False; r.film_transparent = True
    r.filepath = path; bpy.ops.render.render(write_still=True)
    return load(path)

def load(path):
    import OpenEXR
    g = {}
    for part in OpenEXR.File(path, separate_channels=True).parts:
        for k, c in part.channels.items(): g[k.split('.', 1)[1]] = c.pixels
    names = {'lum': 'Combined.R', 'a': 'Combined.A', 'z': 'Depth.Z', 'hu': 'HU.X', 'hv': 'HV.X', 'mat': 'MAT.X', 'nx': 'Normal.X', 'ny': 'Normal.Y', 'nz': 'Normal.Z'}
    return {k: np.asarray(g[v], np.float32) for k, v in names.items()}
