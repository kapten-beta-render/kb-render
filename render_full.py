# -*- coding: utf-8 -*-
"""Full render of the video: new intro, word-by-word line hand-offs, outro hand-off.

  python3 render_full.py audio                  -> /tmp/full_bed.wav
  python3 render_full.py frames FR0 FR1 OUT     -> video-only segment
  python3 render_full.py mux OUT SEG1 SEG2 ...  -> final mp4 with audio
"""
import json, os, subprocess, sys, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview as PV
import build_model as B
import intro_outro as IO
import audio_build as AB
import outro_morph as OM

W, H, FPS = B.W, B.H, B.FPS
CRF, PRESET, ABITRATE = "18", "veryfast", "192k"
MORPH_VARIANT = 1      # 1 = A ring (chosen by Hassan 11:13)


def setup():
    s = PV.setup()
    IO.CHROME_T0 = s["TOTAL_C"]
    B.PROGRESS_T0 = PV.P.CHROME_IN      # the bar starts drawing when the chrome enters the intro
    return s


def frame(s, t):
    beats, TOTAL, TOTAL_C = s["beats"], s["TOTAL"], s["TOTAL_C"]
    intro_end, card_t = s["intro_end"], s["card_t"]
    # the frame, logo and bar fade in together when the first topic starts
    ci = PV.P.CHROME_IN
    B.CHROME_ALPHA = B.ease_io(max(0.0, min(1.0, (t - ci) / 0.70))) if ci <= t < ci + 0.70 else 1.0
    if MORPH_VARIANT and TOTAL_C - OM.MORPH <= t < TOTAL_C:
        return OM.frame(t, s, MORPH_VARIANT)      # the chosen morph, hud included
    B.SHOW_RING = True
    IO.SHOW_RING = True
    B.SHOW_CAPTION = True
    B.SHOW_BAR_DOTS = True
    if t < intro_end:
        fr = PV.P.intro_frame(t, card_t, beats, 0, TOTAL_C, s["lines"], s["card"])
    elif t >= TOTAL_C:
        fr = IO.outro_frame(t - TOTAL_C)
    elif t >= TOTAL_C - B.XDISS:
        u = max(0.0, min(1.0, (t - (TOTAL_C - B.XDISS)) / B.XDISS))
        w1 = B.ease_io(min(1.0, u / 0.50))
        w2 = B.ease_io(min(1.0, max(0.0, (u - 0.35) / 0.40)))
        fr = IO.base_frame(0).convert("RGB")
        fr = B.Image.blend(fr, B.render(t, beats, 0, TOTAL_C), 1.0 - w1)
        fr = B.Image.blend(fr, IO.outro_frame(t - TOTAL_C).convert("RGB"), w2)
    else:
        fr = B.render(t, beats, 0, TOTAL_C)
    ha = 1.0
    if t < intro_end:                        # no countdown on the clean card
        ha = B.ease_io(max(0.0, min(1.0, (t - (PV.P.CHROME_IN + 0.10)) / 0.40)))
    elif t >= TOTAL_C:
        u = (t - (TOTAL_C + IO.FADE_AT)) / IO.FADE_DUR
        ha = 1.0 - B.ease_io(max(0.0, min(1.0, u)))
    return B.hud(fr, t, TOTAL, ha)


def render_frames(s, fr0, fr1, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", CRF,
                          "-preset", PRESET, out], stdin=subprocess.PIPE)
    _hp = os.environ.get("SEG_HASH") or ""
    _hf = open(_hp, "w") if _hp else None
    for i in range(fr0, fr1):
        _fb = frame(s, i / FPS).tobytes()
        if _hf is not None:
            _hf.write("%d %s\n" % (i, hashlib.sha256(_fb).hexdigest()))
        p.stdin.write(_fb)
    if _hf is not None:
        _hf.close()
    p.stdin.close()
    p.wait()
    print("segment %s  frames %d..%d" % (out, fr0, fr1))


if __name__ == "__main__":
    mode = sys.argv[1]
    s = setup()
    NF = int(round(s["TOTAL"] * FPS))
    print("total %.3fs  %d frames  intro_end %.3f  content_end %.3f"
          % (s["TOTAL"], NF, s["intro_end"], s["TOTAL_C"]))
    if mode == "audio":
        PV.build_audio(s, "/tmp/full_bed.wav", length=s["TOTAL"])
        r = json.load(open("/tmp/preview_audio.json"))
        print("voice %.1f LUFS  peak %.2f dBFS  sfx %d"
              % (r["voice_lufs"], r["preview_peak_dbfs"], len(r["events"])))
    elif mode == "frames":
        render_frames(s, int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif mode == "mux":
        out = sys.argv[2]
        lst = "/tmp/full_segs.txt"
        with open(lst, "w") as f:
            for sg in sys.argv[3:]:
                f.write("file '%s'\n" % sg)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                        "-i", "/tmp/full_bed.wav", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", ABITRATE, "-shortest", out], check=True)
        print("wrote", out)
