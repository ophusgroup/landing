"""Simplified black COLab logo for the CV PDF header: 12 large dots per ring, "Lab" kept from the site logo.

Usage: python make_colab_logo_simple.py 12 27 6 images/cv/colab_logo_simple_black.png
  args: dots per ring, dot radius (px), satellites around the centre spot, output path.
Needs light.png in the working directory: the site's header logo
(https://pub.curvenote.com/static/site/ophusgroup/8d1eebbe3d0a30d9e674a94e538df626/colab_website_light.png).
"""
import sys, numpy as np
from PIL import Image, ImageDraw
N, r, sat, OUT = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
GAP_CO, GAP_OL = 45, 90          # px between the C and O rings, and between O and "Lab"
OPEN = np.deg2rad(40)            # the C leaves out its dots within this angle of the right side
S = 4  # supersample
src = Image.open('light.png').convert('L')
H = src.size[1]
cy, top, bot = 240, 58, 422
R = (bot - top) / 2 - r
rc = 40
c1 = (23 + R + r, cy)
c2 = (c1[0] + 2 * (R + r) + GAP_CO, cy)
lab_x0 = 720                          # "Lab" starts at x = 730 in the source
dx = int(round(c2[0] + R + r + GAP_OL - 730))
W = 1500 + dx
img = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(img)
def dot(x, y, rad): d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=255)
for a in np.arange(N) * 2 * np.pi / N:
    if abs(np.angle(np.exp(1j * a))) > OPEN:
        dot(c1[0] + R * np.cos(a), cy + R * np.sin(a), r)
for a in np.arange(N) * 2 * np.pi / N + np.pi / N:
    dot(c2[0] + R * np.cos(a), cy + R * np.sin(a), r)
dot(*c2, rc)
for a in np.arange(sat) * 2 * np.pi / sat + np.pi / 2:
    dot(c2[0] + 2.2 * rc * np.cos(a), cy + 2.2 * rc * np.sin(a), 0.42 * rc)
img = img.resize((W, H), Image.LANCZOS)
lab = 255 - np.array(src).astype(float); lab = np.clip(lab * 255 / (255 - 83), 0, 255)[:, lab_x0:]
alpha = np.array(img).astype(float)
alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]] = np.maximum(alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]], lab)
out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.putalpha(Image.fromarray(alpha.astype(np.uint8)))
out = out.crop(out.getchannel('A').getbbox()); out.save(OUT); print(out.size, 'R', R, 'shift', dx)
