import io
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from app.clip_model import encode_image
from app.db import client
from app.safety import check
from app.detect import detect

app = FastAPI(title="Visual-Lens")
app.mount("/api/images_384", StaticFiles(directory="data/images_384"), name="images")
BAD_FILE = "Please upload a JPG, PNG or WebP under 10 MB."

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
            "brand": p.get("brand"), "price": p.get("price"),
            "type": p.get("article_type"), "image_url": "/api/" + p["image_path"]}

@app.post("/api/detect")
def detect_objects(file: UploadFile = File(...)):
    img = load_image(file.file.read())
    _, warning = check(img)
    return {"warning": warning, "width": img.width, "height": img.height, "boxes": detect(img)}

@app.post("/api/search")
def search(file: UploadFile = File(...), box: str = Form(""), k: int = Form(10)):
    img = load_image(file.file.read())
    vec, warning = check(img)
    if box:  # "x0,y0,x1,y1" in the same pixels /api/detect returned
        vec = encode_image(img.crop(tuple(map(int, box.split(",")))))
    hits = client.query_points("products", query=vec.tolist(), limit=k).points
    return {"warning": warning, "results": [to_result(h) for h in hits]}

@app.get("/api/health")
def health():
    return {"ok": True, "products": client.count("products").count}