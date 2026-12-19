# Workspace Rules — HyperFrames + Local Ming 3.0 TTS

## Default Video & Voice Stack
- **Video framework**: Use **HyperFrames** (`hyperframes` CLI + installed HyperFrames skills) for video/short-drama composition, preview, and deterministic MP4 rendering.
- **Default TTS / Voiceover engine**: Always use the locally installed **Ming 3.0 TTS 0.5B (GGUF + audio.cpp Vulkan/CPU)** via `python tools/ming3-tts/ming_tts.py` (see `.agents/skills/ming3-tts/SKILL.md`).
  - Always generate voiceover clips first into `<project>/assets/voice/` using `ming_tts.py batch` (or `speak`), read exact `duration_s` from `manifest.json`, and lock HyperFrames scene/subtitle timings to the real audio durations.
  - Write Chinese numbers, years, and symbols as spoken words (e.g. `二零二六年`, `三点零`, `百分之八十`) because the native GGUF frontend does not run FST text normalization.

## FFmpeg & Windows Render Notes
- On Windows, install FFmpeg via `winget install -e --id Gyan.FFmpeg` and open a new terminal so `ffmpeg` / `ffprobe` are on `PATH` before running `hyperframes check` or `hyperframes render`.
- `ming_tts.py` defaults to `--backend vulkan` (works on AMD, Intel, and NVIDIA GPUs). Pass `--backend cpu` if no compatible Vulkan GPU is present.
