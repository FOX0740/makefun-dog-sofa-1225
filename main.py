#!/usr/bin/env python3
"""Golden retriever sitting proudly in exploded sofa fluff, acting innocent.

Pure-stdlib raster drawing: row-span shapes with soft horizontal edges,
thick strokes stamped as circles, PNG encoded with zlib/struct.
Writes /output/entry.png (falls back to entry.png beside this script).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def _blend_px(x, y, c, a):
    if a <= 0 or not (0 <= x < W and 0 <= y < H):
        return
    i = (y * W + x) * 3
    if a >= 1:
        buf[i], buf[i + 1], buf[i + 2] = c
    else:
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def _span(y, x0, x1, c, alpha=1.0):
    """Fill row y from float x0 to x1 with anti-aliased ends."""
    if not (0 <= y < H) or x1 < 0 or x0 > W - 1:
        return
    ix0, ix1 = int(math.floor(x0)), int(math.floor(x1))
    if alpha >= 1:
        a, b = max(ix0 + 1, 0), min(ix1 - 1, W - 1)
        if b >= a:
            i = (y * W + a) * 3
            buf[i:i + (b - a + 1) * 3] = bytes(c) * (b - a + 1)
        _blend_px(ix0, y, c, 1 - (x0 - ix0))
        _blend_px(ix1, y, c, x1 - ix1)
    else:
        for x in range(max(ix0, 0), min(ix1, W - 1) + 1):
            edge = min(1.0, x - x0 + 0.5, x1 - x + 0.5)
            _blend_px(x, y, c, alpha * max(0.0, edge))


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H - 1, int(cy + ry)) + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def rect(x, y, w, h, c, alpha=1.0):
    for yy in range(max(0, int(y)), min(H, int(y + h))):
        _span(yy, x, x + w - 1, c, alpha)


def rrect(x, y, w, h, r, c, alpha=1.0):
    for yy in range(max(0, int(y)), min(H, int(y + h))):
        cy = yy + 0.5
        if cy < y + r:
            dy = (y + r - cy) / r
            inset = r - r * math.sqrt(max(0.0, 1 - dy * dy))
        elif cy > y + h - r:
            dy = (cy - (y + h - r)) / r
            inset = r - r * math.sqrt(max(0.0, 1 - dy * dy))
        else:
            inset = 0
        _span(yy, x + inset, x + w - 1 - inset, c, alpha)


def poly(points, c, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        cy = y + 0.5
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], c, alpha)


def line(x1, y1, x2, y2, width, c, alpha=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, c, alpha)


def curve(points, width, c, alpha=1.0):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, c, alpha)


def ring(cx, cy, rx, ry, width, c, a0=0.0, a1=2 * math.pi, alpha=1.0):
    steps = max(24, int((a1 - a0) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c, alpha)
        prev = p


def gradient(top, bottom, y0=0, y1=H):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        i = y * W * 3
        buf[i:i + W * 3] = bytes(c) * W


def fluff(cx, cy, s, seed=0):
    """A puff of sofa stuffing: grey under-puffs, white tops."""
    blobs = [(0, 0, 1.0), (-0.75, 0.18, 0.72), (0.78, 0.15, 0.75),
             (-0.38, -0.42, 0.68), (0.42, -0.4, 0.7), (0.05, 0.38, 0.8)]
    for k, (dx, dy, r) in enumerate(blobs):
        wob = math.sin(seed * 7.3 + k * 2.1) * 0.08
        circle(cx + (dx + wob) * s, cy + dy * s + s * 0.14, r * s, (214, 220, 228))
    for k, (dx, dy, r) in enumerate(blobs):
        wob = math.sin(seed * 7.3 + k * 2.1) * 0.08
        circle(cx + (dx + wob) * s, cy + dy * s, r * s, (252, 253, 255))
    circle(cx - s * 0.25, cy - s * 0.35, s * 0.34, (255, 255, 255))


# ---------------------------------------------------------------- palette
WALL_T, WALL_B = (250, 238, 214), (244, 214, 175)
FLOOR_T, FLOOR_B = (196, 138, 92), (158, 102, 62)
TEAL, TEAL_D, TEAL_L = (38, 128, 132), (26, 96, 104), (66, 156, 158)
GOLD, GOLD_D, GOLD_L = (232, 168, 74), (196, 126, 46), (250, 205, 130)
CREAM = (255, 240, 210)
INK = (52, 36, 28)


def scene():
    gradient(WALL_T, WALL_B, 0, 760)
    gradient(FLOOR_T, FLOOR_B, 760, H)
    for x in range(-200, 1200, 170):  # floor boards
        line(x, 1024, x + 90, 762, 5, (140, 90, 54), 0.55)
    rect(0, 748, W, 14, (226, 196, 158))

    # crooked picture frame, knocked askew by the "accident"
    poly([(96, 96), (300, 70), (322, 252), (118, 278)], (150, 96, 58))
    poly([(118, 116), (284, 94), (302, 236), (136, 258)], (196, 228, 232))
    circle(238, 150, 30, (250, 205, 90))
    poly([(136, 258), (200, 180), (252, 258)], (110, 178, 120))
    poly([(200, 258), (262, 196), (302, 236), (302, 258)], (84, 150, 102))

    # rug
    ellipse(512, 918, 470, 96, (178, 74, 72))
    ellipse(512, 918, 420, 80, (205, 102, 92))
    ellipse(512, 918, 350, 62, (226, 140, 116))

    # ---------------- sofa (the victim) ----------------
    ellipse(512, 856, 440, 52, (90, 52, 34), 0.35)          # shadow
    rrect(96, 356, 832, 330, 70, TEAL_D)                     # back
    rrect(120, 378, 784, 300, 60, TEAL)
    rrect(150, 404, 330, 220, 46, TEAL_L)                    # back cushions
    rrect(544, 404, 330, 220, 46, TEAL_L)
    # left cushion intact, right cushion exploded open
    rrect(150, 606, 330, 118, 40, (52, 142, 146))
    line(170, 640, 460, 640, 6, TEAL_D, 0.6)
    poly([(544, 612), (874, 612), (874, 724), (544, 724)], (52, 142, 146))
    poly([(580, 724), (640, 640), (700, 700), (756, 632), (820, 706),
          (874, 660), (874, 724)], TEAL_D)                   # torn zigzag mouth
    for fx, fy, fs, sd in [(640, 640, 62, 1), (740, 618, 74, 2),
                           (828, 652, 58, 3), (700, 688, 52, 4)]:
        fluff(fx, fy, fs, sd)                                # stuffing bursting out
    rrect(72, 520, 128, 300, 56, TEAL)                       # arms
    rrect(824, 520, 128, 300, 56, TEAL)
    rrect(72, 520, 128, 70, 34, TEAL_L)
    rrect(824, 520, 128, 70, 34, TEAL_L)
    rect(120, 812, 34, 58, (110, 70, 42))
    rect(870, 812, 34, 58, (110, 70, 42))
    # a chewed corner on the right arm, fluff leaking
    fluff(892, 566, 34, 5)
    fluff(150, 560, 26, 6)

    # flying / settled fluff everywhere
    for fx, fy, fs, sd in [(210, 330, 30, 7), (820, 300, 36, 8),
                           (700, 210, 26, 9), (330, 210, 22, 10),
                           (920, 440, 30, 11), (96, 430, 26, 12),
                           (180, 852, 52, 13), (330, 906, 62, 14),
                           (700, 916, 66, 15), (862, 856, 54, 16),
                           (512, 952, 58, 17), (120, 950, 44, 18),
                           (920, 950, 46, 19), (610, 852, 40, 20)]:
        fluff(fx, fy, fs, sd)

    # ---------------- the innocent dog ----------------
    ellipse(512, 880, 210, 40, (90, 52, 34), 0.35)
    # tail thumping behind, tip full of fluff
    curve([(640, 800), (730, 790), (792, 736)], 56, GOLD)
    curve([(640, 800), (730, 790), (792, 736)], 34, GOLD_L)
    fluff(800, 726, 30, 21)
    # haunches + body, sitting up very straight and proper
    ellipse(396, 796, 104, 92, GOLD)
    ellipse(628, 796, 104, 92, GOLD)
    ellipse(512, 700, 168, 196, GOLD)
    ellipse(512, 736, 112, 150, CREAM)                       # chest
    for sx in (462, 512, 562):                               # scalloped chest fluff
        ring(sx, 618, 30, 24, 13, GOLD_L, 0.05 * math.pi, 0.95 * math.pi)
        ring(sx, 668, 26, 20, 11, GOLD_L, 0.05 * math.pi, 0.95 * math.pi)
    # front legs straight down, paws neatly together (suspiciously neat)
    rrect(446, 726, 52, 150, 24, GOLD)
    rrect(526, 726, 52, 150, 24, GOLD)
    ellipse(466, 886, 52, 30, GOLD_L)
    ellipse(558, 886, 52, 30, GOLD_L)
    line(466, 868, 466, 894, 6, GOLD_D)
    line(558, 868, 558, 894, 6, GOLD_D)
    fluff(430, 884, 24, 22)                                  # fluff stuck to paw
    # ears: long, floppy, darker
    ellipse(392, 452, 62, 128, GOLD_D)
    ellipse(632, 452, 62, 128, GOLD_D)
    ellipse(398, 470, 38, 96, (214, 150, 70))
    ellipse(626, 470, 38, 96, (214, 150, 70))
    fluff(648, 540, 26, 23)                                  # fluff in ear
    # head
    ellipse(512, 438, 148, 138, GOLD)
    ellipse(512, 392, 118, 92, (240, 184, 96))
    fluff(512, 302, 34, 24)                                  # fluff hat on head
    # muzzle
    ellipse(512, 512, 86, 64, CREAM)
    ellipse(512, 482, 40, 28, INK)                           # nose
    ellipse(498, 472, 14, 9, (140, 116, 104))
    line(512, 508, 512, 532, 7, INK)
    ring(512, 520, 52, 30, 8, INK, 0.15 * math.pi, 0.85 * math.pi)  # tiny prim mouth
    fluff(588, 528, 20, 25)                                  # fluff at mouth corner
    # innocent eyes: huge, glancing sideways away from the damage
    for ex in (452, 572):
        ellipse(ex, 428, 34, 40, (255, 255, 255))
        circle(ex - 13, 420, 19, INK)                        # pupils look left, away
        circle(ex - 19, 412, 7, (255, 255, 255))
        circle(ex - 6, 432, 4, (255, 255, 255))
    # raised worried brows
    curve([(420, 372), (452, 356), (486, 368)], 11, GOLD_D)
    curve([(538, 368), (572, 356), (604, 372)], 11, GOLD_D)
    # blush of pure innocence
    ellipse(404, 500, 34, 20, (248, 160, 140), 0.55)
    ellipse(620, 500, 34, 20, (248, 160, 140), 0.55)
    # the murder weapon: a ripped cushion dragged onto the rug, guts out
    poly([(96, 836), (300, 796), (348, 884), (150, 934), (84, 896)], TEAL_D)
    poly([(112, 842), (292, 806), (330, 876), (158, 918), (102, 890)], TEAL)
    poly([(170, 852), (216, 824), (238, 858), (282, 830), (300, 872),
          (240, 892), (196, 884)], (24, 74, 82))              # jagged tear
    fluff(232, 848, 44, 31)
    fluff(176, 884, 32, 32)
    poly([(300, 806), (372, 838), (330, 884)], TEAL_L)       # torn fabric flap
    for bx, by in [(128, 862), (150, 850), (172, 842)]:     # bite marks
        ring(bx, by, 13, 13, 6, TEAL_D, 0.1 * math.pi, 0.9 * math.pi)
    # stray single tufts drifting in the air
    for tx, ty, tr in [(262, 470, 13), (770, 430, 15), (660, 150, 12),
                       (388, 150, 11), (884, 640, 13), (140, 660, 12)]:
        fluff(tx, ty, tr, tx)
    # tilted halo, because he is an angel, obviously
    ring(512, 238, 92, 26, 15, (250, 200, 60))
    ring(512, 238, 92, 26, 6, (255, 228, 130))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    scene()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        write_png(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "entry.png"))


if __name__ == "__main__":
    main()
