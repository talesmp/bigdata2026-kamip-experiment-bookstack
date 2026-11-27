import sys, pathlib
from PIL import Image, ImageDraw, ImageFont
arc_dir, ours_dir, out_dir, label = map(pathlib.Path, sys.argv[1:4]) + [sys.argv[4]] if False else (pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4])
out_dir.mkdir(parents=True, exist_ok=True)
W = 1200
try:
    font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 34)
except Exception:
    font = ImageFont.load_default()
for ours in sorted(ours_dir.glob('*.png')):
    arc = arc_dir / ours.name
    if not arc.exists():
        continue
    a, o = Image.open(arc).convert('RGB'), Image.open(ours).convert('RGB')
    a = a.resize((W, round(a.height * W / a.width))); o = o.resize((W, round(o.height * W / o.width)))
    H = max(a.height, o.height) + 60
    sheet = Image.new('RGB', (2 * W + 20, H), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), f'ARC-Bench: {ours.stem}.png', fill='black', font=font)
    d.text((W + 30, 12), f'{label}: {ours.stem}', fill='black', font=font)
    sheet.paste(a, (0, 60)); sheet.paste(o, (W + 20, 60))
    d.line([(W + 10, 0), (W + 10, H)], fill=(200, 0, 0), width=4)
    sheet.save(out_dir / ours.name)
print('composites in', out_dir)
