# -*- coding: utf-8 -*-
"""In-card phone screens, phone-scale layout with proper alignment."""
import math, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

CW, CH = 346, 532
PAD = 20
WHITE = (255, 255, 255)
INK = (26, 32, 44)
GREY = (138, 146, 160)
LINE = (233, 235, 240)
GOLDBG = (255, 246, 226)
GOLDTX = (172, 122, 26)

def status_bar(dr):
    # RTL android: clock on the right, indicators on the left
    dr.text((CW - PAD, 11), "9:41", font=R.F(R.F_LAT_B, 15), fill=(26, 30, 38), anchor="ra")
    # signal: 4 bars, rounded caps, ascending
    x0 = PAD
    for i, bh in enumerate((4, 6.5, 9, 11.5)):
        bx = x0 + i * 5.0
        dr.rounded_rectangle([bx, 23 - bh, bx + 3, 23], radius=1, fill=(26, 30, 38))
    # wifi: three arcs + dot
    wx, wy = PAD + 31, 23
    for rr in (3.5, 6.8, 10.2):
        dr.arc([wx - rr, wy - rr, wx + rr, wy + rr], 208, 332, fill=(26, 30, 38), width=2)
    dr.ellipse([wx - 1.4, wy - 3.4, wx + 1.4, wy - 0.6], fill=(26, 30, 38))
    # battery: rounded body, 70% fill, nub
    bx = PAD + 44
    dr.rounded_rectangle([bx, 13, bx + 23, 23], radius=3, outline=(26, 30, 38), width=2)
    dr.rounded_rectangle([bx + 3, 15, bx + 15, 21], radius=1, fill=(26, 30, 38))
    dr.rounded_rectangle([bx + 24, 16, bx + 26, 20], radius=1, fill=(26, 30, 38))

def rpoly(cx, cy, L, Wd, ang):
    """corners of a rectangle rotated by ang, centred on (cx, cy)"""
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = sx * L / 2.0, sy * Wd / 2.0
        out.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    return out

def chevron(dr, x, y, size=7, colour=(150, 158, 172), width=2, left=True):
    if left:
        dr.line([x + size, y - size, x, y], fill=colour, width=width)
        dr.line([x, y, x + size, y + size], fill=colour, width=width)
    else:
        dr.line([x - size, y - size, x, y], fill=colour, width=width)
        dr.line([x, y, x - size, y + size], fill=colour, width=width)

def check(dr, x, y, colour=(34, 140, 84), size=5, width=2):
    dr.line([x - size, y, x - 1, y + size], fill=colour, width=width)
    dr.line([x - 1, y + size, x + size + 1, y - size], fill=colour, width=width)

def header(dr, title):
    R.text(dr, (CW - PAD - 32, 44), title, R.F(R.F_SANS_B, 24), INK)
    chevron(dr, CW - PAD - 1, 56, size=8, colour=(120, 128, 142), width=2, left=False)
    dr.line([PAD, 88, CW - PAD, 88], fill=(238, 240, 245), width=1)
    return 88

def sep(dr, y):
    dr.line([PAD, y, CW - PAD, y], fill=LINE, width=1)

def row(dr, y, name, value=None, icon=None, hi=False, h=76, name_size=20, val_size=16):
    if hi:
        dr.rectangle([0, y, CW, y + h], fill=GOLDBG)
    xname = CW - PAD
    if icon:
        bx = CW - PAD - 46
        R.rrect(dr, [bx, y + (h - 46) // 2, bx + 46, y + (h - 46) // 2 + 46], 14, fill=(238, 241, 246))
        dr.text((bx + 23, y + h // 2), icon, font=R.F(R.F_LAT_B, 15), fill=(104, 114, 132), anchor="mm")
        xname = bx - 14
    R.text(dr, (xname, y + h // 2), name, R.F(R.F_SANS_B, name_size), INK, anchor="rm")
    if value:
        R.text(dr, (PAD, y + h // 2), value, R.F(R.F_SANS_R, val_size), GREY, anchor="lm")
    sep(dr, y + h)

def shell(title):
    im = Image.new("RGB", (R.CWP, R.CHP), WHITE)
    dr = R.ScaleDraw(ImageDraw.Draw(im), R.SS)
    status_bar(dr)
    y = header(dr, title)
    return im, dr, y

def appinfo(total="12.0", cache="413"):
    im, dr, y = shell("معلومات التطبيق")
    icx, icy, icr = CW / 2.0, y + 32, 29
    dr.ellipse([icx - icr + 1, icy - icr + 2, icx + icr + 1, icy + icr + 2], fill=(226, 232, 240))
    dr.ellipse([icx - icr, icy - icr, icx + icr, icy + icr], fill=(37, 161, 90))
    # white chat bubble with a tail: reads as a messaging app at 58 px
    dr.rounded_rectangle([icx - 15, icy - 13, icx + 15, icy + 9], radius=8, fill=(255, 255, 255))
    dr.polygon([(icx - 9, icy + 7), (icx - 2, icy + 7), (icx - 10, icy + 15)], fill=(255, 255, 255))
    y += 66
    R.text(dr, (CW / 2, y), "واتساب", R.F(R.F_SANS_B, 23), INK, anchor="ma")
    y += 32
    # version line: label and number drawn separately so the gap is exact
    vf = R.F(R.F_SANS_R, 14)
    lbl, ver = "الإصدار", "2.24.12"
    lw = dr.textlength(lbl, font=vf, direction="rtl")
    vw = dr.textlength(ver, font=vf)
    vgap = 9
    tot = lw + vgap + vw
    xr = CW / 2.0 + tot / 2.0
    ymid = y + 9
    R.text(dr, (xr, ymid), lbl, vf, GREY, anchor="rm")
    dr.text((xr - lw - vgap - vw, ymid), ver, font=vf, fill=GREY, anchor="lm")
    y += 32
    labels = ["إيقاف إجباري", "إلغاء التثبيت", "تقييد البطارية"]
    gap = 7
    fs = 14
    while True:
        pf = R.F(R.F_SANS_B, fs)
        ws = [dr.textlength(l, font=pf, direction="rtl") for l in labels]
        if sum(ws) + 3 * 18 + 2 * gap <= CW - 2 * PAD - 8 or fs <= 10:
            break
        fs -= 1
    x = CW - PAD
    for i, (lb, w) in enumerate(zip(labels, ws)):
        bw = w + 18
        x0 = x - bw
        fill = GOLDBG if i == 2 else (248, 249, 251)
        R.rrect(dr, [x0, y, x + 0, y + 46], 10, fill=fill, outline=LINE, width=1)
        R.text(dr, ((x0 + x) / 2.0, y + 23), lb, pf,
               GOLDTX if i == 2 else (54, 60, 76), anchor="mm")
        x = x0 - gap
    y += 58
    sep(dr, y)
    y += 1
    row(dr, y, "البيانات", total + " جيجا", h=72)
    row(dr, y + 72, "الكاش", cache + " ميجا", h=72)
    row(dr, y + 144, "الإشعارات", "مسموحة", h=72)
    return im

def settings(hi=3):
    im, dr, y = shell("الإعدادات")
    for i, nm in enumerate(["الحساب", "الخصوصية", "الأمان", "التخزين والبيانات",
                            "الإشعارات"]):
        row(dr, y, nm, hi=(hi == i))
        chevron(dr, PAD + 4, y + 38, left=True)
        y += 76
    return im

def storage(total="12.0", hi=None, lift=None, toast=0.0, sorted_on=False):
    im, dr, y = shell("إدارة مساحة التخزين")
    R.text(dr, (CW - PAD, y), "مساحة واتساب", R.F(R.F_SANS_R, 15), GREY)
    y += 24
    R.text(dr, (CW - PAD, y), total + " جيجا", R.F(R.F_SANS_B, 32), INK)
    y += 48
    # sort control row
    R.text(dr, (CW - PAD, y + 19), "رتب على", R.F(R.F_SANS_R, 16), GREY, anchor="rm")
    R.rrect(dr, [PAD, y, PAD + 116, y + 38], 19, fill=GOLDBG)
    R.text(dr, (PAD + 58, y + 19), "الأكبر", R.F(R.F_SANS_B, 16), GOLDTX, anchor="mm")
    y += 50
    sep(dr, y)
    y += 1
    chats = [("عيلة الشغل", "3.4 جيجا"), ("أصحاب الجامعة", "2.8 جيجا"), ("بالي", "1.9 جيجا"),
             ("عيلة", "1.4 جيجا")]
    for i, (nm, sz) in enumerate(chats):
        if lift and i == lift[0]:
            a = lift[2]
            if a > 0.03:
                strip = Image.new("RGB", (R.CWP, int(round(76 * R.SS))), WHITE)
                row(R.ScaleDraw(ImageDraw.Draw(strip), R.SS), 0, nm, sz, hi=False, h=76)
                mk = Image.new("L", (R.CWP, int(round(76 * R.SS))), int(255 * a))
                im.paste(strip, (int(-40 * (1 - a)), int(y)), mk)
            y += 76
            continue
        off = -76 * lift[1] if (lift and i > lift[0]) else 0.0
        row(dr, y + off, nm, sz, hi=(hi == i))
        y += 76
    if toast > 0.02:
        bw, bh = 210, 46
        bx = (CW - bw) / 2
        by = CH - 88
        R.rrect(dr, [bx, by, bx + bw, by + bh], 23, fill=(40, 46, 60))
        R.text(dr, (CW / 2, by + 23), "تم حذف الملف", R.F(R.F_SANS_B, 16), WHITE, anchor="mm")
    return im

def chatfiles(total="12.0", hi=None, mode="normal"):
    im, dr, y = shell("ملفات الشات ده")
    R.text(dr, (CW - PAD, y), total + " جيجا في الشات ده", R.F(R.F_SANS_R, 15), GREY)
    y += 26
    tabs = ["الكل", "صور", "فيديو", "صوت"]
    tw = (CW - 2 * PAD) // 4
    for i, tb in enumerate(tabs):
        x = CW - PAD - (i + 1) * tw
        on = (i == 0)
        R.rrect(dr, [x + 4, y, x + tw - 4, y + 34], 17, fill=GOLDBG if on else (243, 245, 249))
        R.text(dr, (x + tw / 2, y + 17), tb, R.F(R.F_SANS_B, 15),
               GOLDTX if on else (106, 114, 130), anchor="mm")
    y += 44
    sep(dr, y)
    y += 1
    files = [("فيديو 1:32", "412 ميجا", "▶"), ("صور 24", "268 ميجا", "▣"),
             ("صوت 0:47", "96 ميجا", "♪"), ("مستند وورد", "12 ميجا", "▤")]
    shown = 3 if mode == "warn" else len(files)
    # rows share the height that is actually left, so the list reaches the bottom
    h = int((CH - y - 18) / shown)
    for i, (nm, sz, ic) in enumerate(files[:shown]):
        row(dr, y, nm, sz, icon=ic, hi=(hi == i), name_size=18, val_size=15, h=h)
        y += h
    if mode == "warn":
        R.rrect(dr, [PAD, CH - 100, CW - PAD, CH - 28], 14, fill=(255, 240, 236))
        R.text(dr, (CW - PAD - 14, CH - 78), "الحذف نهائي", R.F(R.F_SANS_B, 16), (192, 62, 54))
        R.text(dr, (CW - PAD - 14, CH - 52), "اتأكد من النسخة الاحتياطية الأول",
               R.F(R.F_SANS_R, 13), (154, 98, 92))
    return im

def backup(hi=False):
    im, dr, y = shell("النسخة الاحتياطية")
    R.text(dr, (CW - PAD, y), "آخر نسخة: النهارده 9:41", R.F(R.F_SANS_R, 15), GREY)
    y += 26
    R.rrect(dr, [PAD, y, CW - PAD, y + 70], 16, fill=(240, 250, 242))
    R.text(dr, (CW - PAD - 16, y + 16), "مكتملة", R.F(R.F_SANS_B, 18), (32, 138, 82))
    tw = dr.textlength("مكتملة", font=R.F(R.F_SANS_B, 18), direction="rtl")
    check(dr, CW - PAD - 16 - tw - 14, y + 26)
    R.text(dr, (CW - PAD - 16, y + 44), "12.0 جيجا مرفوعة", R.F(R.F_SANS_R, 14), (108, 148, 124))
    y += 86
    R.text(dr, (CW - PAD, y), "الملفات في النسخة", R.F(R.F_SANS_B, 16), (68, 76, 92))
    y += 28
    sep(dr, y)
    y += 1
    for i, nm in enumerate(["فيديو 1:32", "صور 24", "صوت 0:47"]):
        row(dr, y, nm, "موجود", hi=(hi and i == 0), h=70, name_size=18, val_size=15)
        check(dr, PAD + 46, y + 35, size=4, width=2)
        y += 70
    return im

PHOTO_PALS = [
    ((176, 202, 226), (132, 158, 184), (52, 66, 84)),
    ((222, 202, 174), (186, 158, 126), (92, 76, 60)),
    ((198, 216, 200), (152, 180, 152), (64, 84, 68)),
    ((208, 192, 216), (170, 148, 182), (80, 66, 92)),
    ((232, 210, 176), (200, 172, 128), (104, 84, 56)),
]

def photo_thumb(i, s=92):
    sky, mid, gnd = PHOTO_PALS[i % len(PHOTO_PALS)]
    im = Image.new("RGB", (s, s), sky)
    d = ImageDraw.Draw(im)
    for k in range(7):
        t = k / 6.0
        col = tuple(int(sky[j] * (1 - t) + mid[j] * t) for j in range(3))
        d.rectangle([0, int(s * k / 7), s, int(s * (k + 1) / 7)], fill=col)
    d.ellipse([s * 0.62, s * 0.14, s * 0.62 + s * 0.17, s * 0.14 + s * 0.17], fill=(255, 248, 222))
    d.polygon([(0, s), (0, s * 0.72), (s * 0.30, s * 0.52), (s * 0.58, s * 0.74),
               (s * 0.80, s * 0.60), (s, s * 0.78), (s, s)], fill=gnd)
    d.polygon([(0, s), (0, s * 0.86), (s * 0.40, s * 0.74), (s * 0.72, s * 0.90), (s, s * 0.84), (s, s)],
              fill=tuple(int(c * 0.78) for c in gnd))
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, s - 1, s - 1], radius=12, fill=255)
    out = Image.new("RGB", (s, s), (255, 255, 255))
    out.paste(im, (0, 0), m)
    return out

def gallery(mode="normal"):
    im, dr, y = shell("معرض الصور")
    cell = 92
    pad = 8
    n = 0
    for r in range(3):
        for c in range(3):
            x = PAD + c * (cell + pad)
            yy = y + r * (cell + pad)
            if x + cell > CW - PAD + 4:
                continue
            n += 1
            gone = (mode == "deleted" and n == 1)
            if gone:
                R.rrect(dr, [x, yy, x + cell, yy + cell], 12, fill=(236, 239, 244))
            else:
                im.paste(photo_thumb(n - 1, cell), (int(x), int(yy)))
    if mode == "sheet":
        R.rrect(dr, [0, CH - 190, CW, CH], 18, fill=(250, 250, 252))
        R.text(dr, (CW - PAD, CH - 168), "احذف كل النسخ", R.F(R.F_SANS_B, 18), (196, 56, 56))
        R.text(dr, (CW - PAD, CH - 132), "هيتمسح الملف من المعرض", R.F(R.F_SANS_R, 14), GREY)
        R.text(dr, (CW - PAD, CH - 108), "ومن النسخة الاحتياطية", R.F(R.F_SANS_R, 14), GREY)
        R.rrect(dr, [PAD, CH - 72, CW - PAD, CH - 20], 14, fill=(210, 60, 60))
        R.text(dr, (CW / 2, CH - 46), "احذف الكل", R.F(R.F_SANS_B, 17), WHITE, anchor="mm")
    return im


# ================= hook / summary / cta screens =================

def numrow(dr, y, n, name, hi=False, h=76, size=20):
    if hi:
        R.rrect(dr, [PAD - 6, y + 3, CW - PAD + 6, y + h - 3], 12, fill=GOLDBG)
    cx, cy = CW - PAD - 16, y + h / 2.0
    dr.ellipse([cx - 14, cy - 14, cx + 14, cy + 14],
               fill=(255, 196, 96) if hi else (238, 241, 246))
    f = R.F(R.F_SANS_B, 17)
    bb = dr.textbbox((0, 0), str(n), font=f)
    dr.text((cx - (bb[0] + bb[2]) / 2.0, cy - (bb[1] + bb[3]) / 2.0), str(n), font=f,
            fill=(24, 26, 32) if hi else (90, 98, 114))
    R.text(dr, (cx - 34, cy), name, R.F(R.F_SANS_B, size),
           INK if hi else (54, 60, 76), anchor="rm")

def five_steps(hi=None):
    im, dr, y = shell("الخطوات")
    steps = ["الملفات الكبيرة", "التنزيل التلقائي", "جروب جروب",
             "النسخة الاحتياطية", "الكاش"]
    for i, nm in enumerate(steps):
        numrow(dr, y, i + 1, nm, hi=(hi == i))
        y += 76
    return im

def summary(hi=None):
    im, dr, y = shell("الملخص")
    steps = ["احذف الملفات الكبيرة", "وقف التنزيل التلقائي", "نضف جروب جروب",
             "اقفل فيديو النسخة", "امسح الكاش بس"]
    for i, nm in enumerate(steps):
        numrow(dr, y, i + 1, nm, hi=(hi == i))
        check(dr, PAD + 12, y + 38, colour=(34, 140, 84), size=6, width=3)
        y += 76
    return im

def appinfo_warn(total="12.0", cache="413"):
    im = appinfo(total, cache)
    dr = ImageDraw.Draw(im)
    y = 425
    dr.rectangle([PAD - 4, y, CW - PAD + 4, y + 64], fill=(253, 236, 236))
    dr.ellipse([CW - PAD - 30, y + 22, CW - PAD - 10, y + 42], fill=(214, 69, 69))
    R.text(dr, (CW - PAD - 20, y + 32), "!", R.F(R.F_SANS_B, 15), (255, 255, 255), anchor="mm")
    R.text(dr, (CW - PAD - 40, y + 32), "المساحة قربت تخلص", R.F(R.F_SANS_B, 17),
           (176, 42, 42), anchor="rm")
    return im

def cta():
    im, dr, y = shell("")
    cx = CW / 2.0
    dr.rounded_rectangle([cx - 34, 150, cx + 34, 200], radius=14, fill=(238, 241, 246))
    dr.polygon([(cx - 12, 198), (cx - 2, 198), (cx - 14, 212)], fill=(238, 241, 246))
    for dx in (-16, 0, 16):
        dr.ellipse([cx + dx - 3, 172, cx + dx + 3, 178], fill=(150, 158, 172))
    R.text(dr, (cx, 250), "اكتب في الكومنتات", R.F(R.F_KUFI_XB, 27), GOLDTX, anchor="ma")
    R.text(dr, (cx, 306), "موبايلك نوعه إيه؟", R.F(R.F_SANS_B, 23), INK, anchor="ma")
    return im

def build():
    return {
        "appinfo": appinfo(),
        "settings": settings(3),
        "storage": storage("12.0"),
        "storage_hi": storage("12.0", hi=0),
        "chat": chatfiles(),
        "chat_hi": chatfiles(hi=0),
        "chat_warn": chatfiles(hi=0, mode="warn"),
        "backup": backup(False),
        "backup_hi": backup(True),
        "gallery": gallery(),
        "gallery_sheet": gallery("sheet"),
        "autodl": autodl(off_first_video=False),
        "autodl_video_off": autodl(off_first_video=True),
        "autodl_saved": autodl(off_first_video=True, saved=True),
        "group_files": groupfiles(),
        "group_select": groupfiles(selected=(0, 1, 2)),
        "group_deleted": groupfiles(selected=(0, 1, 2), deleted=True, toast=True),
        "media_clear": media_clear(),
        "backup_settings": backup_settings(),
        "android_app_storage": android_app_storage(cache_hi=False),
        "android_app_storage_warn": android_app_storage(cache_hi=True, warn_hi=True),
        "five_steps": five_steps(),
        "five_steps_hi": five_steps(hi=0),
        "summary": summary(),
        "appinfo_warn": appinfo_warn(),
        "cta": cta(),
        "autodl_options": autodl_options(),
        "autodl_types": autodl_types(),
        "autodl_types_off": autodl_types(video_off=True),
        "autodl_ok": autodl_types(video_off=True, ok=True),
        "not_delete": not_delete(),
        "group_sorted": group_sorted(),
    }


def autodl_options(hi=0):
    im, dr, y = shell("التنزيل التلقائي للوسائط")
    y = 96
    names = ["بيانات الهاتف", "Wi-Fi", "التجوال", "الحفظ التلقائي", "جودة الوسائط"]
    # the list fills the whole screen: rows share the height that is actually there
    h = int((CH - y - 18) / len(names))
    for i, nm in enumerate(names):
        if nm == "Wi-Fi":
            if hi == i:
                dr.rectangle([0, y, CW, y + h], fill=GOLDBG)
            dr.text((CW - PAD, y + h / 2), "Wi-Fi", font=R.F(R.F_LAT_B, 19), fill=INK, anchor="rm")
            sep(dr, y + h)
        else:
            row(dr, y, nm, hi=(hi == i), h=h)
        chevron(dr, PAD + 4, y + h / 2, left=True)
        y += h
    return im

def autodl_types(video_off=False, ok=False):
    im, dr, y = shell("بيانات الهاتف")
    y = 96
    for it in AUTODL_TYPES:
        on = not (it == "فيديوهات" and video_off)
        if it == "فيديوهات" and video_off:
            dr.rectangle([0, y, CW, y + 52], fill=GOLDBG)
        R.text(dr, (CW - PAD - 34, y + 26), it, R.F(R.F_SANS_R, 19), INK if on else (128, 136, 150), anchor="rm")
        cbox(dr, CW - PAD - 12, y + 26, on, r=8)
        y += 52
    sep(dr, y + 6)
    bw, bh = 150, 40
    bx, by = (CW - bw) / 2.0, CH - 78
    if ok:
        R.rrect(dr, [bx, by, bx + bw, by + bh], 20, fill=(255, 196, 96))
        R.text(dr, (CW / 2, by + 20), "موافق", R.F(R.F_SANS_B, 17), (24, 26, 32), anchor="mm")
    else:
        R.rrect(dr, [bx, by, bx + bw, by + bh], 20, fill=(240, 243, 248), outline=LINE, width=1)
        R.text(dr, (CW / 2, by + 20), "موافق", R.F(R.F_SANS_B, 17), (104, 112, 128), anchor="mm")
    return im

def not_delete():
    im, dr, y = shell("إيقاف ظهور الوسائط")
    cx, cy = CW / 2.0, 210
    # trash can
    dr.rounded_rectangle([cx - 30, cy - 26, cx + 30, cy + 34], radius=6, outline=(150, 158, 172), width=3)
    dr.line([cx - 40, cy - 34, cx + 40, cy - 34], fill=(150, 158, 172), width=3)
    dr.line([cx - 12, cy - 44, cx + 12, cy - 44], fill=(150, 158, 172), width=3)
    for dx in (-16, 0, 16):
        dr.line([cx + dx, cy - 12, cx + dx, cy + 20], fill=(150, 158, 172), width=3)
    dr.line([cx - 46, cy + 44, cx + 46, cy - 52], fill=(214, 69, 69), width=5)
    R.text(dr, (CW / 2.0, cy + 92), "مش زر حذف", R.F(R.F_KUFI_XB, 30), (214, 69, 69), anchor="ma")
    R.text(dr, (CW / 2.0, cy + 142), "الملفات اللي نزلت بتفضل زي ما هي",
           R.F(R.F_SANS_R, 17), GREY, anchor="ma")
    return im

def group_sorted():
    im, dr, y = shell("جروب العيلة")
    R.text(dr, (CW - PAD, y + 12), "مرتب على الأكبر", R.F(R.F_SANS_R, 15), GREY)
    lbl = "الأكبر"
    f = R.F(R.F_SANS_B, 13)
    w = dr.textlength(lbl, font=f, direction="rtl")
    R.rrect(dr, [PAD, y + 1, PAD + w + 24, y + 27], 13, fill=GOLDBG, outline=(226, 178, 92), width=1)
    R.text(dr, (PAD + (w + 24) / 2.0, y + 14), lbl, f, GOLDTX, anchor="mm")
    y += 40
    files = [("فيديو 1:32", "412 ميجا", "▶"), ("صور 24", "268 ميجا", "▣"),
             ("صوت 0:47", "96 ميجا", "♪"), ("مستند وورد", "12 ميجا", "▤")]
    for nm, sz, ic in files:
        row(dr, y, nm, sz, icon=ic, h=76, name_size=18, val_size=15)
        y += 76
    return im

# ================= new screens for steps 2-5 =================

def cbox(dr, x, y, checked, r=7):
    if checked:
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(37, 161, 90))
        dr.line([x - 3, y, x - 0.5, y + 3], fill=(255, 255, 255), width=2)
        dr.line([x - 0.5, y + 3, x + 3.5, y - 3], fill=(255, 255, 255), width=2)
    else:
        dr.ellipse([x - r, y - r, x + r, y + r], outline=(178, 186, 198), width=2)

def switch(dr, x, y, on, w=42, h=24):
    if on:
        dr.rounded_rectangle([x - w, y - h // 2, x, y + h // 2], radius=12, fill=(37, 161, 90))
        dr.ellipse([x - h + 2, y - h // 2 + 2, x - 2, y + h // 2 - 2], fill=(255, 255, 255))
    else:
        dr.rounded_rectangle([x - w, y - h // 2, x, y + h // 2], radius=12, fill=(216, 221, 229))
        dr.ellipse([x - w + 2, y - h // 2 + 2, x - w + h - 2, y + h // 2 - 2], fill=(255, 255, 255))

AUTODL_TYPES = ["صور", "فيديوهات", "رسائل صوتية", "مستندات"]

def autodl(off_first_video=False, saved=False):
    im, dr, y = shell("التنزيل التلقائي للوسائط")
    y = 88
    groups = [("بيانات الهاتف", off_first_video), ("Wi-Fi", False), ("التجوال", True)]
    for grp, vid_off in groups:
        if grp == "Wi-Fi":
            dr.text((CW - PAD, y + 6), "Wi-Fi", font=R.F(R.F_LAT_B, 14), fill=(104, 112, 128), anchor="ra")
        else:
            R.text(dr, (CW - PAD, y + 6), grp, R.F(R.F_SANS_B, 14), (104, 112, 128))
        y += 24
        for it in AUTODL_TYPES:
            on = not (it == "فيديوهات" and vid_off)
            if it == "فيديوهات" and vid_off:
                dr.rectangle([0, y, CW, y + 24], fill=GOLDBG)
            R.text(dr, (CW - PAD - 24, y + 12), it, R.F(R.F_SANS_R, 14),
                   INK if on else (128, 136, 150), anchor="rm")
            cbox(dr, CW - PAD - 8, y + 12, on, r=6)
            y += 24
    sep(dr, y)
    if saved:
        bw, bh = 150, 38
        bx, by = (CW - bw) / 2.0, CH - 56
        R.rrect(dr, [bx, by, bx + bw, by + bh], 20, fill=(40, 46, 60))
        R.text(dr, (CW / 2, by + 20), "تم الحفظ", R.F(R.F_SANS_B, 15), WHITE, anchor="mm")
    return im

def groupfiles(selected=(), deleted=False, toast=False):
    im, dr, y = shell("جروب العيلة")
    R.text(dr, (CW - PAD, y + 4), "12.0 جيجا في الجروب ده", R.F(R.F_SANS_R, 15), GREY)
    y += 34
    files = [("فيديو 1:32", "412 ميجا", "▶"), ("صور 24", "268 ميجا", "▣"),
             ("صوت 0:47", "96 ميجا", "♪"), ("مستند وورد", "12 ميجا", "▤")]
    for i, (nm, sz, ic) in enumerate(files):
        if deleted and i < len(selected):
            continue
        sel = i in selected
        if sel:
            dr.rectangle([0, y, CW, y + 76], fill=GOLDBG)
        row(dr, y, nm, sz if not sel else None, icon=ic, h=76, name_size=18, val_size=15)
        if sel:
            cbox(dr, PAD + 10, y + 38, True, r=9)
        y += 76
    if selected and not deleted:
        R.rrect(dr, [PAD, CH - 66, CW - PAD, CH - 18], 12, fill=(40, 46, 60))
        bf = R.F(R.F_SANS_B, 16)
        R.text(dr, (CW - PAD - 48, CH - 42), "حذف", bf, WHITE, anchor="rm")
        hw = dr.textlength("حذف", font=bf, direction="rtl")
        dr.text((CW - PAD - 48 - hw - 8, CH - 42), "3", font=R.F(R.F_LAT_B, 16), fill=WHITE, anchor="rm")
        # trash glyph
        tx, ty = CW - PAD - 26, CH - 42
        dr.line([tx - 7, ty - 6, tx + 7, ty - 6], fill=WHITE, width=2)
        dr.line([tx - 3, ty - 9, tx + 3, ty - 9], fill=WHITE, width=2)
        dr.line([tx - 5, ty - 6, tx - 4, ty + 7], fill=WHITE, width=2)
        dr.line([tx + 5, ty - 6, tx + 4, ty + 7], fill=WHITE, width=2)
        dr.line([tx - 4, ty + 7, tx + 4, ty + 7], fill=WHITE, width=2)
    if toast:
        bw, bh = 176, 40
        bx, by = (CW - bw) / 2.0, CH - 64
        R.rrect(dr, [bx, by, bx + bw, by + bh], 20, fill=(40, 46, 60))
        R.text(dr, (CW / 2, by + 20), "تم حذف 3 ملفات", R.F(R.F_SANS_B, 14), WHITE, anchor="mm")
    return im

def media_clear():
    im, dr, y = shell("مسح ملفات الوسائط")
    R.text(dr, (CW - PAD, y + 6), "هيتمسح من الموبايل بس، مش من الجروب",
           R.F(R.F_SANS_R, 14), GREY)
    y += 40
    types = [("فيديوهات", "412 ميجا"), ("صور", "268 ميجا"), ("ملصقات", "34 ميجا"),
             ("مستندات", "12 ميجا"), ("رسائل صوتية", "96 ميجا")]
    for nm, sz in types:
        dr.rectangle([0, y, CW, y + 62], fill=(250, 250, 252))
        R.text(dr, (CW - PAD - 26, y + 22), nm, R.F(R.F_SANS_B, 17), INK, anchor="rm")
        R.text(dr, (CW - PAD - 26, y + 44), sz, R.F(R.F_SANS_R, 13), GREY, anchor="rm")
        cbox(dr, CW - PAD - 8, y + 31, True, r=8)
        sep(dr, y + 62)
        y += 62
    R.rrect(dr, [PAD, CH - 60, CW - PAD, CH - 16], 12, fill=(37, 161, 90))
    R.text(dr, (CW / 2, CH - 38), "مسح", R.F(R.F_SANS_B, 16), WHITE, anchor="mm")
    return im

def backup_settings(video_off=True):
    im, dr, y = shell("نسخ احتياطي للدردشات")
    R.text(dr, (CW - PAD, y + 6), "آخر نسخة: النهارده 9:41", R.F(R.F_SANS_R, 14), GREY)
    y += 30
    R.rrect(dr, [PAD, y, CW - PAD, y + 62], 14, fill=(240, 250, 242))
    R.text(dr, (CW - PAD - 14, y + 14), "مكتملة", R.F(R.F_SANS_B, 16), (32, 138, 82))
    tw = dr.textlength("مكتملة", font=R.F(R.F_SANS_B, 16), direction="rtl")
    check(dr, CW - PAD - 14 - tw - 12, y + 22, size=4)
    R.text(dr, (CW - PAD - 14, y + 38), "12.0 جيجا", R.F(R.F_SANS_R, 13), (108, 148, 124))
    y += 76
    R.text(dr, (CW - PAD, y), "تضمين مقاطع الفيديو", R.F(R.F_SANS_B, 16), INK)
    R.text(dr, (CW - PAD - 54, y + 24), "في النسخة الاحتياطية", R.F(R.F_SANS_R, 13), GREY)
    switch(dr, CW - PAD - 2, y + 34, not video_off)
    R.text(dr, (CW - PAD - 54, y + 52), "مقفول" if video_off else "مفتوح", R.F(R.F_SANS_R, 13),
           (168, 96, 84) if video_off else (32, 138, 82))
    y += 84
    sep(dr, y)
    R.rrect(dr, [PAD, y + 12, CW - PAD, y + 82], 12, fill=(255, 246, 226))
    R.text(dr, (CW - PAD - 14, y + 22), "مثال توضيحي", R.F(R.F_SANS_B, 14), GOLDTX)
    R.text(dr, (CW - PAD - 14, y + 44), "الحجم بيختلف من حساب للتاني",
           R.F(R.F_SANS_R, 12), (150, 122, 66))
    return im

def android_app_storage(cache_hi=True, warn_hi=False):
    im, dr, y = shell("التخزين")
    R.text(dr, (CW - PAD, y + 6), "مساحة التخزين المستخدمة", R.F(R.F_SANS_R, 14), GREY)
    y += 28
    R.text(dr, (CW - PAD, y), "12.0 جيجا", R.F(R.F_SANS_B, 28), INK)
    y += 42
    bw = CW - 2 * PAD
    R.rrect(dr, [PAD, y, PAD + bw, y + 10], 5, fill=(228, 232, 238))
    R.rrect(dr, [PAD, y, PAD + bw * 0.62, y + 10], 5, fill=(37, 161, 90))
    y += 26
    R.text(dr, (CW - PAD, y), "بيانات 7.4 جيجا · ذاكرة مؤقتة 4.6 جيجا",
           R.F(R.F_SANS_R, 13), GREY)
    y += 34
    sep(dr, y)
    for nm, sub, hi, red in (("مسح ذاكرة التخزين المؤقت", "بيانات مؤقتة، مش هتأثر على الشات", cache_hi, False),
                             ("مسح مساحة التخزين", "حذف بيانات التطبيق نهائي", warn_hi, True)):
        if hi:
            dr.rectangle([0, y, CW, y + 70], fill=(255, 240, 236) if red else GOLDBG)
        R.text(dr, (CW - PAD, y + 18), nm, R.F(R.F_SANS_B, 16),
               (192, 62, 54) if red else INK)
        R.text(dr, (CW - PAD, y + 44), sub, R.F(R.F_SANS_R, 12),
               (176, 108, 100) if red else GREY)
        y += 70
        sep(dr, y)
    for nm, sub in (("استخدام البيانات", "2.1 جيجا خلال الشهر"), ("الأذونات", "الكاميرا، الميكروفون، الموقع")):
        R.text(dr, (CW - PAD, y + 18), nm, R.F(R.F_SANS_B, 16), INK)
        R.text(dr, (CW - PAD, y + 44), sub, R.F(R.F_SANS_R, 12), GREY)
        y += 70
        sep(dr, y)
    return im
