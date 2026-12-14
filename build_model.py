# -*- coding: utf-8 -*-
"""Kapten Beta step-1 model: audio-driven timeline, animated card, dotted ring.

Usage: python3 build_model.py <align.json> <wav_dir> <out.mp4> [ring_option]
ring_option: 0 = static ring (original), 2 = 3 deg/s + eased glide, 3 = 2 + entry pulse
"""
import sys, os, json, math, wave, subprocess, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
import samples as S
import screens_model as SM
import random

W, H = 1920, 1080
FPS = 60
K = 1.5                    # the 720p design scaled to 1080p
CW, CH = int(round(346 * K)), int(round(532 * K))
CARD_X, CARD_Y = int(round(800 * K)), int(round(100 * K))
CX, CY = CARD_X + CW / 2.0, CARD_Y + CH / 2.0
GAP = 0.22   # inter-line gap: room for a natural breath (0.18 was too tight)
GLOW_K = 0.32
BEZ = 11
OUT_R = int(round(44 * K))

# chapter name shown in the top-right pill, one per block of the video
SECTION_NAMES = {
    "S1": "المشكلة",
    "S3": "أكبر الملفات",
    "S4": "التنزيل التلقائي",
    "S5": "الجروبات",
    "S6": "النسخة الاحتياطية",
    "S7": "الكاش",
    "S8": "الخلاصة",
}

HEADS = {
    "S3L1": ("خطوة 1", "أكبر الملفات"),
    "S3L2": ("افتح واتساب", "وبعدين الإعدادات"),
    "S3L3": ("التخزين", "والبيانات"),
    "S3L4": ("إدارة", "مساحة التخزين"),
    "S3L5": ("الرقم اللي فوق", "هو مساحة واتساب"),
    "S3L6": ("تحته", "أي شات وملفاته"),
    "S3L7": ("رتب الملفات", "على الأكبر"),
    "S3L8": ("ابدأ من", "أول واحد"),
    "S3L9": ("من أي شات", "دوس على اسمه"),
    "S3L10": ("من إدارة التخزين", "تشوف ملفات الشات ده"),
    "S3L11": ("قبل ما تمسح", "خد بالك"),
    "S3L12": ("الحذف هنا", "نهائي"),
    "S3L13": ("اتأكد من", "النسخة الاحتياطية"),
    "S3L14": ("وإن الملف", "جواها"),
    "S3L15": ("ممكن تفضل نسخة", "في معرض الصور"),
    "S3L16": ("امسحها", "من المعرض كمان"),
    "S3L17": ("أكتر من نسخة", "امسح كلهم"),
    "S1L01": ("بص على الرقم", "ده مساحة واتساب"),
    "S1L02": ("قبل ما تمسح", "صورك أو تجيب موبايل"),
    "S1L03": ("بص على واتساب", "الأول"),
    "S1L04": ("ولو المساحة", "قربت تخلص"),
    "S1L05": ("5 خطوات", "من غير أي برنامج"),
    "S1L06": ("يلا نبدأ", ""),
    "S4L01": ("خطوة 2", "وقف التنزيل التلقائي"),
    "S4L02": ("التخزين والبيانات", "التنزيل التلقائي"),
    "S4L03": ("3 اختيارات", "حسب الشبكة"),
    "S4L04": ("كل واحد فيهم", "نفس الأنواع"),
    "S4L05": ("شيل علامة", "الفيديوهات"),
    "S4L06": ("وسيب الباقي", "زي ما تحب"),
    "S4L07": ("وبعدين", "دوس موافق"),
    "S4L08": ("ده بيمنع", "الفيديو التلقائي"),
    "S4L09": ("لكن لو دوسّت", "بنفسك هينزل"),
    "S4L10": ("وخلي بالك", "من حاجة"),
    "S4L11": ("إيقاف الظهور", "مش زر حذف"),
    "S4L12": ("الملفات اللي نزلت", "بتفضل زي ما هي"),
    "S4L13": ("الإعداد ده", "للي جاي بس"),
    "S5L01": ("خطوة 3", "نضف جروب جروب"),
    "S5L02": ("إدارة مساحة التخزين", "وافتح الجروب"),
    "S5L03": ("شوف الملفات", "اللي جواه"),
    "S5L04": ("حدد اللي", "مش محتاجه"),
    "S5L05": ("ودوس حذف", ""),
    "S5L06": ("الحذف هنا", "من عندك بس"),
    "S5L07": ("والباقي في الجروب", "لسه شايفينها"),
    "S5L08": ("الجروب كبير؟", "رتب على الأكبر"),
    "S5L09": ("راجع الكبار", "الأول"),
    "S5L10": ("تمسح شات كامل", "مرة واحدة"),
    "S5L11": ("خيار مسح الوسائط", "بتحدد الأنواع"),
    "S6L01": ("خطوة 4", "النسخة الاحتياطية"),
    "S6L02": ("دي مش بتفضي", "مساحة الموبايل"),
    "S6L03": ("بتقلل حجم", "النسخة الجاية"),
    "S6L04": ("لأن الفيديوهات", "هي اللي بتتشال"),
    "S6L05": ("الإعدادات", "وبعدين الدردشات"),
    "S6L06": ("نسخ احتياطي", "للدردشات"),
    "S6L07": ("اقفل تضمين", "مقاطع الفيديو"),
    "S6L08": ("كده الفيديوهات", "مش هتدخل"),
    "S6L09": ("مش بيمسح", "من الشات"),
    "S6L10": ("الشاشة بتختلف", "حسب النسخة"),
    "S6L11": ("الأرقام على الشاشة", "مثال توضيحي"),
    "S6L12": ("الحجم بيختلف", "من حساب للتاني"),
    "S7L01": ("خطوة 5", "الكاش على أندرويد"),
    "S7L02": ("الإعدادات والتطبيقات", "وواتساب والتخزين"),
    "S7L03": ("مسح ذاكرة التخزين", "المؤقت بس"),
    "S7L04": ("ومتدوسش على", "مسح مساحة التخزين"),
    "S7L05": ("ده بيمسح البيانات", "نهائي"),
    "S7L06": ("الكاش", "بيانات مؤقتة"),
    "S8L01": ("نلخص الخمسة", ""),
    "S8L02": ("1", "احذف الملفات الكبيرة"),
    "S8L03": ("2", "وقف التنزيل التلقائي"),
    "S8L04": ("3", "نضف جروب جروب"),
    "S8L05": ("4", "اقفل فيديو النسخة"),
    "S8L06": ("5", "امسح الكاش بس"),
    "S8L07": ("3 منهم", "بيفضوا مساحة"),
    "S8L08": ("التنزيل التلقائي", "على اللي عدلته"),
    "S8L09": ("النسخة بتصغر", "لو الفيديوهات جواها"),
    "S8L10": ("ومش وعد", "برقم معين"),
    "S8L11": ("لو الفيديو ساعدك", "اكتب نوع موبايلك"),
}
HLS = {
    "S3L1": "مين واخد المساحة", "S3L2": "الإعدادات", "S3L3": "التخزين والبيانات",
    "S3L4": "إدارة مساحة التخزين", "S3L5": "الرقم اللي فوق", "S3L6": "أي شات",
    "S3L7": "الأكبر", "S3L8": "أول واحد", "S3L9": "دوس على اسمه",
    "S3L10": "ملفات الشات ده", "S3L11": "خد بالك", "S3L12": "نهائي",
    "S3L13": "النسخة الاحتياطية", "S3L14": "جواها", "S3L15": "معرض الصور",
    "S3L16": "من المعرض كمان", "S3L17": "احذف كل النسخ",
}

KEYWORDS = {  # caption in keyword mode: the big headline carries the sentence
    "S1L01": "واتساب واخد كام",
    "S1L02": "الحل مش موبايل",
    "S1L03": "قبل أي حاجة",
    "S1L04": "المساحة خلصت",
    "S1L05": "من غير تطبيقات",
    "S1L06": "يلا بينا",
    "S3L1": "مين واخد المساحة",
    "S3L2": "",
    "S3L3": "",
    "S3L4": "",
    "S3L5": "كام جيجا واخد",
    "S3L6": "كل شات لوحده",
    "S3L7": "الأكبر الأول",
    "S3L8": "",
    "S3L9": "دوس على الاسم",
    "S3L10": "الملفات لوحدها",
    "S3L11": "",
    "S3L12": "مش هيرجع",
    "S3L13": "خد نسخة الأول",
    "S3L14": "افتح وشوف",
    "S3L15": "في المعرض كمان",
    "S3L16": "",
    "S3L17": "النسخ كلها",
    "S4L01": "بينزل لوحده",
    "S4L02": "",
    "S4L03": "على النت إيه",
    "S4L04": "أربع أنواع",
    "S4L05": "الفيديو بس",
    "S4L06": "زي ما يريحك",
    "S4L07": "",
    "S4L08": "قفلناه خلاص",
    "S4L09": "انت اللي تنزّل",
    "S4L10": "",
    "S4L11": "الملف لسه موجود",
    "S4L12": "اللي نزل فضل",
    "S4L13": "للمستقبل بس",
    "S5L02": "من نفس المكان",
    "S5L03": "إيه اللي جوه",
    "S5L04": "اختار وامسح",
    "S5L05": "",
    "S5L06": "الباقي عندهم",
    "S5L07": "عندهم بس",
    "S5L08": "ابدأ بالكبار",
    "S5L09": "الزيادة شيلها",
    "S5L10": "كله مرة واحدة",
    "S5L11": "انت تختار",
    "S6L01": "",
    "S6L02": "المساحة ثابتة",
    "S6L03": "بتصغّر اللي جاي",
    "S6L04": "الفيديو السبب",
    "S6L05": "",
    "S6L06": "",
    "S6L07": "",
    "S6L08": "النسخة تخف",
    "S6L09": "الفيديو مكانه",
    "S6L10": "شكلها يختلف",
    "S6L11": "مش أرقامك",
    "S6L12": "كل حساب غير",
    "S7L01": "",
    "S7L02": "",
    "S7L03": "كلمة مؤقت مهمة",
    "S7L04": "دي خطر",
    "S7L05": "بياناتك تروح",
    "S7L06": "مش خطير",
    "S8L01": "الخلاصة",
    "S8L02": "",
    "S8L03": "",
    "S8L04": "",
    "S8L05": "",
    "S8L06": "",
    "S8L07": "تلاتة بس",
    "S8L08": "انت اللي تحدد",
    "S8L09": "الفيديو بيفرق",
    "S8L10": "مفيش رقم ثابت",
    "S8L11": "قولنا موبايلك إيه",
}

# ---------------- background dot field (measured on the original) ----------------
# Original: density 2.03 dots / 1000 px^2, nearest-neighbour ~13 px, round,
# peak amplitude 5-8 / 255 above the local background, faintly blue-white.
_BG_NP = np.asarray(R.BG).astype(np.float32)
_DLAY = []
_rng = np.random.default_rng(90210)
for _li in range(4):
    _m = np.zeros((H, W), np.float32)
    for _k in range(540):
        _x = int(_rng.integers(0, W)); _y = int(_rng.integers(0, H))
        _a = float(_rng.uniform(0.050, 0.105))
        _rad = float(_rng.uniform(1.00, 2.00))
        _lim = _rad + 0.6
        for _dy in range(-3, 4):
            for _dx in range(-3, 4):
                _d = math.hypot(_dx, _dy)
                if _d > _lim:
                    continue
                _v = _a * (1.0 - (_d / _lim) ** 2)
                _yy = (_y + _dy) % H; _xx = (_x + _dx) % W
                if _v > _m[_yy, _xx]:
                    _m[_yy, _xx] = _v
    _DLAY.append(dict(m=_m,
                      vx=float(_rng.uniform(-3.5, 3.5)), vy=float(_rng.uniform(-2.5, 2.5)),
                      per=float(_rng.uniform(2.2, 5.5)), ph=float(_rng.uniform(0, 6.2832)),
                      k0=float(_rng.uniform(0.80, 1.00)), k1=float(_rng.uniform(0.20, 0.40)),
                      last=None))

def bg_frame(t):
    """Static gradient + the drifting, twinkling dot field."""
    acc = None
    for L in _DLAY:
        ox = int(round(L["vx"] * t)) % W
        oy = int(round(L["vy"] * t)) % H
        if L["last"] is None or L["last"][0] != (ox, oy):
            L["last"] = ((ox, oy), np.roll(np.roll(L["m"], oy, axis=0), ox, axis=1))
        k = L["k0"] + L["k1"] * math.sin(6.2832 * t / L["per"] + L["ph"])
        acc = L["last"][1] * k if acc is None else acc + L["last"][1] * k
    out = _BG_NP + acc[:, :, None] * 255.0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# ---------------- ring (card-sized, follows the card, then wraps the text) ----------------
CARD_R = 337.5          # measured on the original: ring R 215-225, card half-width 173
TEXT_C = (897.0, 507.0)
TEXT_R = 438.0
RING_GAP = 20.7
RING_COL = (186, 194, 216)
RING_GOLD = (243, 186, 96)
_rdot = random.Random(4471)
RDOT_SIZE = []
for _i in range(400):
    _u = _rdot.random()
    RDOT_SIZE.append((1.72 + 3.0 * _u ** 1.6,          # radius 1.72 - 4.72 px
                      0.34 + 0.46 * _rdot.random()))   # opacity 0.34 - 0.80

def draw_ring(dr, cx, cy, rx, ry, rot=0.0, frac=1.0):
    per = math.pi * (3 * (rx + ry) - math.sqrt((3 * rx + ry) * (rx + 3 * ry)))
    n = max(28, int(round(per / RING_GAP)))
    n = max(1, int(round(n * max(0.0, min(1.0, frac)))))
    for i in range(n):
        th = 2 * math.pi * i / n + rot
        x = cx + rx * math.cos(th); y = cy + ry * math.sin(th)
        gold = (i % 26 == 13)
        rad, op = RDOT_SIZE[i % len(RDOT_SIZE)]
        if gold:
            rad, op = rad * 1.05, 0.88
        col = RING_GOLD if gold else RING_COL
        a = int(255 * op)
        dr.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col + (a,))

# ---------------- extra screens ----------------
def screen_backup(state="done", hi=False):
    im, dr = R.card_shell()
    y = 40
    R.text(dr, (CW - 16, y), "النسخة الاحتياطية", R.F(R.F_SANS_B, 15), (32, 38, 50))
    dr.text((CW - 22, y + 2), "‹", font=R.F(R.F_LAT_B, 13), fill=(170, 176, 188))
    y += 32
    R.text(dr, (CW - 16, y), "آخر نسخة: النهارده 9:41", R.F(R.F_SANS_R, 11), (150, 156, 168))
    y += 26
    R.rrect(dr, [16, y, CW - 16, y + 56], 12, fill=(240, 250, 242))
    R.text(dr, (CW - 30, y + 12), "مكتملة ✓", R.F(R.F_SANS_B, 13), (38, 140, 84))
    R.text(dr, (CW - 30, y + 32), "12.0 جيجا مرفوعة", R.F(R.F_SANS_R, 10), (120, 150, 130))
    y += 70
    R.text(dr, (CW - 16, y), "الملفات في النسخة", R.F(R.F_SANS_B, 12), (60, 68, 82))
    y += 26
    rows = ["فيديو 1:32", "صور 24", "صوت 0:47", "مستند.pdf"]
    for i, nm in enumerate(rows):
        if hi and i == 0:
            dr.rectangle([0, y - 4, CW, y + 40], fill=(255, 248, 232))
        R.text(dr, (CW - 16, y), nm, R.F(R.F_SANS_B, 12), (30, 36, 48))
        R.text(dr, (CW - 120, y + 1), "موجود", R.F(R.F_SANS_R, 10), (38, 140, 84))
        dr.line([16, y + 40, CW - 16, y + 40], fill=(238, 240, 244), width=1)
        y += 46
    return im

def screen_gallery(mode="normal"):
    im, dr = R.card_shell()
    y = 40
    R.text(dr, (CW - 16, y), "معرض الصور", R.F(R.F_SANS_B, 15), (32, 38, 50))
    dr.text((CW - 22, y + 2), "‹", font=R.F(R.F_LAT_B, 13), fill=(170, 176, 188))
    y += 32
    cell = 76
    pad = 8
    n = 0
    for r in range(3):
        for c in range(3):
            x = 16 + c * (cell + pad)
            yy = y + r * (cell + pad)
            if x + cell > CW - 16:
                continue
            n += 1
            gone = (mode == "deleted" and n == 1)
            fill = (232, 236, 242) if gone else (206, 216, 228)
            R.rrect(dr, [x, yy, x + cell, yy + cell], 8, fill=fill)
            if not gone:
                dr.ellipse([x + 22, yy + 18, x + 54, yy + 50], fill=(160, 176, 196))
    if mode == "sheet":
        R.rrect(dr, [0, CH - 150, CW, CH], 16, fill=(250, 250, 252))
        R.text(dr, (CW - 20, CH - 132), "احذف كل النسخ", R.F(R.F_SANS_B, 13), (200, 60, 60))
        R.text(dr, (CW - 20, CH - 100), "هيتمسح الملف من المعرض", R.F(R.F_SANS_R, 10), (130, 138, 152))
        R.text(dr, (CW - 20, CH - 74), "ومن النسخة الاحتياطية", R.F(R.F_SANS_R, 10), (130, 138, 152))
        R.rrect(dr, [16, CH - 52, CW - 16, CH - 16], 10, fill=(214, 66, 66))
        R.text(dr, (CW / 2, CH - 44), "احذف الكل", R.F(R.F_SANS_B, 12), (255, 255, 255), anchor="ma")
    return im

SCREENS = {}
def build_screens():
    R.FONT_SCALE = R.SS
    SCREENS.update(SM.build())
    SCREENS["gallery_hi"] = SM.gallery("normal")
    R.FONT_SCALE = 1.0

# ---- scene pacing: a screen must stay long enough to be understood, not just heard ----
# Hassan's rule: scene duration = max(voice line, time needed to read what is on screen).
# Rows are the unit a viewer registers on a phone screen (label + value), not characters.
XDISS = 0.34   # hand-off from the last content frame into the outro, no added time
SECTION_HOLD = float(os.environ.get("SECTION_HOLD", "0.4"))  # hold the first screen of a section before the voice starts
READ_BASE = 0.8          # take in a newly appeared layout
ROW_T = float(os.environ.get("ROW_T", "0.45"))   # register one row
SCREEN_ROWS = {
    "appinfo": 5, "settings": 3, "storage": 4, "storage_hi": 4,
    "chat": 4, "chat_hi": 4, "chat_warn": 4, "backup": 3, "backup_hi": 3,
    "gallery": 3, "gallery_hi": 3, "gallery_sheet": 3,
    "autodl": 12, "autodl_video_off": 12, "autodl_saved": 12,
    "groupfiles": 4, "group_files": 4, "group_select": 4, "group_deleted": 4,
    "media_clear": 5, "backup_settings": 4,
    "android_app_storage": 4, "android_app_storage_warn": 4,
    "five_steps": 5, "summary": 5, "cta": 2, "appinfo_warn": 4,
    "autodl_options": 3, "autodl_types": 4, "autodl_ok": 4, "not_delete": 2,
    "group_sorted": 4,
}

# Where the private runtime assets live. On a runner the workflow checks them out
# into _assets/; locally it is whatever ASSETS_DIR points at.
ASSETS_DIR = os.environ.get("ASSETS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_assets")

def asset_path(*parts):
    """Resolve a runtime file: the assets dir first, then next to this script."""
    for root in (ASSETS_DIR, os.path.dirname(os.path.abspath(__file__))):
        f = os.path.join(root, *parts)
        if os.path.exists(f):
            return f
    return os.path.join(ASSETS_DIR, *parts)

# line tag -> screen key (full 76-line video)
SCREEN_TAG = json.load(open(asset_path("screen_map.json"), encoding="utf-8"))

def screen_of(tag):
    return SCREEN_TAG.get(tag, "appinfo")

def read_need(tag):
    rows = SCREEN_ROWS.get(screen_of(tag), 4)
    return READ_BASE + ROW_T * rows

def storage_dynamic(t, t_del0):
    """storage screen with the delete animation; used on line 12"""
    u = max(0.0, min(1.0, (t - t_del0) / 0.34))          # the row fades + slides left
    v = max(0.0, min(1.0, (t - t_del0 - 0.30) / 0.28))   # the rows below close the gap
    v = v * v * (3 - 2 * v)
    total = 12.0 - 0.4 * u
    lift = (0, v, 1.0 - u) if u > 0.01 else None
    toast = 0.0
    if t > t_del0 + 0.6:
        toast = min(1.0, (t - t_del0 - 0.6) / 0.15)
        if t > t_del0 + 1.25:
            toast = max(0.0, 1.0 - (t - t_del0 - 1.25) / 0.25)
    return SM.storage("%.1f" % total, hi=None, lift=lift, toast=toast)

MASK = None
def card_mask():
    global MASK
    if MASK is None:
        m = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=33, fill=255)
        MASK = m
    return MASK

def ease_out(u):
    return 1 - (1 - u) ** 3

def ease_io(u):
    return u * u * (3 - 2 * u)

def build_timeline(align):
    beats = []
    t = 0.0
    seen_sections = set()
    for ln in align:
        tag = ln["tag"]
        h1, h2 = HEADS.get(tag, ("", ""))
        idx = len(beats) + 1
        sec = tag[:2]
        lead_in = 0.0
        if sec not in seen_sections:
            seen_sections.add(sec)
            lead_in = SECTION_HOLD      # let the viewer see the screen before the voice starts
        need = ln["dur"]
        prev_tag = align[idx - 2]["tag"] if idx > 1 else None
        if idx > 1 and screen_of(tag) != screen_of(prev_tag):
            need = max(need, read_need(tag))
        d = lead_in + need
        b = {"tag": tag, "wav": ln.get("wav", ""), "t0": t, "a0": t + lead_in, "lead_in": lead_in,
             "t1": t + d, "dur": d, "voice_dur": ln["dur"],
             "h1": h1, "h2": h2, "text": ln["text"], "hl_text": HLS.get(tag, ""),
             "hl": None}
        if ln.get("hl"):
            b["hl"] = (t + lead_in + ln["hl"]["start"], t + lead_in + ln["hl"]["end"])
        disp = ln["text"].split()
        tw = ln.get("words") or []
        import re as _re
        def _norm(x):
            x = _re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", x)
            x = x.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي")
            x = x.replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي").replace("\u0640", "")
            x = _re.sub(r"[^\w\u0600-\u06FF ]", " ", x)
            return _re.sub(r"\s+", " ", x).strip()
        toks = []
        j = 0
        for w in disp:
            nw = _norm(w)
            st = en = None
            if nw:
                k = j
                while k < len(tw):
                    cand = tw[k]["w"]
                    if cand == nw or cand.startswith(nw) or nw.startswith(cand):
                        st = tw[k]["start"]; en = tw[k]["end"]; j = k + 1
                        break
                    k += 1
            toks.append([w, st, en])
        known = [(i, x) for i, x in enumerate(toks) if x[1] is not None]
        for i, x in enumerate(toks):
            if x[1] is None:
                prev = [k for k in known if k[0] < i]
                nxt = [k for k in known if k[0] > i]
                x[1] = prev[-1][1][2] if prev else 0.0
                x[2] = nxt[0][1][1] if nxt else ln["dur"]
        # words the aligner gave one shared span: split that span evenly across the run,
        # so the karaoke lights the first word first and never two words at once
        i = 0
        while i < len(toks):
            j = i + 1
            while (j < len(toks) and toks[j][1] is not None and toks[i][1] is not None
                   and toks[j][1] == toks[i][1] and toks[j][2] == toks[i][2]):
                j += 1
            n = j - i
            if n > 1 and toks[i][1] is not None and toks[i][2] > toks[i][1]:
                s0, e0 = toks[i][1], toks[i][2]
                step = (e0 - s0) / n
                for k in range(n):
                    toks[i + k][1] = s0 + k * step
                    toks[i + k][2] = s0 + (k + 1) * step
            i = j
        b["tok"] = [[x[0], t + lead_in + x[1], t + lead_in + x[2]] for x in toks]
        _kw = KEYWORDS.get(tag) if KW_MODE else None
        if _kw is not None:
            if _kw == "":
                b["kw_empty"] = True          # no caption on this line at all
            else:
                b["text"] = _kw
                b["tok"] = [[_kw, b["t0"], b["t1"]]]
        beats.append(b)
        t += d + GAP
    return beats, t

def retime(beats, intro_end, first_audio, tail_hold=0.15, min_first=1.2):
    """Splice the intro in front: the first voice line starts during the title card,
    the first content screen appears when the card ends."""
    out = []
    prev_t1 = None
    for i, b in enumerate(beats):
        nb = dict(b)
        if i == 0:
            nb["t0"] = intro_end
            dt = first_audio - b["a0"]
            nb["a0"] = first_audio
            nb["tok"] = [[w, st + dt, en + dt] for (w, st, en) in b["tok"]]
            if b.get("hl"):
                nb["hl"] = (b["hl"][0] + dt, b["hl"][1] + dt)
            a_end = first_audio + b["voice_dur"]
            nb["t1"] = max(a_end + tail_hold, intro_end + min_first)
            nb["dur"] = nb["t1"] - nb["t0"]
        else:
            nt0 = prev_t1 + GAP
            d = nt0 - b["t0"]
            nb["t0"] = nt0
            nb["t1"] = b["t1"] + d
            nb["a0"] = b["a0"] + d
            nb["tok"] = [[w, st + d, en + d] for (w, st, en) in b["tok"]]
            if b.get("hl"):
                nb["hl"] = (b["hl"][0] + d, b["hl"][1] + d)
        prev_t1 = nb["t1"]
        out.append(nb)
    return out


MONO_B = R._font("DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")

def hud(img, t, TOTAL, alpha=1.0):
    """Bottom-left elapsed timer MM:SS (v5). alpha lets it fade out with the card."""
    el = max(0.0, min(t, TOTAL))
    mm = int(el // 60)
    ss = int(el - mm * 60)
    txt = "%d:%02d" % (mm, ss)
    if alpha <= 0.004:
        return img
    f = R.F(MONO_B, 54)
    bx0, by0, bx1, by1 = 40, H - 150, 460, H - 52
    size = (bx1 - bx0, by1 - by0)
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).text((80 - bx0, (H - 74) - by0), txt, font=f, fill=255, anchor="ls")
    crop = img.crop((bx0, by0, bx1, by1))
    # soft dark shadow only, so the white timer stays readable over the background
    sh = m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.85))
    img.paste(Image.composite(Image.new("RGB", size, (6, 8, 15)), crop, sh), (bx0, by0),
              sh.point(lambda v: int(v * alpha)))
    img.paste(Image.new("RGB", size, (255, 255, 255)), (bx0, by0),
              m.point(lambda v: int(v * alpha)))
    return img


def main():
    align_json, wav_dir, out_mp4 = sys.argv[1], sys.argv[2], sys.argv[3]
    opt = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    _raw = open(align_json, encoding="utf-8").read().replace("/downloads/", ASSETS_DIR.rstrip("/") + "/")
    align = json.loads(_raw)
    beats, TOTAL = build_timeline(align)
    INTRO_END = float(os.environ.get("INTRO_END", "0") or 0.0)
    OUTRO_LEN = 0.0
    if INTRO_END > 0:
        import intro_outro as IO
        OUTRO_LEN = IO.OUTRO_LEN
        beats = retime(beats, INTRO_END, float(os.environ.get("FIRST_AUDIO", "0.6")))
        TOTAL = beats[-1]["t1"] + OUTRO_LEN
    global PROGRESS_T0, PROGRESS_TOTAL
    PROGRESS_T0 = INTRO_END
    PROGRESS_TOTAL = beats[-1]["t1"]
    if INTRO_END > 0:
        IO.CHROME_T0 = beats[-1]["t1"]  # the outro keeps the border bar full, no jump at the cut
    build_screens()
    print("total %.2fs  lines %d" % (TOTAL, len(beats)))

    seg_out = os.environ.get("SEG_OUT") or ""

    # ---- audio bed: voice lines + outro line + SFX (see audio_build.py) ----
    # A chunk job (SEG_OUT set) only renders a frame range; the bed is built once by
    # the assemble job, so skip it here and keep every shard cheap.
    if not seg_out:
        import audio_build as AB
        OUTRO_T0 = beats[-1]["t1"] if INTRO_END > 0 else TOTAL
        bed, rep = AB.build(beats, TOTAL, INTRO_END if INTRO_END > 0 else 0.0, OUTRO_T0,
                            with_sfx=os.environ.get("SFX", "1") != "0")
        AB.write_wav(bed, "/tmp/model_bed.wav")
        json.dump(rep, open("/tmp/sfx_report.json", "w"), ensure_ascii=False, indent=1)
        print("audio: voice %.1f LUFS, voice peak %.1f dBFS, mix peak %.1f dBFS, %d sfx"
              % (rep["voice_lufs"], rep["voice_peak_dbfs"], rep["final_peak_dbfs"], len(rep["events"])))

    if os.environ.get("AUDIO_ONLY"):
        print("audio only: bed written to /tmp/model_bed.wav")
        return

    NF = int(round(TOTAL * FPS))
    # ---- render (supports chunked rendering: FR0/FR1 frame range, SEG_OUT video-only target) ----
    fr0 = int(os.environ.get("FR0", "0"))
    fr1 = int(os.environ.get("FR1", str(NF)))
    vid_target = seg_out or "/tmp/model_video.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-preset", "veryfast", vid_target], stdin=subprocess.PIPE)
    _hash_path = os.environ.get("SEG_HASH") or ""
    _hashf = open(_hash_path, "w") if _hash_path else None
    TOTAL_C = beats[-1]["t1"]
    for i in range(fr0, fr1):
        t = i / FPS
        if INTRO_END > 0 and t < INTRO_END:
            fr = IO.intro_frame(t)
            _b = beats[0]
            for x in beats:
                if x["t0"] <= t:
                    _b = x
            if t >= _b["a0"] - 0.02:
                fr = caption_layer(fr, _b, t)
        elif INTRO_END > 0 and t >= TOTAL_C:
            fr = IO.outro_frame(t - TOTAL_C)
        elif INTRO_END > 0 and t >= TOTAL_C - XDISS:
            # hand the last content frame over to the outro: the content fades out first,
            # the outro comes up behind it, so the two text layouts are never both legible
            u = max(0.0, min(1.0, (t - (TOTAL_C - XDISS)) / XDISS))
            w1 = ease_io(min(1.0, u / 0.50))
            w2 = ease_io(min(1.0, max(0.0, (u - 0.35) / 0.40)))
            fr = IO.base_frame(0).convert("RGB")
            fr = Image.blend(fr, render(t, beats, opt, TOTAL_C), 1.0 - w1)
            fr = Image.blend(fr, IO.outro_frame(t - TOTAL_C).convert("RGB"), w2)
        else:
            fr = render(t, beats, opt, TOTAL_C)
        if TOTAL > 0:
            ha = 1.0
            if INTRO_END > 0 and t >= TOTAL_C:
                u = (t - (TOTAL_C + IO.FADE_AT)) / IO.FADE_DUR
                ha = 1.0 - ease_io(max(0.0, min(1.0, u)))
            fr = hud(fr, t, TOTAL, ha)
        _fb = fr.tobytes()
        if _hashf is not None:
            _hashf.write("%d %s\n" % (i, hashlib.sha256(_fb).hexdigest()))
        p.stdin.write(_fb)
    p.stdin.close()
    p.wait()
    if _hashf is not None:
        _hashf.close()
    json.dump({"total": TOTAL, "beats": beats, "fps": FPS, "ring": opt},
              open("/tmp/model_timeline.json", "w"), ensure_ascii=False, indent=1)
    if seg_out:
        print("segment %s frames %d..%d (of %d)" % (seg_out, fr0, fr1, NF))
        return
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/model_video.mp4",
                    "-i", "/tmp/model_bed.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", out_mp4], check=True)
    print("wrote", out_mp4)


# ---------------- explanatory arrows ----------------
ARROWS = {
    5: dict(p0=(938, 352), p1=(1056, 252), bend=-0.28),   # the "12.0 جيجا" number
    7: dict(p0=(986, 350), p1=(948, 292), bend=0.24),     # the "الأكبر" sort button
    8: dict(p0=(1006, 432), p1=(1028, 352), bend=0.22),   # the first (highlighted) row
}

def arrow(dr, p0, p1, bend=0.0, col=(255, 196, 96), a=215, w=3, frac=1.0):
    x0, y0 = p0; x1, y1 = p1
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    cxp = mx - dy / L * bend * L
    cyp = my + dx / L * bend * L
    pts = []
    for k in range(25):
        u = k / 24.0
        pts.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cxp + u * u * x1,
                    (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cyp + u * u * y1))
    n = max(2, int(round(frac * 24)))
    pts = pts[:n + 1]
    if len(pts) < 3:
        return
    ex, ey = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
    eL = math.hypot(ex, ey) or 1.0
    ux, uy = ex / eL, ey / eL
    tip = pts[-1]
    hl = 12.0
    base = (tip[0] - ux * hl, tip[1] - uy * hl)
    dr.line(pts[:-1] + [base], fill=col + (a,), width=w, joint="curve")
    if frac > 0.92:
        hw = 6.5
        px, py = -uy, ux
        dr.polygon([tip, (base[0] + px * hw, base[1] + py * hw),
                    (base[0] - px * hw, base[1] - py * hw)], fill=col + (a,))

XF_OUT = 0.18      # the outgoing line blurs out and drops over this long, inside the gap
WSTAG = 0.05       # word-by-word entrance: stagger between words
WDUR = 0.20        # word-by-word entrance: how long one word takes to land
WRISE = 12.0       # how far a word rises into place, px
WBLUR = 6.5        # how blurred a word starts, px


def caption_parts(b, t):
    """Layout of one caption line: tokens, wrapped lines, per-word positions, font."""
    sub = b["text"]
    toks = b.get("tok") or [[sub, b["t0"], b["t1"]]]
    right = 1095.0
    lay0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay0)

    def wof(tt, fnt):
        return dr.textlength(" ".join(x[0] for x in tt), font=fnt, direction="rtl")

    fs = 52
    f = R.F(R.F_SANS_B, fs)
    lines = [toks]
    if wof(toks, f) > 660:
        fs = 44
        f = R.F(R.F_SANS_B, fs)
        best = None
        for k in range(1, len(toks)):
            m = max(wof(toks[:k], f), wof(toks[k:], f))
            if best is None or m < best[0]:
                best = (m, k)
        k = best[1] if best else len(toks) // 2
        lines = [toks[:k], toks[k:]]
        while max(wof(l, f) for l in lines) > 660 and fs > 18:
            fs -= 1
            f = R.F(R.F_SANS_B, fs)
    base = [825] if len(lines) == 1 else [828, 900]
    act = -1
    for i_, (w, st, en) in enumerate(toks):
        if t >= st:
            act = i_
    import re as _re2
    _asc = f.getmetrics()[0]
    def _tok(w):
        # a token with Latin letters needs a face that has those glyphs, or it renders as boxes,
        # and it has to be anchored on the baseline so it sits level with the Arabic words
        if _re2.search(r"[A-Za-z]", w):
            return R.F(R.F_LAT_B, max(16, int(round(fs * 0.86)))), "rs", _asc
        return f, "ra", 0
    _sp = dr.textlength(" ", font=f, direction="rtl")
    pos = []
    for li, ln in enumerate(lines):
        x = right
        for wi, tok in enumerate(ln):
            ft, anch, dy = _tok(tok[0])
            pos.append((x, base[li] + dy, ft, anch))
            x -= dr.textlength(tok[0], font=ft, direction="rtl") + _sp
    # the glow canvas must clear the full ink box of every word, descenders included
    return dict(toks=toks, f=f, act=act, pos=pos,
                gbox=(90, base[0] - 135, 1830, base[-1] + 135))


def caption_glow_layer(part, i, w):
    """The neon glow behind one spoken word, as its own layer."""
    if not CAPTION_GLOW:
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gx0, gy0, gx1, gy1 = part["gbox"]
    size = (gx1 - gx0, gy1 - gy0)
    gm = Image.new("L", size, 0)
    ImageDraw.Draw(gm).text((part["pos"][i][0] - gx0, part["pos"][i][1] - gy0), w,
                            font=part["pos"][i][2], fill=255, anchor=part["pos"][i][3],
                            direction="rtl", language="ar")
    # dilate before blurring so thin stems and the first/last letter get the same halo
    gm = gm.filter(ImageFilter.MaxFilter(9))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # three passes so thin ascenders and descenders (lam, yeh, jeem) get the same halo as
    # the thick body: the ink mask already covers them, the outer pass was too faint to see
    for blur, k2, col in ((26, 0.50, (255, 152, 30)), (13, 0.72, (255, 176, 56)),
                          (5, 0.95, (255, 200, 104))):
        m = gm.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, k2=k2: int(v * k2))
        gl = Image.new("RGBA", size, col + (255,))
        gl.putalpha(m)
        lay.alpha_composite(gl, (gx0, gy0))
    return lay


def caption_layers(b, t):
    """The whole line as one layer (fast path, no per-word animation)."""
    part = caption_parts(b, t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if part["act"] >= 0:
        lay = caption_glow_layer(part, part["act"], part["toks"][part["act"]][0])
    dr = ImageDraw.Draw(lay)
    for i_, (w, st, en) in enumerate(part["toks"]):
        act = (i_ == part["act"])
        col = R.WHITE + (CAPTION_ACTIVE_ALPHA if act else CAPTION_IDLE_ALPHA,)
        _p = part["pos"][i_]
        dr.text((_p[0], _p[1]), w, font=_p[2], fill=col, anchor=_p[3],
                direction="rtl", language="ar")
        if act:
            _bb = dr.textbbox((_p[0], _p[1]), w, font=_p[2], anchor=_p[3],
                              direction="rtl", language="ar")
            dr.rectangle([_bb[0], _bb[3] + 5, _bb[2], _bb[3] + 10], fill=(245, 185, 66, 230))
    return lay


def caption_token_layers(b, t):
    """One layer per word, so each word can animate on its own."""
    part = caption_parts(b, t)
    out = []
    for i_, (w, st, en) in enumerate(part["toks"]):
        if i_ == part["act"]:
            lay = caption_glow_layer(part, i_, w)
        else:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        act = (i_ == part["act"])
        col = R.WHITE + (CAPTION_ACTIVE_ALPHA if act else CAPTION_IDLE_ALPHA,)
        _p = part["pos"][i_]
        ImageDraw.Draw(lay).text((_p[0], _p[1]), w, font=_p[2], fill=col,
                                 anchor=_p[3], direction="rtl", language="ar")
        if act:
            _bb = ImageDraw.Draw(lay).textbbox((_p[0], _p[1]), w, font=_p[2], anchor=_p[3],
                                               direction="rtl", language="ar")
            ImageDraw.Draw(lay).rectangle([_bb[0], _bb[3] + 5, _bb[2], _bb[3] + 10],
                                          fill=(245, 185, 66, 230))
        out.append(lay)
    return out


def composite_anim(img, lay, alpha=1.0, dy=0.0, blur=0.0):
    if alpha < 0.999:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    if blur > 0.05:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if abs(dy) > 0.01:
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.alpha_composite(lay, (0, int(round(dy))))
        lay = out
    if lay.getbbox() is None:
        return img
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def caption_anim(img, b, t, alpha=1.0, dy=0.0, blur=0.0):
    return composite_anim(img, caption_layers(b, t), alpha, dy, blur)


def caption_layer(img, b, t):
    """One line, no transition (used on the intro card)."""
    if b.get("kw_empty"):
        return img
    return caption_anim(img, b, t)


def caption_word_in(img, b, t):
    """The line lands word by word: each word sharpens out of a blur and rises into place."""
    for i_, lay in enumerate(caption_token_layers(b, t)):
        k = (t - (b["t0"] + i_ * WSTAG)) / WDUR
        if k <= 0:
            continue
        e = ease_out(min(1.0, k))
        img = composite_anim(img, lay, alpha=e, dy=WRISE * (1.0 - e), blur=WBLUR * (1.0 - e))
    return img


def captions(img, t, beats, b):
    """Line hand-off in the same motion language as the intro: the old line blurs out
    and drops during the gap before the next line, the new one lands word by word."""
    if b.get("kw_empty"):
        return img
    i = beats.index(b)
    if i + 1 < len(beats):
        n0 = beats[i + 1]["t0"]
        if t >= n0 - XF_OUT:
            k = ease_io(max(0.0, min(1.0, (t - (n0 - XF_OUT)) / XF_OUT)))
            return caption_anim(img, b, t, 1.0 - k, 10.0 * k, 3.0 * k)
    ntok = len(b.get("tok") or [b])
    if t < b["t0"] + WSTAG * (ntok - 1) + WDUR:
        return caption_word_in(img, b, t)
    return caption_anim(img, b, t)


def render(t, beats, opt, TOTAL=None):
    img = bg_frame(t)
    dr = ImageDraw.Draw(img)
    b = beats[0]
    for x in beats:
        if x["t0"] <= t:
            b = x
    # end: card fades out, ring morphs from the card to the text column
    u_end = max(0.0, min(1.0, (t - (TOTAL - 1.15)) / 0.90))
    e = ease_io(u_end)
    # target: the spoken sentence at the bottom, wrapped tight
    _sub = b["text"]
    _f = R.F(R.F_SANS_B, 35)
    _fw = dr.textlength(_sub, font=_f, direction="rtl")
    tx_cx, tx_cy = W / 2.0, 572.0
    tx_rx = min(590.0, _fw / 2.0 + 30.0)
    tx_ry = 52.0
    rcx = CX + (tx_cx - CX) * e
    rcy = CY + (tx_cy - CY) * e
    rrx = CARD_R + (tx_rx - CARD_R) * e
    rry = CARD_R + (tx_ry - CARD_R) * e
    card_a = 1.0 - max(0.0, min(1.0, (t - (TOTAL - 1.15)) / 0.55))
    # ring: card-sized, drawn behind the card so it never shows outside the card
    rlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if SHOW_RING:
        draw_ring(ImageDraw.Draw(rlay), rcx, rcy, rrx, rry, math.radians(3.0 * t))
    img = Image.alpha_composite(img.convert("RGBA"), rlay).convert("RGB")
    dr = ImageDraw.Draw(img)
    # card
    idx = beats.index(b) + 1
    te = b["t0"]
    u = min(1.0, (t - te) / 0.45)
    if b["tag"] == "S3L12":
        cur = storage_dynamic(t, te + 0.35)
    else:
        cur = SCREENS[screen_of(b["tag"])]
    if u < 1.0 and idx > 1:
        prev = SCREENS[screen_of(beats[idx - 2]["tag"])]
        ev = ease_out(u)
        canvas = Image.new("RGB", (CW, CH), (250, 250, 252))
        if idx % 2 == 0:          # vertical push, like Android's activity slide
            canvas.paste(prev, (0, int(-CH * ev)))
            canvas.paste(cur, (0, int(CH * (1 - ev))))
        else:                     # horizontal push
            canvas.paste(prev, (int(CW * ev), 0))
            canvas.paste(cur, (int(-CW * (1 - ev)), 0))
        cur = canvas
    if card_a > 0.01:
        mask = card_mask()
        if card_a < 0.99:
            mask = mask.point(lambda v: int(v * card_a))
        aB = card_a
        # soft drop shadow
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle(
            [CARD_X - BEZ + 2, CARD_Y - BEZ + 17,
             CARD_X + CW + BEZ + 2, CARD_Y + CH + BEZ + 17],
            radius=OUT_R, fill=(0, 0, 0, int(165 * aB)))
        lay = lay.filter(ImageFilter.GaussianBlur(24))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        # phone body: bezel + metal edge
        body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(body)
        bd.rounded_rectangle([CARD_X - BEZ, CARD_Y - BEZ, CARD_X + CW + BEZ, CARD_Y + CH + BEZ],
                             radius=OUT_R, fill=(27, 31, 42, int(255 * aB)))
        bd.rounded_rectangle([CARD_X - BEZ, CARD_Y - BEZ, CARD_X + CW + BEZ, CARD_Y + CH + BEZ],
                             radius=OUT_R, outline=(70, 79, 98, int(255 * aB)), width=2)
        img = Image.alpha_composite(img.convert("RGBA"), body).convert("RGB")
        img.paste(cur, (CARD_X, CARD_Y), mask)
        dr = ImageDraw.Draw(img)
        if card_a > 0.5:
            # dynamic island
            dr.rounded_rectangle([CARD_X + CW / 2.0 - 33, CARD_Y + 8,
                                  CARD_X + CW / 2.0 + 33, CARD_Y + 26],
                                 radius=9, fill=(14, 16, 22))
    _ar = ARROWS.get(idx)
    if _ar and card_a > 0.5:
        _af = max(0.0, min(1.0, (t - te - 0.35) / 0.45))
        if _af > 0.02:
            arrow(dr, _ar["p0"], _ar["p1"], _ar["bend"], frac=_af)
    if SHOW_CAPTION:
        img = captions(img, t, beats, b)
    # chrome
    lay = chrome(t, b, CHROME_ALPHA, beats)
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def badge_circle(img, cx, cy, r, fill=None, outline=None, width=2, ss=6):
    """Supersampled circle: PIL's ellipse at ~23px comes out octagonal."""
    size = int(2 * r + 4)
    big = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    box = [ss * 2, ss * 2, (size - 2) * ss, (size - 2) * ss]
    if fill is not None:
        d.ellipse(box, fill=fill)
    if outline is not None:
        d.ellipse(box, outline=outline, width=int(width * ss))
    small = big.resize((size, size), Image.LANCZOS)
    img.paste(small, (int(cx - size / 2), int(cy - size / 2)), small)

def rrect_aa(w, h, r, fill, ss=6):
    """PIL's rounded_rectangle chamfers corners into an octagon at small sizes; draw real arcs."""
    W, H = w * ss, h * ss
    R = r * ss
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([R, 0, W - 1 - R, H - 1], fill=fill)
    d.rectangle([0, R, W - 1, H - 1 - R], fill=fill)
    for (cx, cy, a0, a1) in [(R, R, 180, 270), (W - 1 - R, R, 270, 360),
                             (W - 1 - R, H - 1 - R, 0, 90), (R, H - 1 - R, 90, 180)]:
        d.pieslice([cx - R, cy - R, cx + R, cy + R], a0, a1, fill=fill)
    return im.resize((w, h), Image.LANCZOS)


SHOW_RING = True    # the dotted ring (off during the outro morph, which draws its own)
SHOW_BAR_DOTS = True  # the five chapter dots on the border (off once they have gathered)
PROGRESS_T0 = 0.0   # border progress starts here (set to the intro transition start in main)
CHROME_LOGO = True  # chrome draws the corner logo (off during the intro transition)
SHOW_CAPTION = True # karaoke subtitle (off during the intro transition)
KW_MODE = False      # v5: captions carry the spoken line word by word, not a keyword
CAPTION_GLOW = False # v5: no neon glow; the spoken word is lit by brightness + underline
CAPTION_ACTIVE_ALPHA = 255
CAPTION_IDLE_ALPHA = 170
PROGRESS_TOTAL = None  # real end of the content, so the border bar never saturates early


CHROME_ALPHA = 1.0     # lets the intro fade the whole frame + logo + bar in together


def chrome(t, b, alpha, beats, logo=True):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    a = int(255 * alpha)
    if a <= 2:
        return lay
    X0, Y0, X1, Y1, Rr = S.BARBOX
    dr.rounded_rectangle([X0, Y0, X1, Y1], radius=Rr, outline=(30, 34, 44, a), width=2)
    L = S.BAR_DIST[-1]
    TOT = PROGRESS_TOTAL if PROGRESS_TOTAL else beats[-1]["t1"] + GAP
    span = max(0.001, TOT - PROGRESS_T0)
    # the bar starts at exactly zero when the chrome enters and then follows real time only
    prog = max(0.0, min(1.0, (t - PROGRESS_T0) / span))
    dlen = prog * (0.91 * L)
    fade = 0.0 if t < PROGRESS_T0 else min(1.0, (t - PROGRESS_T0) / 0.6)
    # v5: one straight progress bar along the bottom, five chapter dots on it
    bx0, bx1, by = 80, W - 80, H - 40
    dr.rounded_rectangle([bx0, by, bx1, by + 4], radius=2, fill=(44, 50, 62, a))
    fillw = int((bx1 - bx0) * prog)
    if fillw > 3:
        dr.rounded_rectangle([bx0, by, bx0 + fillw, by + 4], radius=2, fill=S.GOLD + (a,))
    for i in range(5 if SHOW_BAR_DOTS else 0):
        cx = bx0 + (bx1 - bx0) * (i + 0.5) / 5.0
        if (cx - bx0) <= fillw:
            dr.ellipse([cx - 5, by - 3, cx + 5, by + 7], fill=S.GOLD + (a,))
        else:
            dr.ellipse([cx - 5, by - 3, cx + 5, by + 7], outline=(70, 80, 96, a), width=2)
    if not (logo and CHROME_LOGO):
        return lay
    # logo, measured on the original frame: white wordmark x44..187 y58..73,
    # yellow rounded square x198..224 y52..78 (27x27), RGB (255,164,60), soft glow
    SQ = [430, 66, 492, 128]
    gm = Image.new("L", (185, 185), 0)
    ImageDraw.Draw(gm).rounded_rectangle([60, 60, 125, 125], radius=17, fill=255)
    gm = gm.filter(ImageFilter.GaussianBlur(5))
    gm = gm.point(lambda v: int(v * GLOW_K * (a / 255.0)))
    glow = Image.composite(Image.new("RGB", (185, 185), (255, 172, 70)),
                           Image.new("RGB", (185, 185), (6, 8, 15)), gm)
    gr = glow.convert("RGBA")
    gr.putalpha(Image.new("L", (185, 185), 255))
    lay.paste(gr, (SQ[0] - 60, SQ[1] - 60), gm.point(lambda v: 255 if v > 0 else 0))
    sm = rrect_aa(62, 62, 18, (255, 255, 255, 255)).getchannel("A")
    sq = Image.composite(Image.new("RGB", (62, 62), (255, 164, 60)),
                         Image.new("RGB", (62, 62), (6, 8, 15)), sm).convert("RGBA")
    sq.putalpha(Image.new("L", (62, 62), a))
    lay.paste(sq, (SQ[0], SQ[1]), sm.point(lambda v: 255 if v > 0 else 0))
    kf = R.F(R.F_LAT_B, 36)
    kb = dr.textbbox((0, 0), "K", font=kf)
    dr.text(((SQ[0] + SQ[2]) / 2.0 - (kb[0] + kb[2]) / 2.0,
             (SQ[1] + SQ[3]) / 2.0 - (kb[1] + kb[3]) / 2.0),
            "K", font=kf, fill=(30, 21, 8, a))
    # wordmark: original ink box is x44..187 y58..73 (143x16), DejaVu is wider, so squash x
    tmp = Image.new("RGBA", (540, 100), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((3, 3), "KAPTEN BETA", font=R.F(R.F_LAT_B, 50), fill=(255, 255, 255, a), anchor="la")
    tb = tmp.getbbox()
    tt = tmp.crop(tb).resize((322, 36), Image.LANCZOS)
    lay.alpha_composite(tt, (72, 84))
    # pill: the current chapter's name, sized to its text, text centred, no number badge
    pill = SECTION_NAMES.get(str(b.get("tag", ""))[:2], "أكبر الملفات")
    pf = R.F(R.F_KUFI_B, 15)
    ptw = dr.textlength(pill, font=pf, direction="rtl")
    pw = ptw + 40
    px1 = W - 44
    px0 = px1 - pw
    py0 = 29
    pa = a
    if PROGRESS_TOTAL:
        pa = int(a * max(0.0, min(1.0, (PROGRESS_TOTAL - 0.45 - t) / 0.45)))
    if pa <= 2:
        return lay
    R.rrect(dr, [px0, py0, px1, py0 + 30], 15, fill=(240, 166, 58, pa))
    dr.text(((px0 + px1) / 2.0, py0 + 16), pill, font=pf, fill=(27, 19, 5, pa),
            anchor="mm", direction="rtl", language="ar")
    h1f = R.F(R.F_KUFI_XB, 55); h2f = R.F(R.F_KUFI_XB, 60)
    ROW = 47.6
    # v5.1: the explanation block (headline + numbered list) is vertically centred beside the card.
    # The list's height is reserved even in sections that draw no list, so the headline never jumps.
    _lh = 62
    _scr0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    _m2 = _scr0.textbbox((0, 0), b["h2"], font=h2f, anchor="la", direction="rtl", language="ar")
    _head_h = _lh + (_m2[3] - _m2[1])
    _list_h = (len(S.TRACKER) - 1) * ROW + 24
    _block_h = _lh + 70 + 28 + _list_h   # v5.2: constant head height, so the headline never moves
    _top = int(CARD_Y + CH / 2.0 - _block_h / 2.0)
    R.text(dr, (821, _top), b["h1"], h1f, R.WHITE + (a,))
    R.text(dr, (821, _top + _lh), b["h2"], h2f, R.GOLD + (a,))
    bb1 = dr.textbbox((821, _top), b["h1"], font=h1f, anchor="ra", direction="rtl", language="ar")
    bb2 = dr.textbbox((821, _top + _lh), b["h2"], font=h2f, anchor="ra", direction="rtl", language="ar")
    tbot = max(bb1[3], bb2[3])
    block = _list_h
    y = int(_top + _head_h + 28)
    if os.environ.get("NO_LIST") != "1":
        _scratch = ImageDraw.Draw(Image.new("RGB", (2, 2)))
        _tf = R.F(R.F_SANS_B, 25)
        while _tf.size > 15 and _scratch.textlength(max(S.TRACKER, key=len), font=_tf,
                                                    direction="rtl") > 330:
            _tf = R.F(R.F_SANS_B, _tf.size - 1)
        _tg = b.get("tag") or ""
        _sec = int(_tg[1:2]) if _tg[1:2].isdigit() else 0
        _cur = max(0, min(len(S.TRACKER) - 1, _sec - 3))
        for i, s in enumerate(S.TRACKER if _sec >= 3 else []):
            on = (i == _cur)
            R.text(dr, (774, y), s, _tf, (R.WHITE if on else (183, 192, 206)) + (a,))
            _d = "1" if on else str(i + 1)
            _nf = R.F(R.F_LAT_B, 12)
            _sbb = _scratch.textbbox((774, y), s, font=_tf, anchor="ra",
                                     direction="rtl", language="ar")
            _cx, _cy = 795.0, (_sbb[1] + _sbb[3]) / 2.0
            _bb = dr.textbbox((0, 0), _d, font=_nf)      # ink box, not advance width
            if on:
                badge_circle(lay, _cx, _cy, 11.0, fill=R.GOLD + (a,))
                dr = ImageDraw.Draw(lay)
                dr.text((_cx - (_bb[0] + _bb[2]) / 2.0, _cy - (_bb[1] + _bb[3]) / 2.0),
                        _d, font=_nf, fill=(30, 20, 0, a))
            else:
                badge_circle(lay, _cx, _cy, 11.0, outline=(112, 126, 148, a), width=2)
                dr = ImageDraw.Draw(lay)
                dr.text((_cx - (_bb[0] + _bb[2]) / 2.0, _cy - (_bb[1] + _bb[3]) / 2.0),
                        _d, font=_nf, fill=(205, 214, 226, a))
            y += ROW
    return lay

if __name__ == "__main__":
    main()
