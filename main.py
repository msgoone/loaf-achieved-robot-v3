#!/usr/bin/env python3
"""Loaf Achieved V3: a flour-dusted robot hoists its lopsided sourdough.
Pure stdlib rasterizer (span fills + SDF capsules) -> 1024x1024 PNG."""
import math, os, struct, zlib

TITLE = "Loaf Achieved"
W = H = 1024
px = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)
def mix(a, b, t): return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))

def span(y, x0, x1, c):
    if y < 0 or y >= H: return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0: return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

def blend_span(y, x0, x1, c, a):
    if y < 0 or y >= H: return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    for x in range(x0, x1 + 1):
        i = (y * W + x) * 3
        px[i] = clamp(px[i] * (1 - a) + c[0] * a)
        px[i+1] = clamp(px[i+1] * (1 - a) + c[1] * a)
        px[i+2] = clamp(px[i+2] * (1 - a) + c[2] * a)

def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1): span(y, x0, x1, c)

def vgrad(x0, y0, x1, y1, top, bot):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, mix(top, bot, (y - y0) / max(1, y1 - y0)))

def ellipse(cx, cy, rx, ry, c, top=None):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t * t)
        col = mix(top, c, (t + 1) / 2) if top else c
        span(y, cx - dx, cx + dx, col)

def ellipse_a(cx, cy, rx, ry, c, a):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t * t)
        blend_span(y, cx - dx, cx + dx, c, a)

def rrect(x0, y0, x1, y1, r, c, top=None):
    for y in range(int(y0), int(y1) + 1):
        if y < y0 + r: dy = y0 + r - y
        elif y > y1 - r: dy = y - (y1 - r)
        else: dy = 0
        inset = r - math.sqrt(max(0, r * r - dy * dy)) if dy else 0
        col = mix(top, c, (y - y0) / max(1, y1 - y0)) if top else c
        span(y, x0 + inset, x1 - inset, col)

def poly(pts, c, top=None):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        col = mix(top, c, (y - min(ys)) / max(1, max(ys) - min(ys))) if top else c
        for i in range(0, len(xs) - 1, 2): span(y, xs[i], xs[i+1], col)

def capsule(x1, y1, x2, y2, r, c):
    for y in range(int(min(y1, y2) - r), int(max(y1, y2) + r) + 1):
        for x in range(int(min(x1, x2) - r), int(max(x1, x2) + r) + 1):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx*dx + dy*dy)))
            if (x - x1 - t*dx)**2 + (y - y1 - t*dy)**2 <= r*r and 0 <= x < W and 0 <= y < H:
                i = (y * W + x) * 3; px[i:i+3] = bytes(c)

def arc(cx, cy, rx, ry, a0, a1, r, c):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev: capsule(prev[0], prev[1], p[0], p[1], r, c)
        prev = p

def blob(cx, cy, r, c, seed=1):
    for i in range(9):
        a = i * 2.399 + seed
        d = r * (0.35 + 0.13 * ((i * 37 + seed * 11) % 5))
        ellipse(cx + d * math.cos(a), cy + d * math.sin(a) * 0.7,
                r * (0.42 + 0.07 * ((i * 13) % 4)), r * 0.34, c)
    ellipse(cx, cy, r * 0.72, r * 0.5, c)

def sparkle(cx, cy, s, c):
    poly([(cx, cy-s), (cx+s*0.22, cy-s*0.22), (cx+s, cy), (cx+s*0.22, cy+s*0.22),
          (cx, cy+s), (cx-s*0.22, cy+s*0.22), (cx-s, cy), (cx-s*0.22, cy-s*0.22)], c)

# ---- palette ----
CREAM=(255,243,214); PEACH=(248,196,138); WALL=(242,164,105)
TEAL=(38,166,164); TEAL_D=(18,105,112); TEAL_L=(126,224,210)
INK=(24,42,58); GOLD=(255,196,64); PINK=(255,138,140)
CRUST=(196,110,42); CRUST_D=(146,72,28); CRUST_L=(240,170,84)
WOOD=(166,104,56); WOOD_D=(122,70,34); WHITE=(255,252,244)

# ---- warm kitchen, uncluttered ----
vgrad(0, 0, W-1, 830, (252,214,158), WALL)
ellipse(512, 470, 430, 430, (253,226,172))          # halo arch glow
ellipse(512, 470, 392, 392, (255,238,196))
for x in (92, 932):                                   # hanging lamps
    capsule(x, 0, x, 92, 5, WOOD_D)
    poly([(x-58,150),(x+58,150),(x+26,92),(x-26,92)], (214,92,64))
    ellipse(x, 158, 34, 14, GOLD)
for sx in (36, 812):                                  # side shelves + jars
    rect(sx, 330, sx+176, 348, WOOD_D); rect(sx, 520, sx+176, 538, WOOD_D)
    for j, (jx, jc) in enumerate([(sx+18,(232,120,88)), (sx+78,(120,178,150)), (sx+132,(244,190,96))]):
        rrect(jx, 268-j*8, jx+42, 330, 10, jc); rect(jx+6, 256-j*8, jx+36, 270-j*8, WOOD_D)
        rrect(jx+4, 466, jx+38, 520, 9, mix(jc, CREAM, .35))
vgrad(0, 812, W-1, H-1, (196,126,66), WOOD_D)        # counter
rect(0, 812, W-1, 828, (224,158,92))
for gx in range(40, W, 128): capsule(gx, 856, gx+72, 856, 3, (150,92,46))
ellipse_a(512, 918, 300, 42, (90,48,24), .35)         # floor shadow

# ---- arms stretched overhead (behind head/body) ----
for sx, hx in ((356, 296), (668, 728)):
    capsule(sx, 700, hx, 282, 40, TEAL_D)
    capsule(sx, 700, hx, 282, 30, TEAL)
    capsule(sx-10, 690, hx-10, 300, 9, TEAL_L)

# ---- body + apron ----
ellipse(512, 742, 205, 185, TEAL_D)
ellipse(512, 734, 196, 178, TEAL, top=TEAL_L)
poly([(404,612),(620,612),(664,884),(360,884)], (255,246,222), top=WHITE)  # apron
poly([(404,612),(620,612),(632,690),(392,690)], (255,238,204))
capsule(430, 612, 470, 548, 13, (255,246,222)); capsule(594, 612, 554, 548, 13, (255,246,222))
rrect(448, 752, 576, 852, 18, (226,190,140))
rrect(456, 760, 568, 844, 14, (255,240,210))
capsule(456, 776, 568, 776, 4, (226,190,140))
blob(430, 700, 52, WHITE, 3); blob(612, 812, 44, WHITE, 7)   # flour on apron
ellipse(468, 800, 25, 29, (238,220,190))                      # flour handprint
for fx in (-29,-10,9,27): ellipse(468+fx, 762-abs(fx)//3, 9, 16, (238,220,190))
for fx, c in ((408, TEAL_D), (616, TEAL_D)):                  # feet
    ellipse(fx, 912, 74, 30, c); ellipse(fx-8, 902, 58, 20, TEAL)
blob(408, 896, 30, WHITE, 5); blob(626, 900, 26, WHITE, 9)

# ---- head ----
ellipse(268, 500, 42, 62, TEAL_D); ellipse(756, 500, 42, 62, TEAL_D)   # ear knobs
ellipse(268, 500, 24, 40, GOLD); ellipse(756, 500, 24, 40, GOLD)
capsule(512, 300, 512, 252, 8, TEAL_D); ellipse(512, 244, 20, 20, GOLD)  # antenna
ellipse(512, 492, 248, 212, TEAL_D)
ellipse(512, 484, 240, 205, TEAL, top=TEAL_L)
ellipse_a(408, 372, 120, 52, WHITE, .35)                     # dome highlight
rrect(322, 372, 702, 622, 118, INK, top=(44,74,96))          # face screen
ellipse_a(420, 420, 110, 34, (150,210,230), .22)
ellipse(428, 478, 42, 52, GOLD)                              # wide hopeful eye
ellipse(428, 478, 24, 32, (255,226,140)); ellipse(414, 458, 11, 14, WHITE)
arc(596, 486, 46, 34, math.pi*1.08, math.pi*1.92, 11, GOLD)  # squinting proud eye
ellipse(382, 552, 36, 20, PINK); ellipse(642, 552, 36, 20, PINK)
arc(512, 536, 44, 36, math.pi*0.12, math.pi*0.88, 10, CREAM) # proud grin
blob(356, 330, 64, WHITE, 2); blob(676, 356, 46, WHITE, 4)   # flour on head
blob(640, 596, 34, WHITE, 6)                                 # flour on chin

# ---- board + lopsided loaf (the joke, centre-top) ----
rrect(176, 238, 848, 278, 20, WOOD, top=(204,140,80))
rect(176, 262, 848, 278, WOOD_D)
for gx in range(220, 820, 96): capsule(gx, 252, gx+52, 252, 3, (146,92,48))
ellipse(296, 282, 40, 26, TEAL); ellipse(728, 282, 40, 26, TEAL)   # hands gripping
for hx in (296, 728):
    for f in (-24, 0, 24): ellipse(hx+f, 264, 11, 18, TEAL_L)
ellipse(500, 168, 292, 112, CRUST_D)                         # loaf body
ellipse(492, 158, 284, 106, CRUST, top=CRUST_L)
ellipse(712, 202, 86, 90, CRUST_D)                          # sagging droop right
ellipse(706, 194, 80, 84, CRUST, top=CRUST_L)
ellipse(252, 182, 74, 72, CRUST, top=CRUST_L)                # small left cheek
ellipse_a(430, 104, 170, 40, (255,214,140), .5)              # crust sheen
for sx, sy in ((330,128),(452,104),(574,116)):               # score slashes
    arc(sx, sy+26, 58, 30, math.pi*1.15, math.pi*1.85, 13, (255,232,190))
ellipse_a(372, 96, 66, 20, WHITE, .75); ellipse_a(612, 88, 48, 16, WHITE, .7)  # flour dust
for sx, sy, ss in ((196,84,26),(848,64,30),(884,168,20),(140,196,18)):
    sparkle(sx, sy, ss, GOLD)
for cx, cy, cr in ((316,34,13),(344,16,9),(668,28,12),(696,12,8)):  # steam puffs
    ellipse_a(cx, cy, cr, cr*0.72, WHITE, .85)
# oval slice sliding off the right edge, crust outline all round
def tilted(cx, cy, rx, ry, rot, c):
    pts = []
    for i in range(36):
        a = i * math.pi / 18
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x*math.cos(rot) - y*math.sin(rot),
                    cy + x*math.sin(rot) + y*math.cos(rot)))
    poly(pts, c)
tilted(826, 382, 60, 82, 0.38, CRUST_D)
tilted(826, 382, 48, 70, 0.38, (255,236,196))
tilted(826, 382, 26, 42, 0.38, (246,216,166))
arc(916, 316, 30, 50, math.pi*1.25, math.pi*1.75, 6, WHITE)
arc(944, 338, 26, 44, math.pi*1.25, math.pi*1.75, 6, WHITE)

# ---- tipped flour sack + footprints ----
poly([(108,856),(212,856),(238,962),(84,962)], (226,200,160), top=(250,240,218))
ellipse(160, 856, 54, 20, (214,92,64)); ellipse(160, 850, 44, 16, WHITE)
ellipse(160, 916, 32, 32, (214,92,64)); ellipse(160, 916, 22, 22, CREAM)
blob(282, 950, 52, WHITE, 11)
for fx, fy in ((330,956),(392,972),(640,962),(700,976)):
    ellipse_a(fx, fy, 26, 12, WHITE, .8)
ellipse(884, 884, 66, 26, (214,92,64)); ellipse(884, 876, 58, 20, (255,238,204))  # bowl
for ex, ey in ((856,862),(884,850),(912,862)): ellipse(ex, ey, 20, 24, (255,250,238))

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

raw = b"".join(b"\x00" + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f: f.write(png)
print("entry.png", len(png), "bytes")
