"""Simplified black COLab logo for the CV PDF header: 12 large dots per ring, "Lab" kept from the site logo.

Usage: python make_colab_logo_simple.py 12 27 6 images/cv/colab_logo_simple_black.png
  args: dots per ring, dot radius (px), satellites around the centre spot, output path.
Needs light.png in the working directory: the site's header logo
(https://pub.curvenote.com/static/site/ophusgroup/8d1eebbe3d0a30d9e674a94e538df626/colab_website_light.png).
"""
import sys, numpy as np
from PIL import Image, ImageDraw
N, r, R, rc, sat = int(sys.argv[1]), float(sys.argv[2]), None, 40, int(sys.argv[3])
S = 4  # supersample
src = Image.open('light.png').convert('L')
W, H = src.size
cy, top, bot = 240, 58, 422
R = (bot - top) / 2 - r
c1, c2 = (23 + R + r, cy), (689 - R - r, cy)
img = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(img)
def dot(x, y, rad): d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=255)
ring2 = [(c2[0] + R * np.cos(a), cy + R * np.sin(a)) for a in np.arange(N) * 2 * np.pi / N + np.pi / N]
ring1 = [(c1[0] + R * np.cos(a), cy + R * np.sin(a)) for a in np.arange(N) * 2 * np.pi / N]
for p in ring2: dot(*p, r)
for p in ring1:
    if min(np.hypot(p[0] - q[0], p[1] - q[1]) for q in ring2) > 2 * r + 0.6 * r: dot(*p, r)
dot(*c2, rc)
for a in np.arange(sat) * 2 * np.pi / sat + np.pi / 2:
    dot(c2[0] + 2.2 * rc * np.cos(a), cy + 2.2 * rc * np.sin(a), 0.42 * rc)
img = img.resize((W, H), Image.LANCZOS)
# Lab letters from the original (x >= 720), as alpha
a = np.array(img).astype(float)
lab = 255 - np.array(src).astype(float); lab = np.clip(lab * 255 / (255 - 83), 0, 255); lab[:, :720] = 0
alpha = np.maximum(a, lab).astype(np.uint8)
out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.putalpha(Image.fromarray(alpha))
out = out.crop(out.getchannel('A').getbbox()); out.save(sys.argv[4]); print(out.size, 'R', R)
