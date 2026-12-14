import OpenEXR, numpy as np, json, sys, os
from PIL import Image

def load(p):
    with OpenEXR.File(p, separate_channels=True) as e:
        ch = e.channels()
        return np.stack([ch['c.R'].pixels, ch['c.G'].pixels, ch['c.B'].pixels], -1).astype(np.float32)

def enc(x): x = np.clip(x, 0, None); return np.clip((x / (1 + x)) ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8)
def dec(e): e = (e.astype(np.float32) / 255) ** 2.2; e = np.minimum(e, .9995); return e / (1 - e)
def aces(x):
    x = x * .6; y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); y = np.clip(y, 0, 1)
    return np.where(y <= .0031308, 12.92 * y, 1.055 * y ** (1 / 2.4) - .055)

def process(room, dst, preview=False):
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', room)
    B, Dd, G, C = [load(f'{src}/{n}.exr') for n in ('beauty', 'diff', 'gloss', 'cov')]
    cam = json.load(open(f'{src}/cam.json'))
    # reflexo efetivo = beauty - albedo_neutro * difusa (o passe glossy vem sem a cor/Fresnel)
    import cv2
    a0 = .5 * C[..., 0:1] + .72 * C[..., 1:2] + .72 * C[..., 2:3]
    cs = C.sum(-1)
    pure = (cs > .985).astype(np.float32)
    Rr = np.clip(B - a0 * Dd, 0, None) * pure[..., None]
    k = (0, 0); sig = 2.5
    num = cv2.GaussianBlur(Rr, k, sig); den = cv2.GaussianBlur(pure, k, sig)[..., None]
    fill = num / np.maximum(den, 1e-4)
    G = np.where(pure[..., None] > 0, Rr, fill) * (cs[..., None] > .001)
    # difusa coerente com o beauty nos pixels de superfície (evita manchas de cor)
    Dd = np.where(pure[..., None] > 0, (B - Rr) / np.maximum(a0, 1e-3), Dd).astype(np.float32)
    def chroma_smooth(X, sig=7):
        L = X @ np.array([.2126, .7152, .0722], dtype=np.float32)
        ratio = X / np.maximum(L[..., None], 1e-4)
        w = np.minimum(L, 1.)[..., None] + 1e-3
        rs = cv2.GaussianBlur((ratio * w).astype(np.float32), (0, 0), sig) / cv2.GaussianBlur(w.astype(np.float32), (0, 0), sig)[..., None]
        return (L[..., None] * rs).astype(np.float32)
    G = chroma_smooth(G, 15)
    Ds = chroma_smooth(Dd, 40)
    p3 = pure[..., None] > 0
    B = np.where(p3, a0 * Ds + G, B).astype(np.float32)
    Dd = np.where(p3, Ds, Dd).astype(np.float32)
    lum = B @ np.array([.2126, .7152, .0722])
    s = .85 / np.percentile(lum, 88)
    B, Dd, G = B * s, Dd * s, G * s
    os.makedirs(dst, exist_ok=True)
    Image.fromarray(enc(B)).save(f'{dst}/beauty.jpg', quality=90, subsampling=0)
    Image.fromarray(enc(Dd)).save(f'{dst}/diff.jpg', quality=92, subsampling=0)
    Image.fromarray(enc(G)).save(f'{dst}/gloss.jpg', quality=90, subsampling=0)
    Image.fromarray(np.clip(C * 255 + .5, 0, 255).astype(np.uint8)).save(f'{dst}/cov.png', optimize=False)
    cam['exp'] = float(s)
    json.dump(cam, open(f'{dst}/cam.json', 'w'))
    if preview:
        H, W = B.shape[:2]
        jj, ii = np.mgrid[0:H, 0:W]
        u = (ii + .5) / W - .5; v = .5 - (jj + .5) / H
        f = 36 / cam['lens']
        d = np.stack([u * f, (v * H / W + cam['shift_y']) * f, -np.ones_like(u)], -1)
        R = np.array(cam['rot']).T  # columns
        wd = d @ R.T
        o = np.array(cam['loc'])
        def checker(a, b, sz): return (((np.floor(a / sz) + np.floor(b / sz)) % 2) * .5 + .25)
        t = -o[2] / wd[..., 2]; fx, fy = o[0] + t * wd[..., 0], o[1] + t * wd[..., 1]
        tb = (cam['yb'] - o[1]) / wd[..., 1]; bx, bz = o[0] + tb * wd[..., 0], o[2] + tb * wd[..., 2]
        xs = np.where(wd[..., 0] < 0, cam['xl'], cam['xr']); ts = (xs - o[0]) / wd[..., 0]; sy, sz = o[1] + ts * wd[..., 1], o[2] + ts * wd[..., 2]
        af = np.stack([checker(fx, fy, .6), checker(fx, fy, .6) * .7, checker(fx, fy, .6) * .5], -1)
        ab = np.stack([checker(bx, bz, .3) * .6 + .2] * 3, -1) * np.array([.6, .9, .7])
        as_ = np.full_like(B, .7)
        out = B + C[..., 0:1] * ((af - .5) * Dd) + C[..., 1:2] * ((ab - .72) * Dd) + C[..., 2:3] * ((as_ - .72) * Dd)
        pass
        pass

if __name__ == '__main__':
    for r in sys.argv[2:]: process(r, f'{sys.argv[1]}/{r}', True)
