# 竖屏 AI 漫剧自动化原型（《比干掏心》9:16 复古赛璐璐风）

本目录收录了一套纯 Python 实验性原型脚本，用于演示 **9:16 竖屏 AI 漫剧** 的端到端自动化思路（**不含任何生成的图片、音频与 MP4 视频文件**）：

1. **`gen_refs.py`**：使用锁定五色调色板与人物外观提示词，调用本地 MCP 图像服务生成风格一致的 9:16 基准参考图。
2. **`gen_videos.py` / `hailuo_runner.py`**：以参考图为首帧，调用 MiniMax H3 / Hailuo 2.3 生成多段 9:16 分镜视频（底层通过 `magpie_client.py` 轮询下载）。
3. **`gen_shot_voices.py` / `gen_audio.py`**：使用 `edge-tts` 生成分镜旁白与词边界（`WordBoundary`）时间戳 JSON。（生产环境建议替换为仓库根目录的本地 **Ming 3.0 TTS**）。
4. **`assemble_final.py`**：使用 OpenCV + Pillow + NumPy + FFmpeg 将多段视频按语音时长重采样裁剪为 `1080×1920 @ 30fps`，叠加 6 帧甩镜运动模糊转场（whip-pan）、复古赛璐璐胶片调色滤镜、NumPy 合成拟音音效（锣、鼓、刀鸣、甩镜、震惊音效）以及逐词对齐的亮黄色粗描边字幕，最终编码输出 H.264 MP4。

## 可选依赖

```powershell
pip install edge-tts opencv-python pillow numpy
```

另外需确保系统已安装 `ffmpeg` 并在 `PATH` 中。

## 环境变量配置

- `MCP_IMAGE_URL`：本地兼容 MCP 图像/视频服务端点（默认 `http://127.0.0.1:3425/mcp/magpie/image`）
- `BIGAN_OUT_DIR`：素材与输出目录（默认当前目录下的 `./output`）
- `CAPTION_FONT_PATH`：中文字体路径（Windows 默认尝试 `C:\Windows\Fonts\msyhbd.ttc`，macOS/Linux 请指向本机黑体/思源黑体 `.ttf`/`.ttc`）
