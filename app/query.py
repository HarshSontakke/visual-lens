import re
from qdrant_client import models
from app.clip_model import encode_text

NUM = r"(?:rs\.?|₹)?\s*(\d[\d,]*)"
PRICE_MAX = re.compile(r"\b(?:under|below|less than|within)\s*" + NUM, re.I)
PRICE_MIN = re.compile(r"\b(?:above|over|more than)\s*" + NUM, re.I)
WOMEN = re.compile(r"\b(?:for\s+)?(?:women|ladies|female)\b", re.I)
MEN = re.compile(r"\b(?:for\s+)?(?:men|male)\b", re.I)
CHEAPER = re.compile(r"\bcheaper\b", re.I)

def parse_query(text, ref_price=None, price_min=None, price_max=None, brand=None, gender=None):
    """Returns (style words left over, Qdrant filter or None)."""
    if m := PRICE_MAX.search(text):
        price_max = float(m.group(1).replace(",", ""))
    if m := PRICE_MIN.search(text):
        price_min = float(m.group(1).replace(",", ""))
    if CHEAPER.search(text) and ref_price:
        price_max = min(price_max or ref_price, ref_price - 1)
    if WOMEN.search(text):
        gender = "Women"
    elif MEN.search(text):
        gender = "Men"
    style = text
    for rx in (PRICE_MAX, PRICE_MIN, WOMEN, MEN, CHEAPER):
        style = rx.sub("", style)
    style = re.sub(r"\b(?:like this|but|and|similar)\b", "", style, flags=re.I).strip(" ,.")

    must = []
    if price_min is not None or price_max is not None:
        must.append(models.FieldCondition(key="price", range=models.Range(gte=price_min, lte=price_max)))
    if brand:
        must.append(models.FieldCondition(key="brand", match=models.MatchValue(value=brand)))
    if gender:
        must.append(models.FieldCondition(key="gender", match=models.MatchValue(value=gender)))
    return style, (models.Filter(must=must) if must else None)

def guided(vec, style, subject, alpha=1.0):
    """Moves the image vector toward the style words: v + alpha * (t('shoe in blue') - t('shoe'))."""
    if not style:
        return vec
    t = encode_text([f"{subject} {style}", subject])
    q = vec + alpha * (t[0] - t[1])
    return q / q.norm()