#!/usr/bin/env python3
"""American Eagle and United Express liveries for the FlightGear CRJ900 (2048x2048 texture).
Fin and belly shapes come from the SkyWest/Delta texture, which paints them in solid colors."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
base = np.array(Image.open('CRJ700-family/Models/CRJ900-Blank.png').convert('RGB')).astype(float)
skw = np.array(Image.open('CRJ700-family/Models/Liveries/CRJ900/SKW.png').convert('RGB')).astype(float)
H, W = base.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
painted = np.abs(skw - base).sum(2) > 90            # where Delta paint differs from the blank white
dark_blank = base.mean(2) < 120                      # tail cone etc.

def region(x0, y0, x1, y1):
    m = painted & ~dark_blank & (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    lab, n = ndimage.label(m)
    if n > 1: m = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    return m
fin_top = region(1700, 10, 2010, 262)                # top strip: nose left, fin at right
fin_bot = region(0, 370, 340, 600)                   # lower strip: nose right, fin at left
body = (yy < 740) & ~dark_blank & (base.mean(2) > 150)
navy = (skw.mean(2) < 110) & (skw[..., 2] > skw[..., 0] + 15)
belly = navy & body & ~fin_top & ~fin_bot & (((yy > 295) & (yy < 380)) | ((yy > 655) & (yy < 740)))
lab, n = ndimage.label(belly); sizes = np.bincount(lab.ravel()); keep = np.where(sizes > 3000)[0]; keep = keep[keep > 0]
belly = np.isin(lab, keep)

def shade(m):
    s = base.mean(2) / 245.0
    return s.clip(0.72, 1.04)[..., None]

def flag(arr, m, aft_left):
    rows = np.where(m.any(1))[0]; top, bot = rows.min(), rows.max(); h = bot - top + 1
    cols = np.where(m.any(0))[0]; c0, c1 = cols.min(), cols.max()
    xr = (xx - c0) / max(1, c1 - c0)
    v = (yy - top) / h + (0.12 * (xr - 0.5) if aft_left else -0.12 * (xr - 0.5))
    col = np.zeros_like(arr); col[:] = (238, 240, 242)
    band = ((v - 0.40) / 0.60 * 7).astype(int)
    col[(v >= 0.40) & (band % 2 == 0)] = (200, 16, 46); col[v < 0.40] = (32, 64, 140)
    arr[m] = (col * shade(m))[m]

def ua_tail(arr, m, aft_left):
    rows = np.where(m.any(1))[0]; cols = np.where(m.any(0))[0]
    top, bot, c0, c1 = rows.min(), rows.max(), cols.min(), cols.max()
    col = np.zeros_like(arr); col[:] = (16, 52, 120)
    # a simplified globe: white latitude arcs across the fin
    cx = c1 + (c1 - c0) * 0.2 if not aft_left else c0 - (c1 - c0) * 0.2
    cy = bot + (bot - top) * 0.4
    r = np.hypot((xx - cx) * 0.8, yy - cy)
    R = (bot - top) * 1.0
    for k, w in [(0.55, 6), (0.72, 7), (0.88, 8), (1.05, 9)]:
        col[np.abs(r - R * k) < w] = (235, 240, 248)
    arr[m] = (col * shade(m))[m]

def text(im, xy, s, size, fill):
    ImageDraw.Draw(im).text(xy, s, font=ImageFont.truetype(BOLD, size), fill=fill)

# --- American Eagle: polished silver body, flag tail
a = base.copy()
a[body] = a[body] * np.array([0.80, 0.82, 0.86])
flag(a, fin_top, aft_left=False); flag(a, fin_bot, aft_left=True)
im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
text(im, (300, 196), 'American Eagle', 48, (40, 60, 90)); text(im, (1500, 566), 'American Eagle', 48, (40, 60, 90))
im.save('CRJ700-family/Models/Liveries/CRJ900/AAL-web.png')

# --- United Express: white body, blue belly, blue globe tail
u = base.copy()
u[belly] = (np.array([27, 75, 155]) * shade(belly))[belly]
ua_tail(u, fin_top, aft_left=False); ua_tail(u, fin_bot, aft_left=True)
im = Image.fromarray(u.clip(0, 255).astype(np.uint8))
text(im, (300, 196), 'UNITED EXPRESS', 44, (16, 40, 90)); text(im, (1480, 566), 'UNITED EXPRESS', 44, (16, 40, 90))
im.save('CRJ700-family/Models/Liveries/CRJ900/UAL-web.png')
print('fin px', fin_top.sum(), fin_bot.sum(), 'belly px', belly.sum())
