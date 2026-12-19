#!/usr/bin/env python3
"""Delta paint (white top, navy belly and engines, red 'widget' tail, DELTA titles) on the FlightGear 717 AirTran texture."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage
NAVY, RED, DRED, WHITE = (10, 28, 64), (200, 16, 46), (140, 18, 40), (252, 252, 252)
src = np.array(Image.open('717/Models/TRS.png').convert('RGB')).astype(int)
r, g, b = src[..., 0], src[..., 1], src[..., 2]
teal = (g > r + 25) & (b > r + 20) & (abs(g - b) < 45) & (b < 170)
blue = (b > g + 35) & (b > r + 60)
red = (r > g + 80) & (r > b + 70)
out = src.copy()
# engines: blue nacelles -> navy, and their white 'airtran.com' lettering too
lab, n = ndimage.label(blue); sizes = ndimage.sum(blue, lab, range(1, n + 1)); objs = ndimage.find_objects(lab)
eng = np.zeros_like(blue)
for i in np.argsort(sizes)[::-1][:2]:
    sl = objs[i]; comp = lab[sl] == i + 1
    filled = np.zeros_like(comp)
    for y in range(comp.shape[0]):
        xs = np.where(comp[y])[0]
        if len(xs): filled[y, xs.min():xs.max() + 1] = True
    eng[sl] |= filled
out[eng] = NAVY
# small blue/red bits are AirTran titles and registration: paint them out white
text = (blue | red) & ~eng
lab2, n2 = ndimage.label(red); sz2 = ndimage.sum(red, lab2, range(1, n2 + 1)); o2 = ndimage.find_objects(lab2)
stripe = np.zeros_like(red)
for i in range(n2):
    sl = o2[i]
    if (sl[1].stop - sl[1].start) > 300 and (sl[0].stop - sl[0].start) < 14: stripe[sl] |= lab2[sl] == i + 1   # long thin pinstripe
out[text & ~stripe] = WHITE
grow = ndimage.binary_dilation(text & ~stripe, iterations=3) & ~teal & ~eng & (src.mean(2) < 252)
out[grow] = WHITE                                                 # anti-aliased edges of the old lettering
out[teal | stripe] = NAVY                                         # belly, tail base, pinstripe
im = Image.fromarray(out.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
# tails: fill the whole fin (including the white 'a') then draw the widget
def tail(box, lead_left):
    x0, y0, x1, y1 = box
    m = teal[y0:y1, x0:x1]
    from scipy.spatial import ConvexHull
    ys0, xs0 = np.where(m); pts = np.c_[xs0, ys0]
    hull = pts[ConvexHull(pts).vertices]
    hm = Image.new('L', (m.shape[1], m.shape[0]), 0); ImageDraw.Draw(hm).polygon([tuple(v) for v in hull], fill=1)
    fin = (np.array(hm) > 0) & (src[y0:y1, x0:x1].mean(2) < 254.5) | m      # convex fin outline, not the page background
    arr = np.array(im)
    sub = arr[y0:y1, x0:x1]; sub[fin] = NAVY
    ys, xs = np.where(fin); top, bot, lft, rgt = ys.min(), ys.max(), xs.min(), xs.max()
    W, H = rgt - lft, bot - top
    P = lambda u, v: (x0 + lft + (u if lead_left else 1 - u) * W, y0 + top + v * H)
    im2 = Image.fromarray(arr); dd = ImageDraw.Draw(im2)
    big = [P(0.42, 0.06), P(0.10, 0.92), P(0.95, 0.70)]
    dd.polygon(big, fill=RED)
    dd.polygon([P(0.42, 0.06), P(0.52, 0.55), P(0.95, 0.70)], fill=DRED)
    a2 = np.array(im2); keep = np.zeros(a2.shape[:2], bool); keep[y0:y1, x0:x1] = fin
    base = np.array(im); base[keep] = a2[keep]
    return Image.fromarray(base)
# old lettering that the colour rules miss: clear it inside these boxes (only on the white upper fuselage)
cl = np.array(im)
for x0, y0, x1, y1 in [(1060, 262, 1200, 305), (845, 718, 970, 760)]: cl[y0:y1, x0:x1] = WHITE    # registrations
for x0, y0, x1, y1 in [(290, 305, 720, 375), (1050, 255, 1200, 305), (1460, 775, 1780, 835), (840, 712, 975, 760)]:
    sub = cl[y0:y1, x0:x1]; keep = (sub == np.array(NAVY)).all(2); sub[~keep] = WHITE
im = Image.fromarray(cl)
im = tail((1500, 0, 2048, 300), lead_left=True)      # top strip fin (nose to the left)
im = tail((0, 455, 560, 760), lead_left=False)       # lower strip fin (nose to the right)
d = ImageDraw.Draw(im); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 64)
def title(x, y):
    d.polygon([(x, y + 58), (x + 30, y + 4), (x + 60, y + 58)], fill=RED); d.polygon([(x + 30, y + 4), (x + 30, y + 40), (x + 60, y + 58)], fill=DRED)
    d.text((x + 76, y), 'DELTA', font=F, fill=NAVY)
title(360, 245)
title(1430, 700)
im.save('717/Models/DAL-web.png'); print('ok')
