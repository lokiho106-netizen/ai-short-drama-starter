import asyncio
import json
import os
import edge_tts

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))
VOICE = "zh-CN-YunjianNeural"

SHOTS = [
    {
        "id": "shot1",
        "text": "朝歌大殿里，老臣比干亲手把心放进铜盆。这一切，源于一柱香前。",
        "rate": "+24%",
    },
    {
        "id": "shot2",
        "text": "妲己捂胸倒在玉阶，说唯有七窍玲珑心能救命。纣王大笑亮刀，要亲眼数圣人的心。",
        "rate": "+34%",
    },
    {
        "id": "shot3",
        "text": "比干吞符不死，捂胸策马冲出城门。菜摊老妇甩着空心菜，他急问：人无心能活吗？",
        "rate": "+34%",
    },
    {
        "id": "shot4",
        "text": "老妇头也不抬：人无心，即死！王刀没杀死的忠臣，倒在了菜摊前。",
        "rate": "+22%",
    },
]


async def synth_one(shot: dict):
    mp3_path = os.path.join(OUT_DIR, f"{shot['id']}_vo.mp3")
    meta_path = os.path.join(OUT_DIR, f"{shot['id']}_vo.json")
    comm = edge_tts.Communicate(shot["text"], VOICE, rate=shot["rate"], boundary="WordBoundary")
    boundaries = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "text": chunk["text"],
                    "offset_s": chunk["offset"] / 1e7,
                    "duration_s": chunk["duration"] / 1e7,
                })
    speech_end = max((b["offset_s"] + b["duration_s"] for b in boundaries), default=0.0)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "id": shot["id"],
            "text": shot["text"],
            "rate": shot["rate"],
            "speech_end": speech_end,
            "boundaries": boundaries,
        }, f, ensure_ascii=False, indent=2)
    print(f"[{shot['id']}] rate={shot['rate']} | words={len(boundaries)} | speech_end={speech_end:.2f}s")


async def main():
    for s in SHOTS:
        await synth_one(s)


if __name__ == "__main__":
    asyncio.run(main())
