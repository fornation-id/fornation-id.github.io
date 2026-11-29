"""Procedural art for the Subject 47 animatic: scene backgrounds and blocky character portraits."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920


# ---------------------------------------------------------------- helpers
def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None, :]
    b = np.array(bottom, float)[None, None, :]
    arr = (a * (1 - t) + b * t).repeat(w, axis=1)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def radial(w, h, inner, outer, cx=0.5, cy=0.45, r=0.8):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x / w - cx) / r) ** 2 + ((y / h - cy) / r) ** 2)
    d = np.clip(d, 0, 1)[..., None]
    a = np.array(inner, float)
    b = np.array(outer, float)
    return Image.fromarray((a * (1 - d) + b * d).astype(np.uint8), "RGB")


def glow(img, xy, radius, color, strength=0.6):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = xy
    d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.6))
    arr = np.array(img, float) + np.array(layer, float) * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def stars(img, n=500, seed=1, area=None):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = area or (0, 0, img.width, img.height)
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        s = rnd.choice([1, 1, 1, 2, 2, 3])
        c = rnd.randint(140, 255)
        d.ellipse([x, y, x + s, y + s], fill=(c, c, min(255, c + 20)))
    return img


def planet(img, cx, cy, r, base=(40, 110, 200), land=(60, 150, 90), seed=3, clouds=True):
    rnd = random.Random(seed)
    p = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=base + (255,))
    for _ in range(14):
        x, y = rnd.uniform(0.1, 0.9) * 2 * r, rnd.uniform(0.15, 0.85) * 2 * r
        s = rnd.uniform(0.08, 0.25) * r
        d.ellipse([x - s * 1.6, y - s, x + s * 1.6, y + s], fill=land + (255,))
    if clouds:
        for _ in range(18):
            x, y = rnd.uniform(0, 2 * r), rnd.uniform(0, 2 * r)
            s = rnd.uniform(0.04, 0.12) * r
            d.ellipse([x - s * 3, y - s, x + s * 3, y + s], fill=(235, 240, 255, 170))
    mask = Image.new("L", p.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    # terminator shading
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    shade = np.clip(((xx - r * 0.6) / (2 * r)) * 1.6, 0, 0.85)
    arr = np.array(p).astype(float)
    arr[..., :3] *= (1 - shade)[..., None]
    p = Image.fromarray(arr.astype(np.uint8), "RGBA")
    p.putalpha(mask.filter(ImageFilter.GaussianBlur(1)))
    img = glow(img, (cx, cy), int(r * 1.08), (60, 120, 255), 0.35)
    img.paste(p, (cx - r, cy - r), p)
    return img


def cube(img, cx, cy, s, lines=True, color=(8, 8, 12), line=(255, 40, 40)):
    d = ImageDraw.Draw(img)
    dx, dy = s * 0.35, s * 0.22
    front = [(cx - s / 2, cy - s / 2 + dy), (cx + s / 2 - dx, cy - s / 2 + dy),
             (cx + s / 2 - dx, cy + s / 2), (cx - s / 2, cy + s / 2)]
    top = [(cx - s / 2, cy - s / 2 + dy), (cx - s / 2 + dx, cy - s / 2),
           (cx + s / 2, cy - s / 2), (cx + s / 2 - dx, cy - s / 2 + dy)]
    side = [(cx + s / 2 - dx, cy - s / 2 + dy), (cx + s / 2, cy - s / 2),
            (cx + s / 2, cy + s / 2 - dy), (cx + s / 2 - dx, cy + s / 2)]
    d.polygon(front, fill=color)
    d.polygon(top, fill=tuple(min(255, c + 22) for c in color))
    d.polygon(side, fill=tuple(min(255, c + 10) for c in color))
    if lines:
        fx0, fy0 = front[0]
        fx1, fy1 = front[2]
        lw = max(2, int(s / 160))
        for i in range(1, 6):
            y = fy0 + (fy1 - fy0) * i / 6
            d.line([(fx0 + 6, y), (fx1 - 6, y)], fill=line, width=lw)
        for i in range(1, 4):
            x = fx0 + (fx1 - fx0) * i / 4
            d.line([(x, fy0 + 6), (x, fy1 - 6)], fill=tuple(c // 2 for c in line), width=lw)
    return img


def floor_grid(img, horizon, color=(255, 40, 40), base=(6, 6, 10)):
    d = ImageDraw.Draw(img)
    d.rectangle([0, horizon, img.width, img.height], fill=base)
    cx = img.width / 2
    for i in range(-14, 15):
        d.line([(cx, horizon), (cx + i * 220, img.height)], fill=tuple(c // 3 for c in color), width=2)
    y, k = horizon + 4, 6
    while y < img.height:
        d.line([(0, y), (img.width, y)], fill=tuple(c // 3 for c in color), width=2)
        k *= 1.35
        y += k
    return img


def vignette(img, strength=0.65):
    w, h = img.size
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x / w - 0.5) / 0.75) ** 2 + ((y / h - 0.5) / 0.75) ** 2)
    m = 1 - np.clip(d, 0, 1) ** 2 * strength
    arr = np.array(img, float) * m[..., None]
    return Image.fromarray(arr.astype(np.uint8))


def window_frame(img, box, frame=(40, 44, 52), round_=True):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    if round_:
        d.ellipse([x0 - 40, y0 - 40, x1 + 40, y1 + 40], outline=frame, width=60)
    else:
        d.rectangle([x0 - 30, y0 - 30, x1 + 30, y1 + 30], outline=frame, width=50)
    return img


# ---------------------------------------------------------------- scenes
def scene(key, seed=0):
    f = SCENES.get(key, SCENES["space"])
    return vignette(f(seed))


def s_space(seed):
    img = stars(vgrad(W, H, (2, 4, 12), (6, 10, 28)), 700, seed)
    img = planet(img, 300, 1500, 520, seed=4)
    img = planet(img, 830, 520, 120, base=(170, 170, 175), land=(130, 130, 135), clouds=False, seed=8)
    img = cube(img, 760, 470, 300)
    return img


def s_cube_close(seed):
    img = stars(vgrad(W, H, (2, 2, 8), (10, 2, 4)), 500, seed)
    img = glow(img, (540, 900), 700, (120, 10, 10), 0.4)
    img = cube(img, 540, 960, 980)
    return img


def s_room_night(seed):
    img = vgrad(W, H, (10, 14, 28), (4, 6, 12))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1350, W, H], fill=(14, 12, 18))
    d.rectangle([120, 300, 520, 820], fill=(16, 26, 54))           # window
    stars(img, 60, seed, (130, 310, 510, 810))
    d.rectangle([120, 300, 520, 820], outline=(30, 34, 46), width=18)
    d.line([(320, 300), (320, 820)], fill=(30, 34, 46), width=12)
    d.rectangle([600, 760, 1000, 1010], fill=(20, 20, 24))         # TV
    d.rectangle([620, 780, 980, 990], fill=(60, 110, 170))
    img = glow(img, (800, 885), 260, (60, 110, 200), 0.5)
    d = ImageDraw.Draw(img)
    d.rectangle([100, 1180, 900, 1360], fill=(40, 30, 44))          # couch
    d.rectangle([100, 1100, 900, 1190], fill=(52, 40, 58))
    return img


def s_door(seed):
    img = vgrad(W, H, (34, 26, 20), (12, 10, 8))
    d = ImageDraw.Draw(img)
    d.rectangle([300, 300, 780, 1500], fill=(240, 230, 210))
    img = glow(img, (540, 900), 500, (255, 230, 180), 0.4)
    d = ImageDraw.Draw(img)
    for x in (380, 640):
        d.rectangle([x - 70, 620, x + 70, 1500], fill=(10, 10, 14))
        d.rectangle([x - 55, 470, x + 55, 620], fill=(190, 150, 120))
        d.rectangle([x - 60, 450, x + 60, 500], fill=(20, 20, 24))
    return img


def s_facility(seed):
    img = vgrad(W, H, (14, 40, 48), (6, 16, 20))
    d = ImageDraw.Draw(img)
    for i in range(8):
        y = 200 + i * 90
        d.line([(0, y), (W, y + 300)], fill=(30, 70, 80), width=3)
    d.rectangle([0, 1400, W, H], fill=(10, 24, 28))
    # rocket
    d.rectangle([760, 380, 880, 1400], fill=(230, 232, 236))
    d.polygon([(760, 380), (820, 220), (880, 380)], fill=(230, 232, 236))
    d.rectangle([760, 600, 880, 640], fill=(20, 20, 24))
    d.polygon([(760, 1250), (700, 1400), (760, 1400)], fill=(200, 200, 205))
    d.polygon([(880, 1250), (940, 1400), (880, 1400)], fill=(200, 200, 205))
    return img


def s_briefing(seed):
    img = vgrad(W, H, (8, 10, 16), (3, 3, 6))
    d = ImageDraw.Draw(img)
    d.rectangle([80, 260, 1000, 900], fill=(4, 8, 18))
    sub = stars(Image.new("RGB", (900, 620), (4, 6, 14)), 120, seed)
    sub = cube(sub, 450, 320, 360)
    img.paste(sub, (90, 270))
    d.rectangle([80, 260, 1000, 900], outline=(60, 70, 90), width=10)
    img = glow(img, (540, 580), 500, (40, 60, 120), 0.3)
    d = ImageDraw.Draw(img)
    d.rectangle([150, 1250, 930, 1330], fill=(30, 32, 40))
    return img


def s_training(seed):
    img = vgrad(W, H, (24, 28, 34), (10, 12, 14))
    d = ImageDraw.Draw(img)
    d.ellipse([140, 360, 940, 1160], outline=(200, 205, 215), width=40)
    d.ellipse([440, 660, 640, 860], fill=(60, 64, 72))
    for a in range(0, 360, 90):
        x = 540 + 400 * math.cos(math.radians(a + 20))
        y = 760 + 400 * math.sin(math.radians(a + 20))
        d.line([(540, 760), (x, y)], fill=(160, 165, 175), width=24)
    d.rectangle([0, 1450, W, H], fill=(16, 18, 20))
    return img


def s_launchpad(seed):
    img = vgrad(W, H, (40, 60, 110), (250, 150, 90))
    d = ImageDraw.Draw(img)
    img = glow(img, (540, 1450), 400, (255, 200, 120), 0.5)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1500, W, H], fill=(30, 26, 30))
    d.rectangle([470, 420, 610, 1500], fill=(240, 240, 244))
    d.polygon([(470, 420), (540, 230), (610, 420)], fill=(240, 240, 244))
    d.rectangle([470, 700, 610, 740], fill=(20, 20, 24))
    d.rectangle([660, 300, 700, 1500], fill=(60, 50, 60))            # tower
    for y in range(320, 1500, 80):
        d.line([(610, y), (660, y + 40)], fill=(60, 50, 60), width=8)
    rnd = random.Random(seed)
    for _ in range(40):
        x, y, r = rnd.uniform(300, 780), rnd.uniform(1380, 1560), rnd.uniform(40, 110)
        c = rnd.randint(200, 240)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, c))
    return img


def s_capsule(seed):
    img = vgrad(W, H, (30, 32, 38), (12, 12, 16))
    win = stars(vgrad(700, 700, (2, 4, 10), (4, 8, 20)), 120, seed)
    win = planet(win, 350, 760, 420, seed=5)
    m = Image.new("L", (700, 700), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 699, 699], fill=255)
    img.paste(win, (190, 320), m)
    img = window_frame(img, (190, 320, 890, 1020))
    d = ImageDraw.Draw(img)
    for i in range(6):
        d.rectangle([120 + i * 140, 1250, 220 + i * 140, 1320], fill=(50 + 20 * (i % 2), 200, 120))
    return img


def s_capsule_cube(seed):
    img = vgrad(W, H, (24, 10, 12), (8, 4, 6))
    win = stars(vgrad(700, 700, (2, 2, 6), (6, 2, 4)), 100, seed)
    win = cube(win, 350, 360, 620)
    m = Image.new("L", (700, 700), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 699, 699], fill=255)
    img.paste(win, (190, 320), m)
    img = window_frame(img, (190, 320, 890, 1020), frame=(50, 30, 34))
    img = glow(img, (540, 670), 420, (160, 10, 10), 0.35)
    return img


def s_orbit(seed):
    img = stars(vgrad(W, H, (1, 2, 8), (3, 6, 16)), 800, seed)
    img = planet(img, 540, 2300, 1300, seed=6)
    d = ImageDraw.Draw(img)
    d.rectangle([480, 560, 600, 760], fill=(230, 232, 236))
    d.polygon([(480, 560), (540, 470), (600, 560)], fill=(230, 232, 236))
    return img


def s_alien_hall(seed):
    img = vgrad(W, H, (4, 4, 8), (10, 2, 4))
    img = floor_grid(img, 1000)
    d = ImageDraw.Draw(img)
    for x in (120, 960):
        d.rectangle([x - 50, 100, x + 50, 1000], fill=(12, 12, 16))
        d.line([(x, 120), (x, 980)], fill=(200, 30, 30), width=4)
    img = glow(img, (540, 700), 300, (120, 20, 20), 0.3)
    return img


def s_colors(seed):
    img = vgrad(W, H, (6, 6, 12), (4, 2, 8))
    img = floor_grid(img, 1100, color=(120, 80, 255))
    for (x, y, c) in [(250, 500, (40, 120, 255)), (800, 420, (255, 190, 40)),
                      (540, 760, (170, 60, 255)), (180, 950, (40, 220, 200))]:
        img = glow(img, (x, y), 260, c, 0.55)
    return img


def s_archive(seed):
    img = vgrad(W, H, (2, 3, 8), (6, 6, 12))
    rnd = random.Random(seed)
    for i in range(26):
        x, y = rnd.uniform(80, 1000), rnd.uniform(150, 1650)
        s = rnd.uniform(70, 170)
        d = ImageDraw.Draw(img)
        d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], outline=(120, 160, 200), width=3)
        img = planet(img, int(x), int(y), int(s * 0.28), base=(110, 110, 112), land=(85, 85, 88), clouds=False, seed=i)
    d = ImageDraw.Draw(img)
    d.rectangle([390, 1600, 690, 1900], outline=(80, 170, 255), width=6)
    img = glow(img, (540, 1750), 200, (40, 120, 255), 0.6)
    return img


def s_throne(seed):
    img = vgrad(W, H, (4, 2, 10), (2, 2, 4))
    img = floor_grid(img, 1350, color=(90, 60, 200))
    img = glow(img, (540, 600), 450, (60, 40, 160), 0.45)
    img = draw_alien_figure(img, 540, 1500, 1.35, galaxies=True)
    return img


def s_ocean(seed):
    img = vgrad(W, H, (250, 170, 110), (90, 110, 160))
    img = glow(img, (540, 820), 260, (255, 230, 160), 0.8)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 900, W, H], fill=(30, 70, 110))
    for y in range(920, H, 40):
        d.line([(0, y), (W, y + 10)], fill=(60, 110, 150), width=4)
    d.ellipse([430, 1050, 650, 1180], fill=(235, 235, 240))
    d.ellipse([480, 990, 600, 1080], fill=(235, 235, 240))
    return img


def s_stage(seed):
    img = vgrad(W, H, (20, 20, 40), (6, 6, 12))
    rnd = random.Random(seed)
    for _ in range(18):
        img = glow(img, (rnd.uniform(0, W), rnd.uniform(1100, 1800)), rnd.uniform(30, 80), (255, 255, 255), 0.9)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1000, W, 1080], fill=(60, 60, 90))
    return img


def s_apartment(seed):
    img = vgrad(W, H, (60, 40, 30), (20, 14, 12))
    img = glow(img, (540, 500), 300, (255, 200, 140), 0.5)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1400, W, H], fill=(34, 24, 20))
    d.rectangle([380, 380, 700, 1400], fill=(90, 60, 40))
    return img


def s_window_glow(seed):
    img = s_room_night(seed)
    d = ImageDraw.Draw(img)
    d.rectangle([120, 300, 520, 820], fill=(30, 10, 40))
    for (x, y, c) in [(250, 450, (40, 120, 255)), (400, 650, (255, 60, 200)), (300, 700, (255, 190, 40))]:
        img = glow(img, (x, y), 180, c, 0.7)
    return img


def s_black(seed):
    return Image.new("RGB", (W, H), (0, 0, 0))


SCENES = dict(space=s_space, cube_close=s_cube_close, room_night=s_room_night, door=s_door,
              facility=s_facility, briefing=s_briefing, training=s_training, launchpad=s_launchpad,
              capsule=s_capsule, capsule_cube=s_capsule_cube, orbit=s_orbit, alien_hall=s_alien_hall,
              colors=s_colors, archive=s_archive, throne=s_throne, ocean=s_ocean, stage=s_stage,
              apartment=s_apartment, window_glow=s_window_glow, black=s_black)


# ---------------------------------------------------------------- characters
CHARS = {
    "KIRA": dict(skin=(232, 190, 160), hair=(70, 40, 30), style="bob", outfit=(235, 238, 242), trim=(40, 170, 170)),
    "BRAM": dict(skin=(196, 146, 110), hair=(30, 26, 24), style="buzz", outfit=(235, 238, 242), trim=(120, 130, 70), beard=True),
    "AGENT": dict(skin=(205, 160, 125), hair=(20, 20, 22), style="short", outfit=(18, 18, 22), trim=(40, 90, 200), shades=True),
    "DIRECTOR": dict(skin=(215, 175, 140), hair=(170, 170, 175), style="short", outfit=(40, 44, 60), trim=(200, 200, 210)),
    "MOM": dict(skin=(225, 185, 150), hair=(110, 100, 100), style="bun", outfit=(150, 70, 80), trim=(220, 200, 180)),
    "FLIGHT": dict(skin=(200, 160, 130), hair=(60, 50, 40), style="short", outfit=(30, 60, 110), trim=(230, 230, 235), headset=True),
    "NEWSCASTER": dict(skin=(230, 195, 165), hair=(160, 110, 60), style="bob", outfit=(140, 30, 40), trim=(240, 240, 240)),
}


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def draw_face(d, cx, cy, s, mood):
    ex, ey, er = s * 0.2, cy - s * 0.02, s * 0.075
    for sx in (-1, 1):
        x = cx + sx * ex
        if mood == "happy":
            d.arc([x - er, ey - er, x + er, ey + er], 200, 340, fill=(20, 20, 20), width=int(s * 0.025))
            continue
        k = 1.35 if mood == "shock" else 1.0
        d.ellipse([x - er * k, ey - er * k, x + er * k, ey + er * k], fill=(250, 250, 248), outline=(20, 20, 20), width=int(s * 0.012))
        pr = er * 0.45
        d.ellipse([x - pr, ey - pr, x + pr, ey + pr], fill=(20, 20, 20))
        by = ey - er * 1.7
        if mood == "angry":
            d.line([(x - sx * er * 1.3, by - er * 0.5), (x + sx * er * 1.1, by + er * 0.5)], fill=(25, 20, 20), width=int(s * 0.03))
        elif mood in ("worried", "sad"):
            d.line([(x - sx * er * 1.3, by + er * 0.4), (x + sx * er * 1.1, by - er * 0.4)], fill=(25, 20, 20), width=int(s * 0.025))
        else:
            d.line([(x - er * 1.2, by), (x + er * 1.2, by)], fill=(25, 20, 20), width=int(s * 0.025))
    my, mw = cy + s * 0.22, s * 0.12
    if mood == "happy":
        d.chord([cx - mw, my - mw * 0.6, cx + mw, my + mw * 0.9], 0, 180, fill=(120, 30, 40))
    elif mood == "shock":
        d.ellipse([cx - mw * 0.45, my - mw * 0.4, cx + mw * 0.45, my + mw * 0.6], fill=(90, 20, 30))
    elif mood in ("worried", "sad"):
        d.arc([cx - mw * 0.8, my, cx + mw * 0.8, my + mw], 200, 340, fill=(60, 20, 20), width=int(s * 0.02))
    elif mood == "angry":
        d.rectangle([cx - mw * 0.8, my, cx + mw * 0.8, my + mw * 0.3], fill=(60, 20, 20))
    else:
        d.line([(cx - mw * 0.5, my + 6), (cx + mw * 0.5, my + 6)], fill=(60, 20, 20), width=int(s * 0.02))


def draw_person(spec, mood, bg=(30, 40, 60), size=1000):
    img = radial(size, size, _shade(bg, 1.6), _shade(bg, 0.35))
    d = ImageDraw.Draw(img)
    cx = size // 2
    hs = int(size * 0.38)
    hy = int(size * 0.44)
    out, trim, skin = spec["outfit"], spec["trim"], spec["skin"]
    # torso + arms
    d.rectangle([cx - 270, hy + hs // 2 + 40, cx + 270, size + 40], fill=out)
    d.rectangle([cx - 400, hy + hs // 2 + 60, cx - 280, size + 40], fill=_shade(out, 0.85))
    d.rectangle([cx + 280, hy + hs // 2 + 60, cx + 400, size + 40], fill=_shade(out, 0.75))
    d.rectangle([cx - 270, hy + hs // 2 + 40, cx + 270, hy + hs // 2 + 80], fill=trim)
    d.rectangle([cx - 60, hy + hs // 2, cx + 60, hy + hs // 2 + 45], fill=_shade(skin, 0.8))
    # head (front + side + top for blocky 3D)
    x0, y0, x1, y1 = cx - hs // 2, hy - hs // 2, cx + hs // 2, hy + hs // 2
    dep = int(hs * 0.16)
    d.polygon([(x1, y0), (x1 + dep, y0 - dep), (x1 + dep, y1 - dep), (x1, y1)], fill=_shade(skin, 0.7))
    d.rectangle([x0, y0, x1, y1], fill=skin)
    hair, st = spec["hair"], spec["style"]
    d.polygon([(x0, y0), (x0 + dep, y0 - dep), (x1 + dep, y0 - dep), (x1, y0)], fill=_shade(hair, 1.2))
    if st == "bob":
        d.rectangle([x0 - 20, y0 - 10, x1 + 20, y0 + hs * 0.22], fill=hair)
        d.rectangle([x0 - 30, y0, x0 + 40, y1 + 30], fill=hair)
        d.rectangle([x1 - 40, y0, x1 + 30, y1 + 30], fill=_shade(hair, 0.85))
    elif st == "buzz":
        d.rectangle([x0, y0 - 6, x1, y0 + hs * 0.1], fill=hair)
    elif st == "bun":
        d.rectangle([x0 - 10, y0 - 10, x1 + 10, y0 + hs * 0.18], fill=hair)
        d.rectangle([cx - 60, y0 - 110, cx + 60, y0 - 5], fill=hair)
    else:
        d.rectangle([x0 - 8, y0 - 12, x1 + 8, y0 + hs * 0.16], fill=hair)
    if spec.get("beard"):
        d.rectangle([x0 + 10, y1 - hs * 0.16, x1 - 10, y1], fill=_shade(skin, 0.55))
    draw_face(d, cx, hy + hs * 0.06 - (hs * 0.05 if spec.get("beard") else 0), hs, mood)
    if spec.get("shades"):
        ey = hy + hs * 0.04
        d.rectangle([x0 + 30, ey - 34, x1 - 30, ey + 30], fill=(10, 10, 12))
    if spec.get("headset"):
        d.rectangle([x0 - 40, hy - 40, x0 + 5, hy + 60], fill=(30, 30, 34))
        d.line([(x0 - 20, hy + 60), (cx - 60, y1 - 30)], fill=(30, 30, 34), width=12)
    return img


def draw_alien_figure(img, cx, base_y, scale=1.0, galaxies=False):
    d = ImageDraw.Draw(img)
    bw, bh = 160 * scale, 520 * scale
    d.rectangle([cx - bw / 2, base_y - bh, cx + bw / 2, base_y], fill=(26, 26, 34))
    d.rectangle([cx - bw / 2 - 50 * scale, base_y - bh, cx - bw / 2, base_y - bh * 0.35], fill=(20, 20, 28))
    d.rectangle([cx + bw / 2, base_y - bh, cx + bw / 2 + 50 * scale, base_y - bh * 0.35], fill=(18, 18, 24))
    hs = 260 * scale
    hx0, hy0 = cx - hs / 2, base_y - bh - hs - 20 * scale
    img = glow(img, (cx, hy0 + hs / 2), int(hs * 0.7), (80, 160, 255) if not galaxies else (140, 90, 255), 0.6)
    d = ImageDraw.Draw(img)
    d.rectangle([hx0, hy0, hx0 + hs, hy0 + hs], outline=(170, 210, 255), width=max(3, int(5 * scale)))
    if galaxies:
        rnd = random.Random(7)
        for k in range(3):
            gx, gy = hx0 + hs * (0.3 + 0.2 * k), hy0 + hs * (0.35 + 0.15 * (k % 2))
            for i in range(140):
                a = i * 0.25
                r = i * 0.45 * scale
                x, y = gx + r * math.cos(a + k), gy + r * 0.6 * math.sin(a + k)
                if hx0 < x < hx0 + hs and hy0 < y < hy0 + hs:
                    c = rnd.randint(180, 255)
                    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(c, c - 40, 255))
    else:
        for i in range(3):
            r = hs * (0.12 + 0.08 * i)
            d.ellipse([cx - r, hy0 + hs / 2 - r, cx + r, hy0 + hs / 2 + r], outline=(120, 190, 255), width=3)
    return img


def portrait(who, mood="neutral", bg=(30, 40, 60), size=1000):
    if who in ("ARCHIVIST", "WEIGHER"):
        img = radial(size, size, (40, 30, 90) if who == "WEIGHER" else (20, 40, 80), (4, 4, 10))
        img = floor_grid(img, int(size * 0.88), color=(120, 80, 255))
        return draw_alien_figure(img, size // 2, int(size * 0.98), 1.0, galaxies=(who == "WEIGHER"))
    spec = CHARS.get(who, CHARS["DIRECTOR"])
    if who == "NEWSCASTER":
        p = draw_person(spec, mood, (40, 70, 140), size)
        d = ImageDraw.Draw(p)
        d.rectangle([0, size - 150, size, size], fill=(170, 20, 30))
        d.rectangle([0, size - 150, 330, size], fill=(240, 240, 240))
        return p
    if who == "MOM":
        p = draw_person(spec, mood, (60, 50, 80), size)
        d = ImageDraw.Draw(p)
        d.rectangle([10, 10, size - 10, size - 10], outline=(30, 30, 34), width=24)  # video-call frame
        return p
    return draw_person(spec, mood, bg, size)
