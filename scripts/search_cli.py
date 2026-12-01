import sys
from PIL import Image, ImageOps
from app.clip_model import encode_image
from app.db import client

img = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
hits = client.query_points("products", query=encode_image(img).tolist(), limit=10).points
for h in hits:
    p = h.payload
    print(f"{h.score:.3f}  {p['name']}  | {p.get('brand')} | Rs {p.get('price')}")