from collections import defaultdict
import easyocr, numpy as np, pandas as pd, torch
from rapidfuzz import fuzz, process

BRANDS = pd.read_parquet("data/catalog.parquet").brand.dropna().unique().tolist()
BRANDS_LOWER = [b.lower() for b in BRANDS]
READER = easyocr.Reader(["en"], gpu=torch.cuda.is_available())

def ocr_brand(img):
    """Brand printed on the product, e.g. 'N1KE' -> 'Nike'. Returns (brand, 0-1)."""
    best = (None, 0.0)
    for _, word, conf in READER.readtext(np.array(img)):
        if conf < 0.3 or len(word) < 3:
            continue
        m = process.extractOne(word.lower(), BRANDS_LOWER, scorer=fuzz.ratio, score_cutoff=85)
        if m and m[1] / 100 > best[1]:
            best = (BRANDS[m[2]], m[1] / 100)
    return best

def neighbour_vote(hits):
    """Brand most common among the nearest products, weighted by similarity."""
    votes, total = defaultdict(float), sum(h.score for h in hits) or 1.0
    for h in hits:
        if b := h.payload.get("brand"):
            votes[b] += h.score
    if not votes:
        return None, 0.0
    brand = max(votes, key=votes.get)
    return brand, votes[brand] / total

def fuse(img, hits):
    scores = defaultdict(float)
    o_brand, o_score = ocr_brand(img)
    v_brand, v_score = neighbour_vote(hits)
    if o_brand:
        scores[o_brand] += 0.6 * o_score
    if v_brand:
        scores[v_brand] += 0.4 * v_score
    if not scores:
        return {"brand": None, "confidence": 0.0, "label": "Brand unknown"}
    brand = max(scores, key=scores.get)
    conf = round(scores[brand], 2)
    label = (f"Brand: {brand}" if conf >= 0.7 else f"Possibly {brand}" if conf >= 0.4 else "Brand unknown")
    return {"brand": brand if conf >= 0.4 else None, "confidence": conf, "label": label}