# SPDX-License-Identifier: MIT
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
root = Path(__file__).resolve().parents[1]
img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.rounded_rectangle([18, 18, 238, 238], radius=42, fill="#12355B", outline="#4CC9F0", width=10)
try:
    font = ImageFont.truetype("arialbd.ttf", 104)
except OSError:
    font = ImageFont.load_default()
box = draw.textbbox((0, 0), "D", font=font)
draw.text(((256 - (box[2] - box[0])) / 2 - box[0], (256 - (box[3] - box[1])) / 2 - box[1] - 4), "D", font=font, fill="white")
img.save(root / "driverforge.ico", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
