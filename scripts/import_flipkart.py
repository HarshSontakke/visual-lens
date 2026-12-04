"""Adds Flipkart products to the Qdrant 'products' collection, next to the Kaggle catalog.

Needs a .env file in C:\\Visual-Lens with your Flipkart affiliate details:
    FK_AFFILIATE_ID=yourtrackingid
    FK_AFFILIATE_TOKEN=yourtoken

Usage (from C:\\Visual-Lens, with .venv active and Qdrant running):
    python -m scripts.import_flipkart --list
    python -m scripts.import_flipkart --categories mobiles,laptops --limit 500

Product images are not stored: each one is downloaded into memory, turned into a CLIP vector,
and the app shows it from Flipkart's own image link. Re-running updates the same products.
"""
import argparse, io, json, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://affiliate-api.flipkart.net/affiliate"
BROWSER = {"User-Agent": "Mozilla/5.0"}


def load_env(path=".env"):
    env = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def get_json(url, env):
    headers = {"Fk-Affiliate-Id": env["FK_AFFILIATE_ID"], "Fk-Affiliate-Token": env["FK_AFFILIATE_TOKEN"], **BROWSER}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def categories(env, fetch=get_json):
    """Category name -> product feed URL (v1.1.0 feeds only)."""
    data = fetch(f"{API}/api/{env['FK_AFFILIATE_ID']}.json", env)
    out = {}
    for name, item in data["apiGroups"]["affiliate"]["apiListings"].items():
        variant = item.get("availableVariants", {}).get("v1.1.0")
        if variant and variant.get("get"):
            out[name] = variant["get"]
    return out


def fetch_products(url, limit, env, fetch=get_json):
    """Reads feed pages (500 products each) until `limit` in-stock products with an image are collected."""
    items = []
    while url and len(items) < limit:
        data = fetch(url, env)
        for p in data.get("products") or data.get("productInfoList") or []:
            b = p.get("productBaseInfoV1") or {}
            images = b.get("imageUrls") or {}
            image = images.get("400x400") or images.get("800x800") or images.get("200x200")
            if not b.get("productId") or not image or b.get("inStock") is False:
                continue
            price = (b.get("flipkartSpecialPrice") or b.get("flipkartSellingPrice") or {}).get("amount")
            items.append(dict(pid=b["productId"], name=b.get("title") or "Flipkart product",
                              brand=b.get("productBrand"), price=price,
                              image_url=image, url=b.get("productUrl")))
        url = data.get("nextUrl")
    return items[:limit]


def point_id(pid):
    """Stable id, so importing the same product again updates it instead of duplicating it."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "flipkart:" + pid))


def payload(item, category):
    return dict(name=item["name"], brand=item["brand"], price=item["price"],
                category=category, sub_category=category, article_type=category,
                colour=None, gender=None, usage=None,
                image_url=item["image_url"], url=item["url"], source="flipkart")


def download(url):
    from PIL import Image
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=BROWSER), timeout=20) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    except Exception:
        return None


def import_category(name, feed_url, limit, env):
    import torch
    from qdrant_client import models
    from app.clip_model import DEVICE, MODEL, PREPROCESS
    from app.db import client

    items = fetch_products(feed_url, limit, env)
    added = []
    for start in range(0, len(items), 64):
        chunk = items[start:start + 64]
        with ThreadPoolExecutor(8) as ex:
            images = list(ex.map(download, [i["image_url"] for i in chunk]))
        pairs = [(i, im) for i, im in zip(chunk, images) if im is not None]
        if not pairs:
            continue
        with torch.no_grad():
            batch = torch.stack([PREPROCESS(im) for _, im in pairs]).to(DEVICE)
            v = MODEL.encode_image(batch)
            vecs = (v / v.norm(dim=-1, keepdim=True)).float().cpu().numpy()
        client.upsert("products", points=[
            models.PointStruct(id=point_id(i["pid"]), vector=vec.tolist(), payload=payload(i, name))
            for (i, _), vec in zip(pairs, vecs)])
        added += [dict(i, category=name) for i, _ in pairs]
        print(f"  {name}: {len(added)} / {len(items)} added", flush=True)
    return added


def save_list(rows, path=Path("data/flipkart.parquet")):
    """Keeps a list of imported products (used by the API for brand names)."""
    import pandas as pd
    df = pd.DataFrame(rows)
    if path.exists():
        df = pd.concat([pd.read_parquet(path), df]).drop_duplicates("pid", keep="last")
    df.to_parquet(path, index=False)
    return len(df)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="print the category names and stop")
    ap.add_argument("--categories", default="", help="comma-separated names from --list")
    ap.add_argument("--limit", type=int, default=500, help="products per category")
    args = ap.parse_args()

    env = load_env()
    cats = categories(env)
    if args.list or not args.categories:
        print("\n".join(sorted(cats)))
        print(f"\n{len(cats)} categories. Import with: python -m scripts.import_flipkart --categories name1,name2")
        return

    rows = []
    for name in [c.strip() for c in args.categories.split(",") if c.strip()]:
        if name not in cats:
            print(f"Unknown category: {name} (run with --list to see the names)")
            continue
        rows += import_category(name, cats[name], args.limit, env)
    if rows:
        total = save_list(rows)
        print(f"Done: {len(rows)} products added now, {total} Flipkart products in total. Restart the API.")


if __name__ == "__main__":
    main()