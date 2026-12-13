# -*- coding: utf-8 -*-
"""Intro per Hassan's final spec:
   - the card carries the title + gold line only, ink-centred on x=640 and y=360
   - no logo, no tagline, no other element on the card
   - borders stay clean (zero gold) for the whole intro
   - the title is WRITTEN: a right-to-left pen reveals each line in reading order
   - after the read-hold: one 0.7 s motion transition during which the corner logo
     enters and the border progress starts from zero, both at the same moment
   - the first content line starts the instant the transition ends
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_model as B
import intro_outro as IO
import audio_build as AB
import render as R

W, H, FPS = B.W, B.H, B.FPS
LEAD = 1.10        # card alone before the voice
TAIL = 1.30        # air after the last word so the title can be read
XFADE = 0.70       # motion transition
SFX = "reverse-whoosh-medium-soft"
CENTER = 960.0
V_CENTRE = 540.0
W_T0 = 1.13        # the title starts when the voice starts saying it
W1_END = 4.12      # the white line finishes when the voice finishes the title
W2_START = 4.62    # the gold line starts with the second spoken line (0.50 s pause)
W2_END = 6.85      # the gold line finishes when the voice finishes it
FEATHER = 10.0     # soft edge of the pen wipe, px


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def zoom(im, z):
    if z <= 1.0001:
        return im
    w, h = im.size
    nw, nh = int(round(w * z)), int(round(h * z))
    big = im.resize((nw, nh), Image.BICUBIC)
    x, y = (nw - w) // 2, (nh - h) // 2
    return big.crop((x, y, x + w, y + h))


# ---------------- the card ----------------
TARGET_W = 1536.0      # widest line = 80% of the 1920 frame
GOLD_RATIO = 0.72      # gold line width / white line width
INK_GAP_RATIO = 0.276  # air between the two lines = 0.276 x the white line's font size
Y1 = 267.0             # baseline of the white line before the block is centred
AX, AY = 2500.0, 400.0 # measuring anchor on a scratch canvas, far from any edge


def _measure(txt, sz):
    """Ink offsets (left, top, right, bottom) of the string relative to its 'ls' anchor."""
    im = Image.new("RGBA", (3200, 620), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    R.text(dr, (AX, AY), txt, R.F(R.F_KUFI_XB, sz), (255, 255, 255, 255))
    bb = im.getchannel("A").getbbox()
    return bb[0] - AX, bb[1] - AY, bb[2] - AX, bb[3] - AY


def pick_size(txt, target, lo=24, hi=200):
    """Largest font size whose ink width stays at or under target, or the closest above it."""
    last = None
    for sz in range(lo, hi):
        l, t, r, b = _measure(txt, sz)
        w = r - l
        if w <= target:
            last = (sz, w)
        else:
            if last and (target - last[1]) <= (w - target):
                return last
            return (sz, w)
    return last


def line_spec():
    """Font sizes fitted to the width targets; both lines share one ink right edge.

    The gap between the lines is set from their INK, not from the baselines, so the
    air between the two lines stays proportional to the title size.
    """
    s1, w1 = pick_size(IO.TITLE1, TARGET_W)
    s2, w2 = pick_size(IO.TITLE2, GOLD_RATIO * TARGET_W)
    l1, t1o, r1, b1o = _measure(IO.TITLE1, s1)
    l2, t2o, r2, b2o = _measure(IO.TITLE2, s2)
    right = CENTER + w1 / 2.0              # the widest line's ink centred on x=640
    ink_gap = INK_GAP_RATIO * s1
    gap = ink_gap - t2o + b1o              # baseline distance that yields that ink gap
    spec = ((IO.TITLE1, R.WHITE, s1, Y1, right - r1),
            (IO.TITLE2, R.GOLD, s2, Y1 + gap, right - r2))
    return spec, dict(size1=s1, w1=w1, size2=s2, w2=w2, gap=gap, ink_gap=ink_gap,
                      right=right, anchor=right - r1)


def line_layers(dy=0.0):
    """One RGBA layer per line, ink right edges aligned, with its ink bbox and its words."""
    spec, info = line_spec()
    out = []
    for txt, col, sz, y, ax in spec:
        f = R.F(R.F_KUFI_XB, int(sz))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        R.text(dr, (ax, y + dy), txt, f, col + (255,))
        # the same line split into word regions, so each word animates as a whole without
        # ever being re-laid-out (the glyphs stay exactly where the line layer put them)
        words = txt.split()
        probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        edges = [ax]
        for i in range(1, len(words)):
            prefix = " ".join(words[:i]) + " "
            edges.append(ax - probe.textlength(prefix, font=f, direction="rtl"))
        edges.append(ax - probe.textlength(txt, font=f, direction="rtl"))
        alpha = lay.getchannel("A")
        ei = [int(round(x)) for x in edges]
        wl = []
        for i in range(len(words)):
            x1w, x0w = ei[i] - 1, ei[i + 1]
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).rectangle([x0w, 0, x1w, H], fill=255)
            part = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            part.paste(lay, (0, 0), m)
            wl.append(part)
        out.append(dict(lay=lay, bb=lay.getchannel("A").getbbox(), col=col, chars=len(txt),
                        text=txt, size=int(sz), ax=ax, y=y + dy, words=wl))
    return out


def block_layer(dy=0.0):
    """Title line + gold line only (used for measuring and for the transition still)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for L in line_layers(dy):
        lay = Image.alpha_composite(lay, L["lay"])
    return lay


def block_centre(lay):
    bb = lay.getchannel("A").getbbox()
    return bb, (bb[0] + bb[2]) / 2.0


def centre_block():
    """Centre the ink block on x=640 and y=360; return the layers and the numbers."""
    lay0 = block_layer(0.0)
    bb0, c0 = block_centre(lay0)
    dy = V_CENTRE - (bb0[1] + bb0[3]) / 2.0
    lay = block_layer(dy)
    bb2, c2 = block_centre(lay)
    return dict(lay=lay, lines=line_layers(dy), dy=dy, bb0=bb0, c0=c0, bb2=bb2,
                c2=c2, cy2=(bb2[1] + bb2[3]) / 2.0, info=line_spec()[1])


def write_schedule(lines, windows=None):
    """Give each line its own writing window: the white line up front, then the gold one."""
    windows = windows or ((W_T0, W1_END), (W2_START, W2_END))
    for L, (a, b) in zip(lines, windows):
        L["w0"], L["w1"] = a, b
    return lines


def mask_for(bb, p, feather=FEATHER):
    """Right-to-left pen mask: everything right of the pen is already written."""
    x0, y0, x1, y1 = bb
    m = Image.new("L", (W, H), 0)
    if p >= 1.0:
        m.paste(255, (0, 0, W, H))
        return m
    bx = x1 - p * (x1 - x0)
    xs = np.arange(x0, x1, dtype=np.float32)
    col = np.clip((xs - bx) / feather, 0.0, 1.0) * 255.0
    arr = np.repeat(col.astype(np.uint8)[None, :], y1 - y0, axis=0)
    m.paste(Image.fromarray(arr, "L"), (x0, y0))
    return m


def pen_glow(bb, p, col):
    x0, y0, x1, y1 = bb
    bx = x1 - p * (x1 - x0)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle([bx - 2.0, y0 - 4, bx + 2.0, y1 + 4], fill=col + (85,))
    return lay.filter(ImageFilter.GaussianBlur(7))


CHROME_IN = 8.63          # the frame, the logo and the bar enter with the first topic
TEXT_OUT = 0.40           # the intro text fades out over this, ending at CHROME_IN
W_DUR = 0.40              # how long one word takes to land
W_RISE = 11.0             # px it rises while landing
W_BLUR = 7.0              # px of blur it starts from

def card_bg_frame(t, card_t):
    """The clean card background: stars plus the thin faint frame, no text, no chrome."""
    img = IO.base_frame(min(t, card_t), with_chrome=False).convert("RGBA")
    X0, Y0, X1, Y1, Rr = B.S.BARBOX
    ImageDraw.Draw(img).rounded_rectangle([X0, Y0, X1, Y1], radius=Rr,
                                          outline=(29, 32, 41, 255), width=2)
    return img.convert("RGB")


def text_block(lines, alpha=1.0):
    """All intro words at full strength as one layer, so the block can fade as a piece."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for L in lines:
        for w in L["words"]:
            lay = Image.alpha_composite(lay, w)
    if alpha < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    return lay


def card_frame(t, card_t, lines):
    img = card_bg_frame(t, card_t)
    for L in lines:
        wl = L["words"]
        n = len(wl)
        a, b = L["w0"], L["w1"]
        span = max(0.05, b - a)
        dur = min(W_DUR, span * 0.6)
        step = (span - dur) / (n - 1) if n > 1 else 0.0
        for i, lay in enumerate(wl):
            p = (t - (a + i * step)) / dur
            if p <= 0.0:
                continue
            p = 1.0 if p >= 1.0 else smooth(p)
            img = B.composite_anim(img, lay, p, W_RISE * (1.0 - p), W_BLUR * (1.0 - p))
    return img


def add_chrome(img, t, TOTAL_C, logo=True):
    """Border + progress bar drawn from zero + the logo rising, all from the same instant."""
    a = smooth(min(1.0, max(0.0, (t - CHROME_IN) / 0.70)))
    old = (B.PROGRESS_T0, B.PROGRESS_TOTAL)
    B.PROGRESS_T0, B.PROGRESS_TOTAL = CHROME_IN, TOTAL_C
    lay = B.chrome(t, IO.fake_beat(), a, [IO.fake_beat()], logo=False)
    B.PROGRESS_T0, B.PROGRESS_TOTAL = old
    out = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGBA")
    la = smooth(min(1.0, max(0.0, (t - CHROME_IN) / 0.55))) if logo else 0.0
    if la > 0.01:
        IO.draw_logo(out, 44.0, 58.0 + 12.0 * (1.0 - la), 0.94 + 0.06 * la, int(255 * la))
    return out.convert("RGB")


def intro_frame(t, card_t, beats, opt, TOTAL_C, lines, card):
    if t < card_t:
        fr = card_frame(t, card_t, lines)
        if t >= CHROME_IN:
            fr = add_chrome(fr, t, TOTAL_C)
        return fr
    u = (t - card_t) / XFADE
    base = add_chrome(IO.base_frame(t, with_chrome=False).convert("RGB"), t, TOTAL_C)
    bg = card_bg_frame(t, card_t)
    if u < 0.43:
        k = smooth(u / 0.43)
        fr = Image.blend(base, zoom(bg, 1.0 + 0.05 * k), 1.0 - k)
    else:
        v = (u - 0.43) / 0.57
        k = smooth(v)
        B.CHROME_LOGO = False
        B.SHOW_CAPTION = False
        content = B.render(t, beats, opt, TOTAL_C)
        B.CHROME_LOGO = True
        B.SHOW_CAPTION = True
        fr = Image.blend(base, zoom(content.convert("RGB"), 1.03 - 0.03 * k), k)
    # the title and the gold line leave smoothly, ending exactly when the topic starts
    a_txt = 1.0 - smooth(min(1.0, max(0.0, (t - (CHROME_IN - TEXT_OUT)) / TEXT_OUT)))
    if a_txt > 0.002:
        fr = Image.alpha_composite(fr.convert("RGBA"), text_block(lines, a_txt)).convert("RGB")
    return fr


def build(line_wav, out_mp4, frames_out=11.5, shots=()):
    align = json.load(open('/downloads/align_full.json'))
    beats, _ = B.build_timeline(align)
    w = AB.load_wav(line_wav)
    line_dur = len(w) / AB.SR
    card_t = LEAD + line_dur + TAIL
    intro_end = card_t + XFADE
    first_audio = intro_end                      # the video starts the moment the transition ends
    beats = B.retime(beats, intro_end, first_audio)
    TOTAL = beats[-1]['t1'] + IO.OUTRO_LEN
    TOTAL_C = beats[-1]['t1']
    B.PROGRESS_T0 = card_t                       # progress starts drawing as the logo enters
    B.PROGRESS_TOTAL = beats[-1]["t1"]
    B.build_screens()

    cb = centre_block()
    lines = write_schedule(cb["lines"])
    lay, c1, bb2 = cb["lay"], cb["c2"], cb["bb2"]
    print("line %.3fs  card %.3fs  intro_end %.3fs  total %.3fs" % (line_dur, card_t, intro_end, TOTAL))
    print("fonts %d/%d px  ink widths %d/%d px  anchor x %.1f  dy %+.1f"
          % (cb["info"]["size1"], cb["info"]["size2"], cb["info"]["w1"], cb["info"]["w2"],
             cb["info"]["anchor"], cb["dy"]))
    print("block x %d..%d y %d..%d centre (%.1f, %.1f)"
          % (bb2[0], bb2[2], bb2[1], bb2[3], c1, cb["cy2"]))
    for L in lines:
        print("write %d chars %.3f..%.3f" % (L["chars"], L["w0"], L["w1"]))
    card = card_frame(card_t, card_t, lines)

    # ---- audio ----
    bed = AB.build_voice_bed(beats, TOTAL, AB.OUTRO_LINE, TOTAL_C)
    s0 = int(LEAD * AB.SR)
    bed[s0:s0 + len(w)] += w
    bed = bed / (float(np.max(np.abs(bed))) or 1.0) * 0.89
    AB.write_wav(bed, '/tmp/intro_voice.wav')
    vl = AB.measure_lufs('/tmp/intro_voice.wav')
    s = AB.SOUNDS[SFX]
    gain = vl - 4.2 - s["level"]["lufs"]
    x = AB.decode_any(os.path.join(AB.SFX_ROOT, s["file"])) * 10 ** (gain / 20.0)
    st = int(round((intro_end - s["sync"]["at"]) * AB.SR))
    bed[st:st + len(x)] += x[:max(0, len(bed) - st)]
    AB.write_wav(bed, '/tmp/intro_bed.wav')

    nf = int(round(min(TOTAL, frames_out) * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-preset", "veryfast", "/tmp/intro_video.mp4"], stdin=subprocess.PIPE)
    want = {round(s_ * FPS): s_ for s_ in shots}
    for i in range(nf):
        t = i / FPS
        if t < intro_end:
            fr = intro_frame(t, card_t, beats, 0, TOTAL_C, lines, card)
        else:
            fr = B.render(t, beats, 0, TOTAL_C)
        fr = B.hud(fr, t, TOTAL)
        if i in want:
            fr.save('/downloads/intro_shot_%.2f.png' % want[i])
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    p.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/intro_video.mp4",
                    "-t", "%.3f" % (nf / FPS), "-i", "/tmp/intro_bed.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", out_mp4], check=True)
    print("wrote %s  %.3fs" % (out_mp4, nf / FPS))
    return {"line_dur": line_dur, "card_t": card_t, "intro_end": intro_end,
            "total": TOTAL, "centre": c1}


if __name__ == "__main__":
    shots = (0.30, 2.20, 4.60, 7.50, 8.62, 8.9667)
    r = build("/downloads/wav_all/intro_line.wav", "/downloads/intro_new_sample.mp4",
              frames_out=11.5, shots=shots)
    print(json.dumps(r, indent=1))
