# Visual-Lens

**Photograph any product and find the closest matches in a 44,000-item fashion catalog. Then refine the results in plain English, for example "but in blue, under 2000".**

▶ **Demo video:** _coming soon_ <!-- replace with your video link -->

## What it does

- **Search by image.** Upload a photo or use the live camera. You get the 10 most similar catalog products.
- **Pick an object.** If the photo has several items, it detects each one and you choose which to search for.
- **Refine with text.** "but in blue" shifts the search toward that style. "under 2000", "cheaper" and "for women" become filters.
- **Brand recognition.** It reads logos and text on the product (OCR) and checks them against the brands of the most similar products.
- **Safety gate.** NSFW and harmful images are blocked with "This image can't be processed". Photos that don't show a product get a hint to retake the photo.
- **Feedback button.** Users can flag bad results, which are saved for later evaluation.

## Tech stack

| Layer | Tools |
| --- | --- |
| Embeddings | [OpenCLIP](https://github.com/mlfoundations/open_clip) ViT-B/32 (OpenAI weights), 512-d image + text vectors |
| Vector search | [Qdrant](https://qdrant.tech/) (Docker), cosine similarity, payload filters on price / brand / gender |
| Object detection | OWLv2 (`google/owlv2-base-patch16-ensemble`) |
| Safety | `Falconsai/nsfw_image_detection` + CLIP zero-shot prompts |
| Brand recognition | EasyOCR + RapidFuzz fuzzy matching, fused with a nearest-neighbour brand vote |
| Backend | FastAPI, Python 3.12, PyTorch |
| Frontend | React 19 + TypeScript + Vite, with a live camera view |
| Tests | pytest + httpx |

## How it works

```
photo ──► safety gate ──► (optional) OWLv2 crop ──► CLIP image vector
                                                        │
"but in blue, under 2000" ──► parse text ──┬── style words ──► vector shift: v + (t("shoe in blue") − t("shoe"))
                                           └── price / gender / brand ──► Qdrant filter
                                                        │
                                   Qdrant top-k search ──► results + brand (OCR 60% + neighbour vote 40%)
```

1. **Indexing (done once).** Every catalog image is encoded with CLIP. The vectors and product details (name, brand, price, type, gender) are loaded into Qdrant.
2. **Safety.** An NSFW classifier runs first. Then the CLIP vector is compared with a few text prompts ("a weapon", "a screenshot of text"…) to block harmful images or warn when there's no product.
3. **Text-guided search.** Price, gender and brand phrases become exact filters. The words left over ("in blue") move the image vector in the direction between two text vectors, so the results keep the item's shape but change its style.
4. **Brand.** OCR text is fuzzy-matched against the 423 brands in the catalog. That's combined with a similarity-weighted vote among the nearest products.

## Accuracy

The test set is 102 real-world product photos. 63 of them show a product type that exists in the catalog, and each was labelled with its catalog type by hand. The other 39 (electronics, food, drinks) are left out of the score.

| Metric | Score |
| --- | --- |
| **Type precision@10**: share of the top-10 results that are the right product type | **0.37** |
| Recall@10: exact catalog item found in the top 10 | not measured yet |

This is the baseline with general-purpose CLIP. The test photos are harder than the catalog, which is all clean studio shots: they include people wearing the item, shop shelves and several items in one photo. All runs are logged in [experiments.md](experiments.md). The test photos aren't in this repo.

To reproduce, put your photos in `data/test/`, run `python -m scripts.make_queries`, fill in `article_type` in `data/test/queries.csv`, and run `python -m scripts.evaluate`.

## Run it locally

Requirements: Python 3.12, Node 20+ and Docker.

```powershell
# 1. Backend dependencies
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 2. Vector database
docker compose up -d

# 3. Data: put these in data/ (built from the dataset below)
#    data/catalog.parquet   product details
#    data/embeddings.npy    CLIP vectors, same row order as the catalog
#    data/images_384/       product images resized to 384 px
python -m scripts.index_qdrant

# 4. API on http://localhost:8000
uvicorn app.main:app --reload --port 8000

# 5. Web app on http://localhost:5173 (sends /api requests to port 8000)
cd frontend
npm install
npm run dev
```

Tests: `pytest`

## Project structure

```
app/
  main.py          routes: /api/search, /api/detect, /api/filters, /api/feedback, /api/health
  clip_model.py    CLIP loader + encode_image / encode_text
  db.py            Qdrant client
  safety.py        NSFW + harmful-content gate
  detect.py        OWLv2 object detection
  query.py         text -> filters + text-guided query vector
  brand.py         OCR + neighbour-vote brand recognition
scripts/
  index_qdrant.py  load embeddings + metadata into Qdrant
  search_cli.py    search from the terminal
  make_queries.py  list test photos into data/test/queries.csv
  evaluate.py      Type precision@10, Recall@10
notebooks/         Kaggle notebook cells (catalog + embeddings)
frontend/          React + Vite app
tests/             API tests
```

## Dataset

[Fashion Product Images Dataset](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-dataset) by Param Aggarwal on Kaggle. It has 44,419 products across 142 product types and 423 brands, with prices, and is released under the MIT licence. The images and derived data files are not in this repo.

## What I'd do next

- **Use a fashion-specific model.** Swap general CLIP for a fashion-tuned model such as FashionCLIP or Marqo-FashionSigLIP, re-index, and compare the scores in `experiments.md`.
- **Fix the CLIP activation setting.** Load `ViT-B-32-quickgelu` so the model runs the way the OpenAI weights were trained.
- **Add more products through APIs.** Pull live catalogs from retailer and affiliate APIs, so results cover current stock and real prices, not just one static dataset.
- **Measure exact-item recall.** Build a set of photos of known catalog items and track Recall@10.
- **Learn from feedback.** Use the stored feedback to tune the text-guidance strength and the brand weighting.
