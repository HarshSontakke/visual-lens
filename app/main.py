import io, sqlite3, threading, time
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from app.clip_model import encode_image
from app.db import client
from app.safety import check
from app.detect import detect
from app.query import parse_query, guided
from app.brand import fuse
from app.scope import scope

app = FastAPI(title="Visual-Lens")
app.mount("/api/images_384", StaticFiles(directory="data/images_384"), name="images")
BAD_FILE = "Please upload a JPG, PNG or WebP under 10 MB."
FEEDBACK = sqlite3.connect("data/feedback.db", check_same_thread=False)
FEEDBACK.execute("CREATE TABLE IF NOT EXISTS feedback (ts REAL, issue TEXT, detail TEXT, result_ids TEXT)")
LOCK = threading.Lock()
CATALOG = pd.read_parquet("data/catalog.parquet")
FLIPKART = Path("data/flipkart.parquet")
ALL_BRANDS = CATALOG.brand.dropna().tolist() + (pd.read_parquet(FLIPKART).brand.dropna().tolist() if FLIPKART.exists() else [])
BRANDS = {b.lower(): b for b in ALL_BRANDS}
GENDERS = {"men": "Men", "man": "Men", "male": "Men", "women": "Women", "woman": "Women",
           "female": "Women", "ladies": "Women", "boys": "Boys", "boy": "Boys",
           "girls": "Girls", "girl": "Girls", "unisex": "Unisex"}

def load_image(data: bytes) -> Image.Image:
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, BAD_FILE)
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception:
        raise HTTPException(400, BAD_FILE)
    img.thumbnail((1024, 1024))
    return img

def to_result(hit):
    p = hit.payload
    return {"id": hit.id, "score": round(hit.score, 3), "name": p["name"],
            "brand": p.get("brand"), "price": p.get("price"), "type": p.get("article_type"),
            "image_url": p.get("image_url") or "/api/" + p["image_path"],
            "url": p.get("url"), "source": p.get("source", "catalog")}

@app.post("/api/detect")
def detect_objects(file: UploadFile = File(...)):
    img = load_image(file.file.read())
    _, warning = check(img)
    return {"warning": warning, "width": img.width, "height": img.height, "boxes": detect(img)}

@app.post("/api/search")
def search(file: UploadFile = File(...), box: str = Form(""), text: str = Form(""),
           price_min: float | None = Form(None), price_max: float | None = Form(None),
           brand: str = Form(""), gender: str = Form(""), k: int = Form(10)):
    img = load_image(file.file.read())
    vec, warning = check(img)
    crop = img.crop(tuple(map(int, box.split(",")))) if box else img
    if box:
        vec = encode_image(crop)
    ok, looks_like = scope(vec)
    if not ok:
        return {"warning": f"This looks like {looks_like}. Visual-Lens doesn't have that kind of product yet, "
                           "so there are no matching products to show.",
                "brand": None, "understood": None, "results": []}
    plain = client.query_points("products", query=vec.tolist(), limit=10).points
    top = plain[0].payload if plain else {}
    brand = BRANDS.get(brand.strip().lower(), brand.strip())
    gender = GENDERS.get(gender.strip().lower(), gender.strip())
    style, flt = parse_query(text, top.get("price"), price_min, price_max, brand or None, gender or None)
    query = guided(vec, style, f"a photo of {top.get('article_type') or 'a product'}")
    hits = client.query_points("products", query=query.tolist(), query_filter=flt, limit=k).points
    return {"warning": warning, "brand": fuse(crop, plain),
            "understood": {"style": style, "filter": str(flt) if flt else None},
            "results": [to_result(h) for h in hits]}

@app.post("/api/feedback", status_code=204)
def feedback(issue: str = Form(...), detail: str = Form(""), result_ids: str = Form("")):
    with LOCK:
        FEEDBACK.execute("INSERT INTO feedback VALUES (?, ?, ?, ?)", (time.time(), issue, detail, result_ids))
        FEEDBACK.commit()

@app.get("/api/filters")
def filters():
    return {"brands": CATALOG.brand.value_counts().head(200).index.tolist(),
            "genders": sorted(CATALOG.gender.dropna().unique().tolist()),
            "price_min": float(CATALOG.price.min()), "price_max": float(CATALOG.price.max())}

@app.get("/api/health")
def health():
    return {"ok": True, "products": client.count("products").count}