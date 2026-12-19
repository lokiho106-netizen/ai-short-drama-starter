import asyncio
import json
import os
import edge_tts

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))
os.makedirs(OUT_DIR, exist_ok=True)

VOICE = "zh-CN-YunjianNeural"

ACT1_LINES = [
    "朝歌大殿里，老臣比干亲手把心放进铜盆。",
    "一柱香前，妲己捂胸倒在玉阶，却暗暗斜瞄王座。",
    "她说唯有忠臣七窍玲珑心，才能治好心病。",
    "纣王举杯大笑，抬刀要亲眼数一数圣人的心。",
]

ACT2_LINES = [
    "比干吞下密符，捂着空荡胸口，策马冲出城门。",
    "城外菜摊前，老妇甩着空心菜高声叫卖。",
    "比干急问人无心能否活命？老妇冷回：人无心，即死。",
    "王刀没杀死的忠臣，倒在了菜摊前。",
]


async def synth_act(name: str, lines: list[str], rate: str = "+18%"):
    text = " ".join(lines)
    mp3_path = os.path.join(OUT_DIR, f"{name}.mp3")
    meta_path = os.path.join(OUT_DIR, f"{name}_timings.json")
    communicate = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
    boundaries = []
    with open(mp3_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "text": chunk["text"],
                    "offset_s": chunk["offset"] / 1e7,
                    "duration_s": chunk["duration"] / 1e7,
                })
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"text": text, "rate": rate, "boundaries": boundaries}, f, ensure_ascii=False, indent=2)
    last_end = max((b["offset_s"] + b["duration_s"] for b in boundaries), default=0.0)
    print(f"[{name}] rate={rate} | words={len(boundaries)} | speech_end={last_end:.2f}s -> {mp3_path}")


async def main():
    await synth_act("act1_voice", ACT1_LINES, rate="+22%")
    await synth_act("act2_voice", ACT2_LINES, rate="+22%")


if __name__ == "__main__":
    asyncio.run(main())
