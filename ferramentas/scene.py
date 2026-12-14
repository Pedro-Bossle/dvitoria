import bpy, bmesh, math, sys, json, os
from math import radians as rad

ROOM = sys.argv[sys.argv.index('--') + 1]
RES = int(sys.argv[sys.argv.index('--') + 2])
SAMPLES = int(sys.argv[sys.argv.index('--') + 3])
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', ROOM)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = S.collection

# ---------------- materiais ----------------
def mat(name, col=(.8, .8, .8), rough=.5, metal=0., sheen=0., coat=0., trans=0., emit=None, es=0., ior=1.5, spec=.5, aov=None, bump=0., bscale=200., alpha=1.):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 8
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if aov:
        a = nt.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'cov'; a.inputs['Color'].default_value = (*aov, 1)
    return m

def wood(name, c1, c2, scale=3., rough=.45, stretch=8.):
    m = mat(name, c1, rough)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 60)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.5; n.inputs['Detail'].default_value = 6; n.inputs['Roughness'].default_value = .6
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .65
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    nt.links.new(n.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    return m

def lin(h):  # hex sRGB -> linear
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

M = dict(
    floor=mat('floor', (.5, .5, .5), .22, aov=(1, 0, 0)),
    back=mat('back', (.72, .72, .72), .45, aov=(0, 1, 0)),
    side=mat('side', (.72, .72, .72), .45, aov=(0, 0, 1)),
    white=mat('white', (.8, .8, .78), .6),
    ceil=mat('ceil', (.85, .85, .84), .8),
    sofa=mat('sofa', lin('#b9ad9c'), .9, sheen=.6, bump=.15, bscale=400),
    sofa2=mat('sofa2', lin('#c8bdad'), .9, sheen=.6, bump=.15, bscale=400),
    mostarda=mat('mostarda', lin('#c8933c'), .85, sheen=.7, bump=.2, bscale=300),
    verde=mat('verde', lin('#174a33'), .85, sheen=.7, bump=.2, bscale=300),
    linho=mat('linho', lin('#ece8e0'), .85, sheen=.5, bump=.12, bscale=500),
    duvet=mat('duvet', lin('#2f5b48'), .9, sheen=.6, bump=.15, bscale=350),
    cabec=mat('cabec', lin('#cbbba6'), .9, sheen=.6, bump=.15, bscale=400),
    carvalho=wood('carvalho', lin('#b38458'), lin('#8f6440'), 3.5),
    nogueira=wood('nogueira', lin('#6e4a30'), lin('#4a301e'), 4),
    preto=mat('preto', lin('#1b1b1b'), .35, metal=.6),
    pretofosco=mat('pretofosco', lin('#222222'), .6),
    inox=mat('inox', lin('#8f969c'), .32, metal=1),
    latao=mat('latao', lin('#c49a52'), .3, metal=1),
    armverde=mat('armverde', lin('#2d4a3d'), .45, coat=.2),
    quartzo=mat('quartzo', lin('#efede8'), .12, coat=.4),
    vidroPreto=mat('vidroPreto', (.01, .01, .01), .05, coat=1),
    ceramica=mat('ceramica', lin('#f4f3ef'), .08, coat=.6),
    terracota=mat('terracota', lin('#b26a45'), .75),
    potbranco=mat('potbranco', lin('#e8e4dc'), .5),
    folha=mat('folha', lin('#2e5e34'), .45, sheen=.2),
    folha2=mat('folha2', lin('#3f7442'), .45, sheen=.2),
    cupula=mat('cupula', lin('#efe6d2'), .9, sheen=.3, trans=.25, emit=lin('#ffd9a0'), es=1.2),
    espelho=mat('espelho', (.9, .9, .9), .02, metal=1),
    tela1=mat('tela1', lin('#e9e2d4'), .8), tela2=mat('tela2', lin('#c9673f'), .8), tela3=mat('tela3', lin('#1f5a40'), .8), tela4=mat('tela4', lin('#d6a14f'), .8),
    laranja=mat('laranja', lin('#e08a2c'), .5), livro1=mat('livro1', lin('#2b4d6b'), .7), livro2=mat('livro2', lin('#d9cbb0'), .7),
    cortina=mat('cortina', lin('#f3efe8'), .9, sheen=.4, trans=.55),
    toalha=mat('toalha', lin('#dcd3c3'), .95, sheen=.8, bump=.4, bscale=600),
    tabua=wood('tabua', lin('#c29467'), lin('#a87a4f'), 6),
)

# ---------------- geometria ----------------
def finish(name, bm, m, loc, rot, bevel, sub, smooth, idx=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot; me.materials.append(m); ob.pass_index = idx
    if bevel:
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel[0]; bv.segments = bevel[1]; bv.limit_method = 'ANGLE'
    if sub:
        ss = ob.modifiers.new('ss', 'SUBSURF'); ss.levels = sub; ss.render_levels = sub
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob

def box(name, size, loc, m, bevel=(.004, 2), sub=0, rot=(0, 0, 0), smooth=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    return finish(name, bm, m, loc, rot, bevel, sub, smooth)

def cushion(name, size, loc, m, r=.05, rot=(0, 0, 0)):
    return box(name, size, loc, m, bevel=(r, 3), sub=2, rot=rot, smooth=True)

def cyl(name, r, h, loc, m, r2=None, seg=48, rot=(0, 0, 0), bevel=(.003, 2), smooth=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return finish(name, bm, m, loc, rot, bevel, 0, smooth)

def sphere(name, r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    for v in bm.verts: v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return finish(name, bm, m, loc, rot, None, 0, True)

def torus(name, R, r, loc, m, rot=(0, 0, 0)):
    bm = bmesh.new()
    segs, rs = 64, 16
    verts = []
    for i in range(segs):
        a = 2 * math.pi * i / segs; ring = []
        for j in range(rs):
            b = 2 * math.pi * j / rs
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        verts.append(ring)
    for i in range(segs):
        for j in range(rs):
            bm.faces.new((verts[i][j], verts[(i + 1) % segs][j], verts[(i + 1) % segs][(j + 1) % rs], verts[i][(j + 1) % rs]))
    return finish(name, bm, m, loc, rot, None, 0, True)

# ---------------- sala (casca) ----------------
R = {
    'sala':     dict(xl=-2.6, xr=2.6, yf=-1.4, yb=4.2, H=2.7, win=(1.2, 3.0, .8, 2.35), cam=(1.05, .15, 1.3), look=(-0.45, 4.2), lens=23, shift=-.11),
    'cozinha':  dict(xl=-2.6, xr=2.6, yf=-1.4, yb=4.2, H=2.7, win=(1.0, 2.7, 1.05, 2.35), cam=(1.0, .25, 1.4), look=(-0.7, 4.2), lens=23, shift=-.1),
    'quarto':   dict(xl=-2.6, xr=2.6, yf=-1.4, yb=4.2, H=2.7, win=(1.0, 2.9, .8, 2.35), cam=(1.05, .05, 1.35), look=(-0.4, 4.2), lens=23, shift=-.11),
    'banheiro': dict(xl=-1.75, xr=1.75, yf=-1.2, yb=2.6, H=2.6, win=(0.9, 1.9, 1.5, 2.2), cam=(.8, -.45, 1.45), look=(-0.3, 2.6), lens=20, shift=-.1),
}[ROOM]
xl, xr, yf, yb, H = R['xl'], R['xr'], R['yf'], R['yb'], R['H']
T = .2  # espessura
W = xr - xl; D = yb - yf
fl = box('floor', (W + 2 * T, D + 2 * T, T), ((xl + xr) / 2, (yf + yb) / 2, -T / 2), M['floor'], None); fl.pass_index = 1
box('ceil', (W + 2 * T, D + 2 * T, T), ((xl + xr) / 2, (yf + yb) / 2, H + T / 2), M['ceil'], None)
box('back', (W + 2 * T, T, H), ((xl + xr) / 2, yb + T / 2, H / 2), M['back'], None)
box('front', (W + 2 * T, T, H), ((xl + xr) / 2, yf - T / 2, H / 2), M['white'], None)
box('right', (T, D, H), (xr + T / 2, (yf + yb) / 2, H / 2), M['side'], None)
wy0, wy1, wz0, wz1 = R['win']
# parede esquerda com vão da janela
def lw(n, y0, y1, z0, z1): box(n, (T, y1 - y0, z1 - z0), (xl - T / 2, (y0 + y1) / 2, (z0 + z1) / 2), M['side'], None)
lw('l1', yf, wy0, 0, H); lw('l2', wy1, yb, 0, H); lw('l3', wy0, wy1, 0, wz0); lw('l4', wy0, wy1, wz1, H)
# requadro branco (esconde as faces internas do vão)
e = .003
box('rq1', (T, wy1 - wy0, .01), (xl - T / 2 + e, (wy0 + wy1) / 2, wz0 - .005 + e), M['white'], None)
box('rq2', (T, wy1 - wy0, .01), (xl - T / 2 + e, (wy0 + wy1) / 2, wz1 + .005 - e), M['white'], None)
box('rq3', (T, .01, wz1 - wz0), (xl - T / 2 + e, wy0 - .005 + e, (wz0 + wz1) / 2), M['white'], None)
box('rq4', (T, .01, wz1 - wz0), (xl - T / 2 + e, wy1 + .005 - e, (wz0 + wz1) / 2), M['white'], None)
box('peitoril', (.26, wy1 - wy0 + .08, .03), (xl + .03, (wy0 + wy1) / 2, wz0 + .015), M['quartzo'], (.004, 2))
# caixilho
fx = xl - T + .05; ft = .045
for n, sz, lc in [('cx1', (.06, wy1 - wy0, ft), (fx, (wy0 + wy1) / 2, wz0 + ft / 2)), ('cx2', (.06, wy1 - wy0, ft), (fx, (wy0 + wy1) / 2, wz1 - ft / 2)),
                  ('cx3', (.06, ft, wz1 - wz0), (fx, wy0 + ft / 2, (wz0 + wz1) / 2)), ('cx4', (.06, ft, wz1 - wz0), (fx, wy1 - ft / 2, (wz0 + wz1) / 2)),
                  ('cx5', (.06, .035, wz1 - wz0), (fx, (wy0 + wy1) / 2, (wz0 + wz1) / 2))]:
    box(n, sz, lc, M['preto'], (.003, 1))
# rodapé (não no banheiro)
if ROOM != 'banheiro':
    rh, rt = .09, .012
    box('rp_b', (W, rt, rh), ((xl + xr) / 2, yb - rt / 2, rh / 2), M['white'], (.002, 1))
    box('rp_r', (rt, D, rh), (xr - rt / 2, (yf + yb) / 2, rh / 2), M['white'], (.002, 1))
    box('rp_l1', (rt, wy0 - yf, rh), (xl + rt / 2, (yf + wy0) / 2, rh / 2), M['white'], (.002, 1))
    box('rp_l2', (rt, yb - wy0, rh), (xl + rt / 2, (wy0 + yb) / 2, rh / 2), M['white'], (.002, 1))

# cortina de voil ao lado da janela
def curtain(y0, y1, x, z0, z1, n=10):
    bm = bmesh.new(); cols = 60; rows = 6; vs = []
    for i in range(rows + 1):
        row = []
        for j in range(cols + 1):
            t = j / cols; y = y0 + (y1 - y0) * t
            row.append(bm.verts.new((x + .035 * math.sin(t * n * 2 * math.pi), y, z0 + (z1 - z0) * i / rows)))
        vs.append(row)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
    ob = finish('cortina', bm, M['cortina'], (0, 0, 0), (0, 0, 0), None, 1, True)
    sol = ob.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = .003
if ROOM != 'banheiro':
    curtain(wy1 + .02, wy1 + .55, xl + .12, .03, H - .04, 7)
    box('trilho', (.03, wy1 - wy0 + 1.0, .025), (xl + .12, (wy0 + wy1) / 2 + .2, H - .03), M['white'], (.003, 1))

# ---------------- móveis ----------------
def frame(cx, cz, w, h, y, art):
    box('mold', (w, .035, h), (cx, y - .0175, cz), M['pretofosco'], (.003, 2))
    box('pp', (w - .06, .01, h - .06), (cx, y - .036, cz), M['tela1'], None)
    for i, (m, ox, oz, sw, sh) in enumerate(art):
        box(f'art{i}', (sw, .004, sh), (cx + ox, y - .042, cz + oz), M[m], None)

def plant(x, y, s=1., potm='terracota'):
    cyl('vaso', .2 * s, .42 * s, (x, y, .21 * s), M[potm], r2=.16 * s, bevel=(.01, 3))
    cyl('terra', .185 * s, .01, (x, y, .41 * s), M['pretofosco'])
    import random; rnd = random.Random(4)
    for i in range(22):
        a = rnd.random() * 2 * math.pi; tilt = rad(15 + rnd.random() * 45); L = (.35 + rnd.random() * .35) * s
        hz = .42 * s + L * math.cos(tilt) * .6
        cx = x + math.cos(a) * math.sin(tilt) * L * .6; cy = y + math.sin(a) * math.sin(tilt) * L * .6
        cyl('haste', .006, L * .7, (x + (cx - x) * .5, y + (cy - y) * .5, .42 * s + (hz - .42 * s) * .5), M['folha'], rot=(tilt * math.sin(a) * -1, tilt * math.cos(a), 0), seg=8, bevel=None)
        sphere('folha', .16 * s * (.7 + rnd.random() * .5), (cx, cy, hz), M['folha' if i % 2 else 'folha2'], scale=(1, .45, .06), rot=(rad(rnd.random() * 60 - 30), tilt, a))

def lamp_table(x, y, z):
    sphere('base', .1, (x, y, z + .1), M['ceramica'], scale=(1, 1, 1.1))
    cyl('pesc', .012, .12, (x, y, z + .26), M['latao'])
    cyl('cup', .17, .2, (x, y, z + .42), M['cupula'], r2=.13, bevel=None)
    l = bpy.data.lights.new('lb', 'POINT'); l.energy = 14; l.color = (1, .82, .6); l.shadow_soft_size = .05
    o = bpy.data.objects.new('lb', l); COL.objects.link(o); o.location = (x, y, z + .4)

if ROOM == 'sala':
    cx = -.35; by = yb - .03
    # sofá
    sy = by - .47
    for dx in (-1.05, 1.05):
        for dy in (-.38, .38): cyl('pe', .018, .12, (cx + dx, sy + dy, .06), M['nogueira'], r2=.012)
    box('base', (2.3, .92, .3), (cx, sy, .27), M['sofa'], (.03, 3), smooth=True)
    for s in (-1, 1): cushion('braco', (.2, .92, .58), (cx + s * 1.05, sy, .41), M['sofa'], .06)
    cushion('enc', (1.92, .24, .5), (cx, by - .14, .63), M['sofa'], .07)
    for s in (-1, 1):
        cushion('ass', (.94, .68, .17), (cx + s * .475, sy + .1, .5), M['sofa2'], .06)
        cushion('costas', (.92, .2, .44), (cx + s * .475, by - .3, .73), M['sofa2'], .08, rot=(rad(-10), 0, 0))
    cushion('alm1', (.44, .14, .42), (cx - .72, by - .45, .74), M['mostarda'], .07, rot=(rad(-14), 0, rad(8)))
    cushion('alm2', (.42, .14, .4), (cx + .74, by - .45, .74), M['verde'], .07, rot=(rad(-14), 0, rad(-6)))
    cushion('alm3', (.38, .12, .36), (cx + .38, by - .47, .72), M['linho'], .07, rot=(rad(-12), 0, rad(-4)))
    # mesa de centro
    tx, ty = cx + .05, sy - 1.15
    cyl('tampo', .48, .045, (tx, ty, .38), M['nogueira'], bevel=(.01, 3))
    cyl('pedestal', .2, .36, (tx, ty, .18), M['nogueira'], r2=.26)
    box('liv1', (.3, .22, .035), (tx - .12, ty + .05, .42), M['livro1'], (.003, 2), rot=(0, 0, rad(12)))
    box('liv2', (.28, .2, .03), (tx - .11, ty + .06, .45), M['livro2'], (.003, 2), rot=(0, 0, rad(5)))
    sphere('vasinho', .07, (tx + .17, ty - .05, .47), M['ceramica'], scale=(1, 1, 1.3))
    # luminária de chão
    lx, ly = cx + 1.55, by - .3
    cyl('lb', .16, .025, (lx, ly, .012), M['preto'])
    cyl('lh', .012, 1.45, (lx, ly, .74), M['preto'])
    cyl('lc', .2, .3, (lx, ly, 1.55), M['cupula'], r2=.16, bevel=None)
    l = bpy.data.lights.new('fl', 'POINT'); l.energy = 25; l.color = (1, .82, .6); l.shadow_soft_size = .08
    o = bpy.data.objects.new('fl', l); COL.objects.link(o); o.location = (lx, ly, 1.52)
    plant(cx - 1.6, by - .32, 1.25)
    frame(cx, 1.62, 1.1, .75, yb, [('tela2', -.18, .02, .42, .5), ('tela3', .16, -.05, .38, .42), ('tela4', .05, .2, .2, .12)])

elif ROOM == 'quarto':
    cx = -.3; by = yb
    # cabeceira estofada
    for i in range(9):
        cushion('cab', (.22, .1, 1.2), (cx - .92 + i * .23, by - .06, .68), M['cabec'], .05)
    # cama
    L = 2.05; y0 = by - .12 - L
    box('estrado', (1.7, L, .28), (cx, y0 + L / 2, .21), M['nogueira'], (.01, 3))
    for dx in (-.78, .78):
        for yy in (y0 + .08, y0 + L - .1): box('pe', (.06, .06, .08), (cx + dx, yy, .04), M['nogueira'], (.003, 1))
    cushion('colchao', (1.62, L - .04, .24), (cx, y0 + L / 2, .47), M['linho'], .06)
    cushion('edredom', (1.76, 1.45, .1), (cx, y0 + .7, .6), M['duvet'], .05)
    cushion('dobra', (1.78, .32, .11), (cx, y0 + 1.42, .62), M['linho'], .05)
    for s in (-1, 1): cushion('trav', (.7, .16, .46), (cx + s * .42, by - .28, .82), M['linho'], .08, rot=(rad(-18), 0, 0))
    cushion('trav2', (.5, .13, .32), (cx, by - .42, .76), M['verde'], .07, rot=(rad(-15), 0, 0))
    cushion('pe2', (1.78, .5, .05), (cx, y0 + .3, .67), M['mostarda'], .03)
    for s in (-1, 1):
        nx = cx + s * 1.22
        box('cm', (.5, .42, .5), (nx, by - .25, .3), M['carvalho'], (.008, 2))
        box('cmg', (.46, .01, .18), (nx, by - .465, .38), M['carvalho'], (.003, 1))
        box('cmp', (.5, .4, .05), (nx, by - .25, .025), M['nogueira'], (.003, 1))
        lamp_table(nx, by - .25, .55)
    frame(cx - .55, 1.78, .55, .7, yb, [('tela4', 0, .05, .3, .4)])
    frame(cx + .3, 1.78, .55, .7, yb, [('tela3', 0, -.05, .32, .36)])
    plant(xr - .45, by - .4, 1.1, 'potbranco')

elif ROOM == 'cozinha':
    by = yb; x0, x1 = xl, .8
    dep = .6; yc = by - dep / 2
    box('rodape', (x1 - x0, dep - .06, .1), ((x0 + x1) / 2, yc + .03, .05), M['pretofosco'], None)
    box('caixa', (x1 - x0, dep - .02, .78), ((x0 + x1) / 2, yc + .01, .49), M['armverde'], (.003, 1))
    n = 5; dw = (x1 - x0) / n
    for i in range(n):
        dx = x0 + dw * (i + .5)
        box('porta', (dw - .006, .02, .76), (dx, by - dep - .0, .49), M['armverde'], (.004, 2))
        box('puxa', (.24, .018, .012), (dx, by - dep - .02, .82), M['latao'], (.003, 2))
    box('bancada', (x1 - x0 + .02, dep + .03, .03), ((x0 + x1) / 2, yc - .005, .895), M['quartzo'], (.003, 2))
    # cuba e torneira
    sx = -1.55
    box('cuba', (.55, .38, .012), (sx, yc - .02, .906), M['inox'], (.003, 1))
    box('cubaf', (.5, .33, .012), (sx, yc - .02, .9065), M['preto'], (.003, 1))
    cyl('torn', .018, .32, (sx, by - .08, 1.07), M['preto'])
    cyl('bico', .013, .22, (sx, by - .18, 1.22), M['preto'], rot=(rad(90), 0, 0))
    # cooktop
    box('cook', (.58, .5, .008), (-.25, yc - .02, .913), M['vidroPreto'], (.002, 1))
    for ox, oy, r in [(-.14, -.1, .09), (.14, -.1, .07), (-.14, .12, .07), (.14, .12, .09)]:
        torus('boca', r, .003, (-.25 + ox, yc - .02 + oy, .918), M['inox'])
    # armários aéreos
    ux1 = -.75
    box('aereo', (ux1 - x0, .34, .7), ((x0 + ux1) / 2, by - .17, 1.85), M['carvalho'], (.004, 2))
    for i in range(3):
        w3 = (ux1 - x0) / 3
        box('pa', (w3 - .006, .02, .68), (x0 + w3 * (i + .5), by - .35, 1.85), M['carvalho'], (.004, 2))
        box('pp', (.012, .018, .16), (x0 + w3 * (i + .5) + (w3 / 2 - .06) * (1 if i % 2 else -1), by - .37, 1.6), M['latao'], (.003, 2))
    # prateleira
    box('prat', (1.0, .24, .035), (.15, by - .12, 1.6), M['carvalho'], (.004, 2))
    for i, (m, h) in enumerate([('ceramica', .2), ('potbranco', .14), ('ceramica', .16)]):
        cyl('pote', .06, h, (-.18 + i * .2, by - .12, 1.6175 + h / 2), M[m], bevel=(.01, 2))
    plant(.5, by - .12, .38, 'potbranco')
    # geladeira
    gx0, gx1 = .88, 1.72
    box('gel', (gx1 - gx0, .7, 1.9), ((gx0 + gx1) / 2, by - .37, .95), M['inox'], (.012, 3))
    box('gelsep', (gx1 - gx0 - .004, .006, .006), ((gx0 + gx1) / 2, by - .724, 1.22), M['preto'], None)
    for z0, h in [(1.32, .45), (.45, .6)]: box('ali', (.025, .03, h), (gx0 + .08, by - .74, z0 + h / 2), M['inox'], (.006, 2))
    # objetos sobre a bancada
    box('tabua', (.4, .025, .3), (-.95, by - .04, 1.06), M['tabua'], (.008, 3), rot=(rad(-8), 0, 0))
    cyl('chaleira', .09, .2, (.3, yc, 1.01), M['inox'], r2=.07, bevel=(.02, 3))
    cyl('fruteira', .16, .07, (-2.15, yc - .05, .945), M['ceramica'], r2=.12, bevel=(.01, 3))
    for i, (ox, oy) in enumerate([(-.05, 0), (.06, .03), (0, -.06), (.03, .07)]):
        sphere('laranja', .045, (-2.15 + ox, yc - .05 + oy, 1.0 + (.03 if i == 3 else 0)), M['laranja'])
    # pendentes
    for px in (-1.6, -.4):
        cyl('fio', .003, .9, (px, by - 1.35, H - .45), M['preto'], seg=8, bevel=None)
        sphere('domo', .17, (px, by - 1.35, H - .95), M['preto'], scale=(1, 1, .75))
        cyl('lampada', .06, .02, (px, by - 1.35, H - 1.07), M['cupula'], bevel=None)
        l = bpy.data.lights.new('pl', 'SPOT'); l.energy = 60; l.color = (1, .84, .62); l.spot_size = rad(80); l.spot_blend = .6; l.shadow_soft_size = .05
        o = bpy.data.objects.new('pl', l); COL.objects.link(o); o.location = (px, by - 1.35, H - 1.08)

elif ROOM == 'banheiro':
    by = yb; vx = -.55
    # gabinete suspenso
    box('gab', (1.15, .48, .4), (vx, by - .24, .62), M['carvalho'], (.006, 2))
    box('gabp', (1.13, .01, .38), (vx, by - .485, .62), M['carvalho'], (.003, 1))
    box('gabpx', (1.13, .004, .006), (vx, by - .49, .62), M['nogueira'], None)
    box('tampo', (1.17, .5, .025), (vx, by - .25, .835), M['quartzo'], (.003, 2))
    # cuba de apoio
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=.21)
    for v in list(bm.verts):
        if v.co.z > 0.02: v.co.z = .02
    for v in bm.verts: v.co.z *= .62
    ob = finish('cuba', bm, M['ceramica'], (vx, by - .26, .975), (0, 0, 0), None, 1, True)
    ob.scale = (1.2, 1, 1)
    sol = ob.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = .012
    cyl('torn', .016, .16, (vx, by - .02, 1.1), M['preto'], rot=(rad(90), 0, 0))
    # espelho redondo
    torus('molde', .41, .012, (vx, by - .015, 1.62), M['preto'], rot=(rad(90), 0, 0))
    cyl('esp', .405, .01, (vx, by - .01, 1.62), M['espelho'], rot=(rad(90), 0, 0), bevel=None)
    # vaso suspenso
    tx = .42
    cushion('vasob', (.37, .53, .3), (tx, by - .29, .32), M['ceramica'], .12)
    cushion('assento', (.37, .45, .03), (tx, by - .3, .48), M['ceramica'], .015)
    box('placa', (.24, .015, .16), (tx, by - .008, .98), M['preto'], (.003, 2))
    # box de vidro (invisível pra câmera, só perfil) + chuveiro
    gx = .95
    gl = box('vidro', (.01, 1.1, 2.0), (gx, by - .55, 1.0), mat('glass', (1, 1, 1), 0, trans=1.), None)
    gl.visible_camera = False
    box('perf', (.025, .025, 2.0), (gx, by - 1.1, 1.0), M['preto'], (.003, 1))
    box('perf2', (.025, 1.1, .025), (gx, by - .55, 2.0), M['preto'], (.003, 1))
    cyl('braco', .012, .35, (1.35, by - .17, 2.05), M['preto'], rot=(rad(90), 0, 0))
    cyl('ducha', .13, .012, (1.35, by - .35, 2.02), M['preto'], bevel=(.003, 2))
    box('ralo', (.6, .05, .003), (1.35, by - .4, .0015), M['inox'], None)
    # toalha no porta-toalha
    box('tbarra', (.5, .02, .02), (vx, by - .52, .7), M['preto'], (.003, 1))
    cushion('toalha', (.42, .03, .38), (vx - .05, by - .53, .53), M['toalha'], .012)
    for i, (m, h) in enumerate([('pretofosco', .17), ('potbranco', .12)]):
        cyl('frasco', .035, h, (vx + .38 + i * .09, by - .12, .848 + h / 2), M[m], bevel=(.008, 2))
    plant(-1.45, 2.25, .55, 'potbranco')

# ---------------- luz ----------------
w = bpy.data.worlds.new('w'); S.world = w
try: w.use_nodes = True
except Exception: pass
bgn = w.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (.75, .85, 1.0, 1); bgn.inputs['Strength'].default_value = 1.6
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.5; sun.angle = rad(2); sun.color = (1, .93, .82)
so = bpy.data.objects.new('sun', sun); COL.objects.link(so)
so.rotation_euler = (0, rad(-52), rad(-28))
por = bpy.data.lights.new('portal', 'AREA'); por.shape = 'RECTANGLE'; por.size = wy1 - wy0; por.size_y = wz1 - wz0; por.energy = 240 if ROOM != 'banheiro' else 90; por.color = (.85, .92, 1)
po = bpy.data.objects.new('portal', por); COL.objects.link(po)
po.location = (xl - T - .02, (wy0 + wy1) / 2, (wz0 + wz1) / 2); po.rotation_euler = (0, rad(90), 0)
fill = bpy.data.lights.new('fill', 'AREA'); fill.size = 2.0; fill.energy = 60; fill.color = (1, .95, .88)
fo_ = bpy.data.objects.new('fill', fill); COL.objects.link(fo_); fo_.location = (R['cam'][0] - .3, R['cam'][1] + .3, H - .05)

# ---------------- câmera ----------------
cd = bpy.data.cameras.new('cam'); cd.lens = R['lens']; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.shift_y = R['shift']
cam = bpy.data.objects.new('cam', cd); COL.objects.link(cam); S.camera = cam
cam.location = R['cam']
dx, dy = R['look'][0] - R['cam'][0], R['look'][1] - R['cam'][1]
yaw = math.atan2(-dx, dy)
cam.rotation_euler = (rad(90), 0, yaw)

# ---------------- render ----------------
r = S.render; r.engine = 'CYCLES'; r.resolution_x = RES; r.resolution_y = int(RES * 10 / 16); r.resolution_percentage = 100
c = S.cycles; c.samples = SAMPLES; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = False
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 8; c.sample_clamp_indirect = 8
c.device = 'CPU'
r.threads_mode = 'AUTO'
vl = S.view_layers[0]
vl.use_pass_diffuse_direct = vl.use_pass_diffuse_indirect = vl.use_pass_glossy_direct = vl.use_pass_glossy_indirect = True
vl.cycles.denoising_store_passes = True
a = vl.aovs.add(); a.name = 'cov'; a.type = 'COLOR'
r.use_compositing = True
ng = bpy.data.node_groups.new('C', 'CompositorNodeTree'); S.compositing_node_group = ng
rl = ng.nodes.new('CompositorNodeRLayers'); L = ng.links
def addn(x, y):
    m = ng.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'ADD'; m.inputs['Factor'].default_value = 1
    L.new(x, m.inputs[6]); L.new(y, m.inputs[7]); return m.outputs[2]
def dn(img, alb=True):
    d = ng.nodes.new('CompositorNodeDenoise'); L.new(img, d.inputs['Image']); L.new(rl.outputs['Denoising Normal'], d.inputs['Normal'])
    if alb: L.new(rl.outputs['Denoising Albedo'], d.inputs['Albedo'])
    return d.outputs[0]
def fout(nm, sock):
    f = ng.nodes.new('CompositorNodeOutputFile'); f.directory = OUT; f.file_name = nm; f.format.file_format = 'OPEN_EXR_MULTILAYER'; f.format.color_depth = '32'
    f.file_output_items.new('RGBA', 'c'); L.new(sock, f.inputs['c'])
fout('beauty', dn(rl.outputs['Image']))
fout('diff', dn(addn(rl.outputs['Diffuse Direct'], rl.outputs['Diffuse Indirect']), False))
fout('gloss', dn(addn(rl.outputs['Glossy Direct'], rl.outputs['Glossy Indirect']), False))
fout('cov', rl.outputs['cov'])
os.makedirs(OUT, exist_ok=True)
bpy.ops.render.render(write_still=False)
cm = cam.matrix_world
json.dump(dict(loc=list(cam.location), rot=[list(cm.col[0][:3]), list(cm.col[1][:3]), list(cm.col[2][:3])], lens=cd.lens, sw=36, shift_y=cd.shift_y,
               w=r.resolution_x, h=r.resolution_y, xl=xl, xr=xr, yb=yb, H=H), open(OUT + '/cam.json', 'w'))
print('DONE', ROOM)
