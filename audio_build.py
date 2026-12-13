# -*- coding: utf-8 -*-
"""Audio bed for the Kapten Beta video: voice lines + outro line + SFX.

The SFX come from wyzowl/sfx-kit (CC0).  Every sound is placed by the kit's own
rule: start = moment - sync.at, so the sound's loudest point lands exactly on the
cut / reveal it belongs to.
"""
import json, math, os, subprocess, wave
import numpy as np

SR = 44100
ASSETS_DIR = os.environ.get("ASSETS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "_assets")
SFX_ROOT = "/tmp/sfx-kit" if os.path.exists("/tmp/sfx-kit/sounds.json") else os.path.join(ASSETS_DIR, "sfx-kit")
KIT = json.load(open(os.path.join(SFX_ROOT, "sounds.json")))
SOUNDS = {s["id"]: s for s in KIT["sounds"]}

VO_AT = 2.10          # outro voice speech start, seconds after the outro begins
FADE_AT = 7.00        # outro fade-to-black start
OUTRO_LINE = os.path.join(ASSETS_DIR, "wav_all", "outro_line.wav")

# (anchor, sound id, target level deficit in dB under the voice)
# anchor = a beat tag (SFX lands on that line's cut) or intro / outro_start / outro_fade
EVENTS = [
    ("intro",       "reverse-whoosh-medium-soft", 4.2),
    ("S1L04",       "impact-light-firm",          7.0),
    ("S3L1",        "whoosh-medium-hard",         4.8),
    ("S3L4",        "swish-soft",                 6.0),
    ("S3L11",       "pop-medium-in",              7.0),
    ("S4L01",       "whoosh-medium-medium",       4.8),
    ("S4L05",       "click-toggle-off-medium",    7.0),
    ("S5L01",       "whoosh-medium-hard",         5.0),
    ("S5L06",       "appear-poof",                5.0),
    ("S5L10",       "pop-small-out",              8.0),
    ("S6L01",       "whoosh-medium-medium",       4.8),
    ("S7L01",       "whoosh-medium-hard",         5.0),
    ("S8L01",       "whoosh-medium-soft",         4.5),
    ("outro_start", "reverse-whoosh-medium-soft", 4.2),
    ("outro_fade",  "faller-1s-soft",             4.5),
]


def load_wav(path):
    w = wave.open(path)
    n = w.getnframes()
    raw = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    ch = w.getnchannels()
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(1)
    wsr = w.getframerate()
    if wsr != SR:
        from scipy.signal import resample_poly
        g = math.gcd(int(wsr), SR)
        raw = resample_poly(raw, SR // g, int(wsr) // g)
    return raw


def decode_any(path):
    """Decode any wav (48k/24bit) to mono float32 at SR via ffmpeg."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le",
                          "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(out.stdout, dtype="<f4").astype(np.float32)


def build_voice_bed(beats, total, outro_line=None, outro_at=None):
    bed = np.zeros(int(total * SR) + SR // 2, dtype=np.float32)
    for b in beats:
        wpath = b.get("wav") or ""
        if not (wpath and os.path.exists(wpath)):
            continue
        raw = load_wav(wpath)
        s0 = int(b.get("a0", b["t0"]) * SR)
        bed[s0:s0 + len(raw)] += raw
    if outro_line and os.path.exists(outro_line):
        raw = load_wav(outro_line)
        s0 = int((outro_at + VO_AT) * SR)
        bed[s0:s0 + len(raw)] += raw
    peak = float(np.max(np.abs(bed))) or 1.0
    return bed / peak * 0.89


def measure_lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    I = None
    for ln in r.stderr.splitlines():
        ln = ln.strip()
        if ln.startswith("I:") and "LUFS" in ln:
            I = float(ln.split("I:")[1].split("LUFS")[0])
    return I


def event_times(beats, intro_end, outro_t0):
    """Resolve each anchor to (moment, first_word_time or None)."""
    by_tag = {b["tag"]: b for b in beats}
    out = []
    for anchor, sid, deficit in EVENTS:
        if anchor == "intro":
            out.append((anchor, sid, deficit, intro_end, intro_end))
        elif anchor == "outro_start":
            out.append((anchor, sid, deficit, outro_t0, outro_t0 + VO_AT))
        elif anchor == "outro_fade":
            out.append((anchor, sid, deficit, outro_t0 + FADE_AT, None))
        else:
            b = by_tag[anchor]
            out.append((anchor, sid, deficit, b["t0"], b["a0"]))
    return out


def mix_sfx(bed, events, voice_lufs, sr=SR):
    """Place each sound so its sync point meets its moment; gain from its own loudness."""
    rep = []
    for anchor, sid, deficit, moment, first_word in events:
        s = SOUNDS[sid]
        gain_db = voice_lufs - deficit - s["level"]["lufs"]
        g = 10.0 ** (gain_db / 20.0)
        x = decode_any(os.path.join(SFX_ROOT, s["file"])) * g
        start = moment - s["sync"]["at"]
        trim = 0
        if start < 0:
            trim = int(round(-start * sr))
            x = x[trim:]
            start = 0.0
        s0 = int(round(start * sr))
        seg = x[: max(0, len(bed) - s0)]
        bed[s0:s0 + len(seg)] += seg
        pk = float(np.max(np.abs(seg))) if len(seg) else 0.0
        row = {"anchor": anchor, "sound": sid, "moment": round(moment, 3),
               "start": round(start, 3), "gain_db": round(gain_db, 1),
               "peak_dbfs": round(20 * math.log10(pk) if pk > 0 else -99, 1),
               "sync_at": s["sync"]["at"], "meets": s["sync"]["meets"],
               "dur": s["duration"], "lufs_in_mix": round(s["level"]["lufs"] + gain_db, 1),
               "deficit_target": deficit, "trimmed_s": round(trim / sr, 3)}
        if first_word is not None:
            fw = int(round((first_word - start) * sr))
            if 0 <= fw < len(seg):
                tail = float(np.max(np.abs(seg[fw:]))) if fw < len(seg) else 0.0
                row["tail_at_first_word_db"] = round(20 * math.log10(tail / pk) if (pk > 0 and tail > 0) else -99, 1)
                row["tail_end"] = round(start + len(seg) / sr, 3)
                row["ends_before_first_word_s"] = round(first_word - (start + len(seg) / sr), 3)
                row["first_word"] = round(first_word, 3)
            else:
                row["tail_at_first_word_db"] = None
        rep.append(row)
    return bed, rep


def write_wav(bed, path):
    np.clip(bed, -1.0, 1.0)
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((bed * 32767).astype(np.int16).tobytes())
    w.close()


def build(beats, total, intro_end, outro_t0, with_sfx=True, tmp_voice="/tmp/voice_bed.wav"):
    bed = build_voice_bed(beats, total, OUTRO_LINE, outro_t0)
    write_wav(bed, tmp_voice)
    vl = measure_lufs(tmp_voice)
    vpeak = 20 * math.log10(float(np.max(np.abs(bed))))
    rep = []
    if with_sfx:
        ev = event_times(beats, intro_end, outro_t0)
        bed, rep = mix_sfx(bed, ev, vl)
    return bed, {"voice_lufs": vl, "voice_peak_dbfs": round(vpeak, 1),
                 "final_peak_dbfs": round(20 * math.log10(float(np.max(np.abs(bed)))), 1),
                 "events": rep}
