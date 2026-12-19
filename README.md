# AI 短剧与自动化视频工作流参考指南

> **分享与开源说明**：本文档汇总了我们在 AI 短剧 / 漫剧 / 自动化视频探索中收集的全部项目调研、路线对比、工具清单、官方下载地址、实操教程与 Windows 避坑经验，方便朋友直接参考或一键复现。
>
> **精简打包原则**：本资料与配套开源仓库**绝不包含**任何大体积视频成片、第三方软件安装包、二进制程序、模型权重（GGUF 等）、系统字体或依赖缓存；所有外部软件与模型均提供**官方原版下载地址与安装命令**，照做即可从零 1:1 复现。

---

## 目录

1. [主流 AI 短剧 / 短视频路线全景对比（选型指南）](#1-主流-ai-短剧--短视频路线全景对比选型指南)
2. [软件、框架、模型与工具官方下载地址总表](#2-软件框架模型与工具官方下载地址总表)
3. [工作流 A（推荐主链路）：本地 Ming 3.0 TTS + HyperFrames 音画同步制片](#3-工作流-a推荐主链路本地-ming-30-tts--hyperframes-音画同步制片)
4. [工作流 B（图形化工作台）：Huobao Drama（火宝短剧）全栈指南](#4-工作流-b图形化工作台huobao-drama火宝短剧全栈指南)
5. [工作流 C（竖屏 AI 漫剧原型）：《比干掏心》9:16 复古赛璐璐自动化脚本](#5-工作流-c竖屏-ai-漫剧原型比干掏心916-复古赛璐璐自动化脚本)
6. [拓展调研：热门社区工作流与本地消费级 AI 视频评估](#6-拓展调研热门社区工作流与本地消费级-ai-视频评估)
7. [配套开源代码仓库结构与 AI Agent 协作说明](#7-配套开源代码仓库结构与-ai-agent-协作说明)
8. [Windows 实测常见问题与避坑指南](#8-windows-实测常见问题与避坑指南)

---

## 1. 主流 AI 短剧 / 短视频路线全景对比（选型指南）

我们在前期系统对比了当前最主流的 **6 条 AI 视频/短剧生产路线**，核心差异在于**画面来源、角色一致性、精细可控度、算力成本与商用授权**：

### 1.1 总览对比表

| 路线 / 代表项目 | 核心形态 | 画面生产方式 | 角色一致性 | 配音方案 | 制作成本 | 开源协议（商用注意） | 最适合场景 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Huobao Drama（火宝短剧）** | 图形化全栈导演工作台（Web / Electron / Docker） | 全 AI 生成：角色/场景/道具参考图 + `@角色名` 绑定视频大模型逐镜生成 | ★★★★★（多造型卡 + 角色/场景库） | 原生音画视频模型 + `#角色名` 音色参考 | 较高（按次调用生图 + 按秒调用生视频 API） | **CC BY-NC-SA 4.0**（非商用 + 同协议共享） | 多集连续剧情 AI 短剧、动态漫剧、导出剪映草稿精修 |
| **MoneyPrinterTurbo** | 一键批量短视频工厂（Python WebUI / API） | 无版权素材库（Pexels / Pixabay / Coverr）B-roll 混剪为主 | ★☆☆☆☆（无角色资产体系） | 内置免费 Edge TTS / Azure / ElevenLabs + Whisper 字幕 | **极低（可近乎免费）** | **MIT**（宽松，可自由二开与商用） | 科普、语录、财经资讯、海外无露脸矩阵号批量出片 |
| **AI Agent + HyperFrames + Ming 3.0 TTS**（本仓库默认主链路） | 对话式总控 + HTML/CSS/GSAP 代码确定性渲染 | 代码驱动分镜、动效、字幕、图文与外接视频素材混排 | ★★★★☆（角色声纹 `.safetensors` 跨集固定 + 模板统一） | **全本地免费 GPU 加速** Ming 3.0 TTS 0.5B（44.1 kHz） | **全本地 0 按次费用**（仅需可选生图/生视频 API） | MIT（`ming_tts.py` / Ming 3.0）/ HyperFrames 开源 | 精细音画卡点、高并发零成本试错、短剧预告/解说/定制包装 |
| **HyperFrames + Remotion + Video Shotcraft** | 代码化口播后期包装 | 真人实拍视频 + 动态字幕 + 飞入卡片 + 2.5D 运镜模板 | 不适用（真人出镜） | 真人实拍原声 | 极低 | 开源组合（Remotion 商用需看企业条款） | 竖屏口播转横版包装、高质量知识博主成片、可导剪映草稿 |
| **AI Agent + Colab/MiniMax H3 + Editroom MCP / OpenChatCut** | 多光标 MCP 接管剪辑时间线 | 关键帧改图（`MiniMax-H3-Image`）+ 首尾帧桥接生视频（`MiniMax-H3`） | ★★★★☆（首尾帧强约束） | 原生伴音 / 自定义 BGM | 中（Colab 租卡或 MiniMax API 计费） | 各组件独立开源/闭源 | 玩梗二创、换主体对比视频、自动人脸打码/分屏剪辑 |
| **Cola（ColaOS）+ ListenHub** | 面向普通创作者的云端一站式全家桶 | 云端托管自动出图/播客/科普视频/PPT | ★★☆☆☆（偏模板化） | 云端托管 TTS 与声音克隆 | 会员 / 云端额度计费 | 闭源 SaaS + 开放 `marswaveai/skills` | 长文章/PDF 一键转双人播客、速出科普图解视频 |

### 1.2 关键选型建议

- **做连续剧情 AI 短剧 / 动态漫剧** → 用 **Huobao Drama** 管理剧本、角色多造型卡与分镜，或用 **工作流 C** 的「参考图锁画风 + 首帧图生视频」思路批量出镜；需要二次精剪时导出**剪映专业版草稿**。
- **做低成本、可商用的批量解说/矩阵短视频** → 优先选 **MoneyPrinterTurbo**（MIT 协议，无版权素材 + 免费配音）。
- **想零配音成本、精确音画卡点、用 AI 编程助手（Antigravity / Claude Code / Cursor / Codex）一句话指挥剪片返工** → 强烈推荐本仓库落地的 **Ming 3.0 TTS（本地 GPU）+ HyperFrames** 主链路。

---

## 2. 软件、框架、模型与工具官方下载地址总表

> **说明**：以下所有软件、推理引擎、模型权重均**未打包进本仓库**，请直接从对应官方地址下载或通过包管理器安装。

| 类别 | 软件 / 模型 / 项目 | 用途说明 | 实测验证版本 | 安装方式 / 本地放置路径 | 官方下载地址 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AI 短剧平台** | **Huobao Drama（火宝短剧）** | AI 短剧全栈工作台（剧本/资产/分镜/生图/生视频/拼接/导剪映） | `v5.0.1` | `git clone` 或下载桌面安装包 | GitHub：<https://github.com/chatfire-AI/huobao-drama><br>Releases：<https://github.com/chatfire-AI/huobao-drama/releases/latest> |
| **批量短视频** | **MoneyPrinterTurbo** | 一键素材混剪短视频工厂（MIT 协议） | — | `git clone` 或 Docker | GitHub：<https://github.com/harry0703/MoneyPrinterTurbo> |
| **运行环境** | **Node.js** | 运行 HyperFrames CLI 及 Huobao Drama 前后端 | `v24.20.0`（建议 22+） | 系统安装 | 官网：<https://nodejs.org/> |
| **运行环境** | **Python** | 运行 `ming_tts.py`（零第三方依赖）与竖屏漫剧原型脚本 | `3.14`（建议 3.10+） | 系统安装 | 官网：<https://www.python.org/downloads/> |
| **运行环境** | **Git** | 拉取仓库与版本管理 | 稳定版 | 系统安装 | 官网：<https://git-scm.com/downloads> |
| **音视频工具** | **FFmpeg（Gyan.FFmpeg full build）** | HyperFrames 音视频混音编码、分镜拼接压制 | `9.1-full_build` | Windows：`winget install -e --id Gyan.FFmpeg` | 官网：<https://ffmpeg.org/download.html><br>Windows 构建：<https://www.gyan.dev/ffmpeg/builds/> |
| **无头浏览器** | **Google Chrome / Chromium** | HyperFrames 逐帧确定性渲染引擎依赖 | 稳定版 | 系统安装 | 官网：<https://www.google.com/chrome/> |
| **代码视频框架** | **HyperFrames CLI & Skills** | HTML/CSS/GSAP 确定性渲染 MP4 + 450+ 现成组件库 + 9 个 Agent Skills | `0.10.4` | `npm install -g hyperframes`<br>`npx skills add heygen-com/hyperframes` | GitHub：<https://github.com/heygen-com/hyperframes><br>npm：<https://www.npmjs.com/package/hyperframes><br>文档：<https://hyperframes.heygen.com/> |
| **TTS 推理引擎** | **audio.cpp（ShugoAI）** | 纯 C++ / GGML 本地音频推理引擎（支持 Vulkan / CUDA / ROCm / CPU / Metal） | `0.9.7` | 下载对应平台预编译包，解压至 `tools/ming3-tts/bin/`（含 `audiocpp_cli.exe`、`audiocpp_server.exe`、DLL、`model_specs/`） | GitHub：<https://github.com/0xShug0/audio.cpp><br>Releases：<https://github.com/0xShug0/audio.cpp/releases> |
| **TTS 模型权重** | **Ming 3.0 TTS 0.5B（GGUF）** | 蚂蚁 inclusionAI 开源 44.1 kHz 本地 TTS、音色设计、零样本克隆、情绪/方言控制 | `Q8_0`（~1.66 GB，推荐）<br>或 `BF16`（~3.0 GB） | 下载 `.gguf` 放入 `tools/ming3-tts/models/` | GGUF（HF）：<https://huggingface.co/audio-cpp/Ming-3.0-TTS-0.5B-GGUF><br>原版仓库（MIT）：<https://github.com/inclusionAI/Ming-3.0-tts><br>原版权重：<https://huggingface.co/inclusionAI/Ming-3.0-tts-0.5B> |
| **前端动画库** | **GSAP** | HyperFrames 时间轴动画驱动 | `3.15.0` | HTML 通过 CDN 引入，无需本地打包 | 官网：<https://gsap.com/><br>CDN：`https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js` |
| **本地视频模型（调研）** | **h3-ncnn-vulkan** | MiniMax-H3 纯 C++ ncnn+Vulkan 消费级本地移植版（6–8GB 显存可跑） | — | 便携版程序 + HF 权重（需 128–206 GB NVMe SSD） | GitHub：<https://github.com/nihui/h3-ncnn-vulkan><br>生图版：<https://github.com/nihui/h3image-ncnn-vulkan><br>权重：<https://huggingface.co/nihui-szyl/h3-ncnn> |
| **MCP 剪辑器（调研）** | **Editroom / OpenChatCut** | AI 通过 MCP 协议接管本地多轨时间线剪辑 | — | macOS 用 Editroom；Windows 用 OpenChatCut | Editroom（仅 macOS）：<https://github.com/robbietilton/Editroom><br>OpenChatCut（Windows）：<https://github.com/0xsline/OpenChatCut> |
| **竖屏原型依赖（可选）** | **edge-tts / OpenCV / Pillow / NumPy** | 仅运行 `prototypes/bigan-vertical-drama/` 需要 | PyPI 稳定版 | `pip install edge-tts opencv-python pillow numpy` | PyPI：<https://pypi.org/> |

---

## 3. 工作流 A（推荐主链路）：本地 Ming 3.0 TTS + HyperFrames 音画同步制片

这是本工作区经过端到端 1080p 30fps 实测验证的**默认主链路**，核心理念是：

> **先本地生成真实配音 → 读取 `manifest.json` 实测时长 → 用代码锁定分镜与字幕时间轴 → 逐帧确定性渲染 MP4**

彻底解决传统 AI 视频里“人声和画面/字幕对不上”、“云端 TTS 贵且音色漂移”两大痛点。

### 3.1 从零复现 5 步走（以 Windows PowerShell 为例）

#### Step 1：安装基础环境与 HyperFrames CLI

确保已安装 **Node.js (22+)**、**Python (3.10+)**、**Git** 与 **Google Chrome**，然后运行：

```powershell
# 1. 安装 FFmpeg（装完建议重开一个 PowerShell 让 PATH 生效）
winget install -e --id Gyan.FFmpeg

# 2. 全局安装 HyperFrames CLI
npm install -g hyperframes

# 3. （推荐）为 AI 编程助手安装 HyperFrames 全套 9 个官方 Skills
npx skills add heygen-com/hyperframes

# 4. 验证环境
node -v
python --version
ffmpeg -version
hyperframes --version
```

#### Step 2：下载 Ming 3.0 TTS 推理引擎与 GGUF 权重

1. 前往 [`audio.cpp` Releases](https://github.com/0xShug0/audio.cpp/releases) 下载对应平台预编译便携包：
   - Windows 通用 GPU 推荐 **Vulkan** 版（兼容 **AMD / Intel / NVIDIA** 显卡；实测 AMD RX 6650 XT 8GB 显存占用约 1.9 GB，速度快于实时）；NVIDIA 亦可选 CUDA，无独显可选 CPU。
   - 解压到仓库的 `tools/ming3-tts/bin/` 目录，确保包含 `audiocpp_cli.exe`、`audiocpp_server.exe`、DLL 及 `model_specs/`。
2. 前往 [Ming-3.0-TTS-0.5B-GGUF](https://huggingface.co/audio-cpp/Ming-3.0-TTS-0.5B-GGUF) 下载：
   - 推荐：`ming-3.0-tts-0.5b-q8_0.gguf`（约 1.66 GB）
   - 高精度：`ming-3.0-tts-0.5b-bf16.gguf`（约 3.0 GB）
   - 放入 `tools/ming3-tts/models/` 目录（`ming_tts.py` 会自动探测）。
3. 验证本机加速设备：
   ```powershell
   python tools/ming3-tts/ming_tts.py devices
   ```

#### Step 3：为 Demo 准备中文字体

示例项目 `demo-ming-hyperframes/index.html` 通过 `@font-face` 引用了 `assets/fonts/Deng.ttf` 与 `Dengb.ttf`（Windows 自带等线字体，未打包进仓库）：

- **Windows**：直接从系统字体目录复制：
  ```powershell
  mkdir demo-ming-hyperframes\assets\fonts -Force
  copy C:\Windows\Fonts\Deng.ttf demo-ming-hyperframes\assets\fonts\
  copy C:\Windows\Fonts\Dengb.ttf demo-ming-hyperframes\assets\fonts\
  ```
- **macOS / Linux**：放入任意开源中文字体（如思源黑体 Noto Sans SC）到 `demo-ming-hyperframes/assets/fonts/`，并对应修改 `demo-ming-hyperframes/index.html` 中的 `@font-face` 路径即可。

#### Step 4：批量生成双角色配音与时间轴清单

```powershell
python tools/ming3-tts/ming_tts.py batch `
  --script demo-ming-hyperframes/voice_script.json `
  --out-dir demo-ming-hyperframes/assets/voice `
  --project-root demo-ming-hyperframes `
  --start-offset 0.4 `
  --gap 0.35
```

> 无独显或 Vulkan 异常时，在 `batch` 前加 `--backend cpu` 即可回退到 CPU 推理。

#### Step 5：校验合成契约并渲染 1080p MP4

```powershell
cd demo-ming-hyperframes
hyperframes check --json
hyperframes render --output output.mp4
# 如需在浏览器实时预览时间轴：
hyperframes preview
```

### 3.2 `tools/ming3-tts/ming_tts.py` 常用命令速查

`ming_tts.py` 仅依赖 Python 标准库（零 `pip` 安装），内部统一生成 UTF-8 JSON 调用 `audiocpp_cli --request-sequence`，避免 Windows 终端中文乱码。

1. **单句自然语言音色设计（Voice Design）**：
   ```powershell
   python tools/ming3-tts/ming_tts.py speak `
     --text "深夜十一点，整栋写字楼只剩下一盏灯还亮着。" `
     --instruct "低沉磁性的年轻男声，悬疑旁白感，语速偏慢，咬字清晰。" `
     --lang zh --seed 1895 `
     --out my-video/assets/voice/line_01.wav
   ```
2. **零样本音色克隆 + 导出 `.safetensors` 角色声纹（多集短剧锁定角色声音）**：
   ```powershell
   # 首次克隆并导出角色声纹向量
   python tools/ming3-tts/ming_tts.py speak `
     --text "你以为这件事就这么结束了吗？" `
     --voice-ref voices/heroine_ref.wav `
     --ref-text "参考音频里原本说的话。" `
     --export-emb voices/heroine.safetensors `
     --out my-video/assets/voice/heroine_01.wav

   # 后续台词直接加载声纹文件（更快且跨集音色完全一致）
   python tools/ming3-tts/ming_tts.py speak `
     --text "好戏，现在才刚刚开始。" `
     --speaker-emb voices/heroine.safetensors `
     --out my-video/assets/voice/heroine_02.wav
   ```
3. **方言 / 情绪 / 语速 / 音调控制**：
   - 方言：`--dialect cantonese`（粤语）或 `--dialect "chuanyu dialect"`（川渝方言）
   - 情绪：`--emotion 开心`（或 `悲伤`、`愤怒`、`惊讶` 等）
   - 语速/音调/音量：`--speed 慢速|中速|快速`、`--pitch 低|中|高`、`--volume 低|中|高`
   - 英文内置音色：`--voice-id US_Emma`（可选 `US_James`、`UK_George`、`UK_Charlotte`）
4. **启动本地 OpenAI 兼容 HTTP 服务 + 浏览器试音 WebUI（模型常驻显存）**：
   ```powershell
   python tools/ming3-tts/ming_tts.py serve --host 127.0.0.1 --port 8080 --ui
   ```
   打开 `http://127.0.0.1:8080` 即可交互试音，或向 `http://127.0.0.1:8080/v1/audio/speech` 发送 OpenAI TTS 兼容请求。

### 3.3 接入 HyperFrames 的关键渲染契约

1. 从 `assets/voice/manifest.json` 读取每句的 `start_s`、`duration_s`、`end_s` 与 `total_duration_s`。
2. 根容器 `#root` 的 `data-duration` 设为 `total_duration_s` 加上收尾留白（如 `+0.75s`）。
3. 语音轨写成相对路径 `<audio id="voice-line-01" class="clip" src="assets/voice/line_01.wav" data-start="..." data-duration="..." data-track-index="1"></audio>`（**必须有 `id`**，路径不以 `/` 开头，不加 `crossorigin`）。
4. 渲染前务必执行 `hyperframes check --json` 排查布局、对比度与音轨问题。

---

## 4. 工作流 B（图形化工作台）：Huobao Drama（火宝短剧）全栈指南

如果你需要可视化界面管理多集剧情短剧，直接从上游获取 **Huobao Drama**（<https://github.com/chatfire-AI/huobao-drama>）：

### 4.1 架构亮点（源码通读精华）

- **全 TypeScript 栈**：前端 Nuxt 3 + Vue 3 SPA（端口 `3013`）；后端 Hono + Drizzle ORM + `better-sqlite3` (WAL) + Mastra 4 大内置 Agent（`script_rewriter`、`extractor`、`storyboard_breaker`、`prompt_generator`，端口 `5679`）；桌面端 Electron 37（内置 SQLite 与 FFmpeg）。
- **核心工程能力**：
  - **角色/场景/道具资产库**：支持同一角色换装/战损**多造型卡**，分镜提示词中通过 `@角色名`/`@场景名` 绑定参考图，`#角色名` 绑定角色音色。
  - **云存储临时中转（`media-relay`）**：零依赖自研 AWS SigV4，对接 Cloudflare R2 / 阿里云 OSS / 腾讯云 COS / MinIO 签发临时预签名 URL，解决内网/桌面版无公网 IP 时上游视频模型无法拉取本地参考图的问题。
  - **后期合成与剪映草稿导出**：FFmpeg 自动归一化异构镜头并烧录 ASS 字幕；零依赖 ZIP 一键打包**剪映专业版草稿**（含 `draft_content.json`、视频轨、字幕轨与 `subtitles.srt`）。
  - **自动快照回滚**：AI 覆写剧本或重拆分镜前自动保留最多 10 份快照，防止误改丢失。

### 4.2 三大步上手出片

1. **启动平台（三选一）**：
   - **桌面端最快**：从 [GitHub Releases](https://github.com/chatfire-AI/huobao-drama/releases/latest) 下载 `HuobaoDrama.Setup.*.exe` / `.dmg` 安装即用。
   - **Docker 部署**：`docker compose up -d`
   - **源码开发启动**：
     ```powershell
     git clone https://github.com/chatfire-AI/huobao-drama.git
     cd huobao-drama
     cd backend; npm install; cd ..
     cd frontend; npm install; cd ..
     # 分别在两个终端运行：
     npm run dev:backend   # http://localhost:5679
     npm run dev:frontend  # http://localhost:3013
     ```
2. **在「设置」页配齐 3 类 API Key**（写入 SQLite，无需修改遗留 `config.yaml`）：
   - **文本模型**：OpenAI（或兼容中转）/ Gemini / Anthropic
   - **图片模型**：用于角色定妆照、场景/道具参考图
   - **视频模型**：Seedance 2.0 / MiniMax / 阿里 Wan 等（仅当上游模型需要公网读取本地参考图/音频时，才需在设置页配置 S3 云存储中转或 `PUBLIC_BASE_URL`）。
3. **工作台 6 步流水线**：
   1. 新建项目（锁定 `16:9` 或 `9:16` 与画风）
   2. 粘贴小说原文 → AI 改写标准拍摄剧本
   3. 一键提取角色/场景/道具 → 批量生成一致性形象参考图
   4. AI 拆分分镜（8–15 秒/镜）并微调 `@角色名`/`#角色名` 提示词
   5. 批量生成分镜视频（支持单镜重试或换模型重跑）
   6. FFmpeg 拼接导出整集 MP4，或一键导出**剪映专业版草稿 ZIP**继续精修。

---

## 5. 工作流 C（竖屏 AI 漫剧原型）：《比干掏心》9:16 复古赛璐璐自动化脚本

本仓库 `prototypes/bigan-vertical-drama/` 收录了一套我们跑通验证的 **9:16 竖屏 AI 漫剧纯 Python 自动化原型**（仅保留源码，不含任何 `.mp4`/`.mp3`/`.wav`/`.jpg` 媒体文件），适合作为自建自动化管线的代码参考：

### 5.1 管线设计拆解

```text
[1. 锁画风参考图] gen_refs.py
   固定 1970s 手绘赛璐璐五色调色板 + 人物外观描述 → 生成 9:16 基准图 & 跨场景参考图
        │
        ▼
[2. 首帧生分镜视频] gen_videos.py / hailuo_runner.py（底层走 magpie_client.py）
   以参考图为首帧调用 MiniMax H3 / Hailuo 2.3 生成多段 9:16 分镜视频
        │
        ▼
[3. 词边界字幕配音] gen_shot_voices.py / gen_audio.py
   生成分镜旁白 + WordBoundary 逐词时间戳 JSON（生产建议替换为工作流 A 的本地 Ming 3.0 TTS）
        │
        ▼
[4. 全自动剪辑后期压制] assemble_final.py（OpenCV + Pillow + NumPy + FFmpeg）
   • 按语音真实时长重采样裁剪每段视频至 1080×1920 @ 30fps
   • 镜头间叠加 6 帧缩放运动模糊「甩镜转场（whip-pan）」
   • 复古赛璐璐胶片质感后处理（微柔化 + 反锐化边缘 + RGB 2px 错位 + 漂移纸纹 + 暗角 + 细颗粒）
   • 纯 NumPy 合成古风悬疑底噪、锣声、鼓点、刀鸣、甩镜呼啸与反转震惊音效（SFX）并做软限幅混音
   • 逐词对齐压制亮黄色（#ffe21a）粗描边防遮挡竖屏字幕 + 片头悬念标题，直接管道输出 H.264 MP4
```

### 5.2 脚本文件清单

| 文件 | 职责 |
| :--- | :--- |
| `magpie_client.py` | 通用 MCP 图像/视频生成客户端（支持 SSE / JSON 响应解析、异步任务轮询与文件下载，端点可通过环境变量 `MCP_IMAGE_URL` 配置） |
| `gen_refs.py` | 锁定五色调色板与人物一致性的 9:16 参考图生成脚本 |
| `gen_videos.py` / `hailuo_runner.py` | 以参考图为首帧批量调用 MiniMax H3 / Hailuo 2.3 生成分镜视频 |
| `gen_audio.py` / `gen_shot_voices.py` | 调用 `edge-tts` 输出旁白与逐词时间戳 JSON |
| `assemble_final.py` | OpenCV + Pillow + NumPy + FFmpeg 一键完成转场、赛璐璐调色、拟音 SFX 混音、词级字幕压制与 MP4 编码 |

---

## 6. 拓展调研：热门社区工作流与本地消费级 AI 视频评估

以下是在前期调研多篇热门实战帖与开源项目时整理的核心结论，供扩展技术栈参考：

### 6.1 热门多模型细分流水线参考（社区实战组合）

如果想把“纯代码图文动效”升级为“全模态影视级流水线”，社区常见拆法是每个环节接最专精的模型：
- **配音**：**Ming 3.0 TTS**（自然度、情绪、停顿拟人感普遍优于 Qwen3-TTS）
- **字级时间戳对齐**：阿里开源 **FunASR**（把任意本地配音对齐到字级时间轴，驱动卡点字幕）
- **分镜生图**：**Gemini API** / Nano Banana 等多模态生图模型
- **AI 配乐（BGM）**：Google DeepMind **Lyria**
- **AI 拟音音效（Foley）**：腾讯混元开源 **HunyuanVideo-Foley**（根据画面自动补脚步声、风声、碰撞声等）
- **动态成片 / 剪辑**：**HyperFrames** / **Remotion + Video Shotcraft**（2.5D 运镜配方、可导剪映草稿） / **Google Flow**

### 6.2 用 MiniMax API 替代 Google Colab + Windows 端替代 Editroom MCP

针对社区热门的「Antigravity + Colab 跑 MiniMax H3 + Editroom MCP 自动剪辑二创」玩法，我们在 Windows 无 Colab 环境下做了可行性调研：
1. **MiniMax API 替代 Colab**：
   - 关键帧改图/换主体 → `MiniMax-H3-Image`（`/v1/images/edits`，官方 `minimax-mcp` 原生支持 `image_edit`）。
   - 首尾帧桥接生视频 → `MiniMax-H3` / `MiniMax-H3-Max` V2 接口 `POST /v2/video_generation`（在 `content` 中传 `first_frame` + `last_frame`，支持 4–15 秒与原生伴音）。
   - 差异：官方 API 有内容审核且按次计费，但免去 Colab 租卡与环境配置。
2. **Editroom MCP 的 Windows 替代方案**：
   - 原帖用的 [`robbietilton/Editroom`](https://github.com/robbietilton/Editroom) 是 Swift 原生应用，**仅支持 Apple Silicon 的 macOS 14+**。
   - **Windows 方案 A（图形化多轨 MCP 剪辑器）**：[`0xsline/OpenChatCut`](https://github.com/0xsline/OpenChatCut)（Windows 原生开源，内置本地 Streamable HTTP MCP 供 Agent 操控时间线）。
   - **Windows 方案 B（轻量免装大软件）**：直接用 **HyperFrames** 或 **FFmpeg + OpenCV** Python 脚本全自动完成抽帧、分屏对比、人脸打码、混音变速。

### 6.3 消费级本地 AI 视频生成：`nihui/h3-ncnn-vulkan` 评估

ncnn 作者 nihui 移植的 **MiniMax-H3 纯 C++ 推理版**（[`nihui/h3-ncnn-vulkan`](https://github.com/nihui/h3-ncnn-vulkan)，另有生图版 [`nihui/h3image-ncnn-vulkan`](https://github.com/nihui/h3image-ncnn-vulkan)）：
- **软件几乎零依赖**：不需要 Python、PyTorch、CUDA、Conda 或 FFmpeg，只要支持 **Vulkan 的显卡驱动**（NVIDIA / AMD / Intel / Mac 均可）+ 便携程序 + HF 模型权重（`nihui-szyl/h3-ncnn`）。
- **显存门槛极低，但极吃高速 SSD**：采用流式读盘加载 BF16 权重 + 分块计算：
  - **显存（VRAM）**：仅需 **6–8 GB**（如 832×480 实测约占 5–6 GB 显存，AMD 8GB 显卡也可跑）。
  - **硬盘占用（必须是高速 NVMe SSD）**：基础文生视频+立体声（T2VA）约 **128 GB**；加首尾帧控制（FL2VA）约 **131 GB**；完整含图/音参考（Ref2VA）约 **206 GB**（建议预留 250 GB+ 可用空间）。
- **实用建议**：8GB 消费级显卡流式读盘推理速度较慢（通常按分钟计），适合专攻全片最关键的少数动态镜头，再与 HyperFrames 图文动效混剪。

---

## 7. 配套开源代码仓库结构与 AI Agent 协作说明

本参考资料配套整理了一个极轻量（总大小不足 200 KB）、可直接上传 GitHub 开源分享的工程骨架：

```text
ai-short-drama-starter/
├── README.md                                  # 完整参考指南（即本文档）
├── LICENSE                                    # MIT 协议
├── .gitignore                                 # 严格排除大视频、安装包、GGUF 权重、系统字体与缓存
├── AGENTS.md                                  # AI Agent 工作区规则（Antigravity / Claude Code / Codex / Cursor 自动识别）
├── .agents/
│   └── skills/
│       └── ming3-tts/
│           └── SKILL.md                       # 本地 Ming 3.0 TTS + HyperFrames 专属技能文档
├── tools/
│   └── ming3-tts/
│       ├── README.md                          # audio.cpp 与 GGUF 权重下载放置说明
│       └── ming_tts.py                        # 零依赖 Python CLI（speak / batch / serve / devices）
├── demo-ming-hyperframes/                     # 端到端 1080p 双角色双分镜 HyperFrames 示例（纯源码）
│   ├── index.html                             # 根时间轴合成文件
│   ├── compositions/
│   │   ├── scene-01.html                      # 分镜 1（旁白 + 波形动效）
│   │   └── scene-02.html                      # 分镜 2（女主 + 管线卡片动效）
│   ├── voice_script.json                      # 双角色配音剧本
│   ├── hyperframes.json / package.json        # HyperFrames 项目配置
│   └── assets/voice/manifest.example.json     # 时间轴清单示例（脱敏相对路径）
└── prototypes/
    └── bigan-vertical-drama/                  # 《比干掏心》9:16 竖屏 AI 漫剧自动化脚本原型（纯源码）
        ├── README.md
        ├── magpie_client.py
        ├── gen_refs.py
        ├── gen_videos.py
        ├── hailuo_runner.py
        ├── gen_audio.py
        ├── gen_shot_voices.py
        └── assemble_final.py
```

**AI 编程助手开箱即用**：用 Antigravity、Claude Code、Codex 或 Cursor 打开仓库目录后，AI 会自动读取 `AGENTS.md` 与 `.agents/skills/ming3-tts/SKILL.md`；再运行一次 `npx skills add heygen-com/hyperframes`，即可直接用自然语言指挥 AI 写剧本、本地配音、对齐时间轴并渲染 MP4。

---

## 8. Windows 实测常见问题与避坑指南

1. **Ming 3.0 TTS 读错阿拉伯数字、年份或小数**
   - **原因**：Ming 3.0 原生 GGUF 引擎不内置 FST 文本归一化模块。
   - **解决**：台词与 `voice_script.json` 中的数字直接写成中文口语，例如 `二零二六年`、`三点零`、`百分之八十`。
2. **Windows 终端直接调 `audiocpp_cli.exe` 出现中文乱码**
   - **原因**：Windows 控制台默认代码页容易损坏 UTF-8 命令行参数。
   - **解决**：统一通过 `python tools/ming3-tts/ming_tts.py` 调用，脚本内部以 UTF-8 JSON 文件传递 `--request-sequence`。
3. **装完 FFmpeg 后 `hyperframes check` / `render` 仍提示找不到 `ffmpeg`**
   - **解决**：`winget install -e --id Gyan.FFmpeg` 后需重开终端刷新 `PATH`；若当前会话未刷新，可临时把 `Gyan.FFmpeg` 的 `bin` 目录加入 `$env:PATH`。
4. **显卡后端与无头 Chrome 沙盒限制**
   - `audio.cpp` 默认 `--backend vulkan` 支持 AMD / Intel / NVIDIA 显卡；若无兼容 GPU，加 `--backend cpu` 回退。
   - 若在受限沙盒终端运行 `hyperframes check` / `render`，无头 Chrome 可能因 Crashpad IPC 权限报错，切到常规非沙盒终端执行即可。
5. **Windows 下 Git 提示 `detected dubious ownership in repository`**
   - **解决**：按提示将目录加入安全白名单：
     ```powershell
     git config --global --add safe.directory "<你的仓库路径，使用正斜杠>"
     ```
