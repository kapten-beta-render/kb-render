# -*- coding: utf-8 -*-
"""Kapten Beta step-1 model: 45s, animated phone card, PIL + raqm."""
import math, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H = 1920,1080
_HERE = os.path.dirname(os.path.abspath(__file__))

def _font(name, system):
    """Prefer a copy vendored in fonts/, else the system face.

    Parity between the local build and a runner depends on the exact font bytes,
    so any face that differs between machines can be dropped into fonts/ and it
    wins over the system copy without touching the call sites.
    """
    local = os.path.join(_HERE, "fonts", name)
    return local if os.path.exists(local) else system

F_KUFI_B = _font("NotoKufiArabic-Bold.ttf", "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf")
F_KUFI_XB = _font("NotoKufiArabic-ExtraBold.ttf", "/usr/share/fonts/truetype/noto/NotoKufiArabic-ExtraBold.ttf")
F_SANS_B = _font("NotoSansArabic-Bold.ttf", "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf")
F_SANS_R = _font("NotoSansArabic-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf")
F_LAT_B  = _font("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

FONT_SCALE = 1.0     # set to SS while the phone card is being drawn, so its type scales with it
def F(path, size): return ImageFont.truetype(path, max(1, int(round(size * FONT_SCALE))))

WHITE=(255,255,255); GOLD=(245,185,66); GOLD_L=(250,210,140); AMBER=(249,172,32)
INK=(29,36,48); GREY=(154,162,177); LGREY=(238,241,246); CARD_W=(255,255,255)

def base_bg():
    """Fitted to the original's background: 57k background samples from 7 frames of XQAWozR3vWo.
    base RGB (8.8,10.2,19.1); radial glow centre (0.50W,0.85H), radii (1.20W,0.80H),
    amplitude (4.7,18.6,28.5), falloff t^1.2; residual rmse 6.3."""
    img = Image.new("RGB",(W,H),(9,10,19))
    px = img.load()
    cx,cy = 0.50*W, 0.85*H
    rx,ry = 1.20*W, 0.80*H
    for y in range(H):
        ty=(y-cy)/ry
        for x in range(0,W,2):
            d=math.hypot((x-cx)/rx,ty)
            t=max(0.0,1.0-d)**1.2
            r=int(8.8+4.7*t); g=int(10.2+18.6*t); b=int(19.1+28.5*t)
            px[x,y]=(r,g,b); px[x+1,y]=(r,g,b)
    return img

BG = base_bg()

def text(dr, xy, s, font, fill, anchor="ra", spacing=0):
    dr.text(xy, s, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar", spacing=spacing)

def rrect(dr, box, r, fill=None, outline=None, width=2):
    dr.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

# ---------- card screens ----------
CW,CH = 346,532          # the card's design space
SS = 1.5                 # the card is drawn at 1.5x so it stays crisp in a 1920x1080 frame
CWP, CHP = int(round(CW*SS)), int(round(CH*SS))


class ScaleDraw:
    """ImageDraw proxy that multiplies every coordinate by a factor, so card code
    written in the 346x532 design space draws correctly at 1.5x."""

    def __init__(self, dr, k):
        self._dr, self._k = dr, k

    def _xy(self, xy):
        if isinstance(xy, (tuple, list)) and len(xy) == 2:
            return (xy[0] * self._k, xy[1] * self._k)
        if isinstance(xy, (tuple, list)) and len(xy) == 4:
            return [xy[0] * self._k, xy[1] * self._k, xy[2] * self._k, xy[3] * self._k]
        if isinstance(xy, (tuple, list)):
            return [(p[0] * self._k, p[1] * self._k) for p in xy]
        return xy

    def __getattr__(self, name):
        fn = getattr(self._dr, name)
        if name in ("text", "textlength", "textbbox"):
            def wrapped(xy, *a, **k):
                return fn(self._xy(xy), *a, **k)
            return wrapped
        if name in ("rectangle", "rounded_rectangle", "line", "ellipse", "polygon", "arc",
                    "pieslice", "chord"):
            def wrapped(xy, *a, **k):
                if "width" in k and isinstance(k["width"], (int, float)):
                    k["width"] = max(1, int(round(k["width"] * self._k)))
                if "radius" in k and isinstance(k["radius"], (int, float)):
                    k["radius"] = k["radius"] * self._k
                return fn(self._xy(xy), *a, **k)
            return wrapped
        return fn


def card_shell():
    im = Image.new("RGB",(CWP,CHP),(255,255,255))
    dr = ScaleDraw(ImageDraw.Draw(im), SS)
    # status bar
    dr.text((14,10), "9:41", font=F(F_LAT_B,11), fill=(40,44,52))
    dr.rounded_rectangle([CW-40,12,CW-22,20], radius=3, outline=(40,44,52), width=1)
    dr.rectangle([CW-38,14,CW-24,18], fill=(40,44,52))
    for i,bh in enumerate([4,6,8]):
        dr.rectangle([CW-56+i*5, 20-bh, CW-53+i*5, 20], fill=(40,44,52))
    return im, dr

def screen_appinfo(total="12.0", cache="413", flash=None, zoom=1.0):
    im,dr = card_shell()
    y=44
    text(dr,(CW-16,y), "معلومات التطبيق", F(F_SANS_B,17), (32,38,50)); dr.text((CW-20,y+2), "›", font=F(F_LAT_B,13), fill=(150,156,168))
    y+=34
    rrect(dr,[CW-70,y,CW-30,y+40],10, fill=(236,240,247))
    dr.text((CW-50,y+12),"W", font=F(F_LAT_B,16), fill=(90,100,120))
    y+=52
    text(dr,(CW/2,y),"واتساب", F(F_SANS_B,19), (25,30,40), anchor="ma"); y+=34
    text(dr,(CW/2,y),"الإصدار 2.24.12", F(F_SANS_R,12), (150,156,168), anchor="ma"); y+=26
    # buttons
    bw=98; gap=6; bx=CW-16-bw
    labels=["إيقاف إجباري","إلغاء التثبيت","البطارية مقيد"]
    for i,lb in enumerate(labels):
        x = bx - i*(bw+gap)
        fill = (253,246,228) if i==2 else (250,250,252)
        rrect(dr,[x,y,x+bw,y+40],8, fill=fill, outline=(232,234,240), width=1)
        text(dr,(x+bw/2,y+13), lb, F(F_SANS_B,10), (200,150,50) if i==2 else (60,66,80), anchor="ma")
    y+=58
    rows=[("البيانات", f"{total} جيجا", True),("الكاش", f"{cache} ميجا", False),("الإشعارات","",False)]
    for nm,val,strong in rows:
        if flash and nm==flash:
            dr.rectangle([0,y,CW,y+64], fill=(255,246,222))
        text(dr,(CW-16,y+12), nm, F(F_SANS_B,15), (30,36,48))
        if val:
            text(dr,(CW-44,y+12), val, F(F_SANS_R,13), (120,128,142))
            dr.text((CW-26,y+13), "›", font=F(F_LAT_B,12), fill=(160,166,178))
        dr.line([16,y+64,CW-16,y+64], fill=(238,240,244), width=1)
        y+=64
    return im

def screen_storage(files, total="12.0", hi=None, lift=None, zoom=1.0):
    im,dr = card_shell()
    y=44
    text(dr,(CW-16,y),"إدارة مساحة التخزين", F(F_SANS_B,15),(32,38,50))
    y+=28
    text(dr,(CW-16,y),f"{total} جيجا", F(F_SANS_B,13),(120,128,142))
    y+=26
    dr.line([16,y,CW-16,y], fill=(236,238,243), width=1); y+=6
    for i,(nm,sz,ic) in enumerate(files):
        off = 0
        alpha = 1.0
        if lift and i==lift[0]:
            off = lift[1]; alpha = lift[2]
        yy = y + off
        if alpha<=0.02: continue
        # row bg
        if hi==i: dr.rectangle([0,yy,CW,yy+62], fill=(255,248,232))
        text(dr,(CW-16,yy+14), nm, F(F_SANS_B,14), (30,36,48))
        text(dr,(CW-44,yy+14), sz, F(F_SANS_R,12), (120,128,142))
        rrect(dr,[CW-72,yy+12,CW-46,yy+38],8, fill=(238,241,246))
        dr.text((CW-68,yy+18), ic, font=F(F_LAT_B,11), fill=(90,100,120))
        dr.line([16,yy+62,CW-16,yy+62], fill=(238,240,244), width=1)
        y += 62
    return im

# ---------- layout ----------
def draw_chrome(img, t, head1, head2, sub, hl, pill, dots_filled, prog):
    dr = ImageDraw.Draw(img)
    # progress frame
    X0,Y0,X1,Y1,R=15,15,1264,704,24
    track=(30,34,44)
    dr.rounded_rectangle([X0,Y0,X1,Y1], radius=R, outline=track, width=2)
    if prog>0:
        # traced part: clockwise from top-right tangent
        pts=[]
        for i in range(0,91):
            a=-math.pi/2+(math.pi/2)*i/90
            pts.append((X1-R+R*math.cos(a), Y0+R+R*math.sin(a)))
        for y in range(Y0+R+1,Y1-R+1): pts.append((X1,y))
        for i in range(1,91):
            a=(math.pi/2)*i/90; pts.append((X1-R+R*math.cos(a), Y1-R+R*math.sin(a)))
        for x in range(X1-R-1,X0+R-1,-1): pts.append((x,Y1))
        for i in range(1,91):
            a=math.pi/2+(math.pi/2)*i/90; pts.append((X0+R+R*math.cos(a), Y1-R+R*math.sin(a)))
        for y in range(Y1-R-1,Y0+R-1,-1): pts.append((X0,y))
        for i in range(1,91):
            a=math.pi+(math.pi/2)*i/90; pts.append((X0+R+R*math.cos(a), Y0+R+R*math.sin(a)))
        for x in range(X0+R+1,X1-R): pts.append((x,Y0))
        n=int(len(pts)*prog)
        alpha = 0.0 if t<1.9 else min(1.0,(t-1.9)/0.6)
        col=tuple(int(track[k]+(GOLD_L[k]-track[k])*alpha) for k in range(3))
        for i in range(1,min(n,len(pts))):
            dr.line([pts[i-1],pts[i]], fill=col, width=2)
    # header
    SQ=[198,52,225,79]
    for g_i in range(6,0,-1):
        e=g_i*2.0
        dr.rounded_rectangle([SQ[0]-e,SQ[1]-e,SQ[2]+e,SQ[3]+e], radius=7+e, fill=(255,178,74))
    rrect(dr,SQ,7, fill=(255,164,60))
    kf=F(F_LAT_B,17); kb=dr.textbbox((0,0),"K",font=kf)
    dr.text(((SQ[0]+SQ[2])/2.0-(kb[0]+kb[2])/2.0,(SQ[1]+SQ[3])/2.0-(kb[1]+kb[3])/2.0),"K",font=kf,fill=(30,21,8))
    dr.text((44,73),"KAPTEN BETA", font=F(F_LAT_B,22), fill=(255,255,255), anchor="ls")
    # pill
    pw = 60+len(pill)*11
    rrect(dr,[W-34-pw,24,W-34,62],19, fill=(240,166,58))
    dr.text((W-34-pw+14,36), pill, font=F(F_KUFI_B,15), fill=(27,19,5))
    rrect(dr,[W-34-pw+ (pw-58),33, W-34-pw+(pw-36),55],6, fill=(27,19,5))
    dr.text((W-34-pw+(pw-47),37),"1",font=F(F_KUFI_B,13),fill=(247,194,92),anchor="ma")
    # headline
    text(dr,(760,120), head1, F(F_KUFI_XB,44), WHITE)
    text(dr,(760,180), head2, F(F_KUFI_XB,48), GOLD)
    # tracker
    steps=["التطبيقات في الخلفية","المساحة المليانة","التحديثات والكاش","الحرارة والبطارية","الإعلانات والتطبيقات"]
    y=392
    for i,s in enumerate(steps):
        on = (i==0)
        text(dr,(742,y), s, F(F_SANS_B,18), WHITE if on else (139,151,171))
        if on:
            dr.ellipse([748,y+3,764,y+19], fill=GOLD)
            dr.text((753,y+5),"1",font=F(F_LAT_B,9),fill=(30,20,0))
        else:
            dr.ellipse([748,y+3,764,y+19], outline=(74,85,104), width=2)
            dr.text((753,y+5),str(i+1),font=F(F_LAT_B,9),fill=(150,160,175))
        y+=34
    # subtitle with dashed gold box around the keyword
    if sub:
        f=F(F_SANS_B,26)
        w=dr.textlength(sub, font=f, direction="rtl")
        x0=W/2-w/2
        dr.text((W/2,650), sub, font=f, fill=WHITE, anchor="ma", direction="rtl", language="ar")
        if hl and hl in sub:
            pre=sub.split(hl)[0]
            pw2=dr.textlength(pre, font=f, direction="rtl")
            hw=dr.textlength(hl, font=f, direction="rtl")
            bx1 = x0 + w - pw2; bx0 = bx1 - hw
            dr.rounded_rectangle([bx0-10,626,bx1+10,678], radius=8, outline=GOLD, width=2)
    return dr

def dotted_arc(img, t, appear):
    if appear<=0: return
    dr=ImageDraw.Draw(img)
    # bezier from near the text column to the card's left edge
    p0=(700,232); p1=(790,300); p2=(1235,318)
    n=46
    for i in range(n+1):
        u=i/n
        x=(1-u)**2*p0[0]+2*(1-u)*u*p1[0]+u*u*p2[0]
        y=(1-u)**2*p0[1]+2*(1-u)*u*p1[1]+u*u*p2[1]
        if u > appear: break
        r=1.6
        dr.ellipse([x-r,y-r,x+r,y+r], fill=(176,190,210))
    if appear>=1.0:
        for (x,y) in (p0,p2):
            dr.ellipse([x-3,y-3,x+3,y+3], fill=(249,190,79))
