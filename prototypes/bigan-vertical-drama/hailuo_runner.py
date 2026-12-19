import os
import sys
import time
from magpie_client import mcp_call, extract_files, extract_pending_id, download_file, run_and_wait

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))


def poll_existing(pending_id: str, out_path: str, max_polls: int = 60):
    print(f"[POLL-START] {pending_id} -> {out_path}", flush=True)
    for i in range(1, max_polls + 1):
        resp = mcp_call("generation_result", {"id": pending_id}, req_id=i)
        if "error" in resp:
            raise RuntimeError(f"MCP error: {resp['error']}")
        if resp.get("result", {}).get("isError"):
            raise RuntimeError(f"Tool error: {resp['result']}")
        urls = extract_files(resp)
        if urls:
            size = download_file(urls[0], out_path)
            print(f"[DONE] Downloaded {urls[0]} -> {out_path} ({size} bytes)", flush=True)
            return
        pid = extract_pending_id(resp) or pending_id
        print(f"[POLL {i}/{max_polls}] still pending ({pid})...", flush=True)
        pending_id = pid
        time.sleep(3)
    raise TimeoutError(f"Timed out polling {pending_id}")


def gen_shot(name: str, ref_img: str, prompt: str, seconds: int = 6):
    out_path = os.path.join(OUT_DIR, f"{name}.mp4")
    run_and_wait("generate_video", {
        "model": "minimax-code/MiniMax-Hailuo-2.3",
        "prompt": prompt,
        "seconds": seconds,
        "size": "9:16",
        "image": ref_img,
    }, out_path, max_polls=60)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "poll":
        poll_existing(sys.argv[2], sys.argv[3])
    elif cmd == "shot3":
        gen_shot(
            "clip3_market",
            os.path.join(OUT_DIR, "ref_market.jpg"),
            (
                "Vintage 1970s hand-inked 2D cartoon cel animation, variable sepia-black ink outlines, flat cel colors, cobalt dusk shadows, no text, no subtitles. "
                "Starting from the opening frame outside the ancient Shang stone city gate: the white horse snorts and shifts anxiously as "
                "elderly white-bearded minister Bigan clutches his pale robe over his chest and leans down urgently asking a question; "
                "the wrinkled elderly peasant woman waves her bunch of bright green hollow-stem vegetables casually and gestures dismissively as she answers bluntly, "
                "dust and distant palace smoke drifting in the wind. Smooth cinematic camera push-in."
            ),
            seconds=6,
        )
    elif cmd == "shot2":
        gen_shot(
            "clip2_daji_zhou",
            os.path.join(OUT_DIR, "ref_daji_zhou.jpg"),
            (
                "Vintage 1970s hand-inked 2D cartoon cel animation, variable sepia-black ink outlines, flat cel colors, cobalt blue palace shadows, no text, no subtitles. "
                "Starting from the opening frame on the palace jade steps: crimson-and-gold robed Daji dramatically clutches her chest leaning weakly while casting a sharp cunning smirk sideways and pointing a slender finger forward; "
                "behind her on the throne, bulky golden-crowned King Zhou throws his head back laughing smugly, slamming his bronze goblet and raising an ornate ceremonial bronze dagger; "
                "green-armored guards exchange shocked wide-eyed glances. Dynamic dramatic camera push-in."
            ),
            seconds=6,
        )
    elif cmd == "shot4":
        gen_shot(
            "clip4_twist",
            os.path.join(OUT_DIR, "ref_twist.jpg"),
            (
                "Vintage 1970s hand-inked 2D cartoon cel animation, variable sepia-black ink outlines, flat cel colors, cobalt dusk shadows, no text, no subtitles. "
                "Starting from the opening frame: dramatic sudden punch-in on elderly minister Bigan's stunned face as his eyes widen in sheer shock and his jaw drops, "
                "then the camera tilts down rapidly as his tall black Shang scholar cap tumbles and rolls across the cobblestones right next to scattered bright green hollow-stem vegetables, "
                "while ominous dark smoke curls slowly up from the distant ancient Shang palace towers under the twilight sky."
            ),
            seconds=6,
        )
