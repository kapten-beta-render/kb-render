# -*- coding: utf-8 -*-
"""30 s preview: the final-spec intro + the first topic cards, full audio bed.

Modes:
  python3 preview.py setup                 # print timeline facts
  python3 preview.py audio                 # build /tmp/preview_bed.wav (first 30 s)
  python3 preview.py frames FR0 FR1 OUT    # render video-only segment
  python3 preview.py mux OUT               # concat segments + mux audio -> OUT
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_model as B
import intro_outro as IO
import audio_build as AB
import intro2 as P

W, H, FPS = B.W, B.H, B.FPS
ASSETS_DIR = os.environ.get("ASSETS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_assets")
LEN = 30.5      # ends on the last line of the section-2 opener (S3L1 ends 30.398)
CRF, PRESET, ABITRATE = "23", "veryfast", "128k"


def setup():
    _ap = os.path.join(ASSETS_DIR, 'align_full.json')
    # the align file carries absolute /downloads/... paths from the build machine; remap
    # them onto wherever the assets were checked out, or every voice line is skipped.
    _raw = open(_ap, encoding='utf-8').read().replace('/downloads/', ASSETS_DIR.rstrip('/') + '/')
    align = json.loads(_raw)
    beats, _ = B.build_timeline(align)
    w = AB.load_wav(os.path.join(ASSETS_DIR, 'wav_all', 'intro_line.wav'))
    line_dur = len(w) / AB.SR
    card_t = P.LEAD + line_dur + P.TAIL
    intro_end = card_t + P.XFADE
    beats = B.retime(beats, intro_end, intro_end)
    TOTAL = beats[-1]['t1'] + IO.OUTRO_LEN
    TOTAL_C = beats[-1]['t1']
    B.PROGRESS_T0 = card_t
    B.PROGRESS_TOTAL = beats[-1]["t1"]
    B.build_screens()
    cb = P.centre_block()
    lines = P.write_schedule(cb["lines"])
    card = P.card_frame(card_t, card_t, lines)
    return dict(beats=beats, TOTAL=TOTAL, TOTAL_C=TOTAL_C, card_t=card_t,
                intro_end=intro_end, lines=lines, card=card, line_dur=line_dur,
                cb=cb)


def build_audio(s, out='/tmp/preview_bed.wav', length=None):
    beats, TOTAL, TOTAL_C = s['beats'], s['TOTAL'], s['TOTAL_C']
    bed = AB.build_voice_bed(beats, TOTAL, AB.OUTRO_LINE, TOTAL_C)
    w = AB.load_wav(os.path.join(ASSETS_DIR, 'wav_all', 'intro_line.wav'))
    s0 = int(P.LEAD * AB.SR)
    bed[s0:s0 + len(w)] += w
    bed = bed / (float(np.max(np.abs(bed))) or 1.0) * 0.89
    AB.write_wav(bed, '/tmp/preview_voice.wav')
    vl = AB.measure_lufs('/tmp/preview_voice.wav')
    ev = AB.event_times(beats, s['intro_end'], TOTAL_C)
    bed, rep = AB.mix_sfx(bed, ev, vl)
    if length:
        bed = bed[:int(round(length * AB.SR))]
    else:
        n = int(round(LEN * AB.SR))
        bed = bed[:n]
        f = int(0.04 * AB.SR)
        bed[-f:] *= np.linspace(1.0, 0.0, f)
    AB.write_wav(bed, out)
    pk = 20 * math.log10(float(np.max(np.abs(bed))) or 1e-9)
    print("voice %.1f LUFS  preview peak %.2f dBFS  %d sfx in bed  len %.3f"
          % (vl, pk, len(rep), len(bed) / AB.SR))
    for r in rep:
        if r['moment'] < LEN:
            print("  sfx %-14s %-26s moment %6.3f start %6.3f gain %+.1f dB peak %.1f"
                  % (r['anchor'], r['sound'], r['moment'], r['start'], r['gain_db'], r['peak_dbfs']))
    json.dump({"voice_lufs": vl, "preview_peak_dbfs": round(pk, 2), "events": rep},
              open('/tmp/preview_audio.json', 'w'), ensure_ascii=False, indent=1)
    return vl, pk


def frames(s, fr0, fr1, out):
    beats, TOTAL, TOTAL_C = s['beats'], s['TOTAL'], s['TOTAL_C']
    intro_end, card_t = s['intro_end'], s['card_t']
    lines, card = s['lines'], s['card']
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", CRF,
                          "-preset", PRESET, out], stdin=subprocess.PIPE)
    for i in range(fr0, fr1):
        t = i / FPS
        if t < intro_end:
            fr = P.intro_frame(t, card_t, beats, 0, TOTAL_C, lines, card)
        else:
            fr = B.render(t, beats, 0, TOTAL_C)
        fr = B.hud(fr, t, TOTAL)
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    p.wait()
    print("segment %s frames %d..%d" % (out, fr0, fr1))


def mux(s, out, segs):
    lst = '/tmp/preview_segs.txt'
    with open(lst, 'w') as f:
        for sg in segs:
            f.write("file '%s'\n" % sg)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-i", '/tmp/preview_bed.wav', "-c:v", "copy", "-c:a", "aac",
                    "-b:a", ABITRATE, "-t", "%.3f" % LEN, out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    mode = sys.argv[1]
    s = setup()
    if mode == "setup":
        print("line %.3fs card %.3fs intro_end %.3fs total %.3fs" %
              (s['line_dur'], s['card_t'], s['intro_end'], s['TOTAL']))
        for b in s['beats'][:6]:
            print("  %-6s t %7.3f..%7.3f  a0 %7.3f  %s" %
                  (b['tag'], b['t0'], b['t1'], b['a0'], (b.get('text') or '')[:40]))
    elif mode == "audio":
        build_audio(s)
    elif mode == "frames":
        frames(s, int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif mode == "mux":
        mux(s, sys.argv[2], sys.argv[3:])
