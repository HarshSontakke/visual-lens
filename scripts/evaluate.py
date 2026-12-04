"""Type precision@10 and Recall@10 on data/test/queries.csv. Run: python -m scripts.evaluate"""
import pandas as pd
from PIL import Image, ImageOps
from app.clip_model import encode_image
from app.db import client

tests = pd.read_csv("data/test/queries.csv", encoding="utf-8-sig")
type_prec, n_type, found, n_exact = 0.0, 0, 0, 0
for t in tests.itertuples():
    img = ImageOps.exif_transpose(Image.open(t.query_path)).convert("RGB")
    hits = client.query_points("products", query=encode_image(img).tolist(), limit=10).points
    if pd.notna(t.article_type):
        n_type += 1
        type_prec += sum(h.payload.get("article_type") == t.article_type for h in hits) / len(hits)
    if pd.notna(t.correct_id):
        n_exact += 1
        found += int(t.correct_id) in [h.id for h in hits]

if n_type:
    print(f"Type precision@10: {type_prec / n_type:.2f} on {n_type} photos")
if n_exact:
    print(f"Recall@10: {found / n_exact:.2f} on {n_exact} exact-item photos")
