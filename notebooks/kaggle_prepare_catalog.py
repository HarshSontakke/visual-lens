"""Builds the Visual-Lens catalog on Kaggle: catalog.parquet, embeddings.npy and images_384.zip.

How to run (Kaggle notebook):
  1. Settings -> Accelerator -> GPU T4 x2, and Settings -> Internet -> On.
  2. + Add Input -> dataset "paramaggarwal/fashion-product-images-dataset"
     (Fashion Product Images Dataset by Param Aggarwal, MIT licence).
  3. In the first cell run:  !pip install -q open_clip_torch
  4. Paste this file into the next cell and run it.
  5. Download the three files from /kaggle/working into data/ and unzip images_384.zip there.
"""
import glob, json, os, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np, open_clip, pandas as pd, torch
from PIL import Image
from tqdm import tqdm

# ---------- Step 1: resize images and build the product table ----------
hits = [Path(p).parent for p in glob.glob("/kaggle/input/**/styles.csv", recursive=True)
        if (Path(p).parent / "styles").is_dir()]
print("Found:", hits)
SRC = hits[0]
OUT = Path("/kaggle/working")
IMG_OUT = OUT / "images_384"
IMG_OUT.mkdir(parents=True, exist_ok=True)

styles = pd.read_csv(SRC / "styles.csv", on_bad_lines="skip")

def process(pid):
    dst = IMG_OUT / f"{pid}.jpg"
    if not dst.exists():                      # already resized earlier? skip it
        try:
            img = Image.open(SRC / "images" / f"{pid}.jpg")
            img.draft("RGB", (384, 384))      # decode the JPEG at a smaller size: much faster
            img = img.convert("RGB")
            img.thumbnail((384, 384))
            img.save(dst, quality=85)
        except Exception:
            return None
    try:
        with open(SRC / "styles" / f"{pid}.json") as f:
            d = json.load(f)["data"]
        return pid, d.get("brandName"), d.get("price")
    except Exception:
        return pid, None, None

with ThreadPoolExecutor(max_workers=16) as ex:
    results = list(tqdm(ex.map(process, styles.id), total=len(styles)))

info = {r[0]: r[1:] for r in results if r}
rows = []
for r in styles.itertuples():
    if r.id not in info:
        continue
    brand, price = info[r.id]
    rows.append(dict(id=int(r.id), image_path=f"images_384/{r.id}.jpg",
                     name=r.productDisplayName, brand=brand, price=price,
                     category=r.masterCategory, sub_category=r.subCategory,
                     article_type=r.articleType, colour=r.baseColour,
                     gender=r.gender, usage=r.usage))

catalog = pd.DataFrame(rows)
catalog.to_parquet(OUT / "catalog.parquet", index=False)
print(len(catalog), "products;", catalog.brand.notna().mean(), "have a brand")

# ---------- Step 2: CLIP image embeddings (GPU) ----------
device = "cuda" if torch.cuda.is_available() else "cpu"
model, _, preprocess = open_clip.create_model_and_transforms(
    "ViT-B-32", pretrained="openai", device=device)   # must match app/clip_model.py
model.eval()

paths = [OUT / p for p in catalog.image_path]
vecs = []
with torch.no_grad():
    for i in tqdm(range(0, len(paths), 64)):
        batch = torch.stack([preprocess(Image.open(p).convert("RGB"))
                             for p in paths[i:i + 64]]).to(device)
        v = model.encode_image(batch)
        v = v / v.norm(dim=-1, keepdim=True)
        vecs.append(v.float().cpu().numpy())

np.save(OUT / "embeddings.npy", np.concatenate(vecs))  # same row order as catalog.parquet

# ---------- Step 3: zip the resized images for download ----------
shutil.make_archive(str(OUT / "images_384"), "zip", root_dir=OUT, base_dir="images_384")
shutil.rmtree(IMG_OUT)
print(sorted(os.listdir(OUT)))