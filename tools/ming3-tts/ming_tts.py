#!/usr/bin/env python3
"""Local Ming 3.0 TTS (0.5B GGUF / audio.cpp Vulkan) wrapper for HyperFrames workflows.

Zero external Python dependencies (uses Python standard library only).
Always passes text & instructions via UTF-8 JSON (--request-sequence) so Chinese
characters and punctuation work reliably on Windows without codepage corruption.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CLI_BIN = SCRIPT_DIR / "bin" / "audiocpp_cli.exe"
DEFAULT_SERVER_BIN = SCRIPT_DIR / "bin" / "audiocpp_server.exe"
DEFAULT_MODELS_DIR = SCRIPT_DIR / "models"


def find_default_model() -> Path:
    for name in ("ming-3.0-tts-0.5b-q8_0.gguf", "ming-3.0-tts-0.5b-bf16.gguf"):
        candidate = DEFAULT_MODELS_DIR / name
        if candidate.exists():
            return candidate
    ggufs = sorted(DEFAULT_MODELS_DIR.glob("*.gguf")) if DEFAULT_MODELS_DIR.exists() else []
    if ggufs:
        return ggufs[0]
    raise FileNotFoundError(
        f"No Ming 3.0 TTS GGUF model found in {DEFAULT_MODELS_DIR}. "
        "Expected ming-3.0-tts-0.5b-q8_0.gguf or ming-3.0-tts-0.5b-bf16.gguf."
    )


def wav_info(path: Path) -> dict[str, Any]:
    with wave.open(str(path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        channels = wf.getnchannels()
        duration_s = round(frames / float(rate), 3) if rate > 0 else 0.0
    return {
        "duration_s": duration_s,
        "sample_rate": rate,
        "channels": channels,
        "bytes": path.stat().st_size,
    }


def resolve_task(item: dict[str, Any]) -> str:
    task = (item.get("task") or "auto").lower()
    if task != "auto":
        return task
    if item.get("voice_ref") or item.get("speaker_emb"):
        return "clon"
    if item.get("instruct") and not item.get("template_name"):
        return "vdes"
    return "tts"


def build_audiocpp_request(item: dict[str, Any], req_id: str, task: str) -> dict[str, Any]:
    req: dict[str, Any] = {
        "id": req_id,
        "text": str(item["text"]),
    }
    lang = item.get("language") or item.get("lang") or "zh"
    options: dict[str, Any] = {}

    # Determine template_name
    template_name = item.get("template_name")
    if not template_name:
        if item.get("dialect"):
            template_name = "dialect"
        elif item.get("emotion"):
            template_name = "emotion"
        elif item.get("voice_id"):
            template_name = "ip"
        elif any(item.get(k) for k in ("speed", "pitch", "volume")):
            template_name = "basic"
        elif task == "vdes":
            template_name = "voice_design"
        else:
            template_name = "tts"

    if template_name != "dialect":
        req["language"] = lang
        options["language"] = lang

    if template_name not in ("tts", "voice_design"):
        options["template_name"] = template_name
    elif template_name == "voice_design" and task != "vdes":
        options["template_name"] = "voice_design"

    if item.get("instruct"):
        options["instruct"] = str(item["instruct"])
    if item.get("instruction_schema"):
        options["instruction_schema"] = str(item["instruction_schema"])
    if item.get("emotion"):
        options["emotion"] = str(item["emotion"])
    if item.get("dialect"):
        options["dialect"] = str(item["dialect"])
    if item.get("voice_id"):
        options["voice_id"] = str(item["voice_id"])
    if item.get("speed"):
        options["speed"] = str(item["speed"])
    if item.get("pitch"):
        options["pitch"] = str(item["pitch"])
    if item.get("volume"):
        options["volume"] = str(item["volume"])

    if item.get("voice_ref"):
        req["voice_ref"] = str(Path(item["voice_ref"]).resolve())
    if item.get("ref_text") or item.get("reference_text"):
        options["reference_text"] = str(item.get("ref_text") or item.get("reference_text"))
    if item.get("speaker_emb"):
        options["speaker_embedding_file"] = str(Path(item["speaker_emb"]).resolve())
    if item.get("export_emb"):
        export_path = Path(item["export_emb"]).resolve()
        export_path.parent.mkdir(parents=True, exist_ok=True)
        options["export_speaker_embedding_file"] = str(export_path)

    if item.get("seed") is not None:
        req["seed"] = int(item["seed"])
    if item.get("guidance_scale") is not None:
        options["guidance_scale"] = item["guidance_scale"]
    if item.get("temperature") is not None:
        options["temperature"] = item["temperature"]
    if item.get("sigma") is not None:
        options["sigma"] = item["sigma"]
    if item.get("text_chunk_size") is not None:
        options["text_chunk_size"] = int(item["text_chunk_size"])
    if item.get("raw_text"):
        options["raw_text"] = True
    if item.get("trim_silence") is False:
        options["trim_silence"] = False

    if isinstance(item.get("options"), dict):
        options.update(item["options"])

    if options:
        req["options"] = options
    return req


def run_sequence(
    cli_bin: Path,
    model_path: Path,
    task: str,
    requests: list[dict[str, Any]],
    out_dir: Path,
    backend: str = "vulkan",
    device: int = 0,
    threads: int = 8,
    verbose: bool = False,
) -> float:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".json",
        encoding="utf-8",
        delete=False,
    ) as tf:
        json.dump({"requests": requests}, tf, ensure_ascii=False, indent=2)
        seq_path = Path(tf.name)

    cmd = [
        str(cli_bin),
        "--family", "ming3_tts",
        "--task", task,
        "--backend", backend,
        "--device", str(device),
        "--threads", str(threads),
        "--model", str(model_path),
        "--request-sequence", str(seq_path),
        "--out-dir", str(out_dir),
        "--metrics",
    ]
    if verbose:
        cmd.append("--log")

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=not verbose,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = round(time.perf_counter() - t0, 3)
        if proc.returncode != 0:
            err_msg = ""
            if not verbose:
                err_msg = f"\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            raise RuntimeError(f"audiocpp_cli failed (exit {proc.returncode}){err_msg}")
        return elapsed
    finally:
        if seq_path.exists():
            seq_path.unlink()


def cmd_speak(args: argparse.Namespace) -> int:
    text = args.text
    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8").strip()
    if not text:
        print("Error: --text or --text-file is required.", file=sys.stderr)
        return 2

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    model_path = Path(args.model).resolve() if args.model else find_default_model()

    item = {
        "text": text,
        "task": args.task,
        "language": args.lang,
        "template_name": args.template,
        "instruct": args.instruct,
        "voice_ref": args.voice_ref,
        "ref_text": args.ref_text,
        "speaker_emb": args.speaker_emb,
        "export_emb": args.export_emb,
        "emotion": args.emotion,
        "dialect": args.dialect,
        "voice_id": args.voice_id,
        "speed": args.speed,
        "pitch": args.pitch,
        "volume": args.volume,
        "seed": args.seed,
        "guidance_scale": args.guidance_scale,
        "temperature": args.temperature,
        "sigma": args.sigma,
        "text_chunk_size": args.text_chunk_size,
        "raw_text": args.raw_text,
        "trim_silence": not args.no_trim_silence,
    }
    task = resolve_task(item)
    req_id = out_path.stem

    with tempfile.TemporaryDirectory(prefix="ming3_tts_") as tmpdir:
        tmp_out_dir = Path(tmpdir)
        req = build_audiocpp_request(item, req_id, task)
        elapsed = run_sequence(
            cli_bin=Path(args.cli_bin).resolve(),
            model_path=model_path,
            task=task,
            requests=[req],
            out_dir=tmp_out_dir,
            backend=args.backend,
            device=args.device,
            threads=args.threads,
            verbose=args.verbose,
        )
        generated = tmp_out_dir / f"{req_id}.wav"
        if not generated.exists():
            wavs = list(tmp_out_dir.glob("*.wav"))
            if not wavs:
                raise RuntimeError("No WAV file produced by audiocpp_cli.")
            generated = wavs[0]
        shutil.move(str(generated), str(out_path))

    info = wav_info(out_path)
    rtf = round(elapsed / info["duration_s"], 3) if info["duration_s"] > 0 else 0.0
    result = {
        "ok": True,
        "engine": "ming3_tts",
        "task": task,
        "backend": args.backend,
        "path": str(out_path),
        "wall_s": elapsed,
        "rtf": rtf,
        **info,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    script_path = Path(args.script).resolve()
    payload = json.loads(script_path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        defaults: dict[str, Any] = {}
        lines = payload
    else:
        defaults = dict(payload.get("defaults", {}))
        lines = list(payload.get("lines", []))

    if not lines:
        print("Error: script contains no lines.", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = Path(args.model).resolve() if args.model else find_default_model()

    # Group lines by task so the model loads at most once per task type.
    grouped: dict[str, list[tuple[int, str, dict[str, Any], dict[str, Any]]]] = {}
    resolved_items: list[tuple[str, dict[str, Any], str]] = []
    for idx, raw_line in enumerate(lines):
        merged = {**defaults, **raw_line}
        line_id = str(merged.get("id") or f"line_{idx + 1:02d}")
        task = resolve_task(merged)
        req = build_audiocpp_request(merged, line_id, task)
        grouped.setdefault(task, []).append((idx, line_id, merged, req))
        resolved_items.append((line_id, merged, task))

    total_wall = 0.0
    for task, entries in grouped.items():
        reqs = [entry[3] for entry in entries]
        wall = run_sequence(
            cli_bin=Path(args.cli_bin).resolve(),
            model_path=model_path,
            task=task,
            requests=reqs,
            out_dir=out_dir,
            backend=args.backend,
            device=args.device,
            threads=args.threads,
            verbose=args.verbose,
        )
        total_wall += wall

    cursor_s = float(args.start_offset)
    default_gap = float(args.gap)
    manifest_lines: list[dict[str, Any]] = []
    project_root = Path(args.project_root).resolve() if args.project_root else None

    for line_id, merged, task in resolved_items:
        wav_path = out_dir / f"{line_id}.wav"
        if not wav_path.exists():
            raise RuntimeError(f"Expected output file missing: {wav_path}")
        info = wav_info(wav_path)
        start_s = round(float(merged["start_s"]) if "start_s" in merged else cursor_s, 3)
        end_s = round(start_s + info["duration_s"], 3)
        gap_after = float(merged.get("gap_s", default_gap))
        cursor_s = round(end_s + gap_after, 3)

        rel_src = None
        if project_root:
            try:
                rel_src = wav_path.relative_to(project_root).as_posix()
            except ValueError:
                rel_src = wav_path.as_posix()

        entry: dict[str, Any] = {
            "id": line_id,
            "task": task,
            "speaker": merged.get("speaker") or merged.get("role") or "narrator",
            "text": merged["text"],
            "path": str(wav_path),
            "src": rel_src or wav_path.name,
            "start_s": start_s,
            "duration_s": info["duration_s"],
            "end_s": end_s,
            "sample_rate": info["sample_rate"],
            "channels": info["channels"],
        }
        manifest_lines.append(entry)

    total_duration_s = round(max((item["end_s"] for item in manifest_lines), default=0.0), 3)
    manifest = {
        "engine": "ming3_tts",
        "model": model_path.name,
        "backend": args.backend,
        "sample_rate": manifest_lines[0]["sample_rate"] if manifest_lines else 44100,
        "total_duration_s": total_duration_s,
        "wall_s": round(total_wall, 3),
        "lines": manifest_lines,
    }

    manifest_path = Path(args.manifest).resolve() if args.manifest else (out_dir / "manifest.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "manifest": str(manifest_path), "total_duration_s": total_duration_s, "count": len(manifest_lines), "wall_s": round(total_wall, 3)}, ensure_ascii=False, indent=2))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    model_path = Path(args.model).resolve() if args.model else find_default_model()
    server_bin = Path(args.server_bin).resolve()
    cmd = [
        str(server_bin),
        "--family", "ming3_tts",
        "--model", str(model_path),
        "--model-id", "ming-3.0-tts-0.5b",
        "--backend", args.backend,
        "--device", str(args.device),
        "--threads", str(args.threads),
        "--host", args.host,
        "--port", str(args.port),
    ]
    if args.ui:
        cmd.append("--ui")
    if args.verbose:
        cmd.append("--log")
    print(f"Starting Ming 3.0 TTS server at http://{args.host}:{args.port} (backend={args.backend})...", flush=True)
    return subprocess.call(cmd)


def cmd_devices(args: argparse.Namespace) -> int:
    cmd = [str(Path(args.cli_bin).resolve()), "--list-devices", "--json"]
    return subprocess.call(cmd)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Ming 3.0 TTS local CLI wrapper (audio.cpp Vulkan/CPU)")
    p.add_argument("--cli-bin", default=str(DEFAULT_CLI_BIN))
    p.add_argument("--server-bin", default=str(DEFAULT_SERVER_BIN))
    p.add_argument("--model", default=None, help="Path to Ming 3.0 TTS GGUF model (auto-detected by default)")
    p.add_argument("--backend", default="vulkan", choices=["vulkan", "cpu", "cuda", "rocm", "best"])
    p.add_argument("--device", type=int, default=0)
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--verbose", action="store_true")

    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("speak", help="Synthesize a single WAV clip")
    sp.add_argument("--text", help="Text to synthesize")
    sp.add_argument("--text-file", help="UTF-8 text file to synthesize")
    sp.add_argument("--out", required=True, help="Output WAV path")
    sp.add_argument("--task", default="auto", choices=["auto", "tts", "vdes", "clon"])
    sp.add_argument("--lang", default="zh", help="zh|en|ja|ko|de|fr|es")
    sp.add_argument("--template", default=None, help="tts|multilingual|basic|emotion|dialect|ip|voice_design|freeform")
    sp.add_argument("--instruct", default=None, help="Voice design description or freeform instruction")
    sp.add_argument("--voice-ref", default=None, help="Reference WAV path for zero-shot voice cloning")
    sp.add_argument("--ref-text", default=None, help="Transcript of --voice-ref for acoustic prefix cloning")
    sp.add_argument("--speaker-emb", default=None, help="Precomputed .safetensors/.pt speaker embedding")
    sp.add_argument("--export-emb", default=None, help="Export speaker embedding (.safetensors) while cloning")
    sp.add_argument("--emotion", default=None, help="Emotion label (uses template_name=emotion)")
    sp.add_argument("--dialect", default=None, help="cantonese or 'chuanyu dialect'")
    sp.add_argument("--voice-id", default=None, help="US_Emma|US_James|UK_George|UK_Charlotte")
    sp.add_argument("--speed", default=None, choices=["慢速", "中速", "快速"])
    sp.add_argument("--pitch", default=None, choices=["低", "中", "高"])
    sp.add_argument("--volume", default=None, choices=["低", "中", "高"])
    sp.add_argument("--seed", type=int, default=1895)
    sp.add_argument("--guidance-scale", type=float, default=None)
    sp.add_argument("--temperature", type=float, default=None)
    sp.add_argument("--sigma", type=float, default=None)
    sp.add_argument("--text-chunk-size", type=int, default=None)
    sp.add_argument("--raw-text", action="store_true")
    sp.add_argument("--no-trim-silence", action="store_true")
    sp.set_defaults(func=cmd_speak)

    bp = sub.add_parser("batch", help="Batch synthesize a script JSON into WAV clips + HyperFrames manifest.json")
    bp.add_argument("--script", required=True, help="Input script JSON file")
    bp.add_argument("--out-dir", required=True, help="Output directory for generated WAV files")
    bp.add_argument("--manifest", default=None, help="Output manifest JSON path (default: <out-dir>/manifest.json)")
    bp.add_argument("--project-root", default=None, help="HyperFrames project root to compute relative assets/... src paths")
    bp.add_argument("--start-offset", type=float, default=0.0, help="Initial timeline start offset in seconds")
    bp.add_argument("--gap", type=float, default=0.25, help="Default pause between lines in seconds")
    bp.set_defaults(func=cmd_batch)

    sv = sub.add_parser("serve", help="Run local OpenAI-compatible Ming 3.0 TTS HTTP server & WebUI")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8080)
    sv.add_argument("--ui", action="store_true", help="Enable embedded browser WebUI")
    sv.set_defaults(func=cmd_serve)

    dv = sub.add_parser("devices", help="List available Vulkan/CPU devices")
    dv.set_defaults(func=cmd_devices)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
