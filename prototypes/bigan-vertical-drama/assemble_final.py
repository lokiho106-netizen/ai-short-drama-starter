import json
import math
import os
import subprocess
import sys
import wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))
FINAL_MP4 = os.path.join(OUT_DIR, "bigan_taoxin_final.mp4")

W, H = 1080, 1920
FPS = 30
SR = 44100
WHIP_FRAMES = 6

FONT_PATH = os.environ.get("CAPTION_FONT_PATH", r"C:\Windows\Fonts\msyhbd.ttc")

SHOT_DEFS = [
    {"id": "shot1", "video": "clip1_palace.mp4", "vo": "shot1_vo.mp3", "meta": "shot1_vo.json"},
    {"id": "shot2", "video": "clip2_daji_zhou.mp4", "vo": "shot2_vo.mp3", "meta": "shot2_vo.json"},
    {"id": "shot3", "video": "clip3_market.mp4", "vo": "shot3_vo.mp3", "meta": "shot3_vo.json"},
    {"id": "shot4", "video": "clip4_twist.mp4", "vo": "shot4_vo.mp3", "meta": "shot4_vo.json"},
]


def ensure_ffmpeg_on_path():
    extra = os.environ.get("FFMPEG_BIN_DIR", "")
    if extra and extra not in os.environ.get("PATH", ""):
        os.environ["PATH"] = extra + os.pathsep + os.environ.get("PATH", "")


def read_mp3_pcm(path: str, sr: int = SR) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(sr), "pipe:1"
    ]
    out = subprocess.check_output(cmd)
    return np.frombuffer(out, dtype=np.float32).copy()


def load_video_frames(path: str) -> tuple[list[np.ndarray], float]:
    cap = cv2.VideoCapture(path)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        # Scale & center-crop to exact 1080x1920
        sh, sw = rgb.shape[:2]
        scale = max(W / sw, H / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        resized = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        x0 = (nw - W) // 2
        y0 = (nh - H) // 2
        cropped = resized[y0:y0 + H, x0:x0 + W]
        frames.append(cropped)
    cap.release()
    return frames, src_fps


def resample_clip(frames: list[np.ndarray], target_frames: int) -> list[np.ndarray]:
    n = len(frames)
    if n == 0:
        raise RuntimeError("Empty video clip")
    if target_frames <= 1:
        return [frames[0]]
    out = []
    for i in range(target_frames):
        pos = i * (n - 1) / (target_frames - 1)
        idx = int(round(pos))
        idx = max(0, min(n - 1, idx))
        out.append(frames[idx])
    return out


def zoom_blur_frame(img: np.ndarray, zoom: float, blur_px: float, shift_x: int = 0) -> np.ndarray:
    h, w = img.shape[:2]
    if zoom > 1.001:
        cw = int(round(w / zoom))
        ch = int(round(h / zoom))
        cx = w // 2 + shift_x
        cy = h // 2
        x0 = max(0, min(w - cw, cx - cw // 2))
        y0 = max(0, min(h - ch, cy - ch // 2))
        crop = img[y0:y0 + ch, x0:x0 + cw]
        res = cv2.resize(crop, (w, h), interpolation=cv2.INTER_LINEAR)
    else:
        res = img.copy()
    if blur_px >= 1.0:
        k = int(blur_px) * 2 + 1
        # Directional motion-whip kernel (slight diagonal horizontal blur)
        kernel = np.zeros((k, k), dtype=np.float32)
        kernel[k // 2, :] = 1.0 / k
        res = cv2.filter2D(res, -1, kernel)
    return res


def build_vignette_mask(w: int, h: int) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.5) / (h * 0.5)
    r2 = nx * nx + ny * ny
    vig = 1.0 - 0.18 * np.clip(r2 - 0.35, 0.0, 1.5)
    return np.clip(vig, 0.72, 1.0)[:, :, None]


def build_mottle_field(w: int, h: int) -> np.ndarray:
    rng = np.random.default_rng(42)
    small = rng.normal(0.0, 1.0, (h // 32, w // 32)).astype(np.float32)
    field = cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
    field = cv2.GaussianBlur(field, (51, 51), 16.0)
    field = field / (np.max(np.abs(field)) + 1e-6)
    return field


VIG_MASK = build_vignette_mask(W, H)
MOTTLE = build_mottle_field(W, H)


def cel_post_process(rgb: np.ndarray, frame_idx: int) -> np.ndarray:
    """
    Step 7 from prompt:
    - Slight ink soften + pale unsharp rim (radius 5, ~50% strength)
    - Subtle chroma blur > luma + 2px RGB channel offset
    - Slow drifting mottling, warm lift, lifted deep-brown blacks, light vignette, fine luma-only grain
    """
    # 1. Soften slightly then unsharp mask for subtle vintage cel halo
    soft = cv2.GaussianBlur(rgb, (3, 3), 0.7)
    blur5 = cv2.GaussianBlur(soft, (11, 11), 3.0)
    sharp = np.clip(soft.astype(np.float32) * 1.45 - blur5.astype(np.float32) * 0.45, 0, 255).astype(np.uint8)

    # 2. Chroma slightly softer than luma (YCrCb)
    ycrcb = cv2.cvtColor(sharp, cv2.COLOR_RGB2YCrCb)
    ycrcb[:, :, 1] = cv2.GaussianBlur(ycrcb[:, :, 1], (5, 5), 1.4)
    ycrcb[:, :, 2] = cv2.GaussianBlur(ycrcb[:, :, 2], (5, 5), 1.4)
    out = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2RGB).astype(np.float32)

    # 3. Subtle ~2px color channel registration offset (R right +1, B left -1)
    r_ch = np.roll(out[:, :, 0], 1, axis=1)
    b_ch = np.roll(out[:, :, 2], -1, axis=1)
    out[:, :, 0] = r_ch
    out[:, :, 2] = b_ch

    # 4. Warm tone + lifted deep-brown blacks (#140c09)
    out[:, :, 0] = out[:, :, 0] * 0.96 + 12.0  # warm R lift
    out[:, :, 1] = out[:, :, 1] * 0.95 + 8.0   # slight G lift
    out[:, :, 2] = out[:, :, 2] * 0.93 + 6.0   # subtle B shadow lift

    # 5. Slowly drifting cel mottling
    shift_x = int(frame_idx * 1.2) % W
    shift_y = int(frame_idx * 0.5) % H
    m = np.roll(np.roll(MOTTLE, shift_x, axis=1), shift_y, axis=0)
    out *= (1.0 + 0.022 * m[:, :, None])

    # 6. Light vignette
    out *= VIG_MASK

    # 7. Fine luminance-only film grain (subtle vintage cel texture, clean x264 compression)
    rng = np.random.default_rng(10000 + frame_idx)
    grain = rng.normal(0.0, 1.5, (H // 2, W // 2)).astype(np.float32)
    grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_NEAREST)
    out += grain[:, :, None]

    return np.clip(out, 0, 255).astype(np.uint8)


SHOT_PHRASES = {
    "shot1": [
        ("朝歌大殿里", "朝歌大殿里"),
        ("老臣比干", "老臣比干"),
        ("亲手把心", "亲手把心"),
        ("放进铜盆", "放进铜盆"),
        ("这一切", "这一切"),
        ("源于一柱香前", "源于一柱香前"),
    ],
    "shot2": [
        ("妲己捂胸", "妲己捂胸"),
        ("倒在玉阶", "倒在玉阶"),
        ("说唯有", "说唯有"),
        ("七窍玲珑心", "七窍玲珑心"),
        ("能救命", "能救命"),
        ("纣王大笑亮刀", "纣王大笑亮刀"),
        ("要亲眼数", "要亲眼数"),
        ("圣人的心", "圣人的心"),
    ],
    "shot3": [
        ("比干吞符不死", "比干吞符不死"),
        ("捂胸策马", "捂胸策马"),
        ("冲出城门", "冲出城门"),
        ("菜摊老妇", "菜摊老妇"),
        ("甩着空心菜", "甩着空心菜"),
        ("他急问", "他急问"),
        ("人无心能活吗？", "人无心能活吗"),
    ],
    "shot4": [
        ("老妇头也不抬", "老妇头也不抬"),
        ("人无心，即死！", "人无心即死"),
        ("王刀没杀死的", "王刀没杀死的"),
        ("忠臣", "忠臣"),
        ("倒在了菜摊前", "倒在了菜摊前"),
    ],
}


def chunk_words_for_captions(shot_id: str, boundaries: list[dict], shot_start_s: float, vo_lead_s: float) -> list[dict]:
    """Align hand-curated natural Chinese phrases to exact edge-tts character timestamps."""
    # Expand word boundaries into per-character (char, start_s, end_s) timeline
    char_spans = []
    for b in boundaries:
        w = b["text"].strip()
        if not w:
            continue
        ws = shot_start_s + vo_lead_s + b["offset_s"]
        we = ws + b["duration_s"]
        n = len(w)
        for idx, ch in enumerate(w):
            cs = ws + (we - ws) * (idx / n)
            ce = ws + (we - ws) * ((idx + 1) / n)
            char_spans.append((ch, cs, ce))

    joined = "".join(c[0] for c in char_spans)
    chunks = []
    cursor = 0
    for display_txt, match_key in SHOT_PHRASES[shot_id]:
        pos = joined.find(match_key, cursor)
        if pos == -1:
            # fallback sequential advance
            pos = min(cursor, max(0, len(char_spans) - 1))
            end_pos = min(len(char_spans), pos + len(match_key))
        else:
            end_pos = pos + len(match_key)
        if pos < len(char_spans) and end_pos > pos:
            st = char_spans[pos][1]
            en = char_spans[end_pos - 1][2]
            chunks.append({"text": display_txt, "start": st, "end": max(en, st + 0.32)})
            cursor = end_pos

    # Extend last phrase slightly for dramatic readability, keep zero overlap
    if chunks:
        chunks[-1]["end"] += 0.25
    for i in range(len(chunks) - 1):
        if chunks[i]["end"] > chunks[i + 1]["start"] - 0.03:
            chunks[i]["end"] = max(chunks[i]["start"] + 0.20, chunks[i + 1]["start"] - 0.03)
    return chunks


def draw_caption_overlay(frame: np.ndarray, t: float, chunks: list[dict], font_cap, font_title_big, font_title_sub) -> np.ndarray:
    active = None
    for c in chunks:
        if c["start"] <= t <= c["end"]:
            active = c
            break
    show_title = (0.15 <= t <= 2.45)
    if active is None and not show_title:
        return frame

    base = Image.fromarray(frame).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Opening top hook title badge (clear of faces in Shot 1 cobalt wall area)
    if show_title:
        alpha = 1.0
        if t < 0.35:
            alpha = (t - 0.15) / 0.20
        elif t > 2.05:
            alpha = max(0.0, (2.45 - t) / 0.40)
        a_u8 = int(255 * np.clip(alpha, 0.0, 1.0))
        title1 = "比干掏心"
        title2 = "七窍玲珑心"
        bb1 = draw.textbbox((0, 0), title1, font=font_title_big, stroke_width=9)
        tw1 = bb1[2] - bb1[0]
        x1 = (W - tw1) // 2
        y1 = 155
        draw.text((x1 + 5, y1 + 6), title1, font=font_title_big, fill=(23, 11, 8, int(a_u8 * 0.75)))
        draw.text((x1, y1), title1, font=font_title_big, fill=(255, 226, 26, a_u8),
                  stroke_width=9, stroke_fill=(23, 11, 8, a_u8))

        bb2 = draw.textbbox((0, 0), title2, font=font_title_sub, stroke_width=6)
        tw2 = bb2[2] - bb2[0]
        x2 = (W - tw2) // 2
        y2 = 275
        draw.text((x2, y2), title2, font=font_title_sub, fill=(255, 245, 214, a_u8),
                  stroke_width=6, stroke_fill=(23, 11, 8, a_u8))

    # Active bold #ffe21a yellow caption (dim for first 3 frames, then full brightness!)
    if active is not None:
        age_frames = int(round((t - active["start"]) * FPS))
        if age_frames < 3:
            dim_factors = [0.55, 0.74, 0.90]
            bright = dim_factors[max(0, age_frames)]
            alpha_f = 0.72 + 0.09 * age_frames
        else:
            bright = 1.0
            alpha_f = 1.0
        fill_col = (
            int(255 * bright),
            int(226 * bright),
            int(26 * bright),
            int(255 * alpha_f),
        )
        stroke_col = (23, 11, 8, int(255 * alpha_f))
        shadow_col = (23, 11, 8, int(190 * alpha_f))

        txt = active["text"]
        bb = draw.textbbox((0, 0), txt, font=font_cap, stroke_width=11)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx = (W - tw) // 2
        cy = 1665  # lower safe zone, clear of faces and hands across all 4 shots
        draw.text((cx + 5, cy + 7), txt, font=font_cap, fill=shadow_col)
        draw.text((cx, cy), txt, font=font_cap, fill=fill_col, stroke_width=11, stroke_fill=stroke_col)

    out = Image.alpha_composite(base, overlay).convert("RGB")
    return np.array(out)


# -------- Synthesized Dramatic SFX (44.1kHz mono float32) --------

def sfx_whoosh(dur: float = 0.28) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n).astype(np.float32)
    # Band-swept swoosh envelope
    env = np.sin(np.pi * t / dur) ** 1.6
    # Simple moving average lowpass sweep
    k = 18
    smooth = np.convolve(noise, np.ones(k, dtype=np.float32) / k, mode="same")
    tone = 0.25 * np.sin(2 * np.pi * (160 + 520 * (t / dur)) * t)
    return ((smooth * 0.9 + tone) * env * 0.42).astype(np.float32)


def sfx_gong(dur: float = 2.0, base_freq: float = 92.0, amp: float = 0.35) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = (
        0.55 * np.sin(2 * np.pi * base_freq * t)
        + 0.30 * np.sin(2 * np.pi * (base_freq * 1.49) * t)
        + 0.18 * np.sin(2 * np.pi * (base_freq * 2.31) * t)
        + 0.10 * np.sin(2 * np.pi * (base_freq * 3.17) * t)
    )
    attack = np.clip(t / 0.015, 0.0, 1.0)
    decay = np.exp(-2.1 * t)
    return (sig * attack * decay * amp).astype(np.float32)


def sfx_blade_chime(dur: float = 0.55) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = (
        0.5 * np.sin(2 * np.pi * 2450 * t)
        + 0.35 * np.sin(2 * np.pi * 3870 * t)
        + 0.20 * np.sin(2 * np.pi * 5120 * t)
    )
    env = np.clip(t / 0.008, 0.0, 1.0) * np.exp(-7.5 * t)
    return (sig * env * 0.24).astype(np.float32)


def sfx_shock_sting(dur: float = 0.95) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    # Tense dissonant tritone sting + sub thud
    sub = np.sin(2 * np.pi * (110 * np.exp(-4.5 * t) + 38) * t) * np.exp(-4.0 * t)
    sting = (
        0.4 * np.sin(2 * np.pi * 440 * t)
        + 0.4 * np.sin(2 * np.pi * 622.25 * t)  # tritone
        + 0.25 * np.sin(2 * np.pi * 880 * t)
    ) * np.exp(-3.2 * t)
    env = np.clip(t / 0.01, 0.0, 1.0)
    return ((sub * 0.55 + sting * 0.32) * env * 0.45).astype(np.float32)


def sfx_drum_hit(dur: float = 0.35) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 140 * np.exp(-12 * t) + 52
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return (np.sin(phase) * np.exp(-9.5 * t) * 0.36).astype(np.float32)


def mix_at(buf: np.ndarray, sig: np.ndarray, t_sec: float):
    idx = int(round(t_sec * SR))
    if idx < 0:
        sig = sig[-idx:]
        idx = 0
    end = min(len(buf), idx + len(sig))
    if idx < end:
        buf[idx:end] += sig[:end - idx]


def build_tension_bed(total_s: float) -> np.ndarray:
    n = int(round(total_s * SR))
    t = np.linspace(0, total_s, n, endpoint=False)
    # Subtle warm pentatonic/ancient low drone (D2 + A2)
    bed = (
        0.55 * np.sin(2 * np.pi * 73.42 * t)
        + 0.30 * np.sin(2 * np.pi * 110.0 * t)
        + 0.15 * np.sin(2 * np.pi * 146.83 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t))
    )
    fade_in = np.clip(t / 0.6, 0.0, 1.0)
    fade_out = np.clip((total_s - t) / 1.0, 0.0, 1.0)
    return (bed * fade_in * fade_out * 0.055).astype(np.float32)


def main():
    ensure_ffmpeg_on_path()
    font_cap = ImageFont.truetype(FONT_PATH, 88)
    font_title_big = ImageFont.truetype(FONT_PATH, 104)
    font_title_sub = ImageFont.truetype(FONT_PATH, 52)

    loaded_shots = []
    for s in SHOT_DEFS:
        vpath = os.path.join(OUT_DIR, s["video"])
        vopath = os.path.join(OUT_DIR, s["vo"])
        mpath = os.path.join(OUT_DIR, s["meta"])
        with open(mpath, "r", encoding="utf-8") as f:
            meta = json.load(f)
        frames, src_fps = load_video_frames(vpath)
        vo_pcm = read_mp3_pcm(vopath, SR)
        vo_lead = 0.16
        # Shot duration fits exact narration + breathing beat (minimum 5.4s, max 6.4s)
        dur_s = max(5.45, min(6.50, meta["speech_end"] + vo_lead + 0.38))
        n_frames = int(round(dur_s * FPS))
        resampled = resample_clip(frames, n_frames)
        print(f"[{s['id']}] src_frames={len(frames)}@{src_fps:.1f}fps | vo_end={meta['speech_end']:.2f}s | target={dur_s:.2f}s ({n_frames}f)", flush=True)
        loaded_shots.append({
            "id": s["id"],
            "frames": resampled,
            "dur_s": n_frames / FPS,
            "n_frames": n_frames,
            "vo_pcm": vo_pcm,
            "vo_lead": vo_lead,
            "meta": meta,
        })

    # Compute exact shot start times accounting for WHIP_FRAMES overlap
    shot_starts_f = []
    cur_f = 0
    for i, sh in enumerate(loaded_shots):
        shot_starts_f.append(cur_f)
        if i < len(loaded_shots) - 1:
            cur_f += sh["n_frames"] - WHIP_FRAMES
        else:
            cur_f += sh["n_frames"]
    total_frames = cur_f
    total_s = total_frames / FPS
    print(f"[TIMELINE] total_frames={total_frames} | total_s={total_s:.2f}s | starts={[round(f/FPS, 2) for f in shot_starts_f]}", flush=True)

    # Assemble caption chunks across all shots
    all_chunks = []
    for i, sh in enumerate(loaded_shots):
        all_chunks.extend(chunk_words_for_captions(sh["id"], sh["meta"]["boundaries"], shot_starts_f[i] / FPS, sh["vo_lead"]))
    with open(os.path.join(OUT_DIR, "captions_timeline.json"), "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)
    print(f"[CAPTIONS] generated {len(all_chunks)} bold yellow caption chunks", flush=True)

    # Build mixed audio WAV (44.1kHz stereo)
    audio_mono = build_tension_bed(total_s)

    # Voiceover tracks (clear foreground)
    for i, sh in enumerate(loaded_shots):
        vo = sh["vo_pcm"]
        peak = np.max(np.abs(vo)) + 1e-6
        vo_norm = vo * (0.86 / peak)
        mix_at(audio_mono, vo_norm, shot_starts_f[i] / FPS + sh["vo_lead"])

    # Dramatic aligned SFX (~8 events per 10s cadence: gong, whips, drums, blade chime, shock sting)
    mix_at(audio_mono, sfx_gong(2.2, 88.0, 0.28), 0.02)
    mix_at(audio_mono, sfx_drum_hit(0.35), 2.55)
    # Cut 1 -> 2 whip
    t_cut12 = shot_starts_f[1] / FPS
    mix_at(audio_mono, sfx_whoosh(0.28), t_cut12 - 0.06)
    mix_at(audio_mono, sfx_drum_hit(0.32), t_cut12 + 0.05)
    mix_at(audio_mono, sfx_blade_chime(0.55), t_cut12 + 2.75)  # King Zhou raises dagger
    # Cut 2 -> 3 whip
    t_cut23 = shot_starts_f[2] / FPS
    mix_at(audio_mono, sfx_whoosh(0.28), t_cut23 - 0.06)
    mix_at(audio_mono, sfx_drum_hit(0.28), t_cut23 + 0.15)
    mix_at(audio_mono, sfx_drum_hit(0.24), t_cut23 + 0.55)
    mix_at(audio_mono, sfx_drum_hit(0.22), t_cut23 + 0.95)
    # Cut 3 -> 4 whip + Shock Sting on "人无心，即死！"
    t_cut34 = shot_starts_f[3] / FPS
    mix_at(audio_mono, sfx_whoosh(0.28), t_cut34 - 0.06)
    mix_at(audio_mono, sfx_shock_sting(1.05), t_cut34 + 1.15)
    mix_at(audio_mono, sfx_gong(2.5, 72.0, 0.32), total_s - 2.35)

    # Soft limiter to prevent clipping
    audio_mono = np.tanh(audio_mono * 1.05) * 0.95
    pcm16 = np.clip(audio_mono * 32767.0, -32768, 32767).astype(np.int16)
    stereo = np.column_stack([pcm16, pcm16]).ravel()

    wav_path = os.path.join(OUT_DIR, "final_mix.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    print(f"[AUDIO] mixed WAV saved -> {wav_path}", flush=True)

    # Stream composed + post-processed + captioned frames directly into FFmpeg (libx264 CRF 17)
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", wav_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        FINAL_MP4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    # Pre-build raw timeline frames (handling 6-frame whip-zoom transitions)
    shot_idx = 0
    for gf in range(total_frames):
        # Determine if gf is inside a transition between shot k and shot k+1
        in_trans = False
        for k in range(len(loaded_shots) - 1):
            t_start = shot_starts_f[k + 1]
            t_end = t_start + WHIP_FRAMES
            if t_start <= gf < t_end:
                p = (gf - t_start + 0.5) / WHIP_FRAMES  # 0..1
                local_a = gf - shot_starts_f[k]
                local_b = gf - shot_starts_f[k + 1]
                fa = loaded_shots[k]["frames"][min(local_a, loaded_shots[k]["n_frames"] - 1)]
                fb = loaded_shots[k + 1]["frames"][min(local_b, loaded_shots[k + 1]["n_frames"] - 1)]
                za = zoom_blur_frame(fa, 1.0 + 0.36 * p, blur_px=12 * p, shift_x=int(45 * p))
                zb = zoom_blur_frame(fb, 1.36 - 0.36 * p, blur_px=12 * (1.0 - p), shift_x=int(-45 * (1.0 - p)))
                raw_frame = cv2.addWeighted(za, 1.0 - p, zb, p, 0.0)
                in_trans = True
                break
        if not in_trans:
            # Find owning shot
            owner = 0
            for k in range(len(loaded_shots)):
                if gf >= shot_starts_f[k]:
                    owner = k
            local_f = gf - shot_starts_f[owner]
            raw_frame = loaded_shots[owner]["frames"][min(local_f, loaded_shots[owner]["n_frames"] - 1)]

        # Step 7 vintage cel post-processing
        graded = cel_post_process(raw_frame, gf)
        # Burn crisp #ffe21a captions LAST
        final_frame = draw_caption_overlay(graded, gf / FPS, all_chunks, font_cap, font_title_big, font_title_sub)
        proc.stdin.write(final_frame.tobytes())
        if gf % 90 == 0 or gf == total_frames - 1:
            print(f"[ENCODE] frame {gf + 1}/{total_frames} ({(gf + 1) * 100 / total_frames:.1f}%)", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg exited with code {rc}")
    sz = os.path.getsize(FINAL_MP4)
    print(f"[COMPLETE] {FINAL_MP4} ({sz / 1024 / 1024:.2f} MB, {total_s:.2f}s @ 1080x1920 30fps)", flush=True)


if __name__ == "__main__":
    main()
