#!/usr/bin/env python3
"""UPS livery (brown aft fuselage and tail, gold swoosh, gold shield) on the FlightGear 767-300 texture."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
BROWN, GOLD = np.array([53, 30, 24]), np.array([255, 181, 0])
w = np.array(Image.open('767-300/Models/_white.png').convert('RGB')).astype(float)
f = np.array(Image.open('767-300/Models/_FDX.png').convert('RGB')).astype(float)
H, W = w.shape[:2]; S = W / 1024
yy, xx = np.mgrid[0:H, 0:W]
purple = (f[..., 2] > f[..., 1] + 60) & (f[..., 0] > f[..., 1] + 20) & (f.mean(2) < 140)
purple &= yy > 262*S                        # tail parts only (not the FedEx titles)
purple = ndimage.binary_fill_holes(purple)
# the FedEx letters reach the fin edge: fill each big tail piece as its convex hull
from scipy.spatial import ConvexHull
from PIL import ImageDraw as _D
lab0, n0 = ndimage.label(purple); sz = np.bincount(lab0.ravel()); sz[0] = 0
hull_img = Image.new('L', (W, H), 0); hd = _D.Draw(hull_img)
for k in np.argsort(sz)[-2:]:
    ys, xs = np.where(lab0 == k); pts = np.c_[xs, ys][::7]; hv = ConvexHull(pts).vertices
    hd.polygon([tuple(map(float, pts[i])) for i in hv], fill=255)
purple |= np.array(hull_img) > 0
out = w.copy()
lum = (w.mean(2) / 240).clip(0.75, 1.05)[..., None]
for (y0, y1, nose_left) in [(10*S, 125*S, True), (150*S, 262*S, False)]:
    strip = (yy >= y0) & (yy < y1) & (w.mean(2) > 60)
    cols = np.where(strip.any(0))[0]; c0, c1 = cols.min(), cols.max()
    frac = (xx - c0) / (c1 - c0) if nose_left else (c1 - xx) / (c1 - c0)      # 0 at nose, 1 at tail
    rows = np.where(strip.any(1))[0]; yrel = (yy - rows.min()) / (rows.max() - rows.min())
    bound = 0.30 + 0.50 * np.clip(yrel, 0, 1) ** 1.4
    brown = strip & (frac > bound + 0.02)
    gold = strip & (frac > bound - 0.015) & (frac <= bound + 0.02)
    out[brown] = (BROWN * lum)[brown]; out[gold] = (GOLD * lum)[gold]
out[purple] = (BROWN * lum)[purple]
im = Image.fromarray(out.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
lab, n = ndimage.label(purple & (yy > 260*S) & (yy < 650*S))
sizes = np.bincount(lab.ravel()); sizes[0] = 0
for k in np.argsort(sizes)[-2:]:
    ys, xs = np.where(lab == k); cy, cx = ys.mean() - (ys.max()-ys.min())*0.05, xs.mean()
    h = (ys.max() - ys.min()) * 0.36; wd = h * 0.82
    shield = [(cx - wd/2, cy - h/2), (cx + wd/2, cy - h/2 - h*0.06), (cx + wd/2, cy + h*0.12), (cx, cy + h/2), (cx - wd/2, cy + h*0.12)]
    d.polygon(shield, fill=tuple(GOLD)); d.text((cx, cy - h*0.02), 'ups', font=ImageFont.truetype(BOLD, int(h*0.38)), fill=tuple(BROWN), anchor='mm')
im.save('767-300/Models/_UPS.png'); print('ok', purple.sum())
