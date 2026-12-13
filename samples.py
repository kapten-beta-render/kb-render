# -*- coding: utf-8 -*-
"""Two 13s samples: circle-opt2 (rotation + eased glide) and circle-opt3 (+ entry wave)."""
import math, sys, os, random, subprocess, json
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # fonts, card_shell, screen_appinfo, screen_storage, BG

W, H = 1920, 1080
FPS = 30
DUR = 13.0
NF = int(round(DUR * FPS))

CARD_X, CARD_Y, CW, CH = 800, 100, 346, 532
CX, CY = CARD_X + CW / 2.0, CARD_Y + CH / 2.0     # 973, 366
RING_R = 328.0

WHITE = (255, 255, 255)
GOLD = (245, 185, 66)
GOLD_L = (250, 210, 140)

# ---------------- ring ----------------
rnd = random.Random(20261213)
DOTS = []
for i in range(120):
    a = rnd.uniform(0, 2 * math.pi)
    rr = RING_R + rnd.gauss(0, 17)
    rr = max(RING_R - 42, min(RING_R + 42, rr))
    d = rnd.choice([2.6, 3.2, 3.6, 4.2, 5.0, 6.2])
    al = rnd.uniform(0.22, 0.48)
    DOTS.append((a, rr, d, al))

RING_COL = (168, 182, 205)

def draw_ring(dr, cx, cy, rot, wave=0.0, boost=0.0):
    """wave: radius offset px; boost: fractional brightness add."""
    for a, rr, d, al in DOTS:
        th = a + rot
        rad = rr + wave
        x = cx + rad * math.cos(th)
        y = cy + rad * math.sin(th)
        if x < -20 or x > W + 20 or y < -20 or y > H + 20:
            continue
        k = min(1.0, al * (1.0 + boost * 3.0))
        col = tuple(int(12 + (RING_COL[j] - 12) * k) for j in range(3))
        dr.ellipse([x - d / 2, y - d / 2, x + d / 2, y + d / 2], fill=col)

# ---------------- screens ----------------
def screen_settings(hi=None):
    im, dr = R.card_shell()
    y = 44
    R.text(dr, (CW - 16, y), "الإعدادات", R.F(R.F_SANS_B, 17), (32, 38, 50))
    y += 34
    rows = ["الحساب", "الخصوصية", "الأمان", "التخزين والبيانات", "الإشعارات", "الرسائل"]
    for i, nm in enumerate(rows):
        if hi == i:
            dr.rectangle([0, y - 6, CW, y + 46], fill=(255, 248, 232))
        R.text(dr, (CW - 16, y), nm, R.F(R.F_SANS_B, 14), (30, 36, 48))
        dr.text((CW - 24, y + 2), "‹", font=R.F(R.F_LAT_B, 12), fill=(170, 176, 188))
        dr.line([16, y + 46, CW - 16, y + 46], fill=(238, 240, 244), width=1)
        y += 56
    return im

def screen_chat2(total="12.0", hi=None):
    im, dr = R.card_shell()
    y = 40
    R.text(dr, (CW - 16, y), "ملفات الشات ده", R.F(R.F_SANS_B, 15), (32, 38, 50))
    dr.text((CW - 22, y + 2), "‹", font=R.F(R.F_LAT_B, 13), fill=(170, 176, 188))
    y += 28
    R.text(dr, (CW - 16, y), total + " جيجا في الشات ده", R.F(R.F_SANS_R, 11), (150, 156, 168))
    y += 22
    tabs = ["الكل", "صور", "فيديو", "صوت"]
    tw = 58
    for i, tb in enumerate(tabs):
        x = CW - 16 - (i + 1) * tw
        on = (i == 0)
        R.rrect(dr, [x, y, x + tw - 8, y + 26], 13,
                fill=(255, 244, 220) if on else (243, 245, 249))
        R.text(dr, (x + (tw - 8) / 2, y + 5), tb, R.F(R.F_SANS_B, 11),
               (176, 130, 34) if on else (110, 118, 132), anchor="ma")
    y += 38
    dr.line([16, y, CW - 16, y], fill=(234, 236, 241), width=1)
    y += 4
    files = [("فيديو 1:32", "412 ميجا", "▶"), ("صور 24", "268 ميجا", "▣"),
             ("صوت 0:47", "96 ميجا", "♪"), ("مستند.pdf", "12 ميجا", "▤"),
             ("صور 11", "8 ميجا", "▣"), ("فيديو 0:12", "4 ميجا", "▶")]
    for i, (nm, sz, ic) in enumerate(files):
        if hi == i:
            dr.rectangle([0, y - 2, CW, y + 54], fill=(255, 248, 232))
        R.rrect(dr, [CW - 16 - 34, y + 10, CW - 16, y + 40], 9, fill=(238, 241, 246))
        dr.text((CW - 16 - 29, y + 17), ic, font=R.F(R.F_LAT_B, 11), fill=(90, 100, 120))
        R.text(dr, (CW - 58, y + 12), nm, R.F(R.F_SANS_B, 12), (30, 36, 48))
        R.text(dr, (CW - 58, y + 30), sz, R.F(R.F_SANS_R, 10), (134, 142, 156))
        dr.line([16, y + 54, CW - 16, y + 54], fill=(238, 240, 244), width=1)
        y += 60
    return im

def screen_storage2(total="12.0", hi=None, lift=None, toast=0.0):
    im, dr = R.card_shell()
    y = 40
    R.text(dr, (CW - 16, y), "إدارة مساحة التخزين", R.F(R.F_SANS_B, 15), (32, 38, 50))
    dr.text((CW - 22, y + 2), "‹", font=R.F(R.F_LAT_B, 13), fill=(170, 176, 188))
    y += 30
    R.text(dr, (CW - 16, y), "مساحة واتساب", R.F(R.F_SANS_R, 11), (150, 156, 168))
    y += 20
    R.text(dr, (CW - 16, y), total + " جيجا", R.F(R.F_KUFI_B, 22), (28, 34, 46))
    y += 40
    # sort chip row
    R.text(dr, (CW - 16, y + 6), "رتب على", R.F(R.F_SANS_R, 11), (140, 148, 162))
    R.rrect(dr, [CW - 92, y, CW - 16, y + 28], 14, fill=(255, 244, 220))
    R.text(dr, (CW - 54, y + 5), "الأكبر", R.F(R.F_SANS_B, 11), (176, 130, 34), anchor="ma")
    y += 38
    dr.line([16, y, CW - 16, y], fill=(234, 236, 241), width=1)
    y += 4
    chats = [("عيلة الشغل", "3.4 جيجا", "◉"), ("أصحاب الجامعة", "2.8 جيجا", "◉"),
             ("بالي", "1.9 جيجا", "◉"), ("عيلة", "1.4 جيجا", "◉"),
             ("كورس إنجليزي", "0.9 جيجا", "◉"), ("محمود", "0.7 جيجا", "◉"),
             ("سوق", "0.5 جيجا", "◉"), ("أرشيف 2024", "0.4 جيجا", "◉")]
    for i, (nm, sz, ic) in enumerate(chats):
        off = 0.0
        al = 1.0
        if lift and i == lift[0]:
            off = lift[1]
            al = lift[2]
        if al <= 0.06:
            continue
        yy = y + off
        if hi == i:
            dr.rectangle([0, yy - 2, CW, yy + 50], fill=(255, 248, 232))
        R.rrect(dr, [CW - 16 - 30, yy + 8, CW - 16, yy + 38], 15, fill=(238, 241, 246))
        dr.text((CW - 16 - 25, yy + 15), ic, font=R.F(R.F_LAT_B, 10), fill=(96, 106, 126))
        R.text(dr, (CW - 54, yy + 10), nm, R.F(R.F_SANS_B, 12), (30, 36, 48))
        R.text(dr, (CW - 54, yy + 28), sz, R.F(R.F_SANS_R, 10), (134, 142, 156))
        dr.line([16, yy + 50, CW - 16, yy + 50], fill=(238, 240, 244), width=1)
        y += 56
    if toast > 0.02:
        a = toast
        bw, bh = 150, 34
        bx = (CW - bw) / 2
        by = CH - 70
        R.rrect(dr, [bx, by, bx + bw, by + bh], 17, fill=(38, 44, 58))
        R.text(dr, (CW / 2, by + 9), "تم حذف الملف", R.F(R.F_SANS_B, 12),
               (255, 255, 255), anchor="ma")
    return im

# ---------------- chrome ----------------
def dashed_rrect(dr, box, radius, colour, width=2, dash=7, gap=5):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    # build perimeter points of a rounded rect, then dash them
    pts = []
    Rr = int(round(radius))
    steps = 24
    def arc(cx, cy, a0, a1):
        out = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            out.append((cx + Rr * math.cos(a), cy + Rr * math.sin(a)))
        return out
    pts += [(x, y0) for x in range(x1 - Rr, x0 + Rr - 1, -2)]
    pts += arc(x0 + Rr, y0 + Rr, -math.pi / 2, -math.pi)
    pts += [(x0, y) for y in range(y0 + Rr, y1 - Rr + 1, 2)]
    pts += arc(x0 + Rr, y1 - Rr, math.pi, math.pi / 2)
    pts += [(x, y1) for x in range(x0 + Rr, x1 - Rr + 1, 2)]
    pts += arc(x1 - Rr, y1 - Rr, math.pi / 2, 0)
    pts += [(x1, y) for y in range(y1 - Rr, y0 + Rr - 1, -2)]
    pts += arc(x1 - Rr, y0 + Rr, 0, -math.pi / 2)
    on = True
    acc = 0.0
    prev = pts[0]
    for p in pts[1:]:
        acc += math.hypot(p[0] - prev[0], p[1] - prev[1])
        if on:
            dr.line([prev, p], fill=colour, width=width)
        if acc >= (dash if on else gap):
            on = not on
            acc = 0.0
        prev = p

def bar_path():
    X0, Y0, X1, Y1, Rr = 22, 22, 1897, 1057, 36
    pts = []
    for i in range(0, 91):
        a = -math.pi / 2 + (math.pi / 2) * i / 90
        pts.append((X1 - Rr + Rr * math.cos(a), Y0 + Rr + Rr * math.sin(a)))
    for y in range(Y0 + Rr + 1, Y1 - Rr + 1):
        pts.append((X1, y))
    for i in range(1, 91):
        a = (math.pi / 2) * i / 90
        pts.append((X1 - Rr + Rr * math.cos(a), Y1 - Rr + Rr * math.sin(a)))
    for x in range(X1 - Rr - 1, X0 + Rr - 1, -1):
        pts.append((x, Y1))
    for i in range(1, 91):
        a = math.pi / 2 + (math.pi / 2) * i / 90
        pts.append((X0 + Rr + Rr * math.cos(a), Y1 - Rr + Rr * math.sin(a)))
    for y in range(Y1 - Rr - 1, Y0 + Rr - 1, -1):
        pts.append((X0, y))
    for i in range(1, 91):
        a = math.pi + (math.pi / 2) * i / 90
        pts.append((X0 + Rr + Rr * math.cos(a), Y0 + Rr + Rr * math.sin(a)))
    for x in range(X0 + Rr + 1, X1 - Rr):
        pts.append((x, Y0))
    return pts, (X0, Y0, X1, Y1, Rr)

BAR, BARBOX = bar_path()
BAR_DIST = [0.0]
for i in range(1, len(BAR)):
    BAR_DIST.append(BAR_DIST[-1] + math.hypot(BAR[i][0] - BAR[i - 1][0], BAR[i][1] - BAR[i - 1][1]))

def dist_to_pt(d):
    lo, hi = 0, len(BAR_DIST) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if BAR_DIST[mid] < d:
            lo = mid + 1
        else:
            hi = mid
    return BAR[lo]

BEATS = [
    # (t0, t1, h1, h2, sub, hl)
    (0.0, 3.4, "خطوة 1", "أكبر الملفات", "أول خطوة: نعرف مين واخد المساحة.", "مين واخد المساحة"),
    (3.4, 6.2, "افتح واتساب", "وبعدين الإعدادات", "افتح واتساب، وبعدين الإعدادات،", "الإعدادات"),
    (6.2, 9.0, "تحته", "أي شات وملفاته", "وتحته تقدر تفتح أي شات وتراجع ملفاته.", "أي شات"),
    (9.0, 11.4, "رتب الملفات", "على الأكبر", "رتب الملفات على الأكبر، وابدأ من أول واحد.", "الأكبر"),
]
ENTRIES = [0.8, 3.6, 6.4, 9.2]
STEP_DOTS = [0.0, 3.6, 6.4, 9.2, 11.4]
GLIDE_T0, GLIDE_T1 = 11.4, 12.2

TRACKER = ["التطبيقات في الخلفية", "المساحة المليانة", "التحديثات والكاش",
           "الحرارة والبطارية", "الإعلانات والتطبيقات"]

def chrome_layer(t, alpha, dx, dy):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    a = int(255 * alpha)
    if a <= 2:
        return lay
    # progress frame
    X0, Y0, X1, Y1, Rr = BARBOX
    dr.rounded_rectangle([X0, Y0, X1, Y1], radius=Rr, outline=(30, 34, 44, a), width=2)
    dlen = 33 + 20 * max(0.0, t - 1.9)
    fade = 0.0 if t < 1.9 else min(1.0, (t - 1.9) / 0.6)
    if fade > 0:
        col = tuple(int(30 + (GOLD_L[k] - 30) * fade) for k in range(3)) + (a,)
        n = 1
        while n < len(BAR) and BAR_DIST[n] <= dlen:
            n += 1
        for i in range(1, n):
            dr.line([BAR[i - 1], BAR[i]], fill=col, width=2)
    # step dots
    for i, td in enumerate(STEP_DOTS):
        p = dist_to_pt(33 + 20 * td)
        lit = t >= td
        if lit:
            dr.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=GOLD + (a,))
        else:
            dr.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], outline=(70, 80, 96, a), width=2)
    # header
    R.rrect(dr, [34, 26, 68, 60], 8, fill=(247, 194, 92, a))
    dr.text((42, 32), "B", font=R.F(R.F_LAT_B, 20), fill=(32, 22, 10, a))
    dr.text((78, 34), "KAPTEN BETA", font=R.F(R.F_LAT_B, 18), fill=(255, 255, 255, a))
    # pill
    pill = "أكبر الملفات"
    pw = 74 + len(pill) * 11
    R.rrect(dr, [W - 34 - pw, 24, W - 34, 62], 19, fill=(240, 166, 58, a))
    dr.text((W - 34 - pw + 14, 36), pill, font=R.F(R.F_KUFI_B, 15), fill=(27, 19, 5, a),
            direction="rtl", language="ar")
    R.rrect(dr, [W - 34 - pw + (pw - 58), 33, W - 34 - pw + (pw - 36), 55], 6, fill=(27, 19, 5, a))
    dr.text((W - 34 - pw + (pw - 47), 37), "1", font=R.F(R.F_KUFI_B, 13), fill=(247, 194, 92, a), anchor="ma")
    # headline
    b = None
    for (t0, t1, h1, h2, sub, hl) in BEATS:
        if t0 <= t < t1:
            b = (h1, h2, sub, hl)
    if b is None:
        b = BEATS[-1][1:]
        b = (BEATS[-1][2], BEATS[-1][3], BEATS[-1][4], BEATS[-1][5])
    h1, h2, sub, hl = b
    R.text(dr, (760 + dx, 120 + dy), h1, R.F(R.F_KUFI_XB, 44), WHITE + (a,))
    R.text(dr, (760 + dx, 180 + dy), h2, R.F(R.F_KUFI_XB, 48), GOLD + (a,))
    # tracker
    y = 392 + dy
    for i, s in enumerate(TRACKER):
        on = (i == 0)
        R.text(dr, (742 + dx, y), s, R.F(R.F_SANS_B, 18), (WHITE if on else (139, 151, 171)) + (a,))
        if on:
            dr.ellipse([748 + dx, y + 3, 764 + dx, y + 19], fill=GOLD + (a,))
            dr.text((753 + dx, y + 5), "1", font=R.F(R.F_LAT_B, 9), fill=(30, 20, 0, a))
        else:
            dr.ellipse([748 + dx, y + 3, 764 + dx, y + 19], outline=(74, 85, 104, a), width=2)
            dr.text((753 + dx, y + 5), str(i + 1), font=R.F(R.F_LAT_B, 9), fill=(150, 160, 175, a))
        y += 34
    # subtitle + dashed keyword box
    if sub:
        f = R.F(R.F_SANS_B, 26)
        w = dr.textlength(sub, font=f, direction="rtl")
        x0 = W / 2 - w / 2
        dr.text((W / 2, 650), sub, font=f, fill=WHITE + (a,), anchor="ma",
                direction="rtl", language="ar")
        if hl and hl in sub:
            pre = sub.split(hl)[0]
            pw2 = dr.textlength(pre, font=f, direction="rtl")
            hw = dr.textlength(hl, font=f, direction="rtl")
            bx1 = x0 + w - pw2
            bx0 = bx1 - hw
            bb = dr.textbbox((0, 0), sub, font=f, anchor="ma",
                             direction="rtl", language="ar")
            dashed_rrect(dr, [bx0 - 12, 650 + bb[1] - 8, bx1 + 12, 650 + bb[3] + 8], 9,
                         GOLD + (a,), width=2)
    return lay

def ease_out_cubic(u):
    return 1 - (1 - u) ** 3

def screen_at(t):
    """returns (img_prev, img_next, u, dir) for the card interior"""
    if t < ENTRIES[0]:
        return None
    idx = 0
    for i, te in enumerate(ENTRIES):
        if t >= te:
            idx = i
    te = ENTRIES[idx]
    u = (t - te) / 0.45
    if u >= 1.0:
        u = 1.0
    return idx, min(1.0, u)

def beat4_storage(t):
    # delete animation inside beat 4: row leaves, total 12.0 -> 11.6, then a toast
    u = max(0.0, min(1.0, (t - 9.90) / 0.55))
    total = 12.0 - 0.4 * u
    lift = None
    if u > 0.02:
        lift = (0, -46 * u, 1.0 - u)
    toast = 0.0
    if t > 10.45:
        toast = min(1.0, (t - 10.45) / 0.15)
        if t > 11.10:
            toast = max(0.0, 1.0 - (t - 11.10) / 0.25)
    return screen_storage2(total="%.1f" % total, hi=None, lift=lift, toast=toast)

SCREENS = {}

def build_screens():
    SCREENS["appinfo"] = R.screen_appinfo()
    SCREENS["storage"] = screen_storage2(total="12.0", hi=0)
    SCREENS["chat"] = screen_chat2(hi=0)
    SCREENS["settings"] = screen_settings(hi=3)

ORDER = ["appinfo", "settings", "chat", "storage"]

def card_image(t):
    """returns the 346x532 RGB image of the card interior at time t"""
    if t < ENTRIES[0]:
        return None
    idx, u = screen_at(t)
    cur_name = ORDER[idx]
    if idx == 3:
        cur = beat4_storage(t)
    else:
        cur = SCREENS[cur_name]
    if u >= 1.0 or idx == 0:
        return cur
    prev = SCREENS[ORDER[idx - 1]] if idx - 1 != 3 else SCREENS["storage"]
    e = ease_out_cubic(u)
    canvas = Image.new("RGB", (CW, CH), (250, 250, 252))
    if idx % 2 == 1:      # slide up
        canvas.paste(prev, (0, int(-28 * e)))
        canvas.paste(cur, (0, int(28 * (1 - e))))
    else:                 # slide from left
        canvas.paste(prev, (int(40 * e), 0))
        canvas.paste(cur, (int(-40 * (1 - e)), 0))
    return canvas

MASK = None
def card_mask():
    global MASK
    if MASK is None:
        m = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=26, fill=255)
        MASK = m
    return MASK

def render_frame(t, opt):
    img = R.BG.copy()
    dr = ImageDraw.Draw(img)
    # card position
    g = 0.0
    if t > GLIDE_T0:
        g = ease_out_cubic(min(1.0, (t - GLIDE_T0) / (GLIDE_T1 - GLIDE_T0)))
    cx = CX + (640 - CX) * g
    cy = CY + (360 - CY) * g
    x0 = cx - CW / 2.0
    y0 = cy - CH / 2.0
    # ring
    rot = math.radians(3.0 * t) if opt >= 2 else 0.0
    wave = 0.0
    boost = 0.0
    if opt >= 3:
        for te in ENTRIES:
            dt = t - te
            if 0 <= dt <= 0.30:
                s = math.sin(math.pi * dt / 0.30)
                wave = 26.0 * s
                boost = 0.90 * s
    draw_ring(dr, cx, cy, rot, wave, boost)
    # card
    ci = card_image(t)
    if ci is not None:
        card = ci.copy()
        img.paste(card, (int(x0), int(y0)), card_mask())
        dr = ImageDraw.Draw(img)
        dr.rounded_rectangle([x0, y0, x0 + CW, y0 + CH], radius=26, outline=(38, 44, 58), width=2)
    else:
        # card entrance
        u = ease_out_cubic(max(0.0, min(1.0, t / 0.6)))
        dr.rounded_rectangle([x0, y0, x0 + CW, y0 + CH], radius=26,
                             fill=(int(18 + 235 * u), int(20 + 235 * u), int(26 + 230 * u)))
    # chrome
    alpha = 1.0
    if t > GLIDE_T0:
        alpha = max(0.0, 1.0 - (t - GLIDE_T0) / 0.45)
    img = Image.alpha_composite(img.convert("RGBA"), chrome_layer(t, alpha, 0, 0)).convert("RGB")
    return img

def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    only = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    build_screens()
    outs = []
    procs = []
    targets = []
    if which in ("both", "2"):
        targets.append((2, "circle-opt2.mp4"))
    if which in ("both", "3"):
        targets.append((3, "circle-opt3.mp4"))
    for opt, path in targets:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                              "-preset", "veryfast", path], stdin=subprocess.PIPE)
        procs.append(p)
        outs.append(path)
    n = NF if only == 0 else only
    for i in range(n):
        t = i / FPS
        for (opt, path), p in zip(targets, procs):
            fr = render_frame(t, opt)
            p.stdin.write(fr.tobytes())
    for p in procs:
        p.stdin.close()
        p.wait()
    print(json.dumps({"frames": n, "files": outs}))

if __name__ == "__main__":
    main()
