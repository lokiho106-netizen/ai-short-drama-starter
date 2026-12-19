import os
import sys
from magpie_client import run_and_wait

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))
os.makedirs(OUT_DIR, exist_ok=True)

PALACE_PROMPT = (
    "Vertical 9:16 vintage 1970s hand-inked 2D cartoon cel animation still, strictly flat cel shading with thin variable-width "
    "warm sepia-black dip-pen ink outlines (#170b08) and slight hand-drawn wobble, no 3D, no gradients, no text or subtitles. "
    "Locked five-color palette: deep cobalt-blue palace shadows, warm salmon-pink skin with hard cel shadow edge, crimson red and "
    "burnished gold brocade robes, pale cream-ivory highlights, and muted bronze-green guard armor. "
    "Inside a grand ancient Chinese Shang Dynasty palace throne hall lit by one warm diagonal light shaft across cool cobalt shadows: "
    "in the lower-left foreground stands elderly minister Bigan—tall, gaunt, long flowing silver-white beard, deep wrinkles, hooded fierce eyes, "
    "wearing a tall black ancient Shang court cap and pale cream-and-indigo official robe, solemnly holding an ornate green-bronze ritual basin "
    "containing a softly glowing crimson-jade crystal heart artifact. "
    "Behind him on raised jade steps, slender sharp-featured consort Daji with long straight jet-black hair, gold hairpins, narrow sly eyes, "
    "and a rich crimson-and-gold embroidered phoenix robe leans dramatically clutching her chest while casting a cunning sideways glance. "
    "Above on the dark bronze throne sits bulky broad-shouldered King Zhou with heavy jowls, pointed dark beard, golden crown, crimson-black royal robe, "
    "grinning smugly while raising a Shang bronze wine goblet. Two bronze-green armored palace guards stand rigidly beside carved red pillars. "
    "Vintage cel grain, crisp dark dip-pen linework, expressive caricatured proportions."
)

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "palace"
    if stage == "palace":
        out = os.path.join(OUT_DIR, "ref_palace.png")
        try:
            run_and_wait("generate_image", {
                "prompt": PALACE_PROMPT,
                "size": "9:16",
                "quality": "high",
            }, out)
        except Exception as e:
            print(f"[FALLBACK] Default image model failed ({e}), trying minimax-code/MiniMax-Image...", flush=True)
            run_and_wait("generate_image", {
                "model": "minimax-code/MiniMax-Image",
                "prompt": PALACE_PROMPT,
                "size": "9:16",
            }, out)
    elif stage == "market":
        ref_palace = os.path.join(OUT_DIR, "ref_palace.png")
        out = os.path.join(OUT_DIR, "ref_market.png")
        MARKET_PROMPT = (
            "Keep the exact same vintage hand-inked 2D cartoon cel animation art style, variable-width warm sepia-black ink outlines (#170b08), "
            "flat cel shading, locked palette (cobalt blue shadows, warm salmon-pink skin, pale cream, crimson-gold accents, vivid green accent), "
            "and the exact same elderly white-bearded minister Bigan (tall gaunt build, long silver-white beard, tall black Shang scholar cap, "
            "pale cream-and-indigo official robe) from the reference image. No text or subtitles. "
            "Scene outside a massive weathered stone ancient Shang Dynasty city gate at dusk under a pale lilac-blue sky with warm salmon sunset edge "
            "and hard diagonal cobalt-blue shadows: elderly minister Bigan sits atop a pale cream-white horse on the left, pulling the reins taut, "
            "one hand clutched tightly over his chest, leaning down with wide shocked eyes. "
            "On the right beside a weathered wooden roadside market stall and woven bamboo basket stands a short, hunched, deeply wrinkled elderly peasant woman "
            "in faded indigo-brown patched hemp clothing, gesturing casually with one gnarled hand while holding up a crisp bunch of bright green "
            "hollow-stem vegetables (water spinach / kongxincai). Cobblestone street with broken stone masonry lines, distant ancient palace towers with faint rising smoke."
        )
        try:
            run_and_wait("generate_image", {
                "prompt": MARKET_PROMPT,
                "reference_images": [ref_palace],
                "size": "9:16",
                "quality": "high",
            }, out)
        except Exception as e:
            print(f"[FALLBACK] Default image model failed ({e}), trying minimax-code/MiniMax-Image...", flush=True)
            run_and_wait("generate_image", {
                "model": "minimax-code/MiniMax-Image",
                "prompt": MARKET_PROMPT,
                "reference_images": [ref_palace],
                "size": "9:16",
            }, out)
