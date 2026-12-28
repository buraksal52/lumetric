"""Join the DEMO-02 frames into an animated GIF with a caption bar. Usage: python3 demo/scripts/demo02_gif.py FRAMES_DIR OUT_GIF"""
import glob, os, sys
from PIL import Image, ImageDraw
frames_dir, out = sys.argv[1:3]
CAP = {"a": "Target A (SYNTHETIC Testnet data): 4 payers, each with its own funder, each paying its own fee",
       "b": "Target B (SYNTHETIC Testnet data): 1 payer, 4 fee-bump transactions paid by a sponsor; same 100 XLM volume"}
imgs = []
for f in sorted(glob.glob(os.path.join(frames_dir, "*.png"))):
    im = Image.open(f).convert("RGB"); im = im.resize((1000, int(im.height * 1000 / im.width)))
    bar = Image.new("RGB", (im.width, 34), (20, 24, 32)); ImageDraw.Draw(bar).text((10, 10), CAP[os.path.basename(f)[3]], fill=(240, 240, 240))
    canvas = Image.new("RGB", (im.width, im.height + 34)); canvas.paste(bar, (0, 0)); canvas.paste(im, (0, 34)); imgs.append(canvas.quantize(colors=128))
imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=2200, loop=0, optimize=True)
print(out, len(imgs), "frames", os.path.getsize(out) // 1024, "KB")
