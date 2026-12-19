---
name: ming3-tts
description: >-
  Generate studio-quality 44.1 kHz local voiceovers, character voices (voice design),
  zero-shot voice clones, and HyperFrames-ready audio timing manifests using the local
  Ming 3.0 TTS 0.5B GGUF engine (audio.cpp with AMD Vulkan GPU acceleration). Use this
  whenever generating speech, narration, or dialogue for HyperFrames videos or short dramas
  in this workspace.
---

# Ming 3.0 TTS (Local Vulkan GPU) + HyperFrames Workflow

This workspace has **Ming 3.0 TTS 0.5B (Q8_0 GGUF)** installed locally with **audio.cpp Vulkan GPU acceleration** (`AMD Radeon RX 6650 XT`, ~1.9 GB VRAM, 44.1 kHz mono WAV, faster than real time, zero cloud API cost).

- **Wrapper CLI**: `python tools/ming3-tts/ming_tts.py`
- **Engine binary**: `tools/ming3-tts/bin/audiocpp_cli.exe` (and `audiocpp_server.exe`)
- **Model weight**: `tools/ming3-tts/models/ming-3.0-tts-0.5b-q8_0.gguf`
- **Important**: Always call `ming_tts.py` (which uses UTF-8 `--request-sequence` JSON under the hood) instead of passing Chinese strings raw on the Windows shell command line.

---

## 1. Single-Line Synthesis (`speak`)

### Voice Design (Recommended for Narration & Characters)
Describe the desired timbre, gender, age, pacing, and mood in `--instruct`:

```powershell
python tools/ming3-tts/ming_tts.py speak `
  --text "深夜十一点，整栋写字楼只剩下一盏灯还亮着。" `
  --instruct "低沉磁性的年轻男声，悬疑旁白感，语速偏慢，咬字清晰。" `
  --lang zh --seed 1895 `
  --out my-video/assets/voice/line_01.wav
```

### Zero-Shot Voice Cloning & Character Embedding Reuse
To keep a character's voice consistent across every line and episode:

1. **First clone + export reusable speaker embedding** (`.safetensors`):
   ```powershell
   python tools/ming3-tts/ming_tts.py speak `
     --text "你以为这件事就这么结束了吗？" `
     --voice-ref voices/heroine_ref.wav `
     --ref-text "参考音频里原本说的话。" `
     --export-emb voices/heroine.safetensors `
     --out my-video/assets/voice/heroine_01.wav
   ```
2. **Subsequent lines reuse the embedding directly** (fast & consistent):
   ```powershell
   python tools/ming3-tts/ming_tts.py speak `
     --text "好戏，现在才刚刚开始。" `
     --speaker-emb voices/heroine.safetensors `
     --out my-video/assets/voice/heroine_02.wav
   ```

### Structured Controls
- **Dialect** (`cantonese` or `chuanyu dialect`): `--dialect cantonese`
- **Emotion**: `--emotion 开心` (or `悲伤`, `愤怒`, `惊讶`, etc.)
- **Basic prosody**: `--speed 慢速|中速|快速` `--pitch 低|中|高` `--volume 低|中|高`
- **English IP presets**: `--voice-id US_Emma` (`US_James`, `UK_George`, `UK_Charlotte`)
- **Fallback to CPU** (if Vulkan is unavailable): add `--backend cpu` before `speak`.

> Note: Ming 3.0 native GGUF does not run an FST text normalizer. Write numbers, years, and symbols as spoken words when exact Chinese reading matters (e.g. `二零二六年`, `百分之八十`, `三点零`).

---

## 2. Batch Synthesis for HyperFrames (`batch`)

For multi-line narration or short-drama dialogue, put all lines in a UTF-8 JSON file (`voice_script.json`) and run `batch`. The engine loads the GGUF onto VRAM **once per task group**, outputs every WAV into `<project>/assets/voice/`, and writes exact timestamps to `manifest.json`:

```json
{
  "defaults": {
    "language": "zh",
    "seed": 1895
  },
  "lines": [
    {
      "id": "line_01",
      "speaker": "narrator",
      "instruct": "沉稳温和的年轻男声，纪录片解说腔，清晰自然。",
      "text": "第一句旁白内容。",
      "gap_s": 0.3
    },
    {
      "id": "line_02",
      "speaker": "female_lead",
      "instruct": "清亮干练的年轻女声，略带急促和坚定。",
      "text": "第二句角色台词！",
      "gap_s": 0.4
    }
  ]
}
```

Run:

```powershell
python tools/ming3-tts/ming_tts.py batch `
  --script my-video/voice_script.json `
  --out-dir my-video/assets/voice `
  --project-root my-video `
  --start-offset 0.3 `
  --gap 0.3
```

---

## 3. Wiring Ming 3.0 TTS Audio into HyperFrames

Follow the HyperFrames render contract strictly when placing generated WAV files into `<project>/index.html`:

1. Read `my-video/assets/voice/manifest.json` for exact `start_s`, `duration_s`, `end_s`, and `total_duration_s`.
2. Set the root composition's `data-duration` to cover `total_duration_s` plus any intro/outro tail (e.g. `total_duration_s + 0.8`).
3. Place every voice clip in the root `index.html` as a timed `<audio>` element with an `id`, `class="clip"`, `data-track-index`, `data-start`, `data-duration`, and relative `src="assets/voice/<id>.wav"` (no leading `/`, no `crossorigin`):

```html
<audio
  id="voice-line-01"
  class="clip"
  src="assets/voice/line_01.wav"
  data-start="0.3"
  data-duration="3.82"
  data-track-index="2"
></audio>
```

4. Align scene transitions and subtitle/caption `.clip` timings directly to `start_s` and `duration_s` from `manifest.json`.
5. Run `hyperframes check --json` before rendering with `hyperframes render --output out.mp4`.

---

## 4. Optional Local OpenAI-Compatible TTS Server + WebUI

To keep the model hot in VRAM or audition voices interactively in a browser:

```powershell
python tools/ming3-tts/ming_tts.py serve --host 127.0.0.1 --port 8080 --ui
```

Open `http://127.0.0.1:8080` or POST to `http://127.0.0.1:8080/v1/audio/speech`.
