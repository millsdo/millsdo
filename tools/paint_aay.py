#!/usr/bin/env python3
"""Allegiant livery (white body, navy tail with a yellow-orange sunburst, 'allegiant' titles) on the A320 web texture."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
a = np.array(Image.open('/tmp/a320_base.png').convert('RGB')).astype(float)
H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
# fuselage strips -> white paint (keep panel lines, windows and doors)
for y0, y1 in [(72, 218), (246, 392)]:
    m = (yy >= y0) & (yy < y1) & (a.mean(2) > 120)
    a[m] = 255 - (255 - a[m]) * 0.35
for (x0, y0, x1, y1, sun_right) in [(100, 770, 470, 1015, True), (560, 770, 925, 1015, False)]:
    box = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    fin = box & (a.mean(2) < 247) & (a.mean(2) > 110)
    lab, n = ndimage.label(fin); fin = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    ys, xs = np.where(fin); top, bot = ys.min(), ys.max()
    v = (yy - top) / (bot - top)
    col = np.zeros_like(a); col[:] = np.array([10, 45, 110])[None, None, :] * (1 - 0.35 * v[..., None]) + np.array([30, 90, 170]) * 0.35 * v[..., None]
    # sun low on the trailing side of the fin, with rays
    cx = xs.max() - (xs.max() - xs.min()) * 0.30 if sun_right else xs.min() + (xs.max() - xs.min()) * 0.30
    cy = bot - (bot - top) * 0.18
    r = np.hypot(xx - cx, yy - cy); ang = np.arctan2(yy - cy, xx - cx)
    rays = (np.cos(ang * 14) > 0.55) & (r < (bot - top) * 0.75)
    col[rays] = (245, 150, 30)
    col[r < (bot - top) * 0.22] = (255, 200, 40)
    shade = (a.mean(2) / np.percentile(a.mean(2)[fin], 90)).clip(0.8, 1.05)[..., None]
    a[fin] = (col * shade)[fin]
im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
f = ImageFont.truetype(BOLD, 26); navy = (16, 48, 104)
d.text((470, 86), 'allegiant', font=f, fill=navy)    # top strip, nose right
d.text((300, 258), 'allegiant', font=f, fill=navy)   # lower strip, nose left
im.save('/tmp/a320_aay.jpg', quality=90); print('ok')
