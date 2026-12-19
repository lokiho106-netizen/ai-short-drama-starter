import os
import sys
from magpie_client import run_and_wait

OUT_DIR = os.environ.get("BIGAN_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))

ACT1_PROMPT = (
    "Maintain the exact vintage 1970s hand-inked 2D cartoon cel animation style, variable-width dark sepia-black ink outlines, "
    "flat cel colors, cobalt-blue shadows, and the exact character designs from the starting frame throughout every shot. "
    "Strictly 2D cel animation, no 3D realism, no on-screen text, no subtitles, no spoken dialogue — only dramatic ancient Chinese "
    "percussion, tense strings, and subtle ambient sound effects. "
    "Shot 1 (0s-3.5s): Starting from the opening frame, slow tense camera push-in inside the cobalt-blue Shang palace hall as "
    "elderly white-bearded minister Bigan grimly lowers the softly glowing crimson-jade heart relic into the bronze basin, pale incense smoke drifting behind him. "
    "Shot 2 (3.5s-7.5s): Fast whip-pan zoom cut to raised pale jade steps — slender consort Daji in crimson-and-gold phoenix robe "
    "dramatically sinks onto the steps clutching her chest as if fainting, then subtly flicks her eyes sideways with a sly cunning smirk toward the throne; "
    "green-armored palace guards exchange shocked wide-eyed glances. "
    "Shot 3 (7.5s-11.5s): Low-angle punch-in onto the throne — bulky golden-crowned King Zhou throws his head back laughing smugly with his bronze goblet, "
    "then slams his cup and raises an ornate ceremonial bronze blade while Daji extends a slender pointing finger toward Bigan. "
    "Shot 4 (11.5s-15.0s): Dramatic wide tracking shot — gaunt minister Bigan clenches his jaw in fierce resolve, swallows a tiny crimson paper talisman "
    "that bursts with a brief warm golden flash, clutches his pale robe over his chest, and strides firmly out through the towering palace doors as guards step back."
)

ACT2_PROMPT = (
    "Maintain the exact vintage 1970s hand-inked 2D cartoon cel animation style, variable-width dark sepia-black ink outlines, "
    "flat cel colors, cobalt-blue dusk shadows, and the exact character designs of elderly white-bearded minister Bigan from the images throughout every shot. "
    "Strictly 2D cel animation, no 3D realism, no on-screen text, no subtitles, no spoken dialogue — only dramatic ancient Chinese "
    "guzheng/drum tension, horse hooves, market bustle ambience, and a sudden sharp shock sting at the climax. "
    "Shot 1 (0s-3.5s): Starting from the opening frame outside the ancient stone Shang city gate at dusk, dynamic tracking shot as "
    "elderly minister Bigan clutches his pale robe over his chest and rides his pale white horse rapidly past the gate arch, dust and wind sweeping behind him. "
    "Shot 2 (3.5s-7.0s): Quick camera drift onto the rustic roadside market stall — the short deeply-wrinkled elderly peasant woman energetically "
    "waves a fresh bright-green bunch of hollow-stem vegetables above her bamboo basket, hawking loudly while passing townsfolk glance curiously. "
    "Shot 3 (7.0s-11.0s): Tense shot-reverse-shot close-ups — Bigan yanks the horse reins to a sudden halt, leaning down pale and breathless asking an urgent question; "
    "cut to the old woman not even looking up, casually waving one gnarled hand with a blunt indifferent shrug. "
    "Shot 4 (11.0s-15.0s): Sharp dramatic punch-in on Bigan's face — his eyes snap wide open into pale discs with pinpoint pupils and his jaw drops in utter shock; "
    "final tragic cut to his tall black scholar cap tumbling and rolling onto the cobblestones right beside scattered green hollow-stem vegetables, "
    "with dark smoke rising slowly over the distant Shang palace towers under the dusky sky."
)


def generate_act(act: str):
    if act == "act1":
        ref_palace = os.path.join(OUT_DIR, "ref_palace.jpg")
        out = os.path.join(OUT_DIR, "clip1_palace.mp4")
        prompt = ACT1_PROMPT
        image = ref_palace
        refs = None
    elif act == "act2":
        ref_market = os.path.join(OUT_DIR, "ref_market.jpg")
        ref_palace = os.path.join(OUT_DIR, "ref_palace.jpg")
        out = os.path.join(OUT_DIR, "clip2_market.mp4")
        prompt = ACT2_PROMPT
        image = ref_market
        refs = [ref_palace]
    else:
        raise ValueError(f"Unknown act: {act}")

    models = ["minimax-code/MiniMax-H3", "minimax-code-global/MiniMax-H3"]
    last_err = None
    for model in models:
        args = {
            "model": model,
            "prompt": prompt,
            "seconds": 15,
            "size": "9:16",
            "image": image,
        }
        if refs:
            args["reference_images"] = refs
        try:
            print(f"[TRY] {act} with {model} (15s, 9:16)...", flush=True)
            run_and_wait("generate_video", args, out, max_polls=60)
            return
        except Exception as e:
            print(f"[ERR] {model} failed: {e}", flush=True)
            last_err = e
            # If reference_images caused an issue with first-frame image, retry without reference_images
            if refs and ("both" in str(e).lower() or "reference" in str(e).lower() or "400" in str(e)):
                try:
                    args_no_ref = dict(args)
                    args_no_ref.pop("reference_images", None)
                    print(f"[RETRY] {act} with {model} without reference_images...", flush=True)
                    run_and_wait("generate_video", args_no_ref, out, max_polls=60)
                    return
                except Exception as e2:
                    print(f"[ERR] retry failed: {e2}", flush=True)
                    last_err = e2
    raise RuntimeError(f"All models failed for {act}: {last_err}")


if __name__ == "__main__":
    generate_act(sys.argv[1])
