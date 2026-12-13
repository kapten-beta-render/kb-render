# -*- coding: utf-8 -*-
"""Intro (2.6s) and outro (10s) cards, matching the reference video's structure."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_model as B
import render as R
import samples as S
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = B.W, B.H
TITLE1 = "حل مشكلة مساحة واتساب"
TITLE2 = "5 خطوات من غير أي برنامج"
TAG = "خمس خطوات في أربع دقايق"
CTA = "اكتب في الكومنتات"
CTA2 = "موبايلك نوعه إيه؟"
NEXT = "الفيديو الجاي: الرامات"
NEXT_A = "الفيديو الجاي"
NEXT_B = "الرامات"
OUTRO_LEN = 8.03      # total 242.00 s = 4:02 (content ends 233.97)
INTRO_LEN = 1.6
CTA_DUR = 3.5         # CTA card
SLATE_AT = 3.5        # "next video" slide in
FADE_AT = 6.90        # fade to black
FADE_DUR = 0.40       # fade length (card, chrome and HUD all use it); black from outro 7.30
SUB = "اشترك عشان يوصلك اللي بعده"

def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)

def fit_font(text, maxw, start, dr, fontfn, minsize=18):
    f = start
    while f > minsize:
        fo = fontfn(f)
        if dr.textlength(text, font=fo, direction="rtl") <= maxw:
            return f
        f -= 1
    return minsize

def draw_logo(target, ox, oy, scale=1.0, alpha=255):
    """Wordmark + orange K square, same geometry as the running logo.

    Everything is drawn at full strength on a transparent layer and that layer is then
    composited with the requested alpha, so the whole mark fades as one piece.
    """
    a = int(alpha)
    if a <= 2:
        return 154 * scale
    lay = Image.new("RGBA", target.size, (0, 0, 0, 0))
    tmp = Image.new("RGBA", (400, 70), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((4, 4), "KAPTEN BETA", font=R.F(R.F_LAT_B, max(8, int(22 * scale))),
            fill=(255, 255, 255, 255), anchor="la")
    tb = tmp.getbbox()
    if tb:
        tt = tmp.crop(tb).resize((max(1, int(143 * scale)), max(1, int(16 * scale))), Image.LANCZOS)
        lay.alpha_composite(tt, (int(ox), int(oy)))
    s = max(8, int(27 * scale))
    sx = int(ox + 154 * scale); sy = int(oy - 6 * scale)
    # glow
    gl = Image.new("L", (s + 40, s + 40), 0)
    ImageDraw.Draw(gl).rounded_rectangle([20, 20, 20 + s, 20 + s], radius=int(8 * scale), fill=255)
    gl = gl.filter(ImageFilter.GaussianBlur(3 * scale)).point(lambda v: int(v * 0.32))
    g = Image.composite(Image.new("RGB", (s + 40, s + 40), (255, 172, 70)),
                        Image.new("RGB", (s + 40, s + 40), (6, 8, 15)), gl).convert("RGBA")
    g.putalpha(Image.new("L", (s + 40, s + 40), 255))
    lay.paste(g, (sx - 20, sy - 20), gl.point(lambda v: 255 if v > 0 else 0))
    sm = B.rrect_aa(s, s, max(2, int(8 * scale)), (255, 255, 255, 255)).getchannel("A")
    sq = Image.composite(Image.new("RGB", (s, s), (255, 164, 60)),
                         Image.new("RGB", (s, s), (6, 8, 15)), sm).convert("RGBA")
    sq.putalpha(Image.new("L", (s, s), 255))
    lay.paste(sq, (sx, sy), sm.point(lambda v: 255 if v > 0 else 0))
    kf = R.F(R.F_LAT_B, max(7, int(16 * scale)))
    dr = ImageDraw.Draw(lay)
    kb = dr.textbbox((0, 0), "K", font=kf)
    dr.text((sx + s / 2.0 - (kb[0] + kb[2]) / 2.0, sy + s / 2.0 - (kb[1] + kb[3]) / 2.0),
            "K", font=kf, fill=(30, 21, 8, 255))
    if a < 255:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a / 255.0)))
    target.alpha_composite(lay)
    return 154 * scale + s


def doc_icon(lay, cx, cy, a, scale=1.0):
    """The gold document/list glyph from the reference title card."""
    w, h = 54 * scale, 72 * scale
    box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    gl = Image.new("L", (int(w + 60), int(h + 60)), 0)
    ImageDraw.Draw(gl).rounded_rectangle([30, 30, 30 + w, 30 + h], radius=int(10 * scale), outline=255, width=int(3 * scale))
    gl = gl.filter(ImageFilter.GaussianBlur(5 * scale)).point(lambda v: int(v * 0.45 * (a / 255.0)))
    g = Image.composite(Image.new("RGB", gl.size, (255, 170, 60)),
                        Image.new("RGB", gl.size, (6, 8, 15)), gl).convert("RGBA")
    g.putalpha(Image.new("L", gl.size, 255))
    lay.paste(g, (int(cx - (w + 60) / 2), int(cy - (h + 60) / 2)), gl.point(lambda v: 255 if v > 0 else 0))
    dr = ImageDraw.Draw(lay)
    dr.rounded_rectangle(box, radius=int(10 * scale), outline=(255, 178, 70, int(a)), width=max(2, int(3 * scale)))
    for i in range(4):
        yy = cy - h / 2 + (16 + i * 13) * scale
        dr.line([cx - 14 * scale, yy, cx + 14 * scale, yy], fill=(255, 178, 70, int(a)), width=max(2, int(3 * scale)))

def fake_beat(text=""):
    return {"tag": "X", "t0": 0.0, "a0": 0.0, "lead_in": 0.0, "t1": 1.0, "dur": 1.0,
            "voice_dur": 1.0, "h1": "", "h2": "", "text": text, "hl_text": "", "hl": None, "tok": []}

SHOW_RING = True   # the big ring (off during the morph, which draws its own)
CHROME_T0 = 0.0   # clock the border progress bar reads from (set to the content end for the outro)


def base_frame(t, with_chrome=True):
    img = B.bg_frame(t).convert("RGBA")
    if with_chrome:
        lay = B.chrome(CHROME_T0 + max(0.0, t), fake_beat(), 1.0, [fake_beat()], logo=False)
        img = Image.alpha_composite(img, lay)
    return img

def intro_frame(t, ring_t0=1.00):
    """1.6s title card: 0.0-0.4 static, 0.4 logo, 0.8 title left, 1.0-1.6 ring."""
    img = base_frame(t)
    dr = ImageDraw.Draw(img)
    u = ease((t - 0.80) / 0.35)          # move to the left column
    icon_a = 255 * (1 - ease((t - 0.55) / 0.28))
    lines = [(TITLE1, R.WHITE, 58, 178.0), (TITLE2, R.GOLD, 42, 258.0)]
    start_y = [214.0, 300.0]
    for k, (txt, col, fs0, yend) in enumerate(lines):
        fe = fit_font(txt, 660, fs0, dr, lambda s: R.F(R.F_KUFI_XB, s))
        fs = fs0 + (fe - fs0) * u
        F = R.F(R.F_KUFI_XB, int(round(fs)))
        w = dr.textlength(txt, font=F, direction="rtl")
        x = (W / 2.0 + w / 2.0) * (1 - u) + 741.0 * u
        y = start_y[k] * (1 - u) + yend * u
        R.text(dr, (x, y), txt, F, col + (255,))
    if icon_a > 3:
        doc_icon(img, W / 2.0, 132.0 - 18 * ease((t - 0.55) / 0.28), icon_a)
    # logo: appears centred at 0.40, crossfades to the top-left corner from 0.85
    a_center = 255 * ease((t - 0.40) / 0.18) * (1 - ease((t - 0.85) / 0.22))
    a_corner = 255 * ease((t - 0.85) / 0.30)
    if a_center > 3:
        draw_logo(img, (W - 181) / 2.0, 392.0, 1.0, a_center)
    if a_corner > 3:
        draw_logo(img, 44.0, 58.0, 1.0, a_corner)
    # ring draws 1.00 -> 1.55, the card enters at 1.6
    u_ring = ease((t - ring_t0) / 0.55)
    if u_ring > 0:
        rlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        B.draw_ring(ImageDraw.Draw(rlay), B.CX, B.CY, B.CARD_R, B.CARD_R, 0.0, frac=u_ring)
        img = Image.alpha_composite(img, rlay)
    return img.convert("RGB")

def soften_region(img, box, feather=50.0, blur=55, alpha=255):
    """Quiet a busy area with a locally blurred patch that fades out over a wide
    radius, so the dotted ring disappears behind text with no box or edge."""
    import numpy as np
    x0, y0, x1, y1 = box
    crop = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur))
    w, h = crop.size
    ys, xs = np.mgrid[0:h, 0:w]
    gx = xs + x0
    gy = ys + y0
    dx = np.maximum(np.maximum(x0 - gx, gx - x1), 0).astype(np.float32)
    dy = np.maximum(np.maximum(y0 - gy, gy - y1), 0).astype(np.float32)
    d = np.sqrt(dx * dx + dy * dy)
    u = np.clip(1.0 - d / feather, 0.0, 1.0)
    u = u * u * (3 - 2 * u)
    m = Image.fromarray((u * (alpha / 255.0) * 255).astype(np.uint8), "L")
    img.paste(crop, (x0, y0), m)

def draw_cta(img, dr, a):
    """CTA card: logo, brand, the comment ask, then the quiet subscribe line."""
    s = 88
    sm = B.rrect_aa(s, s, 26, (255, 255, 255, 255)).getchannel("A")
    sq = Image.composite(Image.new("RGB", (s, s), (255, 164, 60)),
                         Image.new("RGB", (s, s), (6, 8, 15)), sm).convert("RGBA")
    sq.putalpha(Image.new("L", (s, s), int(a)))
    img.paste(sq, (int(W / 2 - s / 2), 196), sm.point(lambda v: 255 if v > 0 else 0))
    kf = R.F(R.F_LAT_B, 46)
    kb = dr.textbbox((0, 0), "K", font=kf)
    dr.text((W / 2 - (kb[0] + kb[2]) / 2.0, 196 + s / 2 - (kb[1] + kb[3]) / 2.0),
            "K", font=kf, fill=(30, 21, 8, int(a)))
    fw = R.F(R.F_LAT_B, 45)
    tw = dr.textlength("KAPTEN BETA", font=fw)
    dr.text((W / 2 - tw / 2, 306), "KAPTEN BETA", font=fw, fill=(255, 255, 255, int(a)))
    R.text(dr, (W / 2 + dr.textlength(TAG, font=R.F(R.F_SANS_R, 20), direction="rtl") / 2, 352), TAG,
           R.F(R.F_SANS_R, 20), (150, 160, 176, int(a)))
    cta_f = R.F(R.F_KUFI_XB, 52)
    y_cta, y_cta2 = 594, 717
    f2 = R.F(R.F_SANS_B, 32)
    f3 = R.F(R.F_SANS_R, 24)
    y_rule = y_cta2 + 58
    wsub = dr.textlength(SUB, font=f3, direction="rtl")
    xr = W / 2 + wsub / 2
    y_sub = y_rule + 14
    # quiet the dotted ring behind the subscribe line: wide soft fade, no box, no edge,
    # applied before any text is drawn so it can never clip the gold line
    soften_region(img, (int(xr - wsub - 24), int(y_rule - 10), int(xr + 24), int(y_sub + 84)),
                  feather=70, blur=60, alpha=int(a))
    dr = ImageDraw.Draw(img)
    R.text(dr, (W / 2 + dr.textlength(CTA, font=cta_f, direction="rtl") / 2, y_cta), CTA,
           cta_f, R.GOLD + (int(a),))
    R.text(dr, (W / 2 + dr.textlength(CTA2, font=f2, direction="rtl") / 2, y_cta2), CTA2,
           f2, R.WHITE + (int(a),))
    dr.line([W / 2 - 40, y_rule, W / 2 + 40, y_rule], fill=R.GOLD + (int(a * 0.55),), width=2)
    R.text(dr, (xr, y_sub), SUB, f3, (150, 160, 176, int(a)))
    R.text(dr, (xr, y_sub), "اشترك", f3, R.GOLD + (int(a),))


def draw_slate(img, dr, a):
    """The next-video slide: the logo, then the line big in gold Kufi.
    Noto Kufi has no colon glyph, so the colon is drawn from the sans face."""
    draw_logo(img, W / 2 - 181 * 1.35 / 2, 292, 1.35, a)
    dr = ImageDraw.Draw(img)
    fk = R.F(R.F_KUFI_XB, 40)
    fc = R.F(R.F_SANS_B, 44)
    yb = 440.0
    w1 = dr.textlength(NEXT_A, font=fk, direction="rtl")
    w2 = dr.textlength(NEXT_B, font=fk, direction="rtl")
    wc = dr.textlength(":", font=fc)
    g = 7.0
    total = w1 + g + wc + g + w2
    xr = W / 2 + total / 2
    dr.text((xr, yb), NEXT_A, font=fk, fill=R.GOLD + (int(a),), anchor="rs",
            direction="rtl", language="ar")
    dr.text((xr - w1 - g, yb), ":", font=fc, fill=R.GOLD + (int(a),), anchor="rs")
    dr.text((xr - w1 - g - wc - g, yb), NEXT_B, font=fk, fill=R.GOLD + (int(a),), anchor="rs",
            direction="rtl", language="ar")
    return img


def outro_frame(t):
    img = base_frame(t)
    dr = ImageDraw.Draw(img)
    # ring behind the CTA
    u_ring = ease((t + 0.70) / 0.70)      # drawn while the last content frame is still fading
    if u_ring > 0 and SHOW_RING:
        rlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        B.draw_ring(ImageDraw.Draw(rlay), W / 2.0, 558.0, 645.0, 375.0, 0.0, frac=u_ring)
        img = Image.alpha_composite(img, rlay)
        dr = ImageDraw.Draw(img)
    a_cta = 255 * ease((t + 0.55) / 0.25) * (1 - ease((t - (CTA_DUR - 0.35)) / 0.35))
    a_slate = 255 * ease((t - SLATE_AT) / 0.45) * (1 - ease((t - FADE_AT) / FADE_DUR))
    if a_cta > 3:
        draw_cta(img, dr, a_cta)
        dr = ImageDraw.Draw(img)
    if a_slate > 3:
        img = draw_slate(img, dr, a_slate)
    if t > FADE_AT:
        k = ease((t - FADE_AT) / FADE_DUR)
        img = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), (0, 0, 0)), k)
        return img
    return img.convert("RGB")

if __name__ == "__main__":
    B.build_screens()
    os.makedirs("/tmp/io", exist_ok=True)
    for t in (0.0, 0.6, 1.1, 1.6, 2.1, 2.55):
        intro_frame(t).save("/tmp/io/intro_%.2f.png" % t)
    for t in (0.5, 2.0, 5.0, 6.9, 8.0, 9.8):
        outro_frame(t).save("/tmp/io/outro_%.2f.png" % t)
    print("frames written")
