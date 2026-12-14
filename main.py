#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first
lopsided sourdough. Flat-vector scene drawn entirely in code with
a tiny scanline rasterizer; PNG written with stdlib zlib/struct.
Pure stdlib, deterministic, 1024x1024, well under 1 MiB.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2  # supersample factor for smooth edges
CW, CH = W * S, H * S
px = bytearray(CW * CH * 3)


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (1, 3, 5))


def blend(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            px[i:i + 3] = bytes(col)
        else:
            for k in range(3):
                px[i + k] = int(px[i + k] * (1 - a) + col[k] * a)


def fill_rect(x0, y0, x1, y1, col, a=1.0):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        if a >= 1.0:
            i = (y * CW + max(0, x0)) * 3
            px[i:i + len(row)] = row
        else:
            for x in range(max(0, x0), min(CW, x1)):
                blend(x, y, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    x0, x1 = int((cx - ext) * S), int((cx + ext) * S)
    y0, y1 = int((cy - ext) * S), int((cy + ext) * S)
    for Y in range(max(0, y0), min(CH, y1)):
        dy = Y / S - cy
        for X in range(max(0, x0), min(CW, x1)):
            dx = X / S - cx
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                blend(X, Y, col, a)


def poly(points, col, a=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for Y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= Y < y2) or (y2 <= Y < y1):
                nodes.append(x1 + (Y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for X in range(max(0, int(nodes[i])), min(CW, int(nodes[i + 1]) + 1)):
                blend(X, Y, col, a)


def rrect(x0, y0, x1, y1, r, col, a=1.0):
    fill_rect(x0 + r, y0, x1 - r, y1, col, a)
    fill_rect(x0, y0 + r, x1, y1 - r, col, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, a)


def line(x1, y1, x2, y2, w, col, a=1.0):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, a)
    ellipse(x1, y1, w / 2, w / 2, col, a)
    ellipse(x2, y2, w / 2, w / 2, col, a)


def arc(cx, cy, rx, ry, a0, a1, w, col, alpha=1.0):
    steps = max(12, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col, alpha)
        prev = p


def star(cx, cy, r, col, a=1.0):
    pts = []
    for i in range(8):
        t = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    poly(pts, col, a)


def heart(cx, cy, r, col, a=1.0):
    ellipse(cx - r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col, a)
    ellipse(cx + r * 0.45, cy - r * 0.25, r * 0.55, r * 0.55, col, a)
    poly([(cx - r * 0.95, cy), (cx + r * 0.95, cy), (cx, cy + r * 1.15)], col, a)


# ---------- palette ----------
CREAM, PEACH, SAND = C("#FFF3DC"), C("#FBE3BC"), C("#F3C98B")
WALL, WALL2 = C("#F7D9A8"), C("#EFC184")
WOOD, WOOD_D = C("#B4713B"), C("#8A5227")
TEAL, TEAL_D, MINT = C("#2A9D8F"), C("#1D7268"), C("#BFE8DD")
CORAL, RED = C("#F2784B"), C("#D94F3D")
INK, WHITE, FLOUR = C("#3B2A20"), C("#FFFFFF"), C("#FFFDF6")
GOLD, CRUST, CRUMB = C("#E8A33D"), C("#C97A24"), C("#F7DCA8")
SKY, SUN = C("#BEE7F2"), C("#FFD166")


def background():
    # warm wall gradient, top light to deeper honey at the counter
    for y in range(H):
        t = y / H
        col = tuple(int(WALL[k] + (WALL2[k] - WALL[k]) * t) for k in range(3))
        fill_rect(0, y, W, y + 1, col)
    # soft sun glow from the window side
    ellipse(210, 250, 430, 380, SUN, 0.20)
    ellipse(210, 250, 300, 260, SUN, 0.18)
    # tile band behind the counter
    for tx in range(0, W, 86):
        for ty in (560, 646):
            rrect(tx + 4, ty + 4, tx + 82, ty + 82, 10, MINT, 0.55)
    # window, left: frame, sky, sun, hills, curtains
    rrect(66, 84, 356, 446, 26, WOOD_D)
    rrect(84, 102, 338, 428, 18, SKY)
    ellipse(268, 176, 44, 44, SUN)
    ellipse(268, 176, 62, 62, SUN, 0.35)
    ellipse(168, 428, 96, 52, C("#8FD0A0"))
    ellipse(292, 438, 78, 44, C("#6FBF87"))
    ellipse(150, 168, 52, 22, WHITE, 0.9)
    ellipse(196, 156, 40, 18, WHITE, 0.9)
    fill_rect(204, 102, 218, 428, WOOD_D)
    fill_rect(84, 256, 338, 270, WOOD_D)
    poly([(84, 102), (150, 102), (128, 300), (84, 340)], CORAL)
    poly([(338, 102), (272, 102), (294, 300), (338, 340)], CORAL)
    rrect(52, 440, 370, 466, 10, WOOD)
    # plant on the sill
    poly([(150, 440), (196, 440), (188, 402), (158, 402)], RED)
    for dx, dy, r in ((-16, -34, 20), (2, -48, 24), (20, -32, 19)):
        ellipse(173 + dx, 402 + dy, r, r * 0.8, C("#3E9B5F"))
    # shelf, right: jars, bowls, a tiny clock
    rrect(668, 196, 976, 218, 8, WOOD)
    rrect(668, 356, 976, 378, 8, WOOD)
    for jx, jc, jh in ((700, GOLD, 74), (772, CORAL, 92), (852, TEAL, 66)):
        rrect(jx, 196 - jh, jx + 54, 196, 12, jc)
        rrect(jx + 4, 196 - jh - 14, jx + 50, 196 - jh + 4, 7, WOOD_D)
        ellipse(jx + 27, 196 - jh / 2, 15, 15, WHITE, 0.75)
    ellipse(942, 150, 40, 40, WHITE)
    ellipse(942, 150, 40, 40, INK, 0.0)
    arc(942, 150, 40, 40, 0, math.tau, 7, WOOD_D)
    line(942, 150, 942, 122, 6, INK)
    line(942, 150, 964, 160, 6, INK)
    ellipse(942, 150, 6, 6, RED)
    for bx, bc in ((716, TEAL), (800, GOLD), (884, CORAL)):
        poly([(bx, 322), (bx + 72, 322), (bx + 58, 356), (bx + 14, 356)], bc)
        ellipse(bx + 36, 322, 36, 9, WHITE, 0.55)
    # hanging pans + utensils under the shelf
    line(700, 378, 700, 420, 6, INK)
    ellipse(700, 462, 42, 42, C("#7A7F87"))
    ellipse(700, 462, 30, 30, C("#9AA0A8"))
    line(790, 378, 790, 430, 7, WOOD_D)
    ellipse(790, 452, 17, 24, WOOD)
    line(868, 378, 868, 428, 6, INK)
    poly([(848, 428), (888, 428), (878, 486), (858, 486)], C("#9AA0A8"))
    # bunting across the top
    arc(512, -120, 620, 300, math.radians(28), math.radians(152), 4, WOOD_D)
    cols = [CORAL, GOLD, TEAL, RED, MINT]
    for i in range(9):
        t = math.radians(38 + i * 13)
        bx = 512 + 620 * math.cos(t)
        by = -120 + 300 * math.sin(t)
        poly([(bx - 24, by), (bx + 24, by), (bx, by + 46)], cols[i % 5])
    # counter: top slab, front, knob dots
    fill_rect(0, 792, W, H, WOOD)
    fill_rect(0, 792, W, 828, C("#D99A5B"))
    fill_rect(0, 828, W, 842, WOOD_D)
    for kx in range(90, W, 180):
        ellipse(kx, 920, 11, 11, WOOD_D)
        rrect(kx - 68, 862, kx + 68, 984, 14, C("#A86634"))
        ellipse(kx, 920, 11, 11, GOLD)
    # checked cloth draped on the counter, left
    poly([(60, 792), (300, 792), (330, 900), (40, 900)], WHITE)
    for cx in range(70, 320, 42):
        fill_rect(cx, 792, cx + 20, 900, CORAL, 0.45)
    for cy in range(800, 900, 34):
        fill_rect(45, cy, 325, cy + 16, CORAL, 0.45)


def props():
    # flour sack, left foreground, spilling a little
    poly([(104, 792), (124, 664), (216, 664), (234, 792)], C("#EAD9B8"))
    poly([(124, 664), (216, 664), (210, 702), (130, 702)], C("#DCC398"))
    ellipse(170, 666, 44, 13, FLOUR)
    ellipse(170, 734, 28, 28, GOLD)
    arc(170, 734, 28, 28, 0, math.tau, 5, CRUST)
    line(170, 714, 170, 754, 5, CRUST)
    for dx, dy in ((-52, 6), (58, 10), (-20, 16), (28, 18)):
        ellipse(170 + dx, 788 + dy, 16, 7, FLOUR, 0.95)
    # mixing bowl + wooden spoon, right
    poly([(700, 720), (876, 720), (838, 792), (738, 792)], TEAL)
    ellipse(788, 720, 88, 18, TEAL_D)
    ellipse(788, 716, 76, 14, FLOUR)
    line(824, 712, 884, 640, 13, WOOD)
    ellipse(890, 632, 16, 22, WOOD)
    ellipse(788, 758, 20, 20, WHITE, 0.8)
    # rolling pin + scattered flour, far right
    line(884, 778, 990, 778, 26, C("#E5B87E"))
    line(862, 778, 886, 778, 13, WOOD_D)
    line(988, 778, 1012, 778, 13, WOOD_D)
    for fx, fy, fr in ((640, 800, 26), (676, 812, 17), (210, 806, 20),
                       (560, 816, 14), (930, 812, 18)):
        ellipse(fx, fy, fr, fr * 0.38, FLOUR, 0.9)
    # egg + butter dish beside the sack
    ellipse(272, 768, 22, 28, WHITE)
    ellipse(272, 768, 22, 28, SAND, 0.35)
    rrect(308, 754, 380, 784, 8, SKY)
    rrect(320, 732, 368, 758, 8, SUN)


def robot_and_loaf():
    cx = 512
    # ground shadow
    ellipse(cx, 806, 196, 26, INK, 0.18)
    # legs + feet peeking under the apron
    rrect(cx - 86, 742, cx - 38, 792, 16, TEAL_D)
    rrect(cx + 38, 742, cx + 86, 792, 16, TEAL_D)
    ellipse(cx - 66, 796, 44, 15, CORAL)
    ellipse(cx + 66, 796, 44, 15, CORAL)
    # body: round cream shell with teal belly panel
    ellipse(cx, 640, 158, 150, C("#F6E7CE"))
    ellipse(cx, 640, 158, 150, SAND, 0.25)
    ellipse(cx, 668, 112, 104, TEAL)
    # apron: white bib, straps, pocket, flour smears
    poly([(cx - 96, 566), (cx + 96, 566), (cx + 118, 764), (cx - 118, 764)], FLOUR)
    poly([(cx - 96, 566), (cx + 96, 566), (cx + 100, 612), (cx - 100, 612)], WHITE)
    line(cx - 78, 568, cx - 40, 512, 15, FLOUR)
    line(cx + 78, 568, cx + 40, 512, 15, FLOUR)
    rrect(cx - 52, 682, cx + 52, 748, 14, C("#F1E4C8"))
    arc(cx, 716, 26, 22, math.radians(15), math.radians(165), 6, GOLD)
    for fx, fy, fr in ((-70, 640, 26), (58, 618, 20), (84, 706, 24),
                       (-88, 722, 18), (10, 588, 15)):
        ellipse(cx + fx, fy, fr, fr * 0.62, WHITE, 0.95)
    # arms raised high, hoisting the board clear above the face
    line(cx - 138, 596, cx - 222, 378, 44, TEAL)
    line(cx + 138, 596, cx + 222, 378, 44, TEAL)
    line(cx - 138, 596, cx - 222, 378, 44, TEAL_D, 0.25)
    ellipse(cx - 226, 370, 34, 34, C("#F6E7CE"))   # mitten hands
    ellipse(cx + 226, 370, 34, 34, C("#F6E7CE"))
    ellipse(cx - 226, 362, 20, 13, FLOUR, 0.95)    # floury palms
    ellipse(cx + 226, 362, 20, 13, FLOUR, 0.95)
    # head: dome, ear caps, antenna with a cherry bulb
    ellipse(cx, 452, 148, 128, C("#F6E7CE"))
    ellipse(cx, 410, 148, 92, WHITE, 0.55)
    ellipse(cx - 148, 466, 26, 40, TEAL)
    ellipse(cx + 148, 466, 26, 40, TEAL)
    ellipse(cx - 148, 466, 12, 22, GOLD)
    ellipse(cx + 148, 466, 12, 22, GOLD)
    line(cx, 332, cx + 26, 272, 11, TEAL_D)
    ellipse(cx + 32, 262, 19, 19, RED)
    ellipse(cx + 25, 255, 7, 7, WHITE, 0.85)
    # face screen
    rrect(cx - 112, 386, cx + 112, 538, 52, C("#2E3A45"))
    rrect(cx - 112, 386, cx + 112, 452, 52, WHITE, 0.08)
    # one glowing eye squinting with pride (happy arc), one round eye
    arc(cx - 52, 452, 30, 26, math.radians(195), math.radians(345), 13, SUN)
    ellipse(cx + 54, 446, 21, 26, SUN)
    ellipse(cx + 54, 446, 34, 38, SUN, 0.22)
    ellipse(cx + 61, 437, 7, 9, WHITE)
    # proud open smile + tongue
    arc(cx, 478, 34, 28, math.radians(18), math.radians(162), 11, SUN)
    ellipse(cx, 502, 17, 10, CORAL)
    # rosy cheeks, one dusted white
    ellipse(cx - 84, 496, 21, 13, CORAL, 0.75)
    ellipse(cx + 84, 496, 21, 13, CORAL, 0.75)
    ellipse(cx + 88, 490, 15, 9, FLOUR, 0.9)
    # flour dusting over the dome and shoulder
    for fx, fy, fr in ((-92, 372, 34), (-40, 344, 26), (66, 356, 30),
                       (112, 404, 22), (-126, 428, 20), (20, 332, 18)):
        ellipse(cx + fx, fy, fr, fr * 0.6, FLOUR, 0.95)
    for fx, fy, fr in ((-150, 560, 20), (150, 556, 18)):
        ellipse(cx + fx, fy, fr, fr * 0.6, FLOUR, 0.9)


def loaf():
    # wooden board, tilted, resting on both mitten hands
    poly([(252, 352), (772, 316), (784, 348), (264, 384)], WOOD)
    poly([(252, 352), (772, 316), (776, 330), (256, 366)], C("#D99A5B"))
    ellipse(262, 368, 16, 16, WOOD_D)
    # the loaf: gloriously lopsided, sagging to the right, leaning
    # like it might slide off. Big soft body, droopy right cheek.
    ellipse(500, 254, 196, 100, GOLD, 1.0, rot=-0.06)
    ellipse(648, 286, 96, 70, GOLD, 1.0, rot=0.35)      # sagging side
    ellipse(500, 276, 196, 80, CRUST, 0.35, rot=-0.06)  # baked base shade
    ellipse(452, 206, 150, 60, C("#F2BC5E"), 1.0, rot=-0.08)  # crown light
    ellipse(706, 328, 34, 26, GOLD, 1.0, rot=0.5)       # droop tip
    # flour dusting on the crust
    for fx, fy, fr in ((400, 192, 44), (520, 172, 36), (618, 216, 30),
                       (340, 232, 26), (676, 272, 22)):
        ellipse(fx, fy, fr, fr * 0.45, FLOUR, 0.85, rot=-0.1)
    # scoring slashes opening to pale crumb
    for sx, sy, sr in ((392, 224, -0.5), (500, 202, -0.45), (606, 230, -0.4)):
        ellipse(sx, sy, 52, 15, CRUMB, 1.0, rot=sr)
        ellipse(sx, sy - 4, 52, 9, WHITE, 0.7, rot=sr)
    # little steam wisps of triumph
    arc(430, 128, 20, 30, math.radians(200), math.radians(430), 8, WHITE, 0.75)
    arc(560, 116, 17, 26, math.radians(200), math.radians(430), 8, WHITE, 0.75)
    # crumbs escaping off the droopy side
    for fx, fy, fr in ((742, 386, 9), (766, 430, 7), (724, 458, 6),
                       (786, 482, 5), (300, 412, 7), (276, 450, 5)):
        ellipse(fx, fy, fr, fr * 0.8, GOLD)
    # flour puffs where the board meets the hands
    for fx, fy, fr in ((290, 348, 24), (734, 320, 22), (512, 344, 18)):
        ellipse(fx, fy, fr, fr * 0.55, FLOUR, 0.9)


def celebration():
    # sparkles, hearts and confetti: the moment lands
    for sx, sy, sr, sc in ((196, 560, 26, GOLD), (836, 560, 30, GOLD),
                           (150, 660, 18, CORAL), (884, 668, 20, TEAL),
                           (250, 300, 20, GOLD), (800, 268, 24, CORAL),
                           (512, 120, 22, GOLD)):
        star(sx, sy, sr, sc)
    heart(214, 470, 20, RED)
    heart(822, 462, 17, CORAL)
    heart(760, 150, 15, RED, 0.9)
    cols = [CORAL, GOLD, TEAL, RED]
    spots = [(300, 170), (700, 120), (170, 760), (860, 760), (620, 90),
             (400, 110), (920, 470), (110, 470), (660, 620), (360, 620)]
    for i, (fx, fy) in enumerate(spots):
        ellipse(fx, fy, 9, 5, cols[i % 4], 0.95, rot=i * 0.7)


def write_png(path):
    # box-downsample the supersampled canvas, then encode
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for k in range(3):
                raw.append((px[i0 + k] + px[i0 + 3 + k] +
                            px[i1 + k] + px[i1 + 3 + k] + 2) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    props()
    robot_and_loaf()
    loaf()
    celebration()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    assert size <= 1024 * 1024, f"entry.png is {size} bytes, over 1 MiB"


if __name__ == "__main__":
    main()
