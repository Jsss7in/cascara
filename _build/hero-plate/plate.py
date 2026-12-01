"""Cuts assets/hero/vorlage.webp (Justin's picture, 1280 x 721, texts already taken out) into layers so its parts
can move: sky, four clouds, land, branch, two leaf clumps in front. Laid back on top of each other at rest they give
the picture again (each layer's colour is un-mixed from the clean background behind it, F = (I - (1-a) B) / a).
The birds and the burnt-in «Scroll für mehr» are taken out: the page draws them live.

run:  ~/ClaudeC/cascara-pitch/.venv/bin/python -I _build/hero-plate/plate.py [debugdir]
writes assets/hero/p-*.webp and _build/hero-plate/layers.json (each layer's box in picture pixels)
"""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import (dilate, erode, disk_dilate, blur, fill_holes, push_pull, luma, unmix, save_rgba, fill_rows)  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, 'assets/hero/vorlage.webp')
OUT = os.path.join(ROOT, 'assets/hero')
DBG = sys.argv[1] if len(sys.argv) > 1 else None
W, H = 1280, 721

I = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
L = luma(I)
yy, xx = np.mgrid[0:H, 0:W]


def dbg(name, arr):
    if not DBG:
        return
    a = arr
    if a.dtype == bool:
        a = a.astype(np.uint8) * 255
    elif a.dtype != np.uint8:
        a = np.clip(a + .5, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(os.path.join(DBG, name + '.png'))


def rect(x0, y0, x1, y1):
    return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)


def soft_edge(m, r):
    """alpha that is 1 on the mask and falls to 0 over r pixels outside it"""
    a = m.astype(np.float32)
    cur = m
    for k in range(1, r + 1):
        nxt = disk_dilate(cur, 1)
        a[nxt & ~cur] = 1 - k / (r + 1)
        cur = nxt
    return a, cur


# ------------------------------------------------------------------ the branch (dark leaves, cherries, flowers)
roi_branch = rect(660, 150, 1280, 580)
dark = (L < 112) & roi_branch
red = (I[..., 0] > 140) & (I[..., 1] < 110) & (I[..., 2] < 110) & roi_branch & (yy < 440)
flower_roi = (((xx - 1045) / 82.) ** 2 + ((yy - 322) / 82.) ** 2 < 1) | (((xx - 1195) / 62.) ** 2 + ((yy - 398) / 62.) ** 2 < 1)
white = flower_roi & (I[..., 2] > 233) & (I[..., 1] > 238) & (L > 243)
m0 = dark | red | white
m0 = fill_holes(dilate(m0, 2))
m0 = erode(m0, 2)
m0 = dilate(erode(m0, 1), 1)
m0 &= roi_branch
# the land's own dark trees right of the house are not the branch: keep only what hangs together with the branch above
m0 &= ~(rect(660, 470, 1060, 580))
dbg('m_branch', m0)

# ------------------------------------------------------------------ the two leaf clumps in front
roiL = rect(0, 585, 345, 721)
roiR = rect(1060, 600, 1280, 721)
leaf_front = ((L < 108) & (roiL | roiR))
leaf_front = fill_holes(dilate(leaf_front, 2))
leaf_front = erode(leaf_front, 2)
leaf_front = dilate(erode(leaf_front, 1), 1) & (roiL | roiR)
dbg('m_front', leaf_front)

# ------------------------------------------------------------------ what the page draws itself
pill = rect(549, 642, 727, 692)
birds = rect(764, 145, 823, 173) | rect(744, 181, 801, 209)

# ------------------------------------------------------------------ clouds: measured against the sky round them
cloud_boxes = {
    'wolke1': (22, 142, 196, 212),
    'wolke2': (432, 96, 690, 182),
    'wolke3': (476, 424, 700, 498),
    'wolke4': (1106, 86, 1278, 150),
}
box_any = np.zeros((H, W), bool)
for b in cloud_boxes.values():
    box_any |= rect(*b)
S0 = fill_rows(I, box_any | birds)                      # the sky as if there were no clouds (first guess)
d0 = np.sqrt(((S0 - I) ** 2).sum(-1))
cloud_m = box_any & (blur(d0, 1) > 1.6)
cloud_m = fill_holes(disk_dilate(cloud_m, 2))
cloud_hole = disk_dilate(cloud_m, 4) & box_any | birds
dbg('m_cloud', cloud_hole)

# ------------------------------------------------------------------ the clean background, step by step
B = fill_rows(I, cloud_hole)
dbg('B_sky', B)

# «Scroll für mehr»: the furrows beside it are laid in (cloned from the left, blended into the right)
px0, py0, px1, py1 = 549, 642, 727, 692
pw = px1 - px0
src = B[py0:py1, px0 - pw:px0].copy()
src2 = B[py0:py1, px1:px1 + pw].copy()
t = np.linspace(0, 1, pw)[None, :, None]
t = np.clip((t - .55) / .45, 0, 1)
patch = src * (1 - t) + src2 * t
B[py0:py1, px0:px1] = patch
dbg('B_pill', B[py0 - 30:py1 + 30, px0 - 60:px1 + 60])

# ------------------------------------------------------------------ the ridge: where the land begins
br_a, br_hole = soft_edge(m0, 3)
lf_a, lf_hole = soft_edge(leaf_front, 3)
G = blur(B[..., 1], 1)
ridge = np.full(W, np.nan, np.float32)
for x in range(W):
    for y in range(440, 640):
        if br_hole[y, x]:
            continue
        sky = G[y - 6, x]
        if G[y, x] < sky - 5 and G[min(y + 4, H - 1), x] < sky - 5 and not br_hole[y - 6:y + 5, x].any():
            ridge[x] = y
            break
        if br_hole[y - 3:y, x].any():
            continue
# where the branch hangs over the ridge, the line is drawn straight across
idx = np.arange(W)
ok = ~np.isnan(ridge)
ridge = np.interp(idx, idx[ok], ridge[ok]).astype(np.float32)
# a lone column that jumps is noise
r2 = ridge.copy()
for x in range(2, W - 2):
    r2[x] = np.median(ridge[x - 2:x + 3]) if abs(ridge[x] - np.median(ridge[x - 2:x + 3])) > 6 else ridge[x]
ridge = r2
np.save(os.path.join(HERE, 'ridge.npy'), ridge)
above = yy < ridge[None, :]

# under the branch and the front leaves: sky filled from sky, land from land, so the two never run into each other
hole = br_hole | lf_hole
known_sky = ~hole & above
Bs = push_pull(B, ~known_sky)
known_land = ~hole & ~above
Bl = push_pull(B, ~known_land)
fill = np.where(above[..., None], Bs, Bl)
B = np.where(hole[..., None], fill, B)
dbg('B_clean', B)

# ------------------------------------------------------------------ layers
manifest = {}


def put(name, rgb, alpha, quality=90):
    bbox = save_rgba(os.path.join(OUT, f'p-{name}.webp'), rgb, alpha, quality=quality)
    manifest[name] = bbox
    return bbox


# sky: the clean background above the land; below the ridge it carries on in the colour just above the ridge,
# so the land can sink a little on scroll without showing a gap
sky = B.copy()
cap = np.array([B[int(max(ridge[x] - 4, 0)), x] for x in range(W)], np.float32)      # (W, 3)
cap = blur(cap[None], 6)[0]
below = ~above
sky = np.where(below[..., None], cap[None, :, :], sky)
sky_img = Image.fromarray(np.clip(sky + .5, 0, 255).astype(np.uint8), 'RGB')
sky_img.save(os.path.join(OUT, 'p-himmel.webp'), 'WEBP', quality=90, method=6)
manifest['himmel'] = (0, 0, W, H)

# land: from three pixels above the ridge down, soft edge
la = np.clip((yy - (ridge[None, :] - 3)) / 3, 0, 1).astype(np.float32)
put('land', B, la)

# clouds: colour un-mixed from the sky without them
for name, b in cloud_boxes.items():
    m = rect(*b) & cloud_hole
    d = np.sqrt(((B - I) ** 2).sum(-1)) * m
    top = np.percentile(d[m & cloud_m], 92) if (m & cloud_m).any() else 1
    a = np.clip(d / max(top, 1), 0, 1) * m
    a = blur(a, 1) * m
    a = np.maximum(a, (d > .5) * np.clip(d / max(top, 1), 0, 1))
    F = unmix(I, B, a)
    put(name, F, a)

# branch and front leaves: soft edges three pixels wide
F = unmix(I, B, br_a)
put('zweig', F, br_a, quality=92)
for name, roi in (('blatt-l', roiL), ('blatt-r', roiR)):
    a = lf_a * dilate(roi, 4)
    put(name, unmix(I, B, a), a, quality=92)

json.dump({k: list(map(int, v)) for k, v in manifest.items()}, open(os.path.join(HERE, 'layers.json'), 'w'), indent=1)

# ------------------------------------------------------------------ check: the layers laid on top of each other
if DBG:
    comp = sky.copy()

    def over(name):
        global comp
        im = np.asarray(Image.open(os.path.join(OUT, f'p-{name}.webp')).convert('RGBA')).astype(np.float32)
        x0, y0, x1, y1 = manifest[name]
        a = im[..., 3:] / 255
        comp[y0:y1, x0:x1] = im[..., :3] * a + comp[y0:y1, x0:x1] * (1 - a)
    for n in ('wolke1', 'wolke2', 'wolke3', 'wolke4', 'land', 'zweig', 'blatt-l', 'blatt-r'):
        over(n)
    dbg('comp', comp)
    err = np.abs(comp - I).max(-1)
    err[pill | dilate(birds, 2)] = 0
    dbg('err', np.clip(err * 8, 0, 255))
    print('err mean', err.mean().round(3), 'p99', np.percentile(err, 99).round(2), 'max', err.max().round(1))
print(json.dumps(manifest))
