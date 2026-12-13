# -*- coding: utf-8 -*-
"""Two motion-graphics hand-offs from the last content frame into the outro.

The content's own dotted ring (the flat ellipse around the last spoken line) is the
carrier: it opens up and becomes the outro's big ring, and the outro's card appears
inside it. Two variants:

  A  ring   : the ring morphs, everything else fades under it
  B  ring+dots : the same ring morph, plus the five chapter dots leave the border and
                 gather into the K mark

Renders 3.2 s each with the real audio.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_model as B
import intro_outro as IO
import preview as PV
import samples as S
import audio_build as AB

W, H, FPS = B.W, B.H, B.FPS
MORPH = 0.60          # the hand-off window, before the content end
OUTRO_RING = (960.0, 558.0, 645.0, 375.0)
CLIP_T0 = -1.0        # clip: 1.0 s of content before the cut ...
CLIP_T1 = 2.2         # ... and 2.2 s of outro after it


def content_ring(t, s):
    """The content's ring parameters at time t, same formula as render()."""
    beats, TOTAL = s["beats"], s["TOTAL_C"]
    b = beats[0]
    for x in beats:
        if x["t0"] <= t:
            b = x
    u_end = max(0.0, min(1.0, (t - (TOTAL - 1.15)) / 0.90))
    e = B.ease_io(u_end)
    dr = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    fw = dr.textlength(b["text"], font=B.R.F(B.R.F_SANS_B, 35), direction="rtl")
    tx_rx = min(590.0, fw / 2.0 + 30.0)
    return (B.CX + (W / 2.0 - B.CX) * e, B.CY + (572.0 - B.CY) * e,
            B.CARD_R + (tx_rx - B.CARD_R) * e, B.CARD_R + (52.0 - B.CARD_R) * e)


def scaled_caption(b, t, alpha, scale, centre=(640.0, 372.0)):
    """The last spoken line shrunk towards the ring's centre: the text folds into the K."""
    cap = B.caption_layers(b, t)
    bb = cap.getbbox()
    if bb is None:
        return None
    crop = cap.crop(bb)
    nw, nh = max(1, int(crop.width * scale)), max(1, int(crop.height * scale))
    small = crop.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(small, (max(0, int(centre[0] - nw / 2.0)),
                               max(0, int(centre[1] - nh / 2.0))))
    out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


def dot_path(u):
    """The five chapter dots slide along the border and meet in one dot at the top centre."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    L = S.BAR_DIST[-1]
    S_T = 3233.51                     # distance along the border path at the top centre (639, 15)
    out = B.ease_io(min(1.0, max(0.0, (u - 0.68) / 0.27)))
    for i in range(5):
        s0 = (i + 0.5) / 5.0 * L
        kk = B.ease_io(min(1.0, max(0.0, (u - i * 0.025) / 0.50)))
        x, y = S.dist_to_pt(s0 + (S_T - s0) * kk)
        rad = 3.0 + 1.3 * kk
        a = int(255 * min(1.0, 0.62 + 0.38 * kk) * (1.0 - out))
        if a > 2:
            dr.ellipse([x - rad, y - rad, x + rad, y + rad], fill=S.GOLD + (a,))
    return lay


def frame(t, s, variant):
    beats, TC, TOTAL = s["beats"], s["TOTAL_C"], s["TOTAL"]
    t0 = TC - MORPH
    B.SHOW_BAR_DOTS = True
    if t < t0 or t >= TC:
        B.SHOW_RING = True
        IO.SHOW_RING = True
        B.SHOW_CAPTION = True
        fr = B.render(t, beats, 0, TC) if t < t0 else IO.outro_frame(t - TC)
        return B.hud(fr, t, TOTAL)
    u = max(0.0, min(1.0, (t - t0) / MORPH))
    e = B.ease_io(u)
    B.SHOW_RING = False
    IO.SHOW_RING = False
    B.SHOW_CAPTION = False
    b = beats[-1]
    if variant == 2:
        B.SHOW_BAR_DOTS = False
    cont = B.render(t, beats, 0, TC)
    B.SHOW_BAR_DOTS = True
    out = IO.outro_frame(t - TC).convert("RGB")
    base = IO.base_frame(0).convert("RGB")
    w1 = 1.0 - B.ease_io(min(1.0, u / 0.50))                 # the content frame out
    w2 = B.ease_io(min(1.0, max(0.0, (u - 0.28) / 0.45)))    # outro card in
    fr = Image.blend(base, cont, w1)
    fr = Image.blend(fr, out, w2)
    # the one ring that carries the transition: the content's ellipse -> the outro's ring
    a0 = content_ring(t0, s)
    cx, cy, rx, ry = [a0[i] + (OUTRO_RING[i] - a0[i]) * e for i in range(4)]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    B.draw_ring(ImageDraw.Draw(lay), cx, cy, rx, ry, math.radians(3.0 * t0) * (1.0 - e), 1.0)
    fr = Image.alpha_composite(fr.convert("RGBA"), lay).convert("RGB")
    if variant == 2:
        fr = Image.alpha_composite(fr.convert("RGBA"), dot_path(u)).convert("RGB")
    if variant == 2:
        # variant B: the caption dims with the rest, the dots carry the story
        if w1 > 0.01:
            cap = B.caption_layers(b, t)
            cap.putalpha(cap.getchannel("A").point(lambda v: int(v * w1)))
            fr = Image.alpha_composite(fr.convert("RGBA"), cap).convert("RGB")
    elif w1 > 0.01:                                          # variant A: the line dims with the rest
        cap = B.caption_layers(b, t)
        cap.putalpha(cap.getchannel("A").point(lambda v: int(v * w1)))
        fr = Image.alpha_composite(fr.convert("RGBA"), cap).convert("RGB")
    return B.hud(fr, t, TOTAL)


def render(variant, out_mp4, shots=()):
    s = PV.setup()
    IO.CHROME_T0 = s["TOTAL_C"]
    TC = s["TOTAL_C"]
    f0 = int(round((TC + CLIP_T0) * FPS))
    f1 = int(round((TC + CLIP_T1) * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-preset", "veryfast", "/tmp/morph_video.mp4"], stdin=subprocess.PIPE)
    want = {round(x * FPS): x for x in shots}
    for i in range(f0, f1):
        t = i / FPS
        fr = frame(t, s, variant)
        if i in want:
            fr.save("/downloads/morph_%d_%.2f.png" % (variant, want[i]))
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    p.wait()
    # audio for the same window
    bed = AB.load_wav("/tmp/full_bed.wav")
    a0 = int(round((TC + CLIP_T0) * AB.SR))
    a1 = int(round((TC + CLIP_T1) * AB.SR))
    seg = bed[a0:a1].copy()
    f = int(0.03 * AB.SR)
    seg[-f:] *= np.linspace(1.0, 0.0, f)
    AB.write_wav(seg, "/tmp/morph_bed.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/morph_video.mp4",
                    "-i", "/tmp/morph_bed.wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", out_mp4], check=True)
    print("wrote %s  %.2fs" % (out_mp4, (f1 - f0) / FPS))


if __name__ == "__main__":
    render(1, "/downloads/outro_morph_A_ring.mp4", shots=(-0.30, 0.05))
    render(2, "/downloads/outro_morph_B_ring_dots.mp4", shots=(-0.30, 0.05))
