#!/usr/bin/env python3
"""
FAQEER KI SADA — THE CALL OF THE FAQEER
Assembles the claymation short film:
  - title card + 8 claymation scenes
  - stepped (12fps, "on twos") handheld camera moves with per-shot crops/zooms
  - full Urdu narration track + procedural marketplace ambience
  - 24fps H.264 vertical 1080x1920 with AAC audio
"""
import math
import os
import re
import subprocess
import wave

import numpy as np
from PIL import Image
import imageio.v2 as imageio
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root
BASE = os.path.join(ROOT, "faqeer")
OUT = os.path.join(BASE, "faqeer_ki_sada_final.mp4")
SILENT = os.path.join(BASE, "build_video.mp4")
WAV = os.path.join(BASE, "audio", "master.wav")

SR = 44100
FPS_U = 12          # animation grid (shot on twos)
FPS_C = 24          # container fps
OW, OH = 1080, 1920

SCENES = [
    ("scenes/s1_call.png",      "audio/a1.mp3", (0.50, 0.46), (1.02, 1.14)),
    ("scenes/s2_mercy.png",     "audio/a2.mp3", (0.50, 0.34), (1.04, 1.18)),
    ("scenes/s3_freedom.png",   "audio/a3.mp3", (0.50, 0.38), (1.00, 1.16)),
    ("scenes/s4_oppressed.png", "audio/a4.mp3", (0.50, 0.46), (1.02, 1.12)),
    ("scenes/s5_justice.png",   "audio/a5.mp3", (0.50, 0.40), (1.03, 1.15)),
    ("scenes/s6_beiat.png",     "audio/a6.mp3", (0.50, 0.34), (1.05, 1.20)),
    ("scenes/s7_climax.png",    "audio/a7.mp3", (0.50, 0.42), (1.06, 1.22)),
    ("scenes/s8_ending.png",    "audio/a8.mp3", (0.50, 0.40), (1.02, 1.10)),
]

TITLE = os.path.join(BASE, "title.png")
TITLE_FRAMES = 72          # 6 s
NARR_DELAY_FRAMES = 12     # narration starts 1.0 s into a scene
FADE_OUT_FRAMES = 18       # 1.5 s final fade to black


def audio_duration(path):
    r = subprocess.run([FF, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    h, mn, s = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(s)


# ---------------------------------------------------------------- timeline --
plan = []
for img_rel, aud_rel, (bx, by), (z0, z1) in SCENES:
    d = audio_duration(os.path.join(BASE, aud_rel))
    narr_f = math.ceil(d * FPS_U)
    scene_f = max(narr_f + 30, 96)                 # >= 2.5 s tail, >= 8 s
    if aud_rel.endswith("a8.mp3"):
        scene_f = max(scene_f, 120)                # longer quiet hold at end
    plan.append(dict(img=img_rel, aud=aud_rel, bx=bx, by=by, z0=z0, z1=z1,
                     narr_dur=d, frames=scene_f, subshots=0))

total_frames = TITLE_FRAMES + sum(p["frames"] for p in plan)
total_secs = total_frames / FPS_U
print(f"timeline: {total_secs:.2f}s  ({total_frames} unique frames)")

# sub-shot counts (a cut every ~3.3 s)
for p in plan:
    p["subshots"] = max(4, min(7, round(p["frames"] / FPS_U / 3.3)))

# scene start times (frames) and narration starts (seconds)
t0 = TITLE_FRAMES
for p in plan:
    p["start_f"] = t0
    p["narr_start_s"] = (t0 + NARR_DELAY_FRAMES) / FPS_U
    t0 += p["frames"]

# ---------------------------------------------------------------- ambience --
print("synthesising marketplace ambience ...")
N = int((total_secs + 1.5) * SR)
rng = np.random.default_rng(11)
t_axis = np.arange(N) / SR

def shaped_noise(beta):          # beta=1 pink, 2 brown
    w = rng.standard_normal(N)
    Wf = np.fft.rfft(w)
    f = np.fft.rfftfreq(N, 1 / SR)
    Hf = 1.0 / np.maximum(f, 1.0) ** (beta / 2)
    x = np.fft.irfft(Wf * Hf, n=N)
    return x / (np.max(np.abs(x)) + 1e-9)

def bandshape(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(N, 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float)
    m = np.convolve(m, np.ones(48) / 48, mode="same")   # soft edges
    return np.fft.irfft(X * m, n=N)

def slow_env(rate, lo, hi, smooth=3.0):
    n = int(N / SR * rate)
    w = rng.standard_normal(n)
    w = np.convolve(w, np.ones(int(smooth * rate)) / int(smooth * rate), mode="same")
    w = w / (np.max(np.abs(w)) + 1e-9) * 0.5 + 0.5
    return np.interp(t_axis, np.arange(n) / rate, np.clip(w, lo, hi))

def add_event(buf, start, sig, gain, pan=0.0):
    i0 = int(start * SR)
    if i0 >= N:
        return
    seg = sig[: N - i0]
    l = gain * np.sqrt(0.5 * (1 - pan))
    r = gain * np.sqrt(0.5 * (1 + pan))
    buf[i0:i0 + len(seg), 0] += seg * l
    buf[i0:i0 + len(seg), 1] += seg * r

mono = np.zeros(N)      # base layers (wind / hum / murmur)
ev = np.zeros((N, 2))   # panned discrete events

# wind (brown, slow gusts) + room hum + distant murmur
wind = shaped_noise(2.0) * slow_env(2, 0.25, 1.0) * 0.030
hum = shaped_noise(1.0) * 0.020
murmur_src = shaped_noise(1.2)
murmur = bandshape(murmur_src, 180, 900) * slow_env(1.5, 0.2, 1.0) * 0.026
mono += wind + hum + murmur

# bicycle bells
def bell(freq, dur=1.3):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 5.5)
         + 0.45 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt * 8.0)
         + 0.2 * np.sin(2 * np.pi * freq * 5.4 * tt) * np.exp(-tt * 11.0))
    return s / (np.max(np.abs(s)) + 1e-9)

for k, st in enumerate(sorted(rng.choice(np.arange(4, total_secs - 3), size=6, replace=False))):
    add_event(ev,
              float(st) + rng.uniform(0, 0.4),
              bell(rng.uniform(1700, 2400)), 0.045, pan=float(rng.uniform(-0.7, 0.7)))

# motorcycle passes (approach -> depart, pitch falls)
def motorcycle(dur=3.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = np.minimum(tt / 1.2, 1.0) * np.minimum((dur - tt) / 1.4, 1.0)
    env = np.clip(env, 0, 1) ** 1.4
    rum_f = 78 * np.exp(-tt * 0.16) + 46
    rumble = np.sin(2 * np.pi * np.cumsum(rum_f) / SR)
    nz = rng.standard_normal(n)
    # sweeping time-varying one-pole low-pass (doppler-ish darkening)
    cut = 520 * np.exp(-tt * 0.30) + 150
    out = np.zeros(n)
    lp = 0.0
    for i in range(n):
        a = min(0.95, cut[i] / SR * 2 * np.pi)
        lp += a * (nz[i] - lp)
        out[i] = lp
    s = (out * 1.6 + 0.5 * rumble) * env
    return s / (np.max(np.abs(s)) + 1e-9)

for st in [9.5, 47.0, 96.0]:
    add_event(ev, st + rng.uniform(-1, 1), motorcycle(), 0.085,
              pan=float(rng.choice([-0.6, 0.6])))

# footsteps
def step():
    n = int(0.09 * SR)
    tt = np.arange(n) / SR
    s = rng.standard_normal(n) * np.exp(-tt * 60)
    S = np.fft.rfft(s)
    f = np.fft.rfftfreq(n, 1 / SR)
    S *= np.exp(-((f - 900) / 700) ** 2)
    s = np.fft.irfft(S, n=n)
    s += 0.4 * np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 45)
    return s / (np.max(np.abs(s)) + 1e-9)

for st in sorted(rng.choice(np.arange(3, total_secs - 8), size=4, replace=False)):
    tt = float(st)
    for i in range(rng.integers(6, 10)):
        add_event(ev, tt, step(), 0.030, pan=0.25 * float(rng.uniform(-1, 1)))
        tt += float(rng.uniform(0.38, 0.5))

# stick taps at narration starts
def tap():
    n = int(0.14 * SR)
    tt = np.arange(n) / SR
    s = rng.standard_normal(n) * np.exp(-tt * 90)
    S = np.fft.rfft(s)
    f = np.fft.rfftfreq(n, 1 / SR)
    S *= np.exp(-((f - 500) / 400) ** 2)
    s = np.fft.irfft(S, n=n)
    s += 0.5 * np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 55)
    return s / (np.max(np.abs(s)) + 1e-9)

for p in plan:
    add_event(ev, p["narr_start_s"] - 0.25, tap(), 0.040, pan=-0.15)

# distant birds
def chirp():
    n = int(0.45 * SR)
    tt = np.arange(n) / SR
    f = 2600 + 500 * np.sin(2 * np.pi * 9 * tt) - 400 * tt
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
    return s / (np.max(np.abs(s)) + 1e-9)

for st in sorted(rng.choice(np.arange(6, total_secs - 4), size=3, replace=False)):
    add_event(ev, float(st), chirp(), 0.016, pan=float(rng.uniform(-0.8, 0.8)))

# gentle fade-in / fade-out of ambience
fi = int(2.0 * SR)
mono[:fi] *= np.linspace(0, 1, fi) ** 2
fo = int(2.5 * SR)
mono[-fo:] *= np.linspace(1, 0, fo) ** 2

# ---------------------------------------------------------------- narration --
print("loading narration ...")
narr = np.zeros((N, 2))
for p in plan:
    path = os.path.join(BASE, p["aud"])
    raw = subprocess.run(
        [FF, "-v", "quiet", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
         "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    x /= (np.max(np.abs(x)) + 1e-9)
    x *= 0.80
    fade = int(0.03 * SR)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    i0 = int(p["narr_start_s"] * SR)
    i1 = min(i0 + len(x), N)
    narr[i0:i1, 0] += x[: i1 - i0]
    narr[i0:i1, 1] += x[: i1 - i0]

# ambience: base widened (Haas) + panned events
amb = ev
d = int(0.008 * SR)
amb[:, 0] += mono
amb[d:, 1] += mono[:-d]
amb[:d, 1] += mono[:d]

mix = narr * 1.0 + amb
peak = np.max(np.abs(mix))
if peak > 0.95:
    mix *= 0.95 / peak
print("master peak:", round(float(np.max(np.abs(mix))), 3))

with wave.open(WAV, "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("master wav written")

# ------------------------------------------------------------------- video --
print("loading frames ...")
title_img = Image.open(TITLE).convert("RGB")
imgs = [Image.open(os.path.join(BASE, p["img"])).convert("RGB") for p in plan]
for p, im in zip(plan, imgs):
    p["W"], p["H"] = im.size
    print(f"  {p['img']}: {im.size}")

def ease(u):
    return u * u * (3 - 2 * u)

def scene_params(p, j, u, tq, speak):
    """crop params for sub-shot j at local progress u (0..1)."""
    r = np.random.default_rng(hash(p["img"]) % (2**32) + j)
    zj0 = p["z0"] + (p["z1"] - p["z0"]) * r.uniform(0, 0.55)
    zj1 = p["z0"] + (p["z1"] - p["z0"]) * r.uniform(0.45, 1.0)
    z = zj0 + (zj1 - zj0) * ease(u)
    if speak > 0:
        z += 0.008 * math.sin(2 * math.pi * 0.55 * tq) * speak
    # continuous drift across the whole scene
    T = p["frames"] / FPS_U
    ts = j * 3.3 + u * (p["frames"] / FPS_U / p["subshots"])
    dx = 0.030 * (ts / T - 0.5) * 2 * r.uniform(-1, 1) * 0.5
    dy = 0.020 * (ts / T - 0.5) * 2 * r.uniform(-1, 1) * 0.5
    # handheld wander
    wx = (0.009 * math.sin(2 * math.pi * tq / 7.3 + r.uniform(0, 6.28))
          + 0.006 * math.sin(2 * math.pi * tq / 3.7 + r.uniform(0, 6.28)))
    wy = (0.008 * math.sin(2 * math.pi * tq / 6.1 + r.uniform(0, 6.28))
          + 0.005 * math.sin(2 * math.pi * tq / 3.1 + r.uniform(0, 6.28)))
    cx = (p["bx"] + dx + wx) * p["W"]
    cy = (p["by"] + dy + wy) * p["H"]
    return z, cx, cy

writer = imageio.get_writer(
    SILENT, fps=FPS_C, codec="libx264", quality=8,
    pixelformat="yuv420p", macro_block_size=2)

print("rendering frames ...")
n_written = 0
for k in range(total_frames):
    tq = math.floor(k * FPS_U / FPS_C) / FPS_U      # quantised time (on twos)
    frame = None

    if k < TITLE_FRAMES:
        u = k / TITLE_FRAMES
        z = 1.0 + 0.05 * u
        W, H = title_img.size
        cw, ch = W / z, H / z
        left = (W - cw) / 2
        top = (H - ch) * 0.42
        c = title_img.crop((int(left), int(top), int(left + cw), int(top + ch)))
        c = c.resize((OW, OH), Image.BICUBIC)
        a = np.asarray(c).astype(np.float32)
        # fade in (1.2 s) and out (1.0 s)
        if u < 0.2:
            a *= ease(u / 0.2)
        elif u > 1 - 1.0 / (TITLE_FRAMES / FPS_U):
            a *= ease((1 - u) * (TITLE_FRAMES / FPS_U) / 1.0)
        frame = a
    else:
        # locate scene
        kk = k - TITLE_FRAMES
        si = 0
        acc = 0
        for idx, p in enumerate(plan):
            if kk < acc + p["frames"]:
                si = idx
                break
            acc += p["frames"]
        p = plan[si]
        local = kk - acc                              # frame inside scene
        lf = local / FPS_U                            # seconds inside scene
        nsub = p["subshots"]
        sub_len = p["frames"] / nsub
        j = min(int(local / sub_len), nsub - 1)
        u = (local - j * sub_len) / sub_len
        speak = 0.0
        ns = p["narr_start_s"] - p["start_f"] / FPS_U
        ne = ns + p["narr_dur"]
        if ns - 0.25 <= lf <= ne + 0.25:
            ramp = min((lf - (ns - 0.25)) / 0.5, ((ne + 0.25) - lf) / 0.5, 1.0)
            speak = max(0.0, ramp)
        z, cx, cy = scene_params(p, j, u, tq, speak)
        W, H = p["W"], p["H"]
        cw, ch = W / z, H / z
        left = min(max(cx - cw / 2, 0), W - cw)
        top = min(max(cy - ch / 2, 0), H - ch)
        c = imgs[si].crop((int(left), int(top), int(left + cw), int(top + ch)))
        c = c.resize((OW, OH), Image.BICUBIC)
        a = np.asarray(c).astype(np.float32)
        # final fade to black
        rem = total_frames - 1 - k
        if rem < FADE_OUT_FRAMES:
            a *= ease(rem / FADE_OUT_FRAMES)
        frame = a

    f8 = np.clip(frame, 0, 255).astype(np.uint8)
    writer.append_data(f8)     # held twice -> 24 fps container, on twos
    writer.append_data(f8)
    n_written += 1
    if k % 200 == 0:
        print(f"  frame {k}/{total_frames}")

writer.close()
print(f"rendered {n_written} unique frames -> {SILENT}")

# --------------------------------------------------------------------- mux --
print("muxing audio ...")
subprocess.run(
    [FF, "-y", "-v", "error", "-i", SILENT, "-i", WAV,
     "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
     OUT],
    check=True)
os.remove(SILENT)
print("DONE ->", OUT)
