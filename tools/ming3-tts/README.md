# Local Ming 3.0 TTS Setup (No Binaries or Models Bundled)

`ming_tts.py` is a zero-dependency Python wrapper around `audio.cpp` + **Ming 3.0 TTS 0.5B (GGUF)**.
Binaries and model weights are intentionally excluded from this Git repository.

## 1. Download `audio.cpp` Runtime

Download a prebuilt archive for your OS/GPU from official Releases:
- <https://github.com/0xShug0/audio.cpp/releases>

Extract it into `tools/ming3-tts/bin/` so that `tools/ming3-tts/bin/audiocpp_cli.exe` (or `audiocpp_cli` on Linux/macOS), `audiocpp_server.exe`, shared libraries, and `model_specs/` exist inside `bin/`.

> Windows tip: the **Vulkan** build works across AMD, Intel, and NVIDIA GPUs.

## 2. Download Ming 3.0 TTS 0.5B GGUF Model

Download the GGUF weight from Hugging Face:
- <https://huggingface.co/audio-cpp/Ming-3.0-TTS-0.5B-GGUF>

Place `ming-3.0-tts-0.5b-q8_0.gguf` (~1.66 GB, recommended) or `ming-3.0-tts-0.5b-bf16.gguf` (~3.0 GB) into:
- `tools/ming3-tts/models/`

## 3. Verify

```powershell
python tools/ming3-tts/ming_tts.py devices
```
