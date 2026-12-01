"""Small image helpers for cutting Justin's picture into layers (numpy + PIL only; no scipy/cv2)."""
import numpy as np
from PIL import Image, ImageDraw


def to_img(a, mode):
    return Image.fromarray(np.ascontiguousarray(a), mode)


def resize_f(a, size, how=Image.BILINEAR):
    """resize one float plane (h, w) to size (w, h)"""
    return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize(size, how), dtype=np.float32)


def dilate(m, r):
    """binary dilation by a square of radius r (separable, shifts)"""
    m = m.copy()
    out = m.copy()
    for d in range(1, r + 1):
        out[d:, :] |= m[:-d, :]
        out[:-d, :] |= m[d:, :]
    m2 = out.copy()
    for d in range(1, r + 1):
        out[:, d:] |= m2[:, :-d]
        out[:, :-d] |= m2[:, d:]
    return out


def erode(m, r):
    return ~dilate(~m, r)


def disk_dilate(m, r):
    """roundish dilation: a few square passes of radius 1 alternating with plus-shaped ones"""
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:, :] |= out[:-1, :]; n[:-1, :] |= out[1:, :]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]
        out = n
    return out


def blur(a, r):
    """box blur (two passes ~ soft), a is (h, w) or (h, w, c)"""
    for _ in range(2):
        for ax in (0, 1):
            a = box1d(a, r, ax)
    return a


def box1d(a, r, axis):
    if r <= 0:
        return a
    a = np.moveaxis(a, axis, 0)
    n = a.shape[0]
    pad = np.concatenate([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)], 0)
    c = np.cumsum(pad, 0, dtype=np.float64)
    c = np.concatenate([np.zeros_like(c[:1]), c], 0)
    out = (c[2 * r + 1:2 * r + 1 + n] - c[:n]) / (2 * r + 1)
    return np.moveaxis(out.astype(np.float32), 0, axis)


def fill_holes(m):
    """fill enclosed holes of a binary mask"""
    h, w = m.shape
    im = Image.fromarray((m * 255).astype(np.uint8), 'L')
    pad = Image.new('L', (w + 2, h + 2), 0)
    pad.paste(im, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    a = np.asarray(pad)[1:-1, 1:-1]
    return a != 128


def push_pull(img, hole):
    """fill the `hole` pixels of img (h, w, 3 float) smoothly from what lies round them"""
    h, w = hole.shape
    known = (~hole).astype(np.float32)
    levels = [(img.astype(np.float32), known)]
    while min(levels[-1][1].shape) > 2:
        v, k = levels[-1]
        hh, ww = k.shape
        size = (max(1, ww // 2), max(1, hh // 2))
        kn = resize_f(k, size, Image.BOX)
        vn = np.stack([resize_f(v[..., c] * k, size, Image.BOX) for c in range(3)], -1)
        vn = vn / np.maximum(kn[..., None], 1e-6)
        levels.append((vn, kn))
    v, k = levels[-1]
    cur = np.where(k[..., None] > 1e-6, v, v[k > 1e-6].mean(0) if (k > 1e-6).any() else 0)
    for v, k in reversed(levels[:-1]):
        hh, ww = k.shape
        up = np.stack([resize_f(cur[..., c], (ww, hh), Image.BILINEAR) for c in range(3)], -1)
        kk = np.clip(k * 1.0, 0, 1)[..., None]
        cur = v * kk + up * (1 - kk)
    return cur


def luma(a):
    return 0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]


def unmix(I, B, alpha):
    """foreground colour F so that alpha*F + (1-alpha)*B == I (clamped)"""
    a = alpha[..., None]
    F = (I - (1 - a) * B) / np.maximum(a, 1e-3)
    return np.clip(F, 0, 255)


def save_rgba(path, rgb, alpha, quality=92, bbox=None):
    """write rgba as webp (cropped to bbox x0,y0,x1,y1 if given); returns the bbox"""
    a8 = np.clip(alpha * 255 + .5, 0, 255).astype(np.uint8)
    if bbox is None:
        ys, xs = np.where(a8 > 0)
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    x0, y0, x1, y1 = bbox
    rgb8 = np.clip(rgb + .5, 0, 255).astype(np.uint8)
    out = np.dstack([rgb8, a8])[y0:y1, x0:x1]
    # colour under fully transparent pixels does not matter; keep it tidy for the encoder
    Image.fromarray(out, 'RGBA').save(path, 'WEBP', quality=quality, method=6, exact=False)
    return bbox


def fill_rows(img, hole, side=3):
    """fill `hole` along each row, linearly between the known pixels left and right of every run (the sky changes
    mostly from top to bottom, so a row never borrows colour from the land below, as push_pull did); then the filled
    pixels are softened a little from row to row so no streaks show"""
    out = img.astype(np.float32).copy()
    h, w = hole.shape
    for y in range(h):
        row = hole[y]
        if not row.any():
            continue
        x = 0
        while x < w:
            if not row[x]:
                x += 1
                continue
            x0 = x
            while x < w and row[x]:
                x += 1
            x1 = x                      # run is x0 .. x1-1
            left = out[y, max(0, x0 - side):x0].mean(0) if x0 > 0 else None
            right = out[y, x1:min(w, x1 + side)].mean(0) if x1 < w else None
            if left is None:
                left = right
            if right is None:
                right = left
            t = (np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1)
            out[y, x0:x1] = left[None] * (1 - t[:, None]) + right[None] * t[:, None]
    soft = blur(out, 2)
    return np.where(hole[..., None], soft, out)
